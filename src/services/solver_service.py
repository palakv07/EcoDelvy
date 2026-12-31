"""Runs one optimisation at a time."""

import logging
import threading
import time

from ..config import Settings
from ..core.solvers import create_solver
from ..errors import SolverBusy, SolverError
from ..models import ProblemPayload
from .distance_cache import DistanceCacheService
from .problem_builder import apply_matrices, build_problem
from .result_store import ResultStore
from .solution_builder import build_solution

logger = logging.getLogger(__name__)


class SolverService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.distance_cache = DistanceCacheService(
            settings.distance_cache_db, settings.osrm_base_url)
        self.results = ResultStore(settings.results_dir)
        self._lock = threading.Lock()

    def is_busy(self) -> bool:
        return self._lock.locked()

    def reserve(self) -> None:
        """Claim the solver; `run_reserved` releases it."""
        if not self._lock.acquire(blocking=False):
            raise SolverBusy("The solver is already running. Try again shortly.")

    def solve(self, payload: ProblemPayload, **options) -> dict:
        self.reserve()
        return self.run_reserved(payload, **options)

    def run_reserved(self, payload: ProblemPayload, solver: str, time_limit: int,
                     vehicle_penalty_weight, distance_weight: float, mip_gap: float) -> dict:
        try:
            started = time.time()
            built = build_problem(payload)
            if not built.customers:
                return {"status": "no_active_customers", "date": built.date}
            engine = create_solver(solver, built.problem)
            km, times, source = self.distance_cache.matrices(built.locations)
            apply_matrices(built.problem, km, times)
            if vehicle_penalty_weight is None:
                vehicle_penalty_weight = getattr(self.settings, f"{solver}_vehicle_penalty")
            plans, objective = engine.solve(
                time_limit, vehicle_penalty_weight, distance_weight, mip_gap)
            solution = build_solution(built, plans)
            if not plans:
                reasons = "; ".join(sorted({d["reason"] for d in solution["dropped_customers"]}))
                raise SolverError(f"No customer could be scheduled. {reasons}.")
            elapsed = round(time.time() - started, 2)
            logger.info("Finished in %.2fs", elapsed)
            return self.results.save({
                "status": "success", "date": built.date, "solver": solver,
                "execution_time_seconds": elapsed, "distance_source": source,
                "objective_value": round(objective, 2), **solution,
            })
        finally:
            self._lock.release()

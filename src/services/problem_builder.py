"""Turns a validated payload into solver input."""

import math
from dataclasses import dataclass
from typing import List, Tuple

from ..core.solvers import Problem
from ..models import ProblemPayload

FULL_DAY = (240, 1260)


@dataclass
class BuiltProblem:
    problem: Problem
    locations: List[Tuple[float, float]]
    customers: list  # aligned with nodes 1..n
    vehicles: list
    date: str


def build_problem(payload: ProblemPayload) -> BuiltProblem:
    date = payload.solve_date()
    active = []
    for customer in payload.customers:
        if customer.demands_units is not None:
            demand = customer.demands_units.get(date, 0)
        else:
            demand = customer.demand_units or 0
        if demand <= 0:
            continue
        window = (customer.time_windows or {}).get(date) or customer.time_window
        active.append((customer, demand,
                       (window.start_min, window.end_min) if window else FULL_DAY))

    shifts = [(v.time_window.start_min, v.time_window.end_min) if v.time_window else FULL_DAY
              for v in payload.vehicles]
    depot_window = ((payload.metadata and payload.metadata.depot_time_window)
                    or payload.depot.time_window)
    if depot_window:
        shifts = [(max(s, depot_window.start_min), min(e, depot_window.end_min))
                  for s, e in shifts]
        shifts = [(s, max(s, e)) for s, e in shifts]

    problem = Problem(
        demands=[0] + [demand for _, demand, _ in active],
        windows=[(min(s for s, _ in shifts), max(e for _, e in shifts))]
        + [window for _, _, window in active],
        capacities=[v.capacity_units for v in payload.vehicles],
        vehicle_windows=shifts,
    )
    return BuiltProblem(
        problem=problem,
        locations=[payload.depot.location] + [c.location for c, _, _ in active],
        customers=[c for c, _, _ in active],
        vehicles=payload.vehicles,
        date=date,
    )


def apply_matrices(problem: Problem, distances, times_by_period) -> None:
    """Pick traffic by the destination's window: morning, afternoon or evening."""
    size = len(distances)

    def period(node: int) -> str:
        if node == 0:
            return "afternoon"
        start = problem.windows[node][0]
        return "morning" if start < 720 else "afternoon" if start < 1080 else "evening"

    problem.distances = distances
    problem.travel = [[math.ceil(times_by_period[period(j)][i][j]) for j in range(size)]
                      for i in range(size)]

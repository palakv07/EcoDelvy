"""Creates solver engines. Gurobi is optional."""

from importlib.util import find_spec
from typing import List

from ...errors import SolverUnavailable
from .base import BaseSolver, Problem, SolverType


def available_solvers() -> List[str]:
    names = [SolverType.ORTOOLS.value]
    if find_spec("gurobipy"):
        names.append(SolverType.GUROBI.value)
    return names


def create_solver(name: str, problem: Problem) -> BaseSolver:
    if name not in [s.value for s in SolverType]:
        raise SolverUnavailable(f"Unknown solver '{name}'. Use 'ortools' or 'gurobi'.")
    if name not in available_solvers():
        raise SolverUnavailable(
            "Gurobi is not installed. Run: pip install -r requirements-gurobi.txt")
    if name == SolverType.GUROBI:
        from .gurobi_solver import GurobiSolver
        return GurobiSolver(problem)
    from .ortools_solver import ORToolsSolver
    return ORToolsSolver(problem)

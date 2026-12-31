"""Shared solver contract. Index 0 of every node list is the depot."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Tuple

Window = Tuple[int, int]


class SolverType(str, Enum):
    ORTOOLS = "ortools"
    GUROBI = "gurobi"


@dataclass
class Problem:
    demands: List[int]
    windows: List[Window]          # minutes; when service may start
    capacities: List[int]
    vehicle_windows: List[Window]  # shift of each vehicle
    distances: List[List[float]] = field(default_factory=list)  # km
    travel: List[List[int]] = field(default_factory=list)       # minutes

    def service_minutes(self, node: int) -> int:
        """10 minutes plus 2 per unit; none at the depot."""
        return 0 if node == 0 else 10 + 2 * self.demands[node]


@dataclass
class RoutePlan:
    vehicle: int
    nodes: List[int]   # starts and ends with 0
    times: List[int]   # departure, service start per stop, return
    objective: Optional[float] = None


class BaseSolver(ABC):
    def __init__(self, problem: Problem):
        self.problem = problem

    @abstractmethod
    def solve(self, time_limit: int, vehicle_penalty: float,
              distance_weight: float, mip_gap: float) -> Tuple[List[RoutePlan], float]:
        """Return the used routes and the objective value."""

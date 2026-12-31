"""OR-Tools routing engine."""

import logging

from ortools.constraint_solver import pywrapcp, routing_enums_pb2

from .base import BaseSolver, RoutePlan

logger = logging.getLogger(__name__)

DROP_PENALTY = 10_000_000_000  # serving a customer always beats skipping it


class ORToolsSolver(BaseSolver):
    def solve(self, time_limit, vehicle_penalty, distance_weight, mip_gap):
        p = self.problem
        size, fleet = len(p.demands), len(p.capacities)
        manager = pywrapcp.RoutingIndexManager(size, fleet, 0)
        routing = pywrapcp.RoutingModel(manager)
        node = manager.IndexToNode

        # Costs are in hundredths of a km.
        cost = routing.RegisterTransitCallback(
            lambda a, b: int(round(p.distances[node(a)][node(b)] * 100 * distance_weight)))
        routing.SetArcCostEvaluatorOfAllVehicles(cost)
        routing.SetFixedCostOfAllVehicles(int(vehicle_penalty))

        demand = routing.RegisterUnaryTransitCallback(lambda a: p.demands[node(a)])
        routing.AddDimensionWithVehicleCapacity(demand, 0, p.capacities, True, "Capacity")

        # Cumul is the service start time, so a leg is service at origin + travel.
        transit = routing.RegisterTransitCallback(
            lambda a, b: p.service_minutes(node(a)) + p.travel[node(a)][node(b)])
        horizon = max(end for _, end in p.windows + p.vehicle_windows)
        routing.AddDimension(transit, horizon, horizon, False, "Time")
        time = routing.GetDimensionOrDie("Time")

        for i in range(1, size):
            time.CumulVar(manager.NodeToIndex(i)).SetRange(*p.windows[i])
            routing.AddDisjunction([manager.NodeToIndex(i)], DROP_PENALTY)
        for v in range(fleet):
            start, end = p.vehicle_windows[v]
            time.CumulVar(routing.Start(v)).SetRange(start, end)
            time.CumulVar(routing.End(v)).SetRange(start, end)
            routing.AddVariableMinimizedByFinalizer(time.CumulVar(routing.End(v)))
            routing.AddVariableMaximizedByFinalizer(time.CumulVar(routing.Start(v)))

        params = pywrapcp.DefaultRoutingSearchParameters()
        params.first_solution_strategy = (
            routing_enums_pb2.FirstSolutionStrategy.PARALLEL_CHEAPEST_INSERTION)
        params.local_search_metaheuristic = (
            routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH)
        params.time_limit.seconds = time_limit

        logger.info("OR-Tools searching: %d customers, %d vehicles, %ds limit",
                    size - 1, fleet, time_limit)
        solution = routing.SolveWithParameters(params)
        if not solution:
            logger.warning("OR-Tools found no solution")
            return [], 0.0

        plans = []
        for v in range(fleet):
            index = routing.Start(v)
            nodes, times = [], []
            while True:
                nodes.append(node(index))
                times.append(solution.Min(time.CumulVar(index)))
                if routing.IsEnd(index):
                    break
                index = solution.Value(routing.NextVar(index))
            if len(nodes) > 2:
                plans.append(RoutePlan(v, nodes, times))
        return plans, solution.ObjectiveValue() / 100.0

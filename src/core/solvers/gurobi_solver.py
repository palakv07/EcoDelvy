"""Gurobi MILP engine (two-index formulation per vehicle)."""

import logging

import gurobipy as gp
from gurobipy import GRB

from ...errors import SolverError
from .base import BaseSolver, RoutePlan

logger = logging.getLogger(__name__)

DROP_PENALTY = 1e7


class GurobiSolver(BaseSolver):
    def solve(self, time_limit, vehicle_penalty, distance_weight, mip_gap):
        try:
            return self._solve(time_limit, vehicle_penalty, distance_weight, mip_gap)
        except gp.GurobiError as error:
            raise SolverError(f"Gurobi: {error}. Larger problems need a full licence; "
                              "OR-Tools has no size limit.") from error

    def _solve(self, time_limit, vehicle_penalty, distance_weight, mip_gap):
        p = self.problem
        nodes, customers = range(len(p.demands)), range(1, len(p.demands))
        fleet = range(len(p.capacities))
        big_m = 3 * max(end for _, end in p.windows + p.vehicle_windows)

        with gp.Env(params={"OutputFlag": 0}) as env, gp.Model("cvrptw", env=env) as m:
            m.Params.TimeLimit = time_limit
            m.Params.MIPGap = mip_gap
            x = m.addVars([(i, j, k) for k in fleet for i in nodes for j in nodes if i != j],
                          vtype=GRB.BINARY)
            used = m.addVars(fleet, vtype=GRB.BINARY)
            dropped = m.addVars(customers, vtype=GRB.BINARY)
            start = m.addVars(fleet, lb=[w[0] for w in p.vehicle_windows],
                              ub=[w[1] for w in p.vehicle_windows])
            end = m.addVars(fleet, lb=[w[0] for w in p.vehicle_windows],
                            ub=[w[1] for w in p.vehicle_windows])
            at = m.addVars(customers, lb=[p.windows[i][0] for i in customers],
                           ub=[p.windows[i][1] for i in customers])

            visit = {(i, k): gp.quicksum(x[i, j, k] for j in nodes if j != i)
                     for i in nodes for k in fleet}
            m.addConstrs(gp.quicksum(visit[i, k] for k in fleet) + dropped[i] == 1
                         for i in customers)
            m.addConstrs(visit[i, k] == gp.quicksum(x[j, i, k] for j in nodes if j != i)
                         for i in nodes for k in fleet)
            m.addConstrs(visit[0, k] == used[k] for k in fleet)
            m.addConstrs(visit[i, k] <= used[k] for i in customers for k in fleet)
            m.addConstrs(gp.quicksum(p.demands[i] * visit[i, k] for i in customers)
                         <= p.capacities[k] for k in fleet)

            # Time propagation along used arcs (this also rules out subtours).
            for k in fleet:
                for i in customers:
                    service = p.service_minutes(i)
                    m.addConstr(at[i] >= start[k] + p.travel[0][i] - big_m * (1 - x[0, i, k]))
                    m.addConstr(end[k] >= at[i] + service + p.travel[i][0]
                                - big_m * (1 - x[i, 0, k]))
                    for j in customers:
                        if i != j:
                            m.addConstr(at[j] >= at[i] + service + p.travel[i][j]
                                        - big_m * (1 - x[i, j, k]))

            m.setObjective(
                gp.quicksum(p.distances[i][j] * distance_weight * x[i, j, k] for i, j, k in x)
                + vehicle_penalty * used.sum() + DROP_PENALTY * dropped.sum(), GRB.MINIMIZE)
            logger.info("Gurobi optimising: %d variables", len(x))
            m.optimize()
            if m.SolCount == 0:
                logger.warning("Gurobi found no solution (status %s)", m.Status)
                return [], 0.0

            plans = []
            for k in fleet:
                following = {i: j for i, j, v in x if v == k and x[i, j, v].X > 0.5}
                if 0 not in following:
                    continue
                route = [0, following[0]]
                while route[-1] != 0:
                    route.append(following[route[-1]])
                plans.append(RoutePlan(k, route, self._schedule(k, route)))
            return plans, m.ObjVal

    def _schedule(self, vehicle, route):
        """Earliest service times, leaving the depot as late as the first stop allows."""
        p = self.problem
        first = route[1]
        clock = max(p.vehicle_windows[vehicle][0], p.windows[first][0] - p.travel[0][first])
        times = [clock]
        for a, b in zip(route, route[1:]):
            clock += p.service_minutes(a) + p.travel[a][b]
            if b:
                clock = max(clock, p.windows[b][0])
            times.append(clock)
        return times

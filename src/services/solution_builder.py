"""All route metrics are computed here, identically for every solver."""

from typing import List

from ..core.solvers import RoutePlan
from ..utils import clock, duration
from .problem_builder import BuiltProblem


def _route(built: BuiltProblem, plan: RoutePlan) -> dict:
    p = built.problem
    vehicle = built.vehicles[plan.vehicle]
    load = sum(p.demands[n] for n in plan.nodes)
    remaining, stops, previous, departed = load, [], 0, plan.times[0]
    distance = travel = waiting = 0.0

    for position, (node, start) in enumerate(zip(plan.nodes, plan.times)):
        leg_km = p.distances[previous][node] if position else 0.0
        leg_min = p.travel[previous][node] if position else 0
        arrival = departed + leg_min if position else start
        service = p.service_minutes(node)
        distance += leg_km
        travel += leg_min
        waiting += max(0, start - arrival)
        customer = built.customers[node - 1] if node else None
        stops.append({
            "type": "customer" if node else "depot",
            "customer_id": customer.id if customer else None,
            "name": (customer.name or str(customer.id)) if customer else "Depot",
            "location": list(built.locations[node]),
            "arrival_min": arrival,
            "start_min": start,
            "departure_min": start + service,
            "arrival": clock(arrival),
            "start": clock(start),
            "window": [clock(t) for t in p.windows[node]] if node else None,
            "demand": p.demands[node],
            "load_after": remaining - p.demands[node],
            "leg_km": round(leg_km, 2),
            "leg_min": leg_min,
        })
        remaining -= p.demands[node]
        previous, departed = node, start + service

    total = plan.times[-1] - plan.times[0]
    service_total = sum(p.service_minutes(n) for n in plan.nodes)
    capacity = p.capacities[plan.vehicle]
    return {
        "vehicle_id": str(vehicle.id),
        "vehicle_type": vehicle.type,
        "stops": stops,
        "num_customers": len(stops) - 2,
        "distance_km": round(distance, 2),
        "load_units": load,
        "capacity": capacity,
        "saturation_pct": round(load / capacity * 100, 1) if capacity else 0,
        "start": clock(plan.times[0]),
        "end": clock(plan.times[-1]),
        "duration_minutes": total,
        "duration": duration(total),
        "travel_minutes": travel,
        "service_minutes": service_total,
        "waiting_minutes": waiting,
    }


def _dropped(built: BuiltProblem, served: set) -> List[dict]:
    p = built.problem
    result = []
    for node, customer in enumerate(built.customers, start=1):
        if node in served:
            continue
        if p.demands[node] > max(p.capacities, default=0):
            reason = "Demand is larger than any selected vehicle"
        elif all(max(s + p.travel[0][node], p.windows[node][0]) > p.windows[node][1]
                 or max(s + p.travel[0][node], p.windows[node][0])
                 + p.service_minutes(node) + p.travel[node][0] > e
                 for s, e in p.vehicle_windows):
            reason = "Cannot be reached and returned from within the time windows"
        else:
            reason = "Not enough vehicle capacity or time for all customers"
        result.append({"customer_id": customer.id, "name": customer.name or str(customer.id),
                       "location": list(customer.location), "demand": p.demands[node],
                       "window": [clock(t) for t in p.windows[node]], "reason": reason})
    return result


def build_solution(built: BuiltProblem, plans: List[RoutePlan]) -> dict:
    routes = [_route(built, plan) for plan in plans]
    served = {n for plan in plans for n in plan.nodes if n}
    distance = sum(r["distance_km"] for r in routes)
    load = sum(r["load_units"] for r in routes)
    capacity = sum(r["capacity"] for r in routes)
    return {
        "summary": {
            "num_vehicles_used": len(routes),
            "total_vehicles_available": len(built.vehicles),
            "customers_served": len(served),
            "customers_total": len(built.customers),
            "total_distance_km": round(distance, 2),
            "total_load": load,
            "average_saturation_pct": round(load / capacity * 100, 1) if capacity else 0,
            "total_duration": duration(sum(r["duration_minutes"] for r in routes)),
            "total_travel": duration(sum(r["travel_minutes"] for r in routes)),
            "total_service": duration(sum(r["service_minutes"] for r in routes)),
        },
        "routes": routes,
        "dropped_customers": _dropped(built, served),
        "depot": list(built.locations[0]),
    }

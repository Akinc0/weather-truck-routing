from datetime import timedelta

from .geo import distance_miles, simplify
from .risk import Risk, classify
from .routing import find_routes
from .weather import load_forecasts

ROUTE_NAMES = ("A", "B", "C")
AVERAGE_RISK_STEP = 0.25


def plan_trip(origin, destination, departure, load_lb, interval):
    routes, truck_profile = find_routes(origin, destination, load_lb)
    stops = [checkpoint_miles(route.total_miles, interval) for route in routes]
    positions = [
        [route.position_at(mile) for mile in miles] for route, miles in zip(routes, stops)
    ]
    forecasts = load_forecasts([point for points in positions for point in points])

    planned = []
    for name, route, miles, points in zip(ROUTE_NAMES, routes, stops, positions):
        checkpoints = [
            build_checkpoint(route, mile, point, departure, load_lb, forecasts)
            for mile, point in zip(miles, points)
        ]
        planned.append(build_route(name, route, checkpoints, departure))

    planned.sort(key=preference)
    return {
        "routes": planned,
        "recommendation": recommend(planned),
        "truck_profile": truck_profile,
    }


def checkpoint_miles(total, interval):
    miles = []
    mile = 0
    while mile < total:
        miles.append(mile)
        mile += interval
    return miles + [total]


def build_checkpoint(route, mile, point, departure, load_lb, forecasts):
    eta = departure + timedelta(seconds=route.seconds_at(mile))
    weather = forecasts.at(point, eta.timestamp())
    risk, causes = classify(weather, load_lb)
    return {
        "mile": round(mile, 1),
        "lat": round(point[0], 5),
        "lon": round(point[1], 5),
        "eta": eta.isoformat(),
        "weather": weather,
        "risk": int(risk),
        "causes": causes,
    }


def build_route(name, route, checkpoints, departure):
    segments = []
    miles_by_risk = [0.0] * len(Risk)
    index = 0
    for start, end in zip(checkpoints, checkpoints[1:]):
        risk = max(start["risk"], end["risk"])
        miles_by_risk[risk] += end["mile"] - start["mile"]
        coords = [(start["lat"], start["lon"])]
        while index < len(route.miles) and route.miles[index] < end["mile"]:
            if route.miles[index] > start["mile"]:
                coords.append(route.coords[index])
            index += 1
        coords.append((end["lat"], end["lon"]))
        line = [[round(lon, 5), round(lat, 5)] for lat, lon in simplify(coords)]
        segments.append({"risk": risk, "coordinates": line})

    total = sum(miles_by_risk)
    average = sum(risk * miles for risk, miles in enumerate(miles_by_risk)) / total
    return {
        "name": name,
        "distance_miles": round(route.total_miles, 1),
        "duration_seconds": round(route.total_seconds),
        "arrival": (departure + timedelta(seconds=route.total_seconds)).isoformat(),
        "miles_by_risk": [round(miles, 1) for miles in miles_by_risk],
        "average_risk": round(average, 2),
        "worst_risk": max(point["risk"] for point in checkpoints),
        "checkpoints": checkpoints,
        "segments": segments,
    }


def preference(route):
    miles = route["miles_by_risk"]
    return (
        route["worst_risk"] == Risk.NO_TRAVEL,
        round(miles[Risk.NO_TRAVEL]),
        round(miles[Risk.SEVERE]),
        round(miles[Risk.HIGH]),
        round(route["average_risk"] / AVERAGE_RISK_STEP),
        route["duration_seconds"],
    )


def recommend(ranked):
    best = ranked[0]
    if best["worst_risk"] == Risk.NO_TRAVEL:
        return {
            "route": None,
            "reason": "Every route crosses No Travel conditions. Try a later departure.",
        }
    if len(ranked) == 1:
        return {"route": best["name"], "reason": "It is the only route available."}

    fastest = min(ranked, key=lambda route: route["duration_seconds"])
    if fastest is best:
        reason = "It is the fastest route and no other route is clearly safer."
    else:
        minutes = round((best["duration_seconds"] - fastest["duration_seconds"]) / 60)
        reason = f"{safer_because(best, fastest)} and takes {format_minutes(minutes)} longer."
    return {"route": best["name"], "reason": reason}


def safer_because(best, fastest):
    for risk, label in (
        (Risk.NO_TRAVEL, "No Travel"),
        (Risk.SEVERE, "Severe"),
        (Risk.HIGH, "High"),
    ):
        saved = round(fastest["miles_by_risk"][risk]) - round(best["miles_by_risk"][risk])
        if saved > 0:
            return f"It has {saved} fewer {label} miles than the fastest route, {fastest['name']},"
    return f"It has a lower average risk than the fastest route, {fastest['name']},"


def format_minutes(minutes):
    hours, rest = divmod(minutes, 60)
    return f"{hours} h {rest} min" if hours else f"{rest} min"


def same_place(origin, destination):
    return distance_miles(origin, destination) < 1

from functools import cached_property
from math import cos, radians

import requests

from .exceptions import RouteNotFound, UpstreamError
from .geo import cumulative_miles, decode_polyline, distance_miles, interpolate

VALHALLA_URL = "https://valhalla1.openstreetmap.de"
OSRM_URL = "https://router.project-osrm.org/route/v1/driving"

ROUTE_COUNT = 3
MAX_SHARED_ROAD = 0.85
MAX_DETOUR = 1.5
MAX_SNAP_MILES = 10
VIA_OFFSETS = (0.12, -0.12, 0.22, -0.22)

EMPTY_TRUCK_LB = 33_000
LB_PER_TONNE = 2204.62


class TruckRouterUnavailable(Exception):
    pass


class Route:
    def __init__(self, coords, miles, seconds):
        self.coords = coords
        self.miles = miles
        self.seconds = seconds

    @cached_property
    def axes(self):
        return list(zip(*self.coords))

    @property
    def total_miles(self):
        return self.miles[-1]

    @property
    def total_seconds(self):
        return self.seconds[-1]

    def position_at(self, mile):
        lats, lons = self.axes
        return interpolate(self.miles, lats, mile), interpolate(self.miles, lons, mile)

    def seconds_at(self, mile):
        return interpolate(self.miles, self.seconds, mile)


def find_routes(origin, destination, load_lb):
    try:
        router = valhalla_routes
        routes = router(origin, destination, load_lb, ROUTE_COUNT)
        truck_profile = True
    except TruckRouterUnavailable:
        router = osrm_routes
        routes = router(origin, destination, load_lb, ROUTE_COUNT)
        truck_profile = False

    routes = [route for route in routes if reaches(route, origin, destination)]
    if not routes:
        raise RouteNotFound()

    if len(routes) < ROUTE_COUNT:
        add_via_routes(routes, router, origin, destination, load_lb)

    routes.sort(key=lambda route: route.total_seconds)
    return routes, truck_profile


def reaches(route, origin, destination):
    return (
        distance_miles(route.coords[0], origin) <= MAX_SNAP_MILES
        and distance_miles(route.coords[-1], destination) <= MAX_SNAP_MILES
    )


def add_via_routes(routes, router, origin, destination, load_lb):
    fastest = min(routes, key=lambda route: route.total_seconds)
    for offset in VIA_OFFSETS:
        via = highway_near(offset_midpoint(fastest, origin, destination, offset))
        if via is None:
            continue
        try:
            first = router(origin, via, load_lb, 1)[0]
            second = router(via, destination, load_lb, 1)[0]
        except (RouteNotFound, UpstreamError, TruckRouterUnavailable):
            continue
        candidate = join_routes(first, second)
        if candidate.total_seconds > fastest.total_seconds * MAX_DETOUR:
            continue
        if any(shared_road(candidate, route) > MAX_SHARED_ROAD for route in routes):
            continue
        routes.append(candidate)
        if len(routes) == ROUTE_COUNT:
            return


def join_routes(first, second):
    return Route(
        first.coords + second.coords[1:],
        first.miles + [first.total_miles + mile for mile in second.miles[1:]],
        first.seconds + [first.total_seconds + value for value in second.seconds[1:]],
    )


def offset_midpoint(route, origin, destination, offset):
    lat, lon = route.position_at(route.total_miles / 2)
    scale = cos(radians(lat))
    north = destination[0] - origin[0]
    east = (destination[1] - origin[1]) * scale
    return lat + east * offset, lon - north * offset / scale


def highway_near(point):
    body = {
        "locations": [
            {
                "lat": point[0],
                "lon": point[1],
                "search_filter": {"min_road_class": "primary"},
            }
        ],
        "costing": "truck",
    }
    try:
        response = requests.post(f"{VALHALLA_URL}/locate", json=body, timeout=15)
        response.raise_for_status()
        edges = response.json()[0].get("edges")
    except (requests.RequestException, ValueError, IndexError):
        return None
    if not edges:
        return None
    return edges[0]["correlated_lat"], edges[0]["correlated_lon"]


def shared_road(candidate, route):
    tolerance = max(0.2, min(1.5, route.total_miles * 0.01))
    count = max(2, int(route.total_miles / tolerance))
    known = [route.position_at(route.total_miles * i / count) for i in range(count + 1)]
    samples = [candidate.position_at(candidate.total_miles * i / 40) for i in range(1, 40)]
    close = sum(
        any(
            abs(point[0] - other[0]) < 0.03 and distance_miles(point, other) <= tolerance
            for other in known
        )
        for point in samples
    )
    return close / len(samples)


def valhalla_routes(origin, destination, load_lb, count):
    body = {
        "locations": [{"lat": lat, "lon": lon} for lat, lon in (origin, destination)],
        "costing": "truck",
        "costing_options": {
            "truck": {"weight": round((load_lb + EMPTY_TRUCK_LB) / LB_PER_TONNE, 1)}
        },
        "alternates": count - 1,
        "units": "miles",
    }
    try:
        response = requests.post(f"{VALHALLA_URL}/route", json=body, timeout=30)
        data = response.json()
    except (requests.RequestException, ValueError) as error:
        raise TruckRouterUnavailable from error

    if response.status_code == 400 and data.get("error_code") in (171, 442):
        raise RouteNotFound()
    if not response.ok:
        raise TruckRouterUnavailable(data.get("error"))

    trips = [data["trip"]] + [item["trip"] for item in data.get("alternates", [])]
    return [parse_valhalla_trip(trip) for trip in trips[:count]]


def parse_valhalla_trip(trip):
    leg = trip["legs"][0]
    coords = decode_polyline(leg["shape"])
    miles = cumulative_miles(coords)
    seconds = [0.0] * len(coords)
    elapsed = 0.0
    for step in leg["maneuvers"]:
        first, last = step["begin_shape_index"], step["end_shape_index"]
        length = miles[last] - miles[first]
        for i in range(first + 1, last + 1):
            share = (miles[i] - miles[first]) / length if length else 1
            seconds[i] = elapsed + step["time"] * share
        elapsed += step["time"]
    return Route(coords, miles, seconds)


def osrm_routes(origin, destination, load_lb, count):
    path = ";".join(f"{lon:.6f},{lat:.6f}" for lat, lon in (origin, destination))
    params = {
        "overview": "full",
        "geometries": "polyline6",
        "annotations": "duration",
        "alternatives": count if count > 1 else "false",
    }
    try:
        response = requests.get(f"{OSRM_URL}/{path}", params=params, timeout=40)
        data = response.json()
    except (requests.RequestException, ValueError) as error:
        raise UpstreamError("The routing service is not responding. Please try again.") from error

    if data.get("code") in ("NoRoute", "NoSegment"):
        raise RouteNotFound()
    if data.get("code") != "Ok":
        raise UpstreamError("The routing service is not responding. Please try again.")
    return [parse_osrm_route(route) for route in data["routes"][:count]]


def parse_osrm_route(route):
    coords = decode_polyline(route["geometry"])
    durations = route["legs"][0]["annotation"]["duration"]
    miles = cumulative_miles(coords)
    if len(durations) == len(coords) - 1:
        seconds = [0.0]
        for duration in durations:
            seconds.append(seconds[-1] + duration)
        scale = route["duration"] / seconds[-1] if seconds[-1] else 1
        seconds = [value * scale for value in seconds]
    else:
        seconds = [route["duration"] * mile / miles[-1] for mile in miles]
    return Route(coords, miles, seconds)

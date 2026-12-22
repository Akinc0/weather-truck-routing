from unittest.mock import patch

from django.test import SimpleTestCase

from trips.exceptions import RouteNotFound
from trips.routing import Route, TruckRouterUnavailable, find_routes

ORIGIN = (40.0, -100.0)
DESTINATION = (42.0, -100.0)


def route(middle_lon, seconds=7200, end=DESTINATION):
    return Route([ORIGIN, (41.0, middle_lon), end], [0, 70, 140], [0, seconds / 2, seconds])


def halves(middle_lon, seconds=7200):
    middle = (41.0, middle_lon)
    return [
        [Route([ORIGIN, middle], [0, 70], [0, seconds / 2])],
        [Route([middle, DESTINATION], [0, 70], [0, seconds / 2])],
    ]


class FindRoutesTests(SimpleTestCase):
    def find(self, answers):
        with (
            patch("trips.routing.valhalla_routes", side_effect=answers),
            patch("trips.routing.highway_near", return_value=(41, -101)),
        ):
            return find_routes(ORIGIN, DESTINATION, 30_000)

    def test_missing_alternatives_are_filled_with_via_routes(self):
        routes, truck_profile = self.find([[route(-100)], *halves(-101, 8000), *halves(-99, 7600)])
        self.assertEqual([r.total_seconds for r in routes], [7200, 7600, 8000])
        self.assertEqual(routes[1].miles, [0, 70, 140])
        self.assertTrue(truck_profile)

    def test_duplicate_and_slow_routes_are_skipped(self):
        answers = [[route(-100)], *halves(-100), *halves(-101, 20_000), *halves(-99), *halves(-98)]
        routes, _ = self.find(answers)
        self.assertEqual({r.coords[1][1] for r in routes}, {-100, -99, -98})

    def test_general_router_is_used_when_truck_router_fails(self):
        found = [route(-100), route(-99), route(-101)]
        with (
            patch("trips.routing.valhalla_routes", side_effect=TruckRouterUnavailable),
            patch("trips.routing.osrm_routes", return_value=found),
        ):
            routes, truck_profile = find_routes(ORIGIN, DESTINATION, 30_000)
        self.assertEqual(len(routes), 3)
        self.assertFalse(truck_profile)

    def test_route_that_stops_short_is_rejected(self):
        with patch("trips.routing.valhalla_routes", return_value=[route(-100, end=(41.5, -100))]):
            with self.assertRaises(RouteNotFound):
                find_routes(ORIGIN, DESTINATION, 30_000)

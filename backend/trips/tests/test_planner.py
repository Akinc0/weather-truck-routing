from datetime import datetime, timezone
from unittest.mock import patch

from django.test import SimpleTestCase

from trips.planner import checkpoint_miles, plan_trip, preference, recommend
from trips.routing import Route
from trips.weather import Forecast, ForecastSet, snap

START = datetime(2030, 1, 1, tzinfo=timezone.utc)


def summary(name, miles_by_risk, average=1.0, seconds=36_000):
    worst = max(risk for risk, miles in enumerate(miles_by_risk) if miles)
    return {
        "name": name,
        "miles_by_risk": miles_by_risk,
        "average_risk": average,
        "duration_seconds": seconds,
        "worst_risk": worst,
    }


def best_of(*routes):
    return recommend(sorted(routes, key=preference))


class RecommendTests(SimpleTestCase):
    def test_no_travel_route_loses_to_severe_route(self):
        blocked = summary("A", [300, 0, 0, 0, 10], seconds=10_000)
        severe = summary("B", [200, 0, 0, 100, 0], seconds=20_000)
        self.assertEqual(best_of(blocked, severe)["route"], "B")

    def test_severe_miles_come_before_high_miles(self):
        severe = summary("A", [300, 0, 0, 20, 0])
        high = summary("B", [100, 0, 220, 0, 0], average=1.9)
        self.assertEqual(best_of(severe, high)["route"], "B")

    def test_average_risk_comes_before_time(self):
        fast = summary("A", [200, 100, 0, 0, 0], average=0.33, seconds=30_000)
        calm = summary("B", [300, 10, 0, 0, 0], average=0.03, seconds=33_600)
        result = best_of(fast, calm)
        self.assertEqual(result["route"], "B")
        self.assertIn("1 h 0 min longer", result["reason"])

    def test_small_risk_difference_does_not_justify_a_detour(self):
        fast = summary("A", [280, 20, 0, 0, 0], average=0.07, seconds=30_000)
        detour = summary("B", [400, 0, 0, 0, 0], average=0, seconds=60_000)
        self.assertEqual(best_of(fast, detour)["route"], "A")

    def test_time_breaks_ties(self):
        slow = summary("A", [300, 0, 0, 0, 0], average=0, seconds=40_000)
        fast = summary("B", [310, 0, 0, 0, 0], average=0, seconds=30_000)
        self.assertEqual(best_of(slow, fast)["route"], "B")

    def test_nothing_recommended_when_all_routes_are_blocked(self):
        first = summary("A", [300, 0, 0, 0, 10])
        second = summary("B", [300, 0, 0, 0, 20])
        self.assertIsNone(best_of(first, second)["route"])


class PlanTripTests(SimpleTestCase):
    def test_checkpoint_miles(self):
        self.assertEqual(checkpoint_miles(60, 25), [0, 25, 50, 60])
        self.assertEqual(checkpoint_miles(50, 25), [0, 25, 50])

    def test_weather_is_read_at_arrival_time(self):
        coords = [(40.0, -100.0), (41.0, -100.0)]
        route = Route(coords, [0, 100], [0, 7200])
        wind = [10, 10, 50, 50]
        forecast = Forecast(START.timestamp(), wind, wind, [0] * 4, [0] * 4)
        cells = {snap((40 + i / 100, -100), 0.05): forecast for i in range(101)}
        with (
            patch("trips.planner.find_routes", return_value=([route], True)),
            patch("trips.planner.load_forecasts", return_value=ForecastSet(0.05, cells)),
        ):
            result = plan_trip(coords[0], coords[1], START, 20_000, 50)

        planned = result["routes"][0]
        self.assertEqual([p["risk"] for p in planned["checkpoints"]], [0, 0, 3])
        self.assertEqual(planned["miles_by_risk"], [50, 0, 0, 50, 0])
        self.assertEqual(planned["average_risk"], 1.5)
        self.assertEqual(planned["checkpoints"][1]["eta"], "2030-01-01T01:00:00+00:00")


class ForecastTests(SimpleTestCase):
    def test_rain_uses_the_hour_being_driven(self):
        forecast = Forecast(0, [10, 20], [10, 20], [0.0, 0.3], [0, 0])
        weather = forecast.at(1800)
        self.assertEqual(weather["wind"], 15)
        self.assertEqual(weather["rain"], 0.3)

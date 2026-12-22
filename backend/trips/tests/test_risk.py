from django.test import SimpleTestCase

from trips.risk import RAIN_LIMITS, SNOW_LIMITS, Risk, classify, precipitation_risk, wind_risk


class WindRiskTests(SimpleTestCase):
    def check(self, load_lb, expected):
        for mph, risk in expected.items():
            with self.subTest(load_lb=load_lb, mph=mph):
                self.assertEqual(wind_risk(mph, load_lb), risk)

    def test_light_load(self):
        self.check(
            30_000,
            {
                24.9: Risk.LOW,
                25: Risk.MODERATE,
                34.5: Risk.MODERATE,
                35: Risk.HIGH,
                45: Risk.SEVERE,
                54.9: Risk.SEVERE,
                55: Risk.NO_TRAVEL,
            },
        )

    def test_load_over_30000(self):
        self.check(40_000, {35: Risk.HIGH, 44.9: Risk.HIGH, 45: Risk.NO_TRAVEL})

    def test_load_over_40000(self):
        self.check(
            40_001,
            {34.9: Risk.MODERATE, 35: Risk.SEVERE, 44.9: Risk.SEVERE, 45: Risk.NO_TRAVEL},
        )


class PrecipitationRiskTests(SimpleTestCase):
    def test_rain(self):
        for value, risk in {
            0: Risk.LOW,
            0.1: Risk.MODERATE,
            0.25: Risk.HIGH,
            0.5: Risk.SEVERE,
            1.0: Risk.SEVERE,
            1.01: Risk.NO_TRAVEL,
        }.items():
            with self.subTest(value=value):
                self.assertEqual(precipitation_risk(value, RAIN_LIMITS), risk)

    def test_snow(self):
        for value, risk in {
            0.4: Risk.LOW,
            0.5: Risk.MODERATE,
            1.0: Risk.HIGH,
            2.0: Risk.SEVERE,
            3.0: Risk.SEVERE,
            3.1: Risk.NO_TRAVEL,
        }.items():
            with self.subTest(value=value):
                self.assertEqual(precipitation_risk(value, SNOW_LIMITS), risk)


class ClassifyTests(SimpleTestCase):
    def test_worst_condition_wins(self):
        risk, causes = classify({"wind": 30, "rain": 0.6, "snow": 0}, 20_000)
        self.assertEqual(risk, Risk.SEVERE)
        self.assertEqual(causes, ["rain"])

    def test_low_risk_has_no_causes(self):
        self.assertEqual(classify({"wind": 5, "rain": 0, "snow": 0}, 20_000), (Risk.LOW, []))

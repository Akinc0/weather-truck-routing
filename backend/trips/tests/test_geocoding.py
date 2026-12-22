from django.test import SimpleTestCase

from trips.geocoding import in_region


class RegionTests(SimpleTestCase):
    def test_region_matches_name_or_code(self):
        place = {"region": "Colorado"}
        for text in ("", "CO", "co", "Colo", "Colorado, US"):
            with self.subTest(text=text):
                self.assertTrue(in_region(place, text))
        self.assertFalse(in_region(place, "Iowa"))

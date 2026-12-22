import requests
from django.core.cache import cache

from .exceptions import UpstreamError
from .regions import REGION_CODES

SEARCH_URL = "https://geocoding-api.open-meteo.com/v1/search"
COUNTRIES = ("US", "CA", "MX")
CACHE_SECONDS = 24 * 60 * 60
MAX_RESULTS = 6


def search_places(query):
    name, _, region = (part.strip() for part in query.partition(","))
    if len(name) < 2:
        return []
    key = f"places:{name.lower().encode().hex()}"
    places = cache.get(key)
    if places is None:
        places = fetch_places(name)
        cache.set(key, places, CACHE_SECONDS)
    matches = [place for place in places if in_region(place, region)]
    return [
        {"label": place["label"], "lat": place["lat"], "lon": place["lon"]}
        for place in matches[:MAX_RESULTS]
    ]


def fetch_places(name):
    params = {"name": name, "count": 100, "language": "en", "format": "json"}
    try:
        response = requests.get(SEARCH_URL, params=params, timeout=10)
        response.raise_for_status()
        results = response.json().get("results", [])
    except (requests.RequestException, ValueError) as error:
        raise UpstreamError("Place search is not responding. Please try again.") from error

    places = {}
    for result in results:
        if result.get("country_code") not in COUNTRIES:
            continue
        region = result.get("admin1", "")
        label = ", ".join(filter(None, [result["name"], region, result["country_code"]]))
        places.setdefault(
            label,
            {
                "label": label,
                "region": region,
                "lat": result["latitude"],
                "lon": result["longitude"],
            },
        )
    return list(places.values())


def in_region(place, text):
    wanted = text.split(",")[0].strip().lower()
    if not wanted:
        return True
    region = place["region"].lower()
    return region.startswith(wanted) or REGION_CODES.get(region, "").lower() == wanted

from concurrent.futures import ThreadPoolExecutor
from math import ceil, floor

import requests
from django.core.cache import cache

from .exceptions import UpstreamError

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
FORECAST_DAYS = 10
CACHE_SECONDS = 30 * 60
BATCH_SIZE = 80
MAX_LOCATIONS = 300
SNAP_STEPS = (0.05, 0.1, 0.25, 0.5, 1.0)


class Forecast:
    def __init__(self, start, wind, gusts, rain, snow):
        self.start = start
        self.wind = wind
        self.gusts = gusts
        self.rain = rain
        self.snow = snow

    def at(self, timestamp):
        position = (timestamp - self.start) / 3600
        before, after = floor(position), ceil(position)
        if before < 0 or after >= len(self.wind):
            raise UpstreamError("The trip runs past the available weather forecast.")
        ratio = position - before

        def between(values):
            return values[before] + (values[after] - values[before]) * ratio

        return {
            "wind": round(between(self.wind), 1),
            "gusts": round(between(self.gusts), 1),
            "rain": self.rain[after],
            "snow": self.snow[after],
        }


class ForecastSet:
    def __init__(self, step, forecasts):
        self.step = step
        self.forecasts = forecasts

    def at(self, point, timestamp):
        return self.forecasts[snap(point, self.step)].at(timestamp)


def snap(point, step):
    return tuple(round(round(value / step) * step, 2) for value in point)


def load_forecasts(points):
    for step in SNAP_STEPS:
        cells = {snap(point, step) for point in points}
        if len(cells) <= MAX_LOCATIONS:
            break
    return ForecastSet(step, fetch_cells(cells))


def fetch_cells(cells):
    keys = {f"forecast:{lat}:{lon}": (lat, lon) for lat, lon in cells}
    found = cache.get_many(keys)
    forecasts = {keys[key]: forecast for key, forecast in found.items()}
    missing = sorted(cell for cell in keys.values() if cell not in forecasts)
    batches = [missing[i : i + BATCH_SIZE] for i in range(0, len(missing), BATCH_SIZE)]

    with ThreadPoolExecutor(max_workers=4) as pool:
        for batch, results in zip(batches, pool.map(fetch_batch, batches)):
            forecasts.update(zip(batch, results))
            cache.set_many(
                {f"forecast:{lat}:{lon}": forecasts[(lat, lon)] for lat, lon in batch},
                CACHE_SECONDS,
            )
    return forecasts


def fetch_batch(cells):
    params = {
        "latitude": ",".join(str(lat) for lat, _ in cells),
        "longitude": ",".join(str(lon) for _, lon in cells),
        "hourly": "wind_speed_10m,wind_gusts_10m,rain,showers,snowfall",
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "timeformat": "unixtime",
        "timezone": "UTC",
        "forecast_days": FORECAST_DAYS,
    }
    try:
        response = requests.get(FORECAST_URL, params=params, timeout=30)
        if response.status_code == 429:
            raise UpstreamError("The weather service limit was reached. Please try again in a minute.")
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, ValueError) as error:
        raise UpstreamError("The weather service is not responding. Please try again.") from error

    items = data if isinstance(data, list) else [data]
    return [parse_forecast(item["hourly"]) for item in items]


def parse_forecast(hourly):
    columns = [
        hourly[name]
        for name in ("wind_speed_10m", "wind_gusts_10m", "rain", "showers", "snowfall")
    ]
    if any(value is None for column in columns for value in column):
        raise UpstreamError("The weather service returned an incomplete forecast.")
    wind, gusts, rain, showers, snow = columns
    total_rain = [round(a + b, 3) for a, b in zip(rain, showers)]
    return Forecast(hourly["time"][0], wind, gusts, total_rain, snow)

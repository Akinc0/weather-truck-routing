from bisect import bisect_right
from enum import IntEnum


class Risk(IntEnum):
    LOW = 0
    MODERATE = 1
    HIGH = 2
    SEVERE = 3
    NO_TRAVEL = 4


WIND_LIMITS = (25, 35, 45, 55)
RAIN_LIMITS = (0.10, 0.25, 0.50, 1.00)
SNOW_LIMITS = (0.5, 1.0, 2.0, 3.0)

HEAVY_LOAD_LB = 30_000
VERY_HEAVY_LOAD_LB = 40_000


def wind_limits(load_lb):
    moderate, high, severe, no_travel = WIND_LIMITS
    if load_lb > HEAVY_LOAD_LB:
        no_travel = severe
    if load_lb > VERY_HEAVY_LOAD_LB:
        severe = high
    return moderate, high, severe, no_travel


def wind_risk(mph, load_lb):
    return Risk(bisect_right(wind_limits(load_lb), mph))


def precipitation_risk(inches_per_hour, limits):
    if inches_per_hour > limits[-1]:
        return Risk.NO_TRAVEL
    return Risk(bisect_right(limits[:-1], inches_per_hour))


def classify(weather, load_lb):
    risks = {
        "wind": wind_risk(weather["wind"], load_lb),
        "rain": precipitation_risk(weather["rain"], RAIN_LIMITS),
        "snow": precipitation_risk(weather["snow"], SNOW_LIMITS),
    }
    overall = max(risks.values())
    causes = [name for name, risk in risks.items() if risk == overall] if overall else []
    return overall, causes

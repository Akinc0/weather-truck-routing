from math import ceil, floor, hypot

from .risk import RAIN_LIMITS, SNOW_LIMITS, wind_limits
from .weather import fetch_cells

GRID_STEPS = (0.1, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0)
MAX_CELLS = 280
CORRIDOR_WIDTH = 1.6
FORECAST_HOURS = 48


def build_heatmap(paths, departure, load_lb):
    for step in GRID_STEPS:
        cells = corridor_cells(paths, step)
        if len(cells) <= MAX_CELLS:
            break

    places = {cell: (round(cell[0] * step, 2), round(cell[1] * step, 2)) for cell in cells}
    forecasts = fetch_cells(set(places.values()))
    south = min(row for row, _ in cells)
    west = min(col for _, col in cells)
    times = [departure.timestamp() + hour * 3600 for hour in range(FORECAST_HOURS + 1)]

    values = []
    for cell in cells:
        hours = [forecasts[places[cell]].at(time) for time in times]
        values.append(
            {
                "row": cell[0] - south,
                "col": cell[1] - west,
                "wind": [hour["wind"] for hour in hours],
                "rain": [hour["rain"] for hour in hours],
                "snow": [hour["snow"] for hour in hours],
            }
        )

    return {
        "south": round(south * step, 2),
        "west": round(west * step, 2),
        "step": step,
        "rows": max(row for row, _ in cells) - south + 1,
        "cols": max(col for _, col in cells) - west + 1,
        "limits": {
            "wind": wind_limits(load_lb),
            "rain": RAIN_LIMITS,
            "snow": SNOW_LIMITS,
        },
        "cells": values,
    }


def corridor_cells(paths, step):
    cells = set()
    for path in paths:
        for start, end in zip(path, path[1:]):
            length = hypot(end[0] - start[0], end[1] - start[1])
            count = max(1, ceil(length / (step / 2)))
            for i in range(count + 1):
                row = (start[0] + (end[0] - start[0]) * i / count) / step
                col = (start[1] + (end[1] - start[1]) * i / count) / step
                cells.update(cells_around(row, col))
    return sorted(cells)


def cells_around(row, col):
    for r in range(floor(row) - 1, floor(row) + 3):
        for c in range(floor(col) - 1, floor(col) + 3):
            if hypot(r - row, c - col) <= CORRIDOR_WIDTH:
                yield r, c

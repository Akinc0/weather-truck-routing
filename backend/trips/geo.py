from bisect import bisect_right
from math import asin, cos, radians, sin, sqrt

EARTH_RADIUS_MILES = 3958.8


def distance_miles(a, b):
    lat1, lon1, lat2, lon2 = map(radians, (a[0], a[1], b[0], b[1]))
    h = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_MILES * asin(min(1, sqrt(h)))


def cumulative_miles(coords):
    totals = [0.0]
    for previous, current in zip(coords, coords[1:]):
        totals.append(totals[-1] + distance_miles(previous, current))
    return totals


def interpolate(xs, ys, x):
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    i = bisect_right(xs, x)
    ratio = (x - xs[i - 1]) / (xs[i] - xs[i - 1])
    return ys[i - 1] + (ys[i] - ys[i - 1]) * ratio


def decode_polyline(encoded, precision=6):
    factor = 10**precision
    coords = []
    values = [0, 0]
    axis = 0
    shift = 0
    result = 0
    for char in encoded:
        byte = ord(char) - 63
        result |= (byte & 0x1F) << shift
        shift += 5
        if byte >= 0x20:
            continue
        values[axis] += ~(result >> 1) if result & 1 else result >> 1
        if axis == 1:
            coords.append((values[0] / factor, values[1] / factor))
        axis = 1 - axis
        shift = 0
        result = 0
    return coords


def simplify(coords, tolerance=0.0004):
    if len(coords) < 3:
        return list(coords)
    keep = {0, len(coords) - 1}
    stack = [(0, len(coords) - 1)]
    while stack:
        start, end = stack.pop()
        ay, ax = coords[start]
        by, bx = coords[end]
        dx, dy = bx - ax, by - ay
        length_sq = dx * dx + dy * dy
        worst, index = 0, None
        for i in range(start + 1, end):
            y, x = coords[i]
            t = 0
            if length_sq:
                t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / length_sq))
            offset = (x - ax - t * dx) ** 2 + (y - ay - t * dy) ** 2
            if offset > worst:
                worst, index = offset, i
        if index is not None and worst > tolerance**2:
            keep.add(index)
            stack.append((start, index))
            stack.append((index, end))
    return [coords[i] for i in sorted(keep)]

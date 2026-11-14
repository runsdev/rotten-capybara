"""Sample points for a catchment, shared by build_site.py and openmeteo_history.py."""
import math

import numpy as np
import shapely


def sample_points(g, k=9):
    """Up to k points on ERA5's 0.25-degree grid inside the catchment: the most central, then the most spread out."""
    x0, y0, x1, y1 = g.bounds
    xs = np.arange(np.floor(x0 * 4) / 4, x1 + 0.25, 0.25)
    ys = np.arange(np.floor(y0 * 4) / 4, y1 + 0.25, 0.25)
    shapely.prepare(g)
    pts = [(round(float(y), 3), round(float(x), 3)) for y in ys for x in xs if g.contains(shapely.Point(x, y))]
    c = shapely.point_on_surface(g)
    if not pts:
        return [(round(c.y, 3), round(c.x, 3))]
    pts.sort(key=lambda p: (p[0] - c.y) ** 2 + (p[1] - c.x) ** 2)
    chosen = [pts[0]]
    while len(chosen) < min(k, len(pts)):
        d = [min((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 for q in chosen) for p in pts]
        chosen.append(pts[int(np.argmax(d))])
    return chosen


def era5_index(lat, lon):
    """Row/column on Open-Meteo's ERA5 grid (0.25 degrees, rows from 90S)."""
    return round((lat + 90) / 0.25), round((lon + 180) / 0.25)


def era5land_index(lat, lon):
    """Row/column on the ERA5-Land grid (0.1 degrees). Ties round up, as Open-Meteo's API does (checked at -6.25, 106.75)."""
    return math.floor((lat + 90) * 10 + 0.5 + 1e-9), math.floor((lon + 180) * 10 + 0.5 + 1e-9)

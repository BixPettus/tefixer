"""Feature extraction for geometric similarity."""

from __future__ import annotations

from typing import Iterable, List, Sequence, Tuple

import numpy as np

from .geom import split_upper_lower_selig

Point = Tuple[float, float]


def cosine_spacing(n: int) -> np.ndarray:
    if n < 2:
        raise ValueError("n must be >= 2")
    theta = np.linspace(0.0, np.pi, n)
    return 0.5 * (1.0 - np.cos(theta))


def _prepare_surface(surface: Iterable[Point]) -> Tuple[np.ndarray, np.ndarray]:
    pts = sorted(surface, key=lambda p: p[0])
    xs: List[float] = []
    ys: List[float] = []
    for x, y in pts:
        if xs and abs(x - xs[-1]) < 1e-12:
            ys[-1] = y
        else:
            xs.append(x)
            ys.append(y)
    return np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)


def interpolate_surface(surface: Iterable[Point], x_grid: Sequence[float]) -> np.ndarray:
    xs, ys = _prepare_surface(surface)
    if xs.size < 2:
        fill_y = float(ys[0]) if ys.size else 0.0
        return np.full(len(x_grid), fill_y, dtype=float)
    return np.interp(np.asarray(x_grid, dtype=float), xs, ys)


def surfaces_from_points(points: Iterable[Point], x_grid: Sequence[float]) -> Tuple[np.ndarray, np.ndarray]:
    upper, lower = split_upper_lower_selig(points)
    upper_asc = list(reversed(upper))
    lower_asc = list(lower)
    yu = interpolate_surface(upper_asc, x_grid)
    yl = interpolate_surface(lower_asc, x_grid)
    return yu, yl


def compute_thickness_camber(upper: Sequence[float], lower: Sequence[float]) -> Tuple[np.ndarray, np.ndarray]:
    y_upper = np.asarray(upper, dtype=float)
    y_lower = np.asarray(lower, dtype=float)
    thickness = y_upper - y_lower
    camber = 0.5 * (y_upper + y_lower)
    return thickness.astype(float), camber.astype(float)

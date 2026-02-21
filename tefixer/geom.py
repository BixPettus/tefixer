"""Geometry operations for airfoil coordinates."""

from __future__ import annotations

import math
from typing import Iterable, List, Tuple

import numpy as np

Point = Tuple[float, float]


def normalize_unit_chord(points: Iterable[Point]) -> List[Point]:
    pts = list(points)
    if not pts:
        raise ValueError("points are required")

    xs = [p[0] for p in pts]
    min_x = min(xs)
    max_x = max(xs)
    chord = max_x - min_x
    if chord <= 0:
        raise ValueError("Invalid chord length")

    return [((x - min_x) / chord, y / chord) for x, y in pts]


def split_upper_lower_selig(points: Iterable[Point], tol: float = 1e-12) -> Tuple[List[Point], List[Point]]:
    pts = list(points)
    if len(pts) < 2:
        raise ValueError("At least two points are required")

    min_x = min(p[0] for p in pts)
    le_index = None
    for i, (x, _) in enumerate(pts):
        if abs(x - min_x) <= tol:
            le_index = i
            break

    if le_index is None:
        raise ValueError("Leading edge not found")

    upper = pts[: le_index + 1]
    lower = pts[le_index:]

    if len(upper) >= 2 and upper[0][0] < upper[-1][0]:
        upper = list(reversed(upper))
    if len(lower) >= 2 and lower[0][0] > lower[-1][0]:
        lower = list(reversed(lower))

    return upper, lower


def _join_selig(upper: List[Point], lower: List[Point], tol: float = 1e-12) -> List[Point]:
    if not upper:
        return list(lower)
    if not lower:
        return list(upper)

    dx = upper[-1][0] - lower[0][0]
    dy = upper[-1][1] - lower[0][1]
    if (dx * dx + dy * dy) ** 0.5 <= tol:
        return upper + lower[1:]
    return upper + lower


def _cosine_spacing(n: int) -> List[float]:
    if n < 2:
        raise ValueError("n must be >= 2")
    return [0.5 * (1.0 - math.cos(math.pi * i / (n - 1))) for i in range(n)]


def _prepare_surface(surface: Iterable[Point]) -> Tuple[List[float], List[float]]:
    pts = sorted(surface, key=lambda p: p[0])
    xs: List[float] = []
    ys: List[float] = []
    for x, y in pts:
        if xs and abs(x - xs[-1]) < 1e-12:
            ys[-1] = y
        else:
            xs.append(x)
            ys.append(y)
    return xs, ys


def _interp_surface(surface: Iterable[Point], x_new: List[float]) -> List[Point]:
    xs, ys = _prepare_surface(surface)
    if len(xs) < 2:
        fill_y = ys[0] if ys else 0.0
        return [(x, fill_y) for x in x_new]

    y_new = np.interp(x_new, xs, ys)
    return list(zip(x_new, y_new))


def resample(points: Iterable[Point], n_upper: int, n_lower: int) -> List[Point]:
    upper, lower = split_upper_lower_selig(points)

    x_upper = _cosine_spacing(int(n_upper))
    x_lower = _cosine_spacing(int(n_lower))

    upper_interp = _interp_surface(upper, x_upper)
    lower_interp = _interp_surface(lower, x_lower)

    upper_resampled = list(reversed(upper_interp))
    lower_resampled = lower_interp

    return _join_selig(upper_resampled, lower_resampled)

"""Core geometric similarity ranking."""

from __future__ import annotations

from typing import Dict, Iterable, List

import numpy as np

from .features import compute_thickness_camber, cosine_spacing, surfaces_from_points
from .geom import normalize_unit_chord, resample
from .io import Point
from .library import LibraryEntry


def _score_with_alpha(
    thickness_q: np.ndarray,
    camber_q: np.ndarray,
    thickness_i: np.ndarray,
    camber_i: np.ndarray,
    w_thickness: float,
    w_camber: float,
) -> tuple[float, float]:
    alpha = float(np.mean(camber_q - camber_i))
    diff_t = thickness_q - thickness_i
    diff_c = camber_q - (camber_i + alpha)
    score = float(w_thickness * np.linalg.norm(diff_t) + w_camber * np.linalg.norm(diff_c))
    return score, alpha


def _similarity_from_score(score: float) -> float:
    return float(1.0 / (1.0 + max(0.0, score)))


def _prepare_query(points: Iterable[Point], n_points: int) -> tuple[np.ndarray, np.ndarray]:
    x_grid = cosine_spacing(int(n_points))
    normalized = normalize_unit_chord(points)
    sampled = resample(normalized, int(n_points), int(n_points))
    yu, yl = surfaces_from_points(sampled, x_grid)
    return compute_thickness_camber(yu, yl)


def rank_matches(
    query_points: Iterable[Point],
    library_entries: Iterable[LibraryEntry],
    *,
    topk: int = 10,
    n_points: int = 200,
    w_thickness: float = 1.0,
    w_camber: float = 0.5,
) -> Dict[str, object]:
    query_thickness, query_camber = _prepare_query(query_points, int(n_points))

    prepared: List[tuple[LibraryEntry, np.ndarray, np.ndarray]] = []
    for entry in library_entries:
        try:
            t_i, c_i = _prepare_query(entry.points, int(n_points))
        except Exception:
            continue
        prepared.append((entry, t_i, c_i))

    if not prepared:
        raise ValueError("Library has no usable entries after normalization")

    ranked: List[Dict[str, object]] = []
    for entry, t_i, c_i in prepared:
        score, alpha = _score_with_alpha(
            query_thickness,
            query_camber,
            t_i,
            c_i,
            float(w_thickness),
            float(w_camber),
        )
        ranked.append(
            {
                "key": entry.key,
                "name": entry.name,
                "score": float(score),
                "similarity": _similarity_from_score(score),
                "alpha_y": float(alpha),
            }
        )

    ranked.sort(key=lambda item: float(item["score"]))
    limited = ranked[: max(1, int(topk))]
    for idx, item in enumerate(limited, start=1):
        item["rank"] = idx

    return {
        "library_size": len(prepared),
        "ranked_matches": limited,
    }

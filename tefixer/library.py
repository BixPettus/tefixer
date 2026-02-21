"""Library loaders for DAT directories, SQLite libraries, or built-ins."""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List

from .io import Point, parse_dat, read_text
from .naca import naca4


@dataclass
class LibraryEntry:
    key: str
    name: str
    points: List[Point]


def normalize_key(value: str) -> str:
    if value is None:
        return ""
    return re.sub(r"[\s_-]+", "", value.strip().lower())


def _load_sqlite(db_path: Path) -> List[LibraryEntry]:
    with sqlite3.connect(db_path) as conn:
        rows = conn.execute("SELECT key, name, dat_text FROM airfoils ORDER BY key").fetchall()

    entries: List[LibraryEntry] = []
    for key, name, dat_text in rows:
        if not dat_text:
            continue
        try:
            parsed_name, points = parse_dat(str(dat_text))
        except ValueError:
            continue
        entry_key = normalize_key(str(key)) or normalize_key(parsed_name)
        entry_name = str(name) if name else parsed_name
        if entry_key:
            entries.append(LibraryEntry(key=entry_key, name=entry_name, points=points))
    return entries


def _load_dat_files(paths: Iterable[Path]) -> List[LibraryEntry]:
    entries: List[LibraryEntry] = []
    for dat_path in paths:
        try:
            text = read_text(dat_path)
            parsed_name, points = parse_dat(text)
        except (OSError, ValueError):
            continue

        entry_key = normalize_key(dat_path.stem) or normalize_key(parsed_name)
        entry_name = parsed_name or dat_path.stem
        if entry_key:
            entries.append(LibraryEntry(key=entry_key, name=entry_name, points=points))
    return entries


def _builtin_naca_codes(mode: str) -> List[str]:
    mode_clean = mode.strip().lower()
    if mode_clean in {"", "naca4", "naca4-basic", "basic"}:
        return [
            "0006",
            "0009",
            "0012",
            "0015",
            "0018",
            "2408",
            "2412",
            "2415",
            "4412",
            "4415",
            "6409",
            "6412",
        ]

    if mode_clean in {"naca4-grid", "grid"}:
        return [f"{m}{p}{t:02d}" for m in range(0, 10) for p in range(1, 10) for t in range(6, 19)]

    raise ValueError(
        "Unknown built-in library mode. Use builtin:naca4-basic or builtin:naca4-grid."
    )


def _load_builtin(library_arg: str) -> List[LibraryEntry]:
    mode = "naca4-basic"
    if ":" in library_arg:
        _, mode = library_arg.split(":", 1)

    entries: List[LibraryEntry] = []
    for code in _builtin_naca_codes(mode):
        coords = naca4(code, n_per_surface=220, closed_te=True)
        points = [(float(x), float(y)) for x, y in coords]
        entries.append(
            LibraryEntry(
                key=normalize_key(f"naca{code}"),
                name=f"NACA {code}",
                points=points,
            )
        )
    return entries


def load_library(library_arg: str) -> List[LibraryEntry]:
    if not library_arg or not library_arg.strip():
        raise ValueError("--library is required")

    arg = library_arg.strip()
    if arg.lower().startswith("builtin"):
        entries = _load_builtin(arg)
        if not entries:
            raise ValueError("Built-in library is empty")
        return entries

    path = Path(arg)
    if not path.exists():
        raise FileNotFoundError(str(path))

    entries: List[LibraryEntry]
    if path.is_file() and path.suffix.lower() in {".sqlite", ".db"}:
        entries = _load_sqlite(path)
    elif path.is_file():
        entries = _load_dat_files([path])
    elif path.is_dir():
        entries = _load_dat_files(sorted(path.rglob("*.dat")))
    else:
        entries = []

    if not entries:
        raise ValueError("No valid library entries found")

    return entries

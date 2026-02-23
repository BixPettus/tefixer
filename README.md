# TEFixer

Hello Aerospace Engineers.

TEFixer is a Python-based aerofoil geometry utility designed to prepare, repair, and compare coordinate-defined aerofoil profiles for CAD and CFD workflows.
It automates common preprocessing tasks required before importing plotted aerofoil coordinates into tools such as CAD packages or ANSYS. The primary function is to close trailing-edge gaps and correct spline discontinuities so that profiles can be used directly in geometry generation without manual spreadsheet manipulation.
In addition, TEFixer provides geometric similarity matching against reference aerofoil databases, allowing users to identify the closest published profile to an arbitrary coordinate set.

Author: William Walker Pettus VI (Bix). 2026

## Core Capabilities

- Automatic trailing-edge closure and spline correction
- Coordinate normalization to unit chord
- Surface resampling using cosine spacing
- Resolution refinement for low-density coordinate sets
- Geometric similarity ranking against reference libraries
- JSON export for downstream processing

## Input Format

Input file (`--input`) accepts Selig/Lednicer-ish DAT text:

- optional first line name/header
- coordinate rows as `x y` or `x,y`
- optional Lednicer point-count line (`n_upper n_lower`) is supported

Library (`--library`) supports:

- path to SQLite DB with table `airfoils(key, name, dat_text, ...)`
- path to a single `.dat` file
- path to a folder of `.dat` files (recursive)
- built-in option, e.g. `builtin:naca4-basic` or `builtin:naca4-grid`

## Output Format

Output JSON (`--output`) contains:

- query metadata
- library metadata
- ranked matches (`rank`, `key`, `name`, `score`, `similarity`, `alpha_y`)

`score` is a geometric distance (lower is better). `similarity` is `1 / (1 + score)` (higher is better).

## Install and Run

```bash
pip install -e .
```

CLI:

```bash
tefixer --input <path/to/query.dat> --library <path|builtin:naca4-basic> --topk 10 --output matches.json
```

Module form:

```bash
python -m tefixer --input <path/to/query.dat> --library builtin:naca4-basic --topk 10 --output matches.json
```

## Example Command

```bash
tefixer --input examples/te_gap_example.dat --library builtin:naca4-basic --topk 5 --output out/matches.json
```

## Windows Installer Build (PyInstaller + Squirrel)

This repo includes a Windows packaging script that builds a self-contained EXE and a Squirrel.Windows installer.

Run from the repo root (PowerShell):

```powershell
powershell -ExecutionPolicy Bypass -File installer\build_windows_installer.ps1 -Version 1.0.0
```

Notes:

- The script creates/uses a local `.venv` for packaging.
- `requirements-build.txt` uses `PyInstaller 6.x` (Python 3.11 compatible).
- Squirrel.Windows is installed via NuGet (`squirrel.windows`) because the GitHub release zip download is no longer consistently available.

Outputs:

- `dist\TEFixer\TEFixer.exe` (PyInstaller app folder)
- `installer\out\Setup.exe` (Squirrel installer)
- `dist\TEFixerSetup.exe` (copied installer for convenience)

## Limitations

- Purely geometric matching from coordinates; no CFD/performance prediction.
- Accuracy depends on library quality and coordinate cleanliness.
- Built-in library is intentionally minimal unless `builtin:naca4-grid` is used.
- No scraping/crawling logic is included.

## How It Was Used in the Aerofoil Similarity Step

In the aerofoil similarity stage, TEFixer was used to:

1. normalize the extracted/query aerofoil profile,
2. compare it against a reference library of candidate aerofoils,
3. return ranked candidates with similarity scores,
4. carry top-ranked IDs forward for downstream review and transformation.

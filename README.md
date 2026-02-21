# TEFixer

TEFixer is a lightweight Python tool for ranking aerofoil candidates by geometric similarity from coordinate files.

Author: William Walker Pettus VI (Bix).

## What It Does

- Reads an input aerofoil coordinate file (`.dat` or plain whitespace/comma separated `x y` rows).
- Normalizes to unit chord.
- Resamples surfaces with cosine spacing.
- Compares the query profile against a reference library.
- Outputs a ranked list with distance score and normalized similarity score.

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

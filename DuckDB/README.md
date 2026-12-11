# DuckDB 2.0.1 — offline classroom demo

This project is designed for a live presentation. It creates a deterministic synthetic retail dataset locally, so the demonstration does not depend on an external dataset or a working internet connection.

## Requirements

- Python 3.10+ (3.11/3.12 recommended)
- DuckDB Python package 2.0.1
- A few hundred MB of free disk space for generated files

## Install

### Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Prepare and run

Run once before the presentation to generate and cache the files:

```bash
python run_demo.py --rows 500000 --force
```

During the presentation, you can rerun it without regenerating the CSV:

```bash
python run_demo.py --rows 500000
```

Use `--rows 100000` if your laptop is modest. Use `--prepare-only` if you only want to generate the dataset/database before a separate SQL walkthrough.

Generated files appear in `data/`:

- `sales.csv` — generated source data;
- `sales.parquet` — compressed columnar copy;
- `retail_demo.duckdb` — persistent DuckDB database;
- `ml_features.parquet` — derived features for a downstream ML pipeline.

## What the script demonstrates

1. Querying a CSV file directly with SQL.
2. Converting CSV into Parquet with Zstandard compression.
3. Comparing equivalent CSV and Parquet analytical queries.
4. Loading data into a persistent DuckDB database and joining dimensions.
5. Ranking with a window function and `QUALIFY`.
6. Inspecting the physical query plan with `EXPLAIN ANALYZE`.
7. Demonstrating an ACID transaction rollback.
8. Exporting a feature dataset for Python / ML tools.

## Important notes for a fair demo

- The data is synthetic and deterministic; do not present it as real customer data.
- Run the script once before class. File generation is not part of the live story.
- The CSV/Parquet timing comparison is illustrative, not a published benchmark. Results depend on CPU, disk, OS cache, dataset size, and DuckDB settings.
- The script is pinned to DuckDB 2.0.1 because the report describes the 2.0 line. The basic CSV/Parquet/SQL demo can be adapted to other versions, but the optional `VARIANT` example in `demo_queries.sql` is specific to 2.0.

## Optional SQL walkthrough

The DuckDB command-line shell (CLI) is optional and may need to be installed separately from the Python package. If it is available, open the generated database:

```bash
duckdb data/retail_demo.duckdb
```

Then run the statements from `demo_queries.sql` (adjust file paths if your shell's working directory differs). If you do not have the CLI, run the complete demonstration through `python run_demo.py`; it uses the same DuckDB engine through the Python API.

## If something goes wrong

- `ModuleNotFoundError: duckdb`: activate the virtual environment and install requirements.
- Slow generation: lower the row count to `100000` or `200000`.
- SQL path error: run the script from its own folder, or simply use `python /full/path/to/run_demo.py`.
- No time for the full script: use the already generated files and run sections 2, 4, 5, 6, and 7 from `demo_queries.sql`.
- Internet unavailable during the lecture: no issue after the Python package has been installed and the data files have been generated beforehand.

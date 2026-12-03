# Women's World Cup Containerized ETL Pipeline

A containerized Python ETL pipeline that filters international women's football results to **FIFA Women's World Cup** matches (1991–2023), enriches them with penalty shootout outcomes, and writes the transformed dataset to a host-mounted output directory.

## Pipeline Overview

1. **Extract** (`extract()` in `etl.py`): Loads the included sample datasets `results.csv` (international match results) and `shootouts.csv` (FIFA Women's World Cup penalty shootouts extracted from Wikipedia).
2. **Transform** (`transform()` in `etl.py`):
   - Parses match dates and filters `results.csv` to `tournament == "FIFA World Cup"`.
   - Left-joins penalty shootout records onto matching World Cup fixtures using `(date, teams)`.
   - Derives `penalty_shootout` (boolean), aligns `home_penalties` and `away_penalties` (nullable `Int64`) to the home/away teams, and computes the final match `winner` (accounting for shootouts and group-stage draws).
3. **Load** (`load()` in `etl.py`): Saves the cleaned table as `womens_world_cup.csv` inside `OUTPUT_DIR` (defaults to `/output` inside the container, mounted to `./output` on the host).

## Repository Structure

```text
.
├── Dockerfile           # Container definition (Python 3.13-slim + dependencies + ETL & tests)
├── .dockerignore        # Excludes local venv, caches, notebooks, and generated outputs from builds
├── .gitignore           # Excludes local venv, caches, and generated output/ from Git
├── requirements.txt     # Python dependencies (pandas, numpy, pytest)
├── etl.py               # Extract, transform, and load pipeline
├── tests/
│   └── test_etl.py      # Automated pytest suite (5 required test cases)
├── results.csv          # Sample input: women's international match results
├── shootouts.csv        # Sample input: FIFA Women's World Cup penalty shootouts
└── README.md            # Build, run, test, and output documentation
```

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
├── .env.example         # Example environment variable configuration (OUTPUT_DIR)
├── LICENSE              # MIT License
├── requirements.txt     # Python dependencies (pandas, numpy, pytest)
├── etl.py               # Extract, transform, and load pipeline
├── tests/
│   └── test_etl.py      # Automated pytest suite (5 required test cases)
├── results.csv          # Sample input: women's international match results
├── shootouts.csv        # Sample input: FIFA Women's World Cup penalty shootouts
├── expected_output/
│   └── womens_world_cup.csv  # Expected transformed output for verification
└── README.md            # Build, run, test, and output documentation
```

## Prerequisites & Configuration

- **Docker** (Docker Desktop or Rancher Desktop with `dockerd (moby)`).
- No Python installation, API keys, or secrets are required on the host machine.
- **Environment variables (optional):** See `.env.example`. `etl.py` reads `OUTPUT_DIR` (defaults to `/output` inside the container). To override it at run time, pass `-e OUTPUT_DIR=/custom/path` or `--env-file .env` to `docker run`.

## Build the Image

From the repository root, build the Docker image:

```bash
docker build -t womens-wc-etl:1.0.0 .
```

## Run the Pipeline (Sample Data)

Run the complete ETL pipeline in a single command, mounting your local `output/` directory to `/output` inside the container so the transformed CSV persists after the container exits:

```bash
docker run --rm -v "$PWD/output":/output womens-wc-etl:1.0.0
```

Expected console output:

```text
Saved 348 rows to /output/womens_world_cup.csv
```

## Run Automated Tests

Run all automated tests in `tests/` inside the container with a separate command (`pytest` reports pass/fail and exits with a non-zero status if any test fails):

```bash
docker run --rm womens-wc-etl:1.0.0 pytest -v
```

The suite in `tests/test_etl.py` covers all five required test cases on small, fixed inputs:
1. **Extraction** (`test_extraction_returns_expected_records_and_fields`)
2. **Transformation** (`test_transformation_filters_world_cup_and_computes_winners`)
3. **Invalid or missing data** (`test_invalid_or_missing_data_is_rejected_or_raises_error`)
4. **Loading** (`test_loading_writes_expected_csv_fields_and_values`)
5. **Complete pipeline** (`test_complete_pipeline_produces_expected_final_output`)

## Output Location & Expected Result

Because `-v "$PWD/output":/output` mounts the host's `output/` folder into the container at `/output`, the generated file remains available on the host after `--rm` removes the container:

- **Container path:** `/output/womens_world_cup.csv`
- **Host path:** `./output/womens_world_cup.csv`
- **Expected output reference:** [`expected_output/womens_world_cup.csv`](expected_output/womens_world_cup.csv)
- **Shape:** `348 rows × 13 columns` (`349` lines including the header), including `11` matches decided by penalty shootouts.

### Columns

`date`, `home_team`, `away_team`, `home_score`, `away_score`, `tournament`, `city`, `country`, `neutral`, `penalty_shootout`, `home_penalties`, `away_penalties`, `winner`

### Example Expected Result

First 3 rows (`head -n 4 output/womens_world_cup.csv`):

```csv
date,home_team,away_team,home_score,away_score,tournament,city,country,neutral,penalty_shootout,home_penalties,away_penalties,winner
1991-11-16,China,Norway,4,0,FIFA World Cup,Guangzhou,China,False,False,,,China
1991-11-17,Denmark,New Zealand,3,0,FIFA World Cup,Guangzhou,China,True,False,,,Denmark
1991-11-17,Japan,Brazil,0,1,FIFA World Cup,Foshan,China,True,False,,,Brazil
```

Example row decided by a penalty shootout:

```csv
1999-07-10,United States,China,0,0,FIFA World Cup,Pasadena,United States,False,True,5,4,United States
```

## Data Sources & Credits

- **International match results (`results.csv`):** *Women's International Football Results* dataset (Mart Jürisoo, Kaggle / GitHub: <https://github.com/martj42/womens-international-results>).
- **FIFA Women's World Cup penalty shootouts (`shootouts.csv`):** Extracted from Wikipedia, [*List of FIFA Women's World Cup penalty shoot-outs*](https://en.wikipedia.org/wiki/List_of_FIFA_Women%27s_World_Cup_penalty_shoot-outs) (CC BY-SA 4.0).
- **Code & Tools:** Built with Python 3.13, [pandas](https://pandas.pydata.org/), [NumPy](https://numpy.org/), [pytest](https://docs.pytest.org/), and [Docker](https://www.docker.com/).
- **License:** Released under the [MIT License](LICENSE).

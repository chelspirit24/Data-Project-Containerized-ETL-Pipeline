# Women's World Cup Containerized ETL Pipeline

A containerized Python ETL pipeline that filters international women's football results to **FIFA Women's World Cup** matches (1991–2023), enriches them with penalty shootout outcomes, and loads the transformed dataset to a host-mounted CSV file (and optionally to MongoDB Atlas).

## Pipeline Purpose & Overview

1. **Extract** (`extract()` in `etl.py`): Loads `results.csv` (women's international match results) and `shootouts.csv` (FIFA Women's World Cup penalty shootouts).
2. **Transform** (`transform()` in `etl.py`):
   - Validates required columns, coerces dates and scores, and drops rows with missing/invalid required values.
   - Filters `results.csv` to `tournament == "FIFA World Cup"`.
   - Left-joins penalty shootout records onto matching World Cup fixtures using `(date, teams)`.
   - Derives `penalty_shootout` (boolean), aligns `home_penalties` and `away_penalties` (nullable `Int64`) to home/away teams, and computes the final match `winner` (accounting for shootouts and group-stage draws).
3. **Load** (`load()` and `load_to_mongodb()` in `etl.py`):
   - Writes `womens_world_cup.csv` to `OUTPUT_DIR` (defaults to `/output` in the container, mounted to `./output` on the host).
   - Optionally loads all transformed records into MongoDB Atlas when `MONGODB_ATLAS_URL` is configured.

## Data Sources

- **International match results (`results.csv`):** *Women's International Football Results* dataset (Mart Jürisoo, Kaggle / GitHub: <https://github.com/martj42/womens-international-results>).
- **FIFA Women's World Cup penalty shootouts (`shootouts.csv`):** Extracted from Wikipedia, [*List of FIFA Women's World Cup penalty shoot-outs*](https://en.wikipedia.org/wiki/List_of_FIFA_Women%27s_World_Cup_penalty_shoot-outs) (CC BY-SA 4.0).

## Architecture

![Women's World Cup Containerized ETL Pipeline Architecture](assets/architecture.png)

## Required Configuration

- **Runtime requirement:** **Docker** (Docker Desktop or Rancher Desktop with `dockerd (moby)`). No local Python installation, API keys, or secrets are required for default CSV-only execution.
- **Environment variables:** See [`.env.example`](.env.example). Copy `.env.example` to `.env` (gitignored) to override defaults or enable MongoDB Atlas loading:

| Variable | Required? | Default | Purpose |
| --- | --- | --- | --- |
| `OUTPUT_DIR` | Optional | `/output` | Output directory inside the container for `womens_world_cup.csv` |
| `MONGODB_ATLAS_URL` | Optional (enables MongoDB load) | *(unset)* | MongoDB Atlas connection string/host; if unset, MongoDB load is skipped |
| `MONGODB_ATLAS_USER` | Required if `MONGODB_ATLAS_URL` is set | *(unset)* | MongoDB Atlas username |
| `MONGODB_ATLAS_PWD` | Required if `MONGODB_ATLAS_URL` is set | *(unset)* | MongoDB Atlas password |
| `MONGODB_DB` | Optional | `womens_world_cup` | Target MongoDB database name |
| `MONGODB_COLLECTION` | Optional | `matches` | Target MongoDB collection name |

## Exact Build, Run, and Test Commands

### 1. Build the Docker Image

```bash
docker build -t womens-wc-etl:1.0.0 .
```

### 2. Run the Pipeline

**Default (CSV output only):**

```bash
docker run --rm -v "$PWD/output":/output womens-wc-etl:1.0.0
```

Expected console output:

```text
Saved 348 rows to /output/womens_world_cup.csv
```

**With optional MongoDB Atlas loading (using `.env`):**

```bash
docker run --rm --env-file .env -v "$PWD/output":/output womens-wc-etl:1.0.0
```

Expected console output:

```text
Saved 348 rows to /output/womens_world_cup.csv
Loaded 348 documents into womens_world_cup.matches
```

### 3. Run Automated Tests

```bash
docker run --rm womens-wc-etl:1.0.0 pytest -v
```

`tests/test_etl.py` runs five automated tests on small, fixed inputs and exits non-zero if any test fails:
1. **Extraction** (`test_extraction_returns_expected_records_and_fields`)
2. **Transformation** (`test_transformation_filters_world_cup_and_computes_winners`)
3. **Invalid or missing data** (`test_invalid_or_missing_data_is_rejected_or_raises_error`)
4. **Loading** (`test_loading_writes_expected_csv_fields_and_values`)
5. **Complete pipeline** (`test_complete_pipeline_produces_expected_final_output`)

## Output Location & Expected Result

- **Container CSV path:** `/output/womens_world_cup.csv` (or `$OUTPUT_DIR/womens_world_cup.csv`)
- **Host CSV path (with `-v "$PWD/output":/output`):** `./output/womens_world_cup.csv`
- **Optional MongoDB Atlas target:** `womens_world_cup.matches` (`$MONGODB_DB.$MONGODB_COLLECTION`, `348` documents when `MONGODB_ATLAS_URL` is set)
- **Expected output reference:** [`expected_output/womens_world_cup.csv`](expected_output/womens_world_cup.csv)
- **Shape:** `348 rows × 13 columns` (`349` lines including header), including `11` matches decided by penalty shootouts.

**Columns:** `date`, `home_team`, `away_team`, `home_score`, `away_score`, `tournament`, `city`, `country`, `neutral`, `penalty_shootout`, `home_penalties`, `away_penalties`, `winner`

First 3 rows (`head -n 4 output/womens_world_cup.csv`):

```csv
date,home_team,away_team,home_score,away_score,tournament,city,country,neutral,penalty_shootout,home_penalties,away_penalties,winner
1991-11-16,China,Norway,4,0,FIFA World Cup,Guangzhou,China,False,False,,,China
1991-11-17,Denmark,New Zealand,3,0,FIFA World Cup,Guangzhou,China,True,False,,,Denmark
1991-11-17,Japan,Brazil,0,1,FIFA World Cup,Foshan,China,True,False,,,Brazil
```

Example shootout row:

```csv
1999-07-10,United States,China,0,0,FIFA World Cup,Pasadena,United States,False,True,5,4,United States
```

## Repository Structure

```text
.
├── Dockerfile                  # Container definition (Python 3.13-slim + dependencies + ETL & tests)
├── .dockerignore               # Excludes local venv, caches, notebooks, and generated outputs from builds
├── .gitignore                  # Excludes local venv, caches, .env, and generated output/ from Git
├── .env.example                # Example environment variables (OUTPUT_DIR and optional MongoDB Atlas config)
├── LICENSE                     # MIT License
├── requirements.txt            # Python dependencies (pandas, numpy, pytest, pymongo[srv])
├── etl.py                      # Extract, transform, CSV load, and optional MongoDB Atlas load
├── tests/
│   └── test_etl.py             # Automated pytest suite (5 test cases)
├── results.csv                 # Input: women's international match results
├── shootouts.csv               # Input: FIFA Women's World Cup penalty shootouts
├── expected_output/
│   └── womens_world_cup.csv    # Expected transformed output for verification
├── assets/
│   └── architecture.png        # Pipeline architecture diagram
├── extra_credit/               # Cloud execution & MongoDB output verification screenshots
└── README.md                   # Pipeline documentation
```

## Tools & License

- **Stack:** Python 3.13, [pandas](https://pandas.pydata.org/), [NumPy](https://numpy.org/), [PyMongo](https://pymongo.readthedocs.io/), [pytest](https://docs.pytest.org/), and [Docker](https://www.docker.com/).
- **License:** Released under the [MIT License](LICENSE).

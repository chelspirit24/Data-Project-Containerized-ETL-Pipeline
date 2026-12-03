import pandas as pd
import pytest

from etl import extract, load, run_pipeline, transform


# 1. Extraction: A known input produces the expected records and fields.
def test_extraction_returns_expected_records_and_fields(tmp_path):
    results_csv = tmp_path / "results.csv"
    shootouts_csv = tmp_path / "shootouts.csv"

    results_csv.write_text(
        "date,home_team,away_team,home_score,away_score,tournament,city,country,neutral\n"
        "2023-08-20,Spain,England,1,0,FIFA World Cup,Sydney,Australia,True\n"
        "2023-08-06,Sweden,United States,0,0,FIFA World Cup,Melbourne,Australia,True\n",
        encoding="utf-8",
    )
    shootouts_csv.write_text(
        "date,tournament,round,winner,loser,winner_penalties,loser_penalties\n"
        "2023-08-06,FIFA World Cup,Round of 16,Sweden,United States,5,4\n",
        encoding="utf-8",
    )

    results, shootouts = extract(results_csv, shootouts_csv)

    assert len(results) == 2
    assert list(results.columns) == [
        "date", "home_team", "away_team", "home_score", "away_score",
        "tournament", "city", "country", "neutral",
    ]
    assert results.loc[0, "home_team"] == "Spain"
    assert results.loc[0, "home_score"] == 1

    assert len(shootouts) == 1
    assert list(shootouts.columns) == [
        "date", "tournament", "round", "winner", "loser",
        "winner_penalties", "loser_penalties",
    ]
    assert shootouts.loc[0, "winner"] == "Sweden"
    assert shootouts.loc[0, "winner_penalties"] == 5


# 2. Transformation: Chosen transformations produce specific, correct values.
def test_transformation_filters_world_cup_and_computes_winners():
    sample_results = pd.DataFrame([
        {
            "date": "2023-08-20", "home_team": "Spain", "away_team": "England",
            "home_score": 1, "away_score": 0, "tournament": "FIFA World Cup",
            "city": "Sydney", "country": "Australia", "neutral": True,
        },
        {
            "date": "2025-07-23", "home_team": "Germany", "away_team": "Spain",
            "home_score": 0, "away_score": 1, "tournament": "UEFA Euro",
            "city": "Zürich", "country": "Switzerland", "neutral": True,
        },
        {
            "date": "2023-07-27", "home_team": "United States", "away_team": "Netherlands",
            "home_score": 1, "away_score": 1, "tournament": "FIFA World Cup",
            "city": "Wellington", "country": "New Zealand", "neutral": True,
        },
        {
            "date": "2023-08-06", "home_team": "Sweden", "away_team": "United States",
            "home_score": 0, "away_score": 0, "tournament": "FIFA World Cup",
            "city": "Melbourne", "country": "Australia", "neutral": True,
        },
        {
            "date": "2025-07-27", "home_team": "England", "away_team": "Spain",
            "home_score": 1, "away_score": 1, "tournament": "UEFA Euro",
            "city": "Basel", "country": "Switzerland", "neutral": False,
        },
    ])
    sample_shootouts = pd.DataFrame([
        {
            "date": "2023-08-06", "tournament": "FIFA World Cup",
            "round": "Round of 16", "winner": "Sweden", "loser": "United States",
            "winner_penalties": 5, "loser_penalties": 4,
        }
    ])

    out = transform(sample_results, sample_shootouts)

    # Non-World Cup rows (UEFA Euro) are filtered out
    assert len(out) == 3
    assert (out["tournament"] == "FIFA World Cup").all()

    # Normal regulation win (Spain 1-0 England)
    assert out.loc[0, "winner"] == "Spain"
    assert bool(out.loc[0, "penalty_shootout"]) is False

    # Group-stage draw with no shootout
    assert out.loc[1, "winner"] == "Draw"
    assert bool(out.loc[1, "penalty_shootout"]) is False
    assert pd.isna(out.loc[1, "home_penalties"])
    assert pd.isna(out.loc[1, "away_penalties"])

    # Penalty shootout (Sweden beat United States 5-4 on penalties)
    assert bool(out.loc[2, "penalty_shootout"]) is True
    assert out.loc[2, "home_penalties"] == 5
    assert out.loc[2, "away_penalties"] == 4
    assert out.loc[2, "winner"] == "Sweden"


# 3. Invalid or missing data: Missing/invalid rows are dropped; missing columns raise ValueError.
def test_invalid_or_missing_data_is_rejected_or_raises_error():
    dirty_results = pd.DataFrame([
        # Valid row
        {
            "date": "2023-08-20", "home_team": "Spain", "away_team": "England",
            "home_score": 1, "away_score": 0, "tournament": "FIFA World Cup",
            "city": "Sydney", "country": "Australia", "neutral": True,
        },
        # Invalid date
        {
            "date": "not-a-date", "home_team": "France", "away_team": "Brazil",
            "home_score": 2, "away_score": 1, "tournament": "FIFA World Cup",
            "city": "Brisbane", "country": "Australia", "neutral": True,
        },
        # Missing score
        {
            "date": "2023-08-19", "home_team": "Australia", "away_team": "Sweden",
            "home_score": None, "away_score": 2, "tournament": "FIFA World Cup",
            "city": "Brisbane", "country": "Australia", "neutral": False,
        },
        # Non-numeric score
        {
            "date": "2023-08-16", "home_team": "Australia", "away_team": "England",
            "home_score": "bad", "away_score": 3, "tournament": "FIFA World Cup",
            "city": "Sydney", "country": "Australia", "neutral": False,
        },
    ])
    empty_shootouts = pd.DataFrame(
        columns=["date", "winner", "loser", "winner_penalties", "loser_penalties"]
    )

    cleaned = transform(dirty_results, empty_shootouts)
    assert len(cleaned) == 1
    assert cleaned.loc[0, "home_team"] == "Spain"
    assert cleaned.loc[0, "winner"] == "Spain"

    # Missing required column raises a clear ValueError
    bad_schema = dirty_results.drop(columns=["home_score"])
    with pytest.raises(ValueError, match="missing required columns"):
        transform(bad_schema, empty_shootouts)


# 4. Loading: The saved CSV contains the expected fields and values.
def test_loading_writes_expected_csv_fields_and_values(tmp_path):
    transformed = pd.DataFrame([
        {
            "date": "2023-08-20", "home_team": "Spain", "away_team": "England",
            "home_score": 1, "away_score": 0, "tournament": "FIFA World Cup",
            "city": "Sydney", "country": "Australia", "neutral": True,
            "penalty_shootout": False, "home_penalties": pd.NA,
            "away_penalties": pd.NA, "winner": "Spain",
        },
        {
            "date": "2023-08-06", "home_team": "Sweden", "away_team": "United States",
            "home_score": 0, "away_score": 0, "tournament": "FIFA World Cup",
            "city": "Melbourne", "country": "Australia", "neutral": True,
            "penalty_shootout": True, "home_penalties": 5,
            "away_penalties": 4, "winner": "Sweden",
        },
    ])

    output_path = load(transformed, tmp_path)

    assert output_path == tmp_path / "womens_world_cup.csv"
    assert output_path.exists()

    saved = pd.read_csv(output_path)
    assert len(saved) == 2
    assert list(saved.columns) == list(transformed.columns)
    assert saved.loc[0, "winner"] == "Spain"
    assert bool(saved.loc[1, "penalty_shootout"]) is True
    assert saved.loc[1, "home_penalties"] == 5
    assert saved.loc[1, "away_penalties"] == 4


# 5. Complete pipeline: Extraction through loading on a fixed sample produces expected output.
def test_complete_pipeline_produces_expected_final_output(tmp_path):
    results_csv = tmp_path / "results.csv"
    shootouts_csv = tmp_path / "shootouts.csv"
    out_dir = tmp_path / "output"

    results_csv.write_text(
        "date,home_team,away_team,home_score,away_score,tournament,city,country,neutral\n"
        "2023-08-20,Spain,England,1,0,FIFA World Cup,Sydney,Australia,True\n"
        "2023-08-06,Sweden,United States,0,0,FIFA World Cup,Melbourne,Australia,True\n"
        "2025-07-23,Germany,Spain,0,1,UEFA Euro,Zürich,Switzerland,True\n",
        encoding="utf-8",
    )
    shootouts_csv.write_text(
        "date,tournament,round,winner,loser,winner_penalties,loser_penalties\n"
        "2023-08-06,FIFA World Cup,Round of 16,Sweden,United States,5,4\n",
        encoding="utf-8",
    )

    output_path = run_pipeline(results_csv, shootouts_csv, out_dir)

    assert output_path.exists()
    saved = pd.read_csv(output_path)

    expected_cols = [
        "date", "home_team", "away_team", "home_score", "away_score",
        "tournament", "city", "country", "neutral",
        "penalty_shootout", "home_penalties", "away_penalties", "winner",
    ]
    assert list(saved.columns) == expected_cols
    assert len(saved) == 2
    assert list(saved["winner"]) == ["Spain", "Sweden"]
    assert int(saved["penalty_shootout"].sum()) == 1
    assert saved.loc[1, "home_penalties"] == 5
    assert saved.loc[1, "away_penalties"] == 4

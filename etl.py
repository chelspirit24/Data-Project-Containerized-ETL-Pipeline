import os
from pathlib import Path
import numpy as np
import pandas as pd

REQUIRED_RESULTS_COLS = {
    "date", "home_team", "away_team", "home_score", "away_score", "tournament",
}
REQUIRED_SHOOTOUTS_COLS = {
    "date", "winner", "loser", "winner_penalties", "loser_penalties",
}


# Extract
def extract(results_path="results.csv", shootouts_path="shootouts.csv"):
    results = pd.read_csv(results_path)
    shootouts = pd.read_csv(shootouts_path)
    return results, shootouts


# Transform
def transform(results: pd.DataFrame, shootouts: pd.DataFrame) -> pd.DataFrame:
    missing_results = REQUIRED_RESULTS_COLS - set(results.columns)
    if missing_results:
        raise ValueError(f"results is missing required columns: {sorted(missing_results)}")

    missing_shootouts = REQUIRED_SHOOTOUTS_COLS - set(shootouts.columns)
    if missing_shootouts:
        raise ValueError(f"shootouts is missing required columns: {sorted(missing_shootouts)}")

    results = results.copy()
    shootouts = shootouts.copy()

    # Coerce dates and scores; drop records with missing or invalid required values
    results["date"] = pd.to_datetime(results["date"], errors="coerce")
    results["home_score"] = pd.to_numeric(results["home_score"], errors="coerce")
    results["away_score"] = pd.to_numeric(results["away_score"], errors="coerce")
    results = results.dropna(
        subset=["date", "home_team", "away_team", "home_score", "away_score", "tournament"]
    ).copy()
    results["home_score"] = results["home_score"].astype(int)
    results["away_score"] = results["away_score"].astype(int)

    shootouts["date"] = pd.to_datetime(shootouts["date"], errors="coerce")
    shootouts["winner_penalties"] = pd.to_numeric(shootouts["winner_penalties"], errors="coerce")
    shootouts["loser_penalties"] = pd.to_numeric(shootouts["loser_penalties"], errors="coerce")
    shootouts = shootouts.dropna(
        subset=["date", "winner", "loser", "winner_penalties", "loser_penalties"]
    ).copy()

    world_cup = results[results["tournament"] == "FIFA World Cup"].reset_index(drop=True)
    world_cup["teams"] = [
        frozenset([h, a]) for h, a in zip(world_cup["home_team"], world_cup["away_team"])
    ]
    shootouts["teams"] = [
        frozenset([w, l]) for w, l in zip(shootouts["winner"], shootouts["loser"])
    ]

    merged = world_cup.merge(
        shootouts[["date", "teams", "winner", "winner_penalties", "loser_penalties"]]
        .rename(columns={"winner": "shootout_winner"}),
        on=["date", "teams"],
        how="left",
    )

    merged["penalty_shootout"] = merged["shootout_winner"].notna()

    is_home_winner = merged["shootout_winner"] == merged["home_team"]
    merged["home_penalties"] = np.where(
        is_home_winner, merged["winner_penalties"], merged["loser_penalties"]
    )
    merged["away_penalties"] = np.where(
        is_home_winner, merged["loser_penalties"], merged["winner_penalties"]
    )
    merged[["home_penalties", "away_penalties"]] = merged[
        ["home_penalties", "away_penalties"]
    ].astype("Int64")

    merged["winner"] = np.select(
        [
            merged["home_score"] > merged["away_score"],
            merged["away_score"] > merged["home_score"],
            merged["penalty_shootout"],
        ],
        [
            merged["home_team"],
            merged["away_team"],
            merged["shootout_winner"],
        ],
        default="Draw",
    )

    world_cup = merged.drop(
        columns=["teams", "shootout_winner", "winner_penalties", "loser_penalties"]
    )
    return world_cup


# Load
def load(world_cup: pd.DataFrame, output_dir: Path) -> Path:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / "womens_world_cup.csv"
    world_cup.to_csv(output_path, index=False)

    print(f"Saved {len(world_cup)} rows to {output_path}")
    return output_path


# Loading to MongoDB
from pymongo import MongoClient


def to_mongo_records(world_cup: pd.DataFrame) -> list[dict]:
    """Convert DataFrame rows to MongoDB-safe Python dicts (pd.NA -> None)."""
    df = world_cup.copy()
    df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")

    records = []
    for row in df.to_dict(orient="records"):
        cleaned = {
            k: (None if pd.isna(v) else (v.item() if hasattr(v, "item") else v))
            for k, v in row.items()
        }
        records.append(cleaned)
    return records


def load_to_mongodb(world_cup: pd.DataFrame) -> int:
    """Load transformed matches into MongoDB Atlas when MONGODB_ATLAS_URL is set."""
    url = os.environ.get("MONGODB_ATLAS_URL")
    if not url:
        return 0  

    db_name = os.environ.get("MONGODB_DB", "womens_world_cup")
    col_name = os.environ.get("MONGODB_COLLECTION", "matches")

    client = MongoClient(
        url,
        username=os.environ.get("MONGODB_ATLAS_USER"),
        password=os.environ.get("MONGODB_ATLAS_PWD"),
        serverSelectionTimeoutMS=10000,
    )
    try:
        collection = client[db_name][col_name]
        records = to_mongo_records(world_cup)
        collection.delete_many({})          
        if records:
            collection.insert_many(records)
        print(f"Loaded {len(records)} documents into {db_name}.{col_name}")
        return len(records)
    finally:
        client.close()

def run_pipeline(results_path="results.csv", shootouts_path="shootouts.csv", output_dir=None) -> Path:
    if output_dir is None:
        output_dir = Path(os.environ.get("OUTPUT_DIR", "/output"))
    results, shootouts = extract(results_path, shootouts_path)
    world_cup = transform(results, shootouts)
    output_path = load(world_cup, output_dir)
    load_to_mongodb(world_cup)
    return output_path

def main():
    run_pipeline()

if __name__ == "__main__":
    main()

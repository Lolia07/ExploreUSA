
from pathlib import Path
from functools import lru_cache

import duckdb
import pandas as pd
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity


DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "usa_places.parquet"


# Normalize state names and abbreviations
STATE_CODES = {
    "alabama": "AL", "alaska": "AK", "arizona": "AZ",
    "arkansas": "AR", "california": "CA", "colorado": "CO",
    "connecticut": "CT", "delaware": "DE", "florida": "FL",
    "georgia": "GA", "hawaii": "HI", "idaho": "ID",
    "illinois": "IL", "indiana": "IN", "iowa": "IA",
    "kansas": "KS", "kentucky": "KY", "louisiana": "LA",
    "maine": "ME", "maryland": "MD", "massachusetts": "MA",
    "michigan": "MI", "minnesota": "MN", "mississippi": "MS",
    "missouri": "MO", "montana": "MT", "nebraska": "NE",
    "nevada": "NV", "new hampshire": "NH", "new jersey": "NJ",
    "new mexico": "NM", "new york": "NY", "north carolina": "NC",
    "north dakota": "ND", "ohio": "OH", "oklahoma": "OK",
    "oregon": "OR", "pennsylvania": "PA", "rhode island": "RI",
    "south carolina": "SC", "south dakota": "SD", "tennessee": "TN",
    "texas": "TX", "utah": "UT", "vermont": "VT",
    "virginia": "VA", "washington": "WA", "west virginia": "WV",
    "wisconsin": "WI", "wyoming": "WY",
    "district of columbia": "DC"
}

STATE_NAMES = {code: name for name, code in STATE_CODES.items()}


def normalize_state(state: str) -> str:
    """Convert state names, abbreviations, and US-XX formats to a state code."""
    if not state:
        return ""

    value = str(state).strip().upper()
    value = value.replace("US-", "").strip()

    if value in STATE_NAMES:
        return value

    return STATE_CODES.get(value.lower(), value)


def normalize_city(city: str) -> str:
    """Normalize city text for matching."""
    return str(city).strip().lower()


@lru_cache(maxsize=1)
def get_embedding_model():
    return SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")


def retrieve_city_candidates(
    city: str,
    state: str,
    limit: int = 1500
) -> pd.DataFrame:
    """Retrieve named places for a city and state using flexible location matching."""

    if not city or not state:
        return pd.DataFrame()

    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Dataset missing: {DATA_PATH}. "
            "Place usa_places.parquet in the data folder."
        )

    city_clean = normalize_city(city)
    state_code = normalize_state(state)
    state_name = STATE_NAMES.get(state_code, state_code)

    # Support city labels like Houston, Houston, TX, and Houston, Texas
    city_variants = [
        city_clean,
        f"{city_clean}, {state_code.lower()}",
        f"{city_clean}, {state_name.lower()}"
    ]

    # Support TX, US-TX, Texas, and US-Texas
    state_variants = [
        state_code,
        f"US-{state_code}",
        state_name.upper(),
        f"US-{state_name.upper()}"
    ]

    city_conditions = ", ".join(["?"] * len(city_variants))
    state_conditions = ", ".join(["?"] * len(state_variants))

    query = f"""
        SELECT
            name,
            category,
            city,
            state,
            country,
            address,
            confidence
        FROM read_parquet(?)
        WHERE LOWER(TRIM(city)) IN ({city_conditions})
          AND UPPER(TRIM(state)) IN ({state_conditions})
          AND name IS NOT NULL
          AND TRIM(name) != ''
          AND category IS NOT NULL
        ORDER BY confidence DESC NULLS LAST
        LIMIT ?
    """

    params = [
        str(DATA_PATH),
        *city_variants,
        *state_variants,
        int(limit)
    ]

    with duckdb.connect() as con:
        candidates = con.execute(query, params).fetchdf()

    return candidates


def semantic_rank_places(
    df: pd.DataFrame,
    user_query: str
) -> pd.DataFrame:
    """Rank retrieved places by semantic similarity to the user's request."""

    if df.empty or not user_query:
        return df.copy()

    ranked = df.copy()

    for col in ["name", "category", "address", "city", "state"]:
        if col not in ranked:
            ranked[col] = ""

        ranked[col] = ranked[col].fillna("").astype(str)

    category_text = ranked["category"].str.replace(
        "_", " ", regex=False
    )

    ranked["search_text"] = (
        ranked["name"]
        + ". Category: " + category_text
        + ". Address: " + ranked["address"]
        + ". Location: " + ranked["city"]
        + ", " + ranked["state"]
    )

    model = get_embedding_model()

    query_vec = model.encode(
        [user_query],
        normalize_embeddings=True
    )

    place_vecs = model.encode(
        ranked["search_text"].tolist(),
        normalize_embeddings=True,
        show_progress_bar=False,
        batch_size=64
    )

    ranked["semantic_score"] = cosine_similarity(
        query_vec,
        place_vecs
    )[0]

    ranked = ranked.sort_values(
        ["semantic_score", "confidence"],
        ascending=[False, False],
        na_position="last"
    )

    return ranked.reset_index(drop=True)


def search_places(
    city: str,
    state: str,
    query: str = None,
    limit: int = 50
) -> pd.DataFrame:
    """Retrieve city/state candidates, then optionally semantically rank them."""

    candidates = retrieve_city_candidates(city, state)

    if candidates.empty:
        return candidates

    if query:
        candidates = semantic_rank_places(candidates, query)

    return candidates.head(limit).reset_index(drop=True)


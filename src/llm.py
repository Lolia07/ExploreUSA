import json
import os
import re
from typing import Any

from dotenv import load_dotenv
from groq import Groq

load_dotenv()
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")


def get_client():
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY is missing. Add it to your .env file.")
    return Groq(api_key=key)


def _chat(system: str, user: str, temperature: float = 0.2) -> str:
    response = get_client().chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=temperature,
    )
    return response.choices[0].message.content or ""


def _extract_json(text: str) -> Any:
    text = text.strip()
    text = re.sub(r"^```(?:json)?", "", text, flags=re.IGNORECASE).strip()
    text = re.sub(r"```$", "", text).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        text = text[start:end + 1]
    return json.loads(text)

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


def extract_location(user_query: str) -> dict:
    """Extract city and state from a natural-language place request."""

    query = user_query.strip()

    # First try Groq, which understands natural-language requests
    try:
        raw = _chat(
            "Extract ONLY the actual US city and state from the user's request. "
            "Ignore phrases like find, recommend, cozy cafes, restaurants, "
            "places to visit, and other descriptions. "
            "For example, 'Find cozy cafes in Champaign, Illinois' returns "
            "{\"city\":\"Champaign\",\"state\":\"IL\"}. "
            "Return state as a two-letter abbreviation. "
            "Return JSON only: {\"city\": string|null, \"state\": string|null}.",
            query,
            temperature=0
        )

        result = _extract_json(raw)

        city = result.get("city")
        state = result.get("state")

        if state:
            state = str(state).strip()
            state = STATE_CODES.get(state.lower(), state.upper())

        if city and state:
            return {
                "city": str(city).strip(),
                "state": state
            }

    except Exception:
        pass

    # Fallback: match a city/state phrase at the end of the request
    match = re.search(
        r"\bin\s+([A-Za-z][A-Za-z .'-]+?),\s*([A-Za-z .'-]+)$",
        query,
        re.IGNORECASE
    )

    if match:
        city = match.group(1).strip()
        state = match.group(2).strip()

        state = STATE_CODES.get(state.lower(), state.upper())

        if state in STATE_CODES.values():
            return {"city": city, "state": state}

    return {"city": None, "state": None}

def extract_preferences(user_query: str) -> list:
    """Extract only explicit place/dining/activity preferences from this message."""
    try:
        raw = _chat(
            "Extract up to 3 concise, reusable place-discovery preferences explicitly stated "
            "in this message. Do not invent preferences. Return JSON only: "
            "{\"preferences\": [string]}. If none, return an empty list.",
            user_query,
            temperature=0
        )
        result = _extract_json(raw)
        values = result.get("preferences", [])
        return [str(x).strip() for x in values if str(x).strip()][:3]
    except Exception:
        return []


def chat_with_ai(user_query: str, city: str, state: str, places, profile: dict) -> str:
    """Generate a recommendation response grounded in the provided place records."""
    records = []
    for _, row in places.iterrows():
        records.append({
            "name": str(row.get("name", "")),
            "category": str(row.get("category", "")),
            "city": str(row.get("city", city)),
            "state": str(row.get("state", state)),
            "address": str(row.get("address", "")),
            "confidence": row.get("confidence"),
            "semantic_score": row.get("semantic_score"),
        })

    payload = json.dumps(records, ensure_ascii=False, default=str)
    preferences = json.dumps(profile.get("preferences", []), ensure_ascii=False)

    return _chat(
        "You are ExploreUSA, a helpful place-discovery assistant. "
        "Recommend only venues present in the supplied records. Never invent venue names, "
        "addresses, hours, prices, reviews, atmosphere, or amenities. Dataset fields do not "
        "verify subjective qualities such as cozy, romantic, or luxury; explain that limitation "
        "and use category/name clues cautiously. Give a concise shortlist with each venue name, "
        "category, and address only if present. Explain that results are dataset-based and invite "
        "the user to refine their request. If the records don't support a requested attribute, "
        "be transparent.",
        f"User request: {user_query}\nLocation: {city}, {state}\n"
        f"Saved preferences: {preferences}\nRetrieved place records: {payload}",
        temperature=0.3
    )

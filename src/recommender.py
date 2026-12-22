import json
import re
import pandas as pd

from src.llm import _chat, _extract_json


def rerank_places(candidates: pd.DataFrame, user_query: str, profile: dict, top_k: int = 8):
    """
    Ask the LLM to select and order candidate row indices.
    It can only choose among the supplied records; semantic score is retained.
    """
    if candidates.empty:
        return candidates

    shortlist = candidates.head(30).copy()
    records = []
    for idx, row in enumerate(shortlist.to_dict(orient="records")):
        records.append({
            "candidate_index": idx,
            "name": str(row.get("name", "")),
            "category": str(row.get("category", "")),
            "address": str(row.get("address", "")),
            "semantic_score": row.get("semantic_score"),
            "confidence": row.get("confidence"),
        })

    try:
        raw = _chat(
            "You are a recommendation reranker. Select the most relevant candidates from the "
            "provided list only. Do not infer facts not present in the records. Return JSON only: "
            "{\"ranked_indices\": [integer, ...]}. Do not include indices outside the list.",
            f"User request: {user_query}\nPreferences: "
            f"{json.dumps(profile.get('preferences', []))}\nCandidates: "
            f"{json.dumps(records, ensure_ascii=False, default=str)}",
            temperature=0
        )
        result = _extract_json(raw)
        indices = result.get("ranked_indices", [])
        valid = []
        for i in indices:
            if isinstance(i, int) and 0 <= i < len(shortlist) and i not in valid:
                valid.append(i)
        if valid:
            ranked = shortlist.iloc[valid]
            remaining = shortlist.drop(shortlist.index[valid])
            return pd.concat([ranked, remaining]).head(top_k).reset_index(drop=True)
    except Exception:
        pass

    return shortlist.head(top_k).reset_index(drop=True)

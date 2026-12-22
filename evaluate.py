"""
Simple offline retrieval sanity check.
Run: python evaluate.py
This checks that semantic ranking produces scores and a sorted result.
It is not a formal benchmark; add human relevance labels for real evaluation.
"""
from src.places import search_places

TESTS = [
    ("Champaign", "Illinois", "parks and outdoor places"),
    ("Champaign", "Illinois", "cafes and coffee shops"),
    ("Champaign", "Illinois", "places to shop for clothes"),
]

for city, state, query in TESTS:
    print(f"\nQuery: {query} in {city}, {state}")
    results = search_places(city, state, query=query, limit=10)
    if results.empty:
        print("No records found. Check city/state names in the dataset.")
    else:
        columns = [c for c in ["name", "category", "semantic_score", "confidence"] if c in results]
        print(results[columns].to_string(index=False))

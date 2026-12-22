from src.places import search_places

city = input("City: ").strip()
state = input("State: ").strip()
query = input("Describe what you're looking for: ").strip()

results = search_places(city, state, query=query, limit=10)
if results.empty:
    print("No results found.")
else:
    cols = [c for c in ["name", "category", "city", "state", "address", "semantic_score"] if c in results]
    print(results[cols].to_string(index=False))

import duckdb

con = duckdb.connect()

# Ask the user which city to search
city = input("Enter a US city: ")

# Search the nationwide dataset for that city
query = """
    SELECT
        name,
        category,
        city,
        state
    FROM 'data/usa_places.parquet'
    WHERE LOWER(city) = LOWER(?)
    AND name IS NOT NULL
    LIMIT 20
"""

results = con.execute(query, [city]).fetchdf()

# Display the results
if not results.empty:
    print(f"\nPlaces found in {city}:\n")
    print(results.to_string(index=False))
else:
    print(f"No places found in {city}. Try another city.")

con.close()
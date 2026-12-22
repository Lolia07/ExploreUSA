
import duckdb

con = duckdb.connect()

dataset_path = "data/usa_places.parquet"

# Count records in each category
print("\nTOP 30 PLACE CATEGORIES")

categories = con.execute(f"""
    SELECT category, COUNT(*) AS total
    FROM read_parquet('{dataset_path}')
    GROUP BY category
    ORDER BY total DESC
    LIMIT 30
""").fetchdf()

print(categories.to_string(index=False))

# Check missing values in important columns
print("\nMISSING DATA REPORT")

missing = con.execute(f"""
    SELECT
        COUNT(*) AS total_records,
        COUNT(*) FILTER (WHERE name IS NULL OR name = '') AS missing_names,
        COUNT(*) FILTER (WHERE category IS NULL OR category = '') AS missing_categories,
        COUNT(*) FILTER (WHERE city IS NULL OR city = '') AS missing_cities,
        COUNT(*) FILTER (WHERE state IS NULL OR state = '') AS missing_states,
        COUNT(*) FILTER (WHERE address IS NULL OR address = '') AS missing_addresses
    FROM read_parquet('{dataset_path}')
""").fetchdf()

print(missing.to_string(index=False))

con.close()

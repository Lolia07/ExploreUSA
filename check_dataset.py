import duckdb

con = duckdb.connect()

# Count places in our dataset
count = con.execute("""
    SELECT COUNT(*)
    FROM 'data/usa_places.parquet'
""").fetchone()[0]

print(f"Total places in dataset: {count:,}")

# Display 10 sample places
sample = con.execute("""
    SELECT name, category, city, state
    FROM 'data/usa_places.parquet'
    LIMIT 10
""").fetchdf()

print(sample)

con.close()
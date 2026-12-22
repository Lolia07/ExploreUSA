
import duckdb

# Connect to DuckDB
con = duckdb.connect()

# Location of our places dataset
dataset_path = "data/usa_places.parquet"

# Inspect the dataset's columns and data types
schema = con.execute(
    f"DESCRIBE SELECT * FROM read_parquet('{dataset_path}')"
).fetchall()

print("\nDATASET STRUCTURE")
print("-" * 50)

for column in schema:
    print(f"Column: {column[0]} | Type: {column[1]}")

# Display a few sample records
print("\nSAMPLE RECORDS")
print("-" * 50)

samples = con.execute(
    f"SELECT * FROM read_parquet('{dataset_path}') LIMIT 5"
).fetchdf()

print(samples.to_string())

con.close()

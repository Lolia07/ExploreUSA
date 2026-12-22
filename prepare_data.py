from pathlib import Path
import duckdb

# Create the data folder if it doesn't exist
data_folder = Path("data")
data_folder.mkdir(exist_ok=True)

# Output file
output_file = data_folder / "usa_places.parquet"

# Connect to DuckDB
con = duckdb.connect()

# Enable spatial data support
con.execute("INSTALL spatial")
con.execute("LOAD spatial")

# Access Overture's cloud dataset
con.execute("SET s3_region = 'us-west-2'")

# Extract useful fields for US locations
query = """
SELECT
    id,
    names.primary AS name,
    taxonomy.primary AS category,
    addresses[1].locality AS city,
    addresses[1].region AS state,
    addresses[1].country AS country,
    addresses[1].freeform AS address,
    confidence,
    geometry
FROM read_parquet(
    's3://overturemaps-us-west-2/release/2026-12-16.0/theme=places/type=place/*',
    hive_partitioning=1
)
WHERE addresses[1].country = 'US'
AND names.primary IS NOT NULL
"""

print("Extracting US places from Overture Maps...")

con.execute(f"""
COPY ({query})
TO '{output_file.as_posix()}'
(FORMAT PARQUET)
""")

print("Extraction complete!")
print(f"Dataset saved to: {output_file.resolve()}")

con.close()
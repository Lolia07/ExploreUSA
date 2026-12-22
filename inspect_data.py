import duckdb

# Create a DuckDB connection
con = duckdb.connect()

# Enable access to cloud files
con.execute("INSTALL httpfs")
con.execute("LOAD httpfs")

# Set the AWS region hosting Overture data
con.execute("SET s3_region = 'us-west-2'")

# Inspect the dataset's columns
query = """
DESCRIBE
SELECT *
FROM read_parquet(
    's3://overturemaps-us-west-2/release/2026-12-16.0/theme=places/type=place/*'
)
"""

columns = con.execute(query).fetchdf()
print(columns)

# Display a sample of real places
sample = con.execute("""
    SELECT
        names.primary AS name,
        categories.primary AS category,
        addresses[1].locality AS city,
        addresses[1].country AS country
    FROM read_parquet(
        's3://overturemaps-us-west-2/release/2026-12-16.0/theme=places/type=place/*'
    )
    WHERE addresses[1].country = 'US'
    LIMIT 10
""").fetchdf()

print(sample)
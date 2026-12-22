import duckdb
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent / "data" / "usa_places.parquet"

with duckdb.connect() as con:
    result = con.execute("""
        SELECT city, state, COUNT(*) AS total
        FROM read_parquet(?)
        WHERE LOWER(city) LIKE '%houston%'
        GROUP BY city, state
        ORDER BY total DESC
        LIMIT 30
    """, [str(DATA_PATH)]).fetchdf()

print(result)
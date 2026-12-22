
from pathlib import Path
import duckdb

DATA_PATH = (
    Path(__file__).resolve().parent
    / "data"
    / "usa_places.parquet"
)

con = duckdb.connect()

query = f"""
    SELECT category, COUNT(*) AS total
    FROM read_parquet('{str(DATA_PATH).replace("\\", "/")}')
    WHERE category IS NOT NULL
    GROUP BY category
    ORDER BY total DESC
    LIMIT 40
"""

print(con.execute(query).fetchdf())

con.close()

from pathlib import Path
from tempfile import TemporaryDirectory
import duckdb

with TemporaryDirectory() as folder, duckdb.connect() as db:
    path = str(Path(folder) / "sales.parquet")
    db.execute("""
        CREATE TABLE lines AS
        SELECT i AS id, i % 10 AS region, 100+i%3 AS cents,
               'description-' || i AS details
        FROM range(120000) t(i)
    """)
    db.table("lines").order("region,id").to_parquet(
        path, compression="zstd", row_group_size=4096
    )
    query = """
        SELECT count(*), sum(cents)
        FROM read_parquet(?)
        WHERE region=2
    """
    amount = db.execute(query, [path]).fetchone()
    assert amount == (12000, 1212000)
    print(amount)
    plan = db.execute("EXPLAIN ANALYZE " + query, [path]).fetchone()
    print(plan[1])
    groups = db.execute("""
        SELECT row_group_id, stats_min_value, stats_max_value
        FROM parquet_metadata(?) WHERE path_in_schema='region'
        ORDER BY row_group_id LIMIT 6
    """, [path]).fetchall()
    print(groups)

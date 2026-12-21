"""Run all SQL files in numerical order. No credentials or external services needed."""
from pathlib import Path
import duckdb

def build():
    con = duckdb.connect()
    for path in sorted(Path('sql').glob('*.sql')):
        print(path, flush=True)
        for query in con.extract_statements(path.read_text(encoding="utf-8")):
            result = con.execute(query)
            if str(query.type).endswith("SELECT"):
                print([d[0] for d in result.description], result.fetchmany(60), flush=True)
    assert con.sql("select count(*) from fact").fetchone()[0] == 316981
    n, cm = con.sql("select count(*),round(sum(cm),2) from fact where night").fetchone()
    assert n == 29343 and abs(cm - (-714893.05))<0.01, (n, cm)
    return con

if __name__ == "__main__":
    build()

"""run_sql(query): run a query on Neon PostgreSQL if DATABASE_URL works, else on a local SQLite mirror of the raw CSVs
(same SQL; only EXTRACT(EPOCH ...) / CAST(.. AS timestamp) are translated). AI-assisted (Claude)."""
import os, re, sqlite3
import pandas as pd
from src.data_access import load_tables, _load_env

_CON = None
SOURCE = None

def _to_sqlite(q):
    q = re.sub(r"EXTRACT\(EPOCH FROM \(CAST\(([\w.]+) AS timestamp\) - CAST\(([\w.]+) AS timestamp\)\)\)", r"((julianday(\1) - julianday(\2)) * 86400.0)", q)
    return re.sub(r"CAST\(([\w.]+ \* 0\.975) AS NUMERIC\)", r"\1", q)

def _mirror():
    global _CON
    if _CON is None:
        _CON = sqlite3.connect(":memory:"); _CON.execute("ATTACH DATABASE ':memory:' AS laurier_raw")
        for name, df in load_tables("csv").items():
            d = df.copy()
            for c in d.columns:
                if str(d[c].dtype).startswith("datetime"): d[c] = d[c].astype(str).replace("NaT", None)
            d.to_sql(name, _CON, index=False)
            _CON.execute(f"CREATE TABLE laurier_raw.{name} AS SELECT * FROM main.{name}"); _CON.execute(f"DROP TABLE main.{name}")
    return _CON

def run_sql(q):
    """Returns a DataFrame. Sets SOURCE to 'postgres' or 'sqlite-mirror'."""
    global SOURCE
    _load_env(); url = os.environ.get("DATABASE_URL")
    if url:
        try:
            from sqlalchemy import create_engine, text
            with create_engine(url).connect() as con: df = pd.read_sql(text(q), con)
            SOURCE = "postgres"; return df
        except Exception as e: print(f"Postgres unavailable ({type(e).__name__}); using the local SQLite mirror")
    SOURCE = "sqlite-mirror"; return pd.read_sql(_to_sqlite(q), _mirror())

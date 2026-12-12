"""
03_load_sql.py
--------------
Creates a SQLite database (data/finsight.db) from sql/schema.sql, loads the
cleaned star-schema CSV tables from data/clean/, enforces and validates
referential integrity, executes every analytical query in sql/queries.sql, and
exports each query result as a CSV file in reports/query_results/.
"""

from pathlib import Path
import re
import sqlite3
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
SQL_DIR = PROJECT_ROOT / "sql"
DB_PATH = PROJECT_ROOT / "data" / "finsight.db"
RESULTS_DIR = PROJECT_ROOT / "reports" / "query_results"

LOAD_ORDER = [
    "dim_month",
    "dim_date",
    "dim_category",
    "dim_payment_method",
    "fact_transactions",
    "fact_budgets",
]


def parse_named_queries(sql_text: str) -> list[tuple[str, str]]:
    """Split sql/queries.sql into (query_name, sql_statement) pairs."""
    pattern = re.compile(r"^--\s*QUERY:\s*([A-Za-z0-9_]+)\s*$", re.MULTILINE)
    matches = list(pattern.finditer(sql_text))
    queries: list[tuple[str, str]] = []
    for i, m in enumerate(matches):
        name = m.group(1)
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(sql_text)
        stmt = sql_text[start:end].strip()
        if stmt:
            queries.append((name, stmt))
    return queries


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    schema_sql = (SQL_DIR / "schema.sql").read_text(encoding="utf-8")
    queries_sql = (SQL_DIR / "queries.sql").read_text(encoding="utf-8")

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(schema_sql)

        print("[P8] Loading cleaned star-schema tables into SQLite (data/finsight.db):")
        for table in LOAD_ORDER:
            csv_path = CLEAN_DIR / f"{table}.csv"
            df = pd.read_csv(csv_path)
            df.to_sql(table, conn, if_exists="append", index=False)
            print(f"     -> Loaded {table}: {len(df)} rows")

        # Validate foreign key integrity across the database
        fk_violations = conn.execute("PRAGMA foreign_key_check;").fetchall()
        if fk_violations:
            raise RuntimeError(f"Foreign key violations detected: {fk_violations}")
        print("     -> Referential integrity verified (0 foreign key violations).")

        # Execute and export analytical queries
        named_queries = parse_named_queries(queries_sql)
        print(f"[P8] Executing {len(named_queries)} analytical queries from sql/queries.sql:")
        for q_name, q_sql in named_queries:
            res_df = pd.read_sql_query(q_sql, conn)
            out_path = RESULTS_DIR / f"{q_name}.csv"
            res_df.to_csv(out_path, index=False)
            print(f"     -> {q_name}: {len(res_df)} rows -> reports/query_results/{q_name}.csv")
    finally:
        conn.close()


if __name__ == "__main__":
    main()

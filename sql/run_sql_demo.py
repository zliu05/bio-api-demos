"""SQL demo: load the PBMC 3k tables into SQLite and run the queries in queries.sql.

Run from the repo root:  python sql/run_sql_demo.py
Uses only the Python standard library for SQL (sqlite3); pandas/pyarrow read the Parquet files.
"""
import re
import sqlite3
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from common.scrna_data import prepare  # noqa: E402

DATA = ROOT / "data"
DB_PATH = DATA / "pbmc3k.db"
QUERY_FILE = ROOT / "sql" / "queries.sql"
OUTPUT_MD = ROOT / "sql" / "example_output.md"


def load_queries(path=QUERY_FILE):
    """Parse queries.sql into {name: (title, sql)}."""
    text = Path(path).read_text()
    queries = {}
    for block in re.split(r"^-- name:\s*", text, flags=re.M)[1:]:
        name, _, rest = block.partition("\n")
        title_line, _, sql = rest.partition("\n")
        title = title_line.replace("-- title:", "").strip()
        queries[name.strip()] = (title, sql.strip())
    return queries


def build_database(db_path=DB_PATH):
    """Create the SQLite database from the Parquet tables (rebuilt each time)."""
    if not (DATA / "expression.parquet").exists():
        prepare(DATA)
    db_path = Path(db_path)
    db_path.unlink(missing_ok=True)
    con = sqlite3.connect(db_path)
    con.executescript("""
        CREATE TABLE cells (cell_id TEXT PRIMARY KEY, cell_type TEXT NOT NULL,
                            n_genes INTEGER, n_counts REAL, percent_mito REAL);
        CREATE TABLE genes (gene TEXT PRIMARY KEY, n_cells_expressing INTEGER);
        CREATE TABLE expression (cell_id TEXT NOT NULL REFERENCES cells(cell_id),
                                 gene TEXT NOT NULL REFERENCES genes(gene),
                                 value REAL NOT NULL, PRIMARY KEY (cell_id, gene))
                                 WITHOUT ROWID;
    """)
    for name in ["cells", "genes", "expression"]:
        df = pd.read_parquet(DATA / f"{name}.parquet")
        df.to_sql(name, con, if_exists="append", index=False, chunksize=100_000)
    con.executescript("CREATE INDEX idx_expression_gene ON expression(gene);"
                      "CREATE INDEX idx_cells_type ON cells(cell_type);")
    con.commit()
    return con


def run_query(con, sql):
    return pd.read_sql_query(sql, con)


def main():
    con = build_database()
    for table in ["cells", "genes", "expression"]:
        n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"{table}: {n} rows")

    lines = ["# SQL demo output (SQLite)", ""]
    for name, (title, sql) in load_queries().items():
        t0 = time.time()
        df = run_query(con, sql)
        print(f"\n== {name}: {title} ({time.time() - t0:.2f} s)")
        print(df.to_string(index=False))
        lines += [f"## {title}", "", f"`{name}`", "", df.to_markdown(index=False), ""]
    OUTPUT_MD.write_text("\n".join(lines))
    print(f"\nSaved {OUTPUT_MD.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

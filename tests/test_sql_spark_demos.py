"""Check the SQL (SQLite) and Spark demos against an independent pandas calculation.

Run from the repo root:  python -m pytest
"""
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "sql"))
sys.path.insert(0, str(ROOT / "spark"))

from common.scrna_data import prepare  # noqa: E402
from run_sql_demo import build_database, load_queries, run_query  # noqa: E402

QUERIES = ["cells_per_type", "marker_expression", "top_genes_per_type",
           "gene_detection_buckets", "high_mito_cells"]
# Absolute tolerance per column: the engines round their output, the reference does not.
TOL = {"avg_genes_detected": 0.51, "avg_percent_mito": 0.0051, "mean_expression": 0.0006,
       "pct_cells_expressing": 0.051, "mean_diff": 0.0006, "pct_high_mito": 0.051}
KEYS = {"cells_per_type": ["cell_type"], "marker_expression": ["gene", "cell_type"],
        "top_genes_per_type": ["cell_type", "rank"], "gene_detection_buckets": ["detected_in"],
        "high_mito_cells": ["cell_type"]}


@pytest.fixture(scope="module")
def tables():
    prepare(ROOT / "data")
    return {n: pd.read_parquet(ROOT / "data" / f"{n}.parquet")
            for n in ["cells", "genes", "expression"]}


@pytest.fixture(scope="module")
def con(tables):
    c = build_database()
    yield c
    c.close()


@pytest.fixture(scope="module")
def spark(tables):
    pytest.importorskip("pyspark")
    if shutil.which("java") is None:
        pytest.skip("Java is required for Spark")
    from run_spark_demo import get_spark, load_tables
    s = get_spark()
    s.sparkContext.setLogLevel("ERROR")
    load_tables(s)
    yield s
    s.stop()


# ---- independent reference, written with pandas only -------------------------------

def reference(name, t):
    cells, genes, expr = t["cells"], t["genes"], t["expression"]
    n_type = cells.groupby("cell_type").size()
    if name == "cells_per_type":
        g = cells.groupby("cell_type")
        out = pd.DataFrame({"n_cells": g.size(), "avg_genes_detected": g["n_genes"].mean(),
                            "avg_percent_mito": g["percent_mito"].mean() * 100}).reset_index()
        return out
    e = expr.merge(cells[["cell_id", "cell_type"]], on="cell_id")
    if name == "marker_expression":
        markers = ["CD79A", "MS4A1", "NKG7", "GNLY", "S100A8", "FCER1A", "PPBP"]
        g = e[e.gene.isin(markers)].groupby(["gene", "cell_type"])["value"].agg(["sum", "size"])
        g = g.reset_index()
        g["n"] = g["cell_type"].map(n_type)
        g = g[g["size"] / g["n"] >= 0.5]
        return pd.DataFrame({"gene": g.gene, "cell_type": g.cell_type,
                             "mean_expression": g["sum"] / g["n"],
                             "pct_cells_expressing": 100 * g["size"] / g["n"]}).reset_index(drop=True)
    if name == "top_genes_per_type":
        n_total = len(cells)
        total = expr.groupby("gene")["value"].sum()
        gt = e.groupby(["cell_type", "gene"])["value"].sum().reset_index(name="type_sum")
        gt["n"] = gt["cell_type"].map(n_type)
        gt["mean_diff"] = (gt["type_sum"] / gt["n"]
                           - (gt["gene"].map(total) - gt["type_sum"]) / (n_total - gt["n"]))
        gt = gt.sort_values(["cell_type", "mean_diff", "gene"], ascending=[True, False, True])
        gt["rank"] = gt.groupby("cell_type").cumcount() + 1
        return gt[gt["rank"] <= 5][["cell_type", "rank", "gene", "mean_diff"]].reset_index(drop=True)
    if name == "gene_detection_buckets":
        n = genes["n_cells_expressing"]
        bucket = np.select([n >= 1000, n >= 100, n >= 10],
                           ["1000+ cells", "100-999 cells", "10-99 cells"], "fewer than 10 cells")
        return bucket_counts(bucket)
    if name == "high_mito_cells":
        g = cells.assign(high=cells["percent_mito"] > 0.03).groupby("cell_type")["high"]
        out = pd.DataFrame({"n_cells": g.size(), "n_high_mito": g.sum()}).reset_index()
        out["pct_high_mito"] = 100.0 * out["n_high_mito"] / out["n_cells"]
        return out
    raise KeyError(name)


def bucket_counts(bucket):
    s = pd.Series(bucket).value_counts()
    return pd.DataFrame({"detected_in": s.index, "n_genes": s.values})


def assert_same(actual, expected, name):
    keys = KEYS[name]
    a = actual.sort_values(keys).reset_index(drop=True)
    b = expected.sort_values(keys).reset_index(drop=True)
    assert set(a.columns) == set(b.columns), (name, list(a.columns), list(b.columns))
    assert len(a) == len(b), f"{name}: {len(a)} rows vs {len(b)}"
    for col in b.columns:
        if pd.api.types.is_numeric_dtype(b[col]):
            np.testing.assert_allclose(a[col].astype(float), b[col].astype(float),
                                       rtol=0, atol=TOL.get(col, 1e-9), err_msg=f"{name}.{col}")
        else:
            assert a[col].tolist() == b[col].tolist(), f"{name}.{col}"


# ---- tests --------------------------------------------------------------------------

def test_queries_file_parses():
    assert list(load_queries()) == QUERIES


def test_tables_are_consistent(tables):
    cells, genes, expr = tables["cells"], tables["genes"], tables["expression"]
    assert len(cells) == 2638 and len(genes) == 1838
    assert cells["cell_id"].is_unique and genes["gene"].is_unique
    assert not expr.duplicated(["cell_id", "gene"]).any()
    assert expr["cell_id"].isin(cells["cell_id"]).all()
    assert expr["gene"].isin(genes["gene"]).all()
    assert (expr["value"] > 0).all()
    detected = expr.groupby("gene").size()
    assert genes.set_index("gene")["n_cells_expressing"].equals(
        detected.reindex(genes["gene"]).fillna(0).astype("int64").rename("n_cells_expressing")
        .rename_axis("gene"))


def test_sqlite_loaded_all_rows(con, tables):
    for name, df in tables.items():
        assert con.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0] == len(df)
    assert con.execute("PRAGMA foreign_key_check").fetchall() == []


@pytest.mark.parametrize("name", QUERIES)
def test_sqlite_matches_pandas(name, con, tables):
    assert_same(run_query(con, load_queries()[name][1]), reference(name, tables), name)


@pytest.mark.parametrize("name", QUERIES)
def test_spark_sql_matches_pandas(name, spark, tables):
    sql = load_queries()[name][1]
    assert_same(spark.sql(sql).toPandas(), reference(name, tables), name)


def test_spark_dataframe_api_matches_pandas(spark, tables):
    import run_spark_demo as d
    t = {n: spark.table(n) for n in ["cells", "genes", "expression"]}
    assert_same(d.cells_per_type(t["cells"]).toPandas(),
                reference("cells_per_type", tables), "cells_per_type")
    assert_same(d.marker_expression(t["cells"], t["expression"]).toPandas(),
                reference("marker_expression", tables), "marker_expression")
    assert_same(d.top_genes_per_type(t["cells"], t["expression"]).toPandas(),
                reference("top_genes_per_type", tables), "top_genes_per_type")


def test_known_markers_rank_first(con):
    top = run_query(con, load_queries()["top_genes_per_type"][1])
    first = top[top["rank"] == 1].set_index("cell_type")["gene"]
    assert first["B cells"] == "CD79A"
    assert first["CD14+ Monocytes"] == "S100A8"
    assert first["Megakaryocytes"] == "PPBP"
    assert first["CD8 T cells"] == "CCL5"

"""Spark demo: analyze the PBMC 3k tables with PySpark.

Run from the repo root:  python spark/run_spark_demo.py
Needs Java (17 or 21) and `pip install pyspark`.

The same five questions as the SQL demo are answered two ways:
  * the DataFrame API  (cells_per_type, marker_expression, top_genes_per_type)
  * Spark SQL, reusing the exact text in sql/queries.sql  (all five queries)
"""
import sys
import time
from pathlib import Path

from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "sql"))
from common.scrna_data import prepare  # noqa: E402
from run_sql_demo import load_queries  # noqa: E402

DATA = ROOT / "data"
OUTPUT_MD = ROOT / "spark" / "example_output.md"
MARKERS = ["CD79A", "MS4A1", "NKG7", "GNLY", "S100A8", "FCER1A", "PPBP"]


def get_spark():
    return (SparkSession.builder.master("local[2]").appName("pbmc3k-demo")
            .config("spark.sql.shuffle.partitions", "4")
            .config("spark.ui.enabled", "false")
            .config("spark.driver.memory", "2g")
            .getOrCreate())


def load_tables(spark):
    """Read the Parquet tables and register them as SQL views."""
    if not (DATA / "expression.parquet").exists():
        prepare(DATA)
    tables = {n: spark.read.parquet(str(DATA / f"{n}.parquet"))
              for n in ["cells", "genes", "expression"]}
    for name, df in tables.items():
        df.createOrReplaceTempView(name)
    return tables


# ---- DataFrame API versions -------------------------------------------------------

def cells_per_type(cells):
    return (cells.groupBy("cell_type")
            .agg(F.count("*").alias("n_cells"),
                 F.round(F.avg("n_genes"), 0).alias("avg_genes_detected"),
                 F.round(F.avg("percent_mito") * 100, 2).alias("avg_percent_mito"))
            .orderBy(F.desc("n_cells"), "cell_type"))


def marker_expression(cells, expression):
    type_size = cells.groupBy("cell_type").agg(F.count("*").alias("n_cells"))
    return (expression.filter(F.col("gene").isin(MARKERS))
            .join(cells.select("cell_id", "cell_type"), "cell_id")
            .groupBy("gene", "cell_type")
            .agg(F.sum("value").alias("value_sum"), F.count("*").alias("n_expressing"))
            .join(type_size, "cell_type")
            .filter(F.col("n_expressing") / F.col("n_cells") >= 0.5)
            .select("gene", "cell_type",
                    F.round(F.col("value_sum") / F.col("n_cells"), 3).alias("mean_expression"),
                    F.round(100.0 * F.col("n_expressing") / F.col("n_cells"), 1)
                    .alias("pct_cells_expressing"))
            .orderBy("gene", F.desc("mean_expression")))


def top_genes_per_type(cells, expression, n_top=5):
    n_total = cells.count()
    type_size = cells.groupBy("cell_type").agg(F.count("*").alias("n_cells"))
    gene_total = expression.groupBy("gene").agg(F.sum("value").alias("total_sum"))
    gene_type = (expression.join(cells.select("cell_id", "cell_type"), "cell_id")
                 .groupBy("cell_type", "gene").agg(F.sum("value").alias("type_sum")))
    scored = (gene_type.join(gene_total, "gene").join(type_size, "cell_type")
              .withColumn("mean_diff",
                          F.col("type_sum") / F.col("n_cells")
                          - (F.col("total_sum") - F.col("type_sum"))
                          / (F.lit(n_total) - F.col("n_cells"))))
    w = Window.partitionBy("cell_type").orderBy(F.desc("mean_diff"), "gene")
    return (scored.withColumn("rank", F.row_number().over(w))
            .filter(F.col("rank") <= n_top)
            .select("cell_type", "rank", "gene", F.round("mean_diff", 3).alias("mean_diff"))
            .orderBy("cell_type", "rank"))


def main():
    spark = get_spark()
    spark.sparkContext.setLogLevel("ERROR")
    t = load_tables(spark)
    print(f"Spark {spark.version}; cells={t['cells'].count()}, genes={t['genes'].count()}, "
          f"expression rows={t['expression'].count()}")

    lines = ["# Spark demo output", "", "## DataFrame API", ""]
    api = {
        "cells_per_type": cells_per_type(t["cells"]),
        "marker_expression": marker_expression(t["cells"], t["expression"]),
        "top_genes_per_type": top_genes_per_type(t["cells"], t["expression"]),
    }
    for name, df in api.items():
        t0 = time.time()
        pdf = df.toPandas()
        print(f"\n== DataFrame API: {name} ({time.time() - t0:.1f} s)")
        print(pdf.to_string(index=False))
        lines += [f"### `{name}`", "", pdf.to_markdown(index=False), ""]

    lines += ["## Spark SQL (same text as sql/queries.sql)", ""]
    for name in ["gene_detection_buckets", "high_mito_cells"]:
        title, sql = load_queries()[name]
        t0 = time.time()
        pdf = spark.sql(sql).toPandas()
        print(f"\n== Spark SQL: {name} ({time.time() - t0:.1f} s)")
        print(pdf.to_string(index=False))
        lines += [f"### {title}", "", f"`{name}`", "", pdf.to_markdown(index=False), ""]

    OUTPUT_MD.write_text("\n".join(lines))
    print(f"\nSaved {OUTPUT_MD.relative_to(ROOT)}")
    spark.stop()


if __name__ == "__main__":
    main()

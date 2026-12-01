# bio-api-demos

Small demos of getting and querying public biomedical data.

| Demo | Language | What it does |
|---|---|---|
| `pubmed/pubmed_test.py` | Python | Searches PubMed with the E-utilities API (`esearch`), fetches the records (`efetch`), and prints the title, journal, year and start of the abstract |
| `geo/geo_demo.R` | R | Downloads a GEO series with the `GEOquery` package and shows its expression matrix, sample metadata and linked PubMed ID |
| `sql/run_sql_demo.py` | Python + SQL | Loads single-cell RNA-seq data into SQLite and runs five queries (`sql/queries.sql`) |
| `spark/run_spark_demo.py` | PySpark | Answers the same questions with the Spark DataFrame API and with Spark SQL |

## Single-cell data for the SQL and Spark demos

Both use the public 10x Genomics **PBMC 3k** dataset (2,638 cells, 8 annotated cell types),
as processed for the Scanpy clustering tutorial and hosted in the
[chanzuckerberg/cellxgene](https://github.com/chanzuckerberg/cellxgene) repository. The first
run downloads it (24 MB, checksum-verified) into `data/` and writes three tidy tables:

| Table | Columns | Rows |
|---|---|---|
| `cells` | `cell_id`, `cell_type`, `n_genes`, `n_counts`, `percent_mito` | 2,638 |
| `genes` | `gene`, `n_cells_expressing` | 1,838 |
| `expression` | `cell_id`, `gene`, `value` (log-normalized, non-zero values only) | 408,743 |

The queries cover joins, `GROUP BY`/`HAVING`, CTEs, `CASE`, and a window function
(`ROW_NUMBER() OVER (PARTITION BY ...)`) to find the top marker genes of each cell type.
Example results are in `sql/example_output.md` and `spark/example_output.md`. As expected,
the top genes are canonical PBMC markers, such as `CD79A` for B cells, `S100A8` for
CD14+ monocytes, `NKG7`/`GNLY` for NK cells and `PPBP` for megakaryocytes.

Because zeros are not stored, a mean over a group of cells is `SUM(value)` divided by the
number of cells in the group, not `AVG(value)`.

```bash
pip install -r requirements.txt
python sql/run_sql_demo.py        # SQLite, standard library only for the SQL part
python spark/run_spark_demo.py    # needs Java 17 or 21 for Spark
python -m pytest                  # 15 tests
```

### Tests

`tests/test_sql_spark_demos.py` calculates every answer a second, independent way with
pandas and checks that SQLite, Spark SQL and the Spark DataFrame API all agree with it. It
also checks the tables (unique keys, no orphan rows, gene counts) and that known markers
rank first for their cell types.

## PubMed (E-utilities)

```bash
python pubmed/pubmed_test.py
```

Edit the `term` and `retmax` values in the script to change the query. NCBI allows 3
requests per second without an API key (the script waits 0.4 s between calls); with a free
API key it allows 10.

## GEO (GEOquery)

```bash
Rscript geo/geo_demo.R
```

The first run installs `GEOquery` from Bioconductor if needed. Downloaded files go to
`geo_cache/` and tables to `output/`. Change `accession` at the top of the script to use
a different series.

## Status

- **SQL and Spark demos:** run and tested (15 tests passing) with Python 3.13, Java 21 and
  PySpark 4.3.
- **`pubmed_test.py`:** compiles but has not been run end to end, because the environment
  used to prepare this repo had no access to NCBI.
- **`geo_demo.R`:** has **not been run**. Expect to adjust small details, such as whether
  the chosen accession has a series matrix file.

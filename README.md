# bio-api-demos

Small demos of downloading public biomedical data from NCBI.

| Demo | Language | What it does |
|---|---|---|
| `pubmed/pubmed_test.py` | Python | Searches PubMed with the E-utilities API (`esearch`), fetches the records (`efetch`), and prints the title, journal, year and start of the abstract |
| `geo/geo_demo.R` | R | Downloads a GEO series with the `GEOquery` package and shows its expression matrix, sample metadata and linked PubMed ID |

## PubMed (E-utilities)

```bash
pip install requests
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

- `pubmed_test.py` compiles but has not been run end to end in the environment used to
  prepare this repo, which had no access to NCBI.
- `geo_demo.R` has **not been run**. Expect to adjust small details, such as whether the
  chosen accession has a series matrix file.

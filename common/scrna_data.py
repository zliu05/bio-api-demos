"""Download PBMC 3k and export it as three tidy tables: cells, genes and expression.

The expression table is "long" (one row per cell/gene pair with a non-zero value), the
natural shape for SQL and Spark. Values are log-normalized expression of the 1,838 highly
variable genes.
"""
import hashlib
import shutil
import urllib.request
from pathlib import Path

import anndata as ad
import numpy as np
import pandas as pd
from scipy import sparse

# 10x Genomics PBMC 3k, processed as in the Scanpy clustering tutorial (2,638 cells,
# 8 annotated cell types), hosted in the chanzuckerberg/cellxgene repository.
URL = ("https://raw.githubusercontent.com/chanzuckerberg/cellxgene/main/"
       "example-dataset/pbmc3k.h5ad")
SHA256 = "0db367b991dd95809732b218539ede489bea99113807f62ebd7ccc970025fe38"
DATA_DIR = Path("data")


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(path=DATA_DIR / "pbmc3k.h5ad"):
    path = Path(path)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        with urllib.request.urlopen(URL, timeout=120) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f)
        tmp.replace(path)
    if _sha256(path) != SHA256:
        raise ValueError(f"Checksum mismatch for {path}")
    return path


def build_tables(h5ad_path):
    """Return (cells, genes, expression) DataFrames."""
    a = ad.read_h5ad(h5ad_path)
    genes = np.asarray(a.var_names)
    cells_ids = np.asarray(a.obs_names)
    X = a.raw[:, list(genes)].X  # log-normalized; .X is scaled and not used
    coo = sparse.coo_matrix(X)
    keep = coo.data > 0
    expression = pd.DataFrame({
        "cell_id": cells_ids[coo.row[keep]],
        "gene": genes[coo.col[keep]],
        "value": coo.data[keep].astype("float64"),
    })
    cells = pd.DataFrame({
        "cell_id": cells_ids,
        "cell_type": a.obs["louvain"].astype(str).to_numpy(),
        "n_genes": a.obs["n_genes"].astype("int64").to_numpy(),
        "n_counts": a.obs["n_counts"].astype("float64").to_numpy(),
        "percent_mito": a.obs["percent_mito"].astype("float64").to_numpy(),
    })
    detected = expression.groupby("gene").size()
    genes_df = pd.DataFrame({"gene": genes})
    genes_df["n_cells_expressing"] = genes_df["gene"].map(detected).fillna(0).astype("int64")
    return cells, genes_df, expression


def prepare(data_dir=DATA_DIR):
    """Download the data and write cells/genes/expression Parquet files."""
    data_dir = Path(data_dir)
    cells, genes, expression = build_tables(download(data_dir / "pbmc3k.h5ad"))
    for name, df in [("cells", cells), ("genes", genes), ("expression", expression)]:
        df.to_parquet(data_dir / f"{name}.parquet", index=False)
    return cells, genes, expression


if __name__ == "__main__":
    c, g, e = prepare()
    print(f"cells: {len(c)}, genes: {len(g)}, expression rows: {len(e)}")

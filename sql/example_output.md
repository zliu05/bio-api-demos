# SQL demo output (SQLite)

## Number of cells and quality metrics per cell type

`cells_per_type`

| cell_type         |   n_cells |   avg_genes_detected |   avg_percent_mito |
|:------------------|----------:|---------------------:|-------------------:|
| CD4 T cells       |      1144 |                  810 |               1.92 |
| CD14+ Monocytes   |       480 |                  867 |               2.31 |
| B cells           |       342 |                  725 |               2.17 |
| CD8 T cells       |       316 |                  838 |               2.33 |
| NK cells          |       154 |                  905 |               2.08 |
| FCGR3A+ Monocytes |       150 |                 1229 |               2.49 |
| Dendritic cells   |        37 |                 1467 |               2.04 |
| Megakaryocytes    |        15 |                  577 |               2.24 |

## Mean expression and % of cells expressing known marker genes, by cell type

`marker_expression`

| gene   | cell_type       |   mean_expression |   pct_cells_expressing |
|:-------|:----------------|------------------:|-----------------------:|
| CD79A  | B cells         |             1.431 |                   93.6 |
| FCER1A | Dendritic cells |             1.583 |                   83.8 |
| GNLY   | NK cells        |             2.724 |                   94.8 |
| MS4A1  | B cells         |             0.993 |                   86   |
| NKG7   | NK cells        |             3.102 |                  100   |
| NKG7   | CD8 T cells     |             1.877 |                   90.5 |
| PPBP   | Megakaryocytes  |             3.594 |                  100   |
| S100A8 | CD14+ Monocytes |             2.488 |                   97.5 |

## Top 5 genes per cell type, by mean expression in the type minus mean in all other cells

`top_genes_per_type`

| cell_type         |   rank | gene     |   mean_diff |
|:------------------|-------:|:---------|------------:|
| B cells           |      1 | CD79A    |       1.4   |
| B cells           |      2 | HLA-DPB1 |       1.369 |
| B cells           |      3 | CD79B    |       1.19  |
| B cells           |      4 | HLA-DRB1 |       1.183 |
| B cells           |      5 | HLA-DPA1 |       1.138 |
| CD14+ Monocytes   |      1 | S100A8   |       2.377 |
| CD14+ Monocytes   |      2 | CST3     |       2.107 |
| CD14+ Monocytes   |      3 | TYROBP   |       1.999 |
| CD14+ Monocytes   |      4 | LGALS1   |       1.617 |
| CD14+ Monocytes   |      5 | FCN1     |       1.557 |
| CD4 T cells       |      1 | LTB      |       0.91  |
| CD4 T cells       |      2 | IL32     |       0.691 |
| CD4 T cells       |      3 | HINT1    |       0.334 |
| CD4 T cells       |      4 | GIMAP7   |       0.317 |
| CD4 T cells       |      5 | CD2      |       0.296 |
| CD8 T cells       |      1 | CCL5     |       1.769 |
| CD8 T cells       |      2 | NKG7     |       1.544 |
| CD8 T cells       |      3 | IL32     |       0.864 |
| CD8 T cells       |      4 | CST7     |       0.786 |
| CD8 T cells       |      5 | GZMA     |       0.756 |
| Dendritic cells   |      1 | CST3     |       2.776 |
| Dendritic cells   |      2 | HLA-DPB1 |       2.649 |
| Dendritic cells   |      3 | HLA-DPA1 |       2.496 |
| Dendritic cells   |      4 | HLA-DRB1 |       2.426 |
| Dendritic cells   |      5 | HLA-DQA1 |       1.99  |
| FCGR3A+ Monocytes |      1 | LST1     |       2.395 |
| FCGR3A+ Monocytes |      2 | AIF1     |       2.245 |
| FCGR3A+ Monocytes |      3 | FCER1G   |       2.207 |
| FCGR3A+ Monocytes |      4 | CST3     |       2.174 |
| FCGR3A+ Monocytes |      5 | TYROBP   |       2.012 |
| Megakaryocytes    |      1 | PPBP     |       3.576 |
| Megakaryocytes    |      2 | PF4      |       2.678 |
| Megakaryocytes    |      3 | GPX1     |       2.13  |
| Megakaryocytes    |      4 | GNG11    |       1.998 |
| Megakaryocytes    |      5 | SDPR     |       1.953 |
| NK cells          |      1 | NKG7     |       2.743 |
| NK cells          |      2 | GNLY     |       2.592 |
| NK cells          |      3 | GZMB     |       2.048 |
| NK cells          |      4 | PRF1     |       1.554 |
| NK cells          |      5 | FGFBP2   |       1.436 |

## How many genes are detected in many, some or few cells

`gene_detection_buckets`

| detected_in         |   n_genes |
|:--------------------|----------:|
| 1000+ cells         |        57 |
| 100-999 cells       |       974 |
| 10-99 cells         |       654 |
| fewer than 10 cells |       153 |

## Share of cells with more than 3% mitochondrial reads, by cell type

`high_mito_cells`

| cell_type         |   n_cells |   n_high_mito |   pct_high_mito |
|:------------------|----------:|--------------:|----------------:|
| CD8 T cells       |       316 |            74 |            23.4 |
| FCGR3A+ Monocytes |       150 |            34 |            22.7 |
| Megakaryocytes    |        15 |             3 |            20   |
| CD14+ Monocytes   |       480 |            86 |            17.9 |
| B cells           |       342 |            48 |            14   |
| NK cells          |       154 |            18 |            11.7 |
| CD4 T cells       |      1144 |           116 |            10.1 |
| Dendritic cells   |        37 |             2 |             5.4 |

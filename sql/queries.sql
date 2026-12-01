-- Queries for the PBMC 3k tables. Written in standard SQL so the same text runs on
-- SQLite (sql/run_sql_demo.py) and Spark SQL (spark/run_spark_demo.py).
--
-- Tables
--   cells(cell_id, cell_type, n_genes, n_counts, percent_mito)
--   genes(gene, n_cells_expressing)
--   expression(cell_id, gene, value)   -- non-zero log-normalized values only
--
-- Because zeros are not stored, a mean over a group of cells is SUM(value) divided by the
-- number of cells in the group, not AVG(value).

-- name: cells_per_type
-- title: Number of cells and quality metrics per cell type
SELECT cell_type,
       COUNT(*)                         AS n_cells,
       ROUND(AVG(n_genes), 0)           AS avg_genes_detected,
       ROUND(AVG(percent_mito) * 100, 2) AS avg_percent_mito
FROM cells
GROUP BY cell_type
ORDER BY n_cells DESC, cell_type;

-- name: marker_expression
-- title: Mean expression and % of cells expressing known marker genes, by cell type
WITH type_size AS (
    SELECT cell_type, COUNT(*) AS n_cells
    FROM cells
    GROUP BY cell_type
)
SELECT e.gene,
       c.cell_type,
       ROUND(SUM(e.value) * 1.0 / t.n_cells, 3) AS mean_expression,
       ROUND(100.0 * COUNT(*) / t.n_cells, 1)   AS pct_cells_expressing
FROM expression e
JOIN cells c ON c.cell_id = e.cell_id
JOIN type_size t ON t.cell_type = c.cell_type
WHERE e.gene IN ('CD79A', 'MS4A1', 'NKG7', 'GNLY', 'S100A8', 'FCER1A', 'PPBP')
GROUP BY e.gene, c.cell_type, t.n_cells
HAVING COUNT(*) * 1.0 / t.n_cells >= 0.5
ORDER BY e.gene, mean_expression DESC;

-- name: top_genes_per_type
-- title: Top 5 genes per cell type, by mean expression in the type minus mean in all other cells
WITH type_size AS (
    SELECT cell_type, COUNT(*) AS n_cells
    FROM cells
    GROUP BY cell_type
),
total_size AS (
    SELECT COUNT(*) AS n_total FROM cells
),
gene_total AS (
    SELECT gene, SUM(value) AS total_sum
    FROM expression
    GROUP BY gene
),
gene_type AS (
    SELECT c.cell_type, e.gene, SUM(e.value) AS type_sum
    FROM expression e
    JOIN cells c ON c.cell_id = e.cell_id
    GROUP BY c.cell_type, e.gene
),
scored AS (
    SELECT gt.cell_type,
           gt.gene,
           gt.type_sum * 1.0 / ts.n_cells
             - (g.total_sum - gt.type_sum) * 1.0 / (tot.n_total - ts.n_cells) AS mean_diff
    FROM gene_type gt
    JOIN gene_total g ON g.gene = gt.gene
    JOIN type_size ts ON ts.cell_type = gt.cell_type
    CROSS JOIN total_size tot
),
ranked AS (
    SELECT cell_type, gene, mean_diff,
           ROW_NUMBER() OVER (PARTITION BY cell_type
                              ORDER BY mean_diff DESC, gene) AS rnk
    FROM scored
)
SELECT cell_type, rnk AS rank, gene, ROUND(mean_diff, 3) AS mean_diff
FROM ranked
WHERE rnk <= 5
ORDER BY cell_type, rnk;

-- name: gene_detection_buckets
-- title: How many genes are detected in many, some or few cells
SELECT CASE WHEN n_cells_expressing >= 1000 THEN '1000+ cells'
            WHEN n_cells_expressing >= 100  THEN '100-999 cells'
            WHEN n_cells_expressing >= 10   THEN '10-99 cells'
            ELSE 'fewer than 10 cells' END AS detected_in,
       COUNT(*) AS n_genes
FROM genes
GROUP BY CASE WHEN n_cells_expressing >= 1000 THEN '1000+ cells'
              WHEN n_cells_expressing >= 100  THEN '100-999 cells'
              WHEN n_cells_expressing >= 10   THEN '10-99 cells'
              ELSE 'fewer than 10 cells' END
ORDER BY MIN(n_cells_expressing) DESC;

-- name: high_mito_cells
-- title: Share of cells with more than 3% mitochondrial reads, by cell type
SELECT cell_type,
       COUNT(*) AS n_cells,
       SUM(CASE WHEN percent_mito > 0.03 THEN 1 ELSE 0 END) AS n_high_mito,
       ROUND(100.0 * SUM(CASE WHEN percent_mito > 0.03 THEN 1 ELSE 0 END) / COUNT(*), 1)
           AS pct_high_mito
FROM cells
GROUP BY cell_type
ORDER BY pct_high_mito DESC, cell_type;

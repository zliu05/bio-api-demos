# geo_demo.R
# Demo: download a GEO series with the GEOquery package (Bioconductor) and look at
# its expression matrix, sample metadata and linked PubMed ID.
#
# Run from this folder:  Rscript geo_demo.R
# Change `accession` to any GSE number you want to try.

if (!requireNamespace("BiocManager", quietly = TRUE)) install.packages("BiocManager")
if (!requireNamespace("GEOquery", quietly = TRUE)) BiocManager::install("GEOquery")

library(GEOquery)
library(Biobase)

accession <- "GSE2553"   # a small microarray series; swap in your own accession
cache_dir <- "geo_cache" # downloaded files are stored here and reused next time
out_dir   <- "output"
dir.create(cache_dir, showWarnings = FALSE)
dir.create(out_dir, showWarnings = FALSE)

# 1. Download the series matrix file(s). Returns a list with one ExpressionSet
#    per platform used in the series.
gse_list <- getGEO(accession, GSEMatrix = TRUE, destdir = cache_dir)
cat("Series", accession, "has", length(gse_list), "platform(s):",
    paste(names(gse_list), collapse = ", "), "\n")
gse <- gse_list[[1]]

# 2. Expression matrix (features x samples), sample metadata, feature annotation
expr  <- exprs(gse)
meta  <- pData(phenoData(gse))
feats <- fData(featureData(gse))
cat("Expression matrix:", nrow(expr), "features x", ncol(expr), "samples\n")

cat("\nFirst sample annotations:\n")
print(head(meta[, seq_len(min(5, ncol(meta)))], 5))

cat("\nTop-left corner of the expression matrix:\n")
print(expr[seq_len(min(5, nrow(expr))), seq_len(min(5, ncol(expr)))])

# 3. Study-level information, including the PubMed ID of the paper (if given).
#    You can feed this ID to the PubMed demo in ../pubmed to fetch the abstract.
info <- experimentData(gse)
cat("\nTitle:  ", info@title, "\n")
cat("PubMed: ", paste(pubMedIds(info), collapse = ", "), "\n")

# 4. Save tables for later use
write.csv(expr, file.path(out_dir, paste0(accession, "_expression.csv")))
write.csv(meta, file.path(out_dir, paste0(accession, "_sample_metadata.csv")))
write.csv(feats, file.path(out_dir, paste0(accession, "_feature_annotation.csv")))
cat("\nSaved CSV files to", out_dir, "\n")

# Optional: download the supplementary files attached to the series (can be large).
# getGEOSuppFiles(accession, baseDir = cache_dir)

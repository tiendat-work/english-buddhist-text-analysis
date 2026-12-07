args <- commandArgs(trailingOnly = TRUE)
clean_dir   <- ifelse(length(args) >= 1, args[1], "data/clean")
results_dir <- ifelse(length(args) >= 2, args[2], "results")

if (!requireNamespace("stylo", quietly = TRUE)) {
  stop("Package 'stylo' not installed. Run: install.packages('stylo')")
}
library(stylo)

corpus <- load.corpus.and.parse(
  files = "all",
  corpus.dir = clean_dir,
  markup.type = "plain",
  corpus.lang = "Other",
  features = "c",
  ngram.size = 3
)
freqs <- make.frequency.list(corpus, head = 2000)
tab   <- make.table.of.frequencies(corpus, features = freqs)

dist <- as.matrix(dist.delta(tab))
write.csv(dist, file = file.path(results_dir, "delta_matrix_R.csv"))

png(file.path(results_dir, "pca_R.png"), width = 1000, height = 800)
stylo(frequencies = tab, analysis.type = "PCR", gui = FALSE)
dev.off()

cat("stylo cross-check written to", results_dir, "\n")

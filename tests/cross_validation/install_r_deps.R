#!/usr/bin/env Rscript

# Install R dependencies for cross-validation testing
# Run this script before running cross-validation tests

cat("Installing R dependencies for pycansim cross-validation...\n\n")

# Required packages
packages <- c(
  "cansim",      # Statistics Canada data access
  "jsonlite",    # JSON handling
  "tibble",      # Data frames
  "dplyr"        # Data manipulation
)

# Check and install missing packages
for (pkg in packages) {
  if (!require(pkg, character.only = TRUE, quietly = TRUE)) {
    cat(sprintf("Installing %s...\n", pkg))
    install.packages(pkg, repos = "https://cloud.r-project.org/")
  } else {
    cat(sprintf("✓ %s already installed\n", pkg))
  }
}

cat("\n✓ All R dependencies installed successfully!\n")
cat("\nYou can now run cross-validation tests with:\n")
cat("  pytest tests/cross_validation/ -v\n")

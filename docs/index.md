# pycansim Documentation

**Python port of the R cansim package for accessing Statistics Canada data**

```{toctree}
:maxdepth: 2
:caption: Contents

installation
quickstart
tutorials/index
api/index
migration
```

## Overview

`pycansim` is a Python library for accessing Statistics Canada data tables and vectors. It provides Pythonic access to Statistics Canada's New Data Model (NDM) with comprehensive data normalization and caching capabilities.

This package is a port of the R [cansim package](https://github.com/mountainMath/cansim) with full cross-validation against the original R implementation.

## Features

- **Core Data Retrieval**: Get complete Statistics Canada data tables
- **Vector Time Series**: Retrieve specific vector time series data
- **Table Discovery**: Search and list available data tables
- **Data Normalization**: Automatic handling of scalar factors, percentages, and date parsing
- **SQLite Caching**: Efficient caching for large datasets with database-level filtering
- **Bilingual Support**: Full English and French language support
- **Production-Grade**: Robust error handling, retry logic, and progress indicators
- **R-Equivalent**: Cross-validated against R cansim for accuracy

## Quick Example

```python
import pycansim as pc

# Get a Statistics Canada data table
data = pc.get_cansim("17-10-0005-01")

# Get time series for specific vectors
vectors = pc.get_cansim_vector(["v41690973", "v41690974"],
                                start_time="2015-01-01")

# Search for tables
results = pc.search_cansim_cubes("GDP")
```

## Development Status

This package is currently in **active development (alpha stage)**.

See the [GitHub repository](https://github.com/mountainMath/pycansim) for development progress and to contribute.

## Indices and tables

* {ref}`genindex`
* {ref}`modindex`
* {ref}`search`

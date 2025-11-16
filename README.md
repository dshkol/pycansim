# pycansim

**Python port of the R cansim package for accessing Statistics Canada data**

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Development Status](https://img.shields.io/badge/status-alpha-orange.svg)](https://github.com/mountainMath/pycansim)

## Overview

`pycansim` is a Python library for accessing Statistics Canada data tables and vectors. It provides Pythonic access to Statistics Canada's New Data Model (NDM) with comprehensive data normalization and caching capabilities.

This package is a port of the R [cansim package](https://github.com/mountainMath/cansim) with full cross-validation against the original R implementation.

## Features (Planned)

- 🎯 **Core Data Retrieval**: Get complete Statistics Canada data tables
- 📊 **Vector Time Series**: Retrieve specific vector time series data
- 🔍 **Table Discovery**: Search and list available data tables
- 📈 **Data Normalization**: Automatic handling of scalar factors, percentages, and date parsing
- 💾 **SQLite Caching**: Efficient caching for large datasets with database-level filtering
- 🌐 **Bilingual Support**: Full English and French language support
- 🛡️ **Production-Grade**: Robust error handling, retry logic, and progress indicators
- ✅ **R-Equivalent**: Cross-validated against R cansim for accuracy

## Installation

```bash
# Basic installation
pip install pycansim

# With cross-validation dependencies (for development)
pip install pycansim[cross-validation]

# Full installation with all dependencies
pip install pycansim[all]
```

## Quick Start

```python
import pycansim as pc

# Get a Statistics Canada data table
data = pc.get_cansim("17-10-0005-01")

# Get time series for specific vectors
vectors = pc.get_cansim_vector(["v41690973", "v41690974"],
                                start_time="2015-01-01")

# Search for tables
results = pc.search_cansim_cubes("GDP")

# List all available tables
all_tables = pc.list_cansim_cubes()
```

## Development Status

**This package is currently in active development (alpha stage).**

Development follows an 8-10 week implementation plan with comprehensive cross-validation testing against the R cansim package to ensure accuracy and equivalence.

### Implementation Progress

- [x] **Phase 0**: Project setup and architectural design ✅
- [x] **Phase 1**: Core data retrieval (CSV format) ✅
  - `get_cansim()` fully functional with metadata enrichment
  - 87% cross-validation equivalence with R
  - All 21 columns matching R's structure
  - Bilingual support operational
- [x] **Phase 1.5**: Vector operations ✅
  - `get_cansim_vector()` implemented
  - Batch processing (300 vectors max)
  - Date range filtering
- [ ] **Phase 2**: Table discovery and search
- [ ] **Phase 3**: Caching mechanism (SQLite)
- [ ] **Phase 4**: Additional metadata functions
- [ ] **Phase 5**: Parquet/Arrow support
- [ ] **Phase 6**: Production hardening
- [ ] **Phase 7**: Documentation and publication

**Current Status**: ~3,900 lines of production code, cross-validation framework operational, core functionality working!

## Documentation

Full documentation will be available at [https://pycansim.readthedocs.io](https://pycansim.readthedocs.io) (coming soon).

## Differences from R cansim

While `pycansim` aims for functional equivalence with the R package, some Pythonic adaptations have been made:

- **Data structures**: Returns pandas DataFrames instead of R tibbles
- **Factors**: Uses pandas Categorical dtype instead of R factors
- **Naming**: Simplified function names where appropriate (e.g., `set_cache_path()` vs `set_cansim_cache_path()`)
- **No API key required**: Statistics Canada data is public (unlike CensusMapper API used by cancensus)

## Contributing

Contributions are welcome! This project follows the proven development pattern from [pycancensus](https://github.com/mountainMath/pycancensus), including:

- Cross-validation testing against R cansim
- Comprehensive test coverage (unit, integration, performance tests)
- Production-grade error handling and resilience
- Clear documentation and examples

## License

MIT License - see [LICENSE](LICENSE) file for details.

## Acknowledgments

- Original R cansim package by Jens von Bergmann and Dmitry Shkolnik
- Statistics Canada for providing open data access
- pycancensus project for establishing the porting methodology

## Related Projects

- [cansim](https://github.com/mountainMath/cansim) - Original R package
- [pycancensus](https://github.com/mountainMath/pycancensus) - Python port of cancensus
- [cancensus](https://github.com/mountainMath/cancensus) - R package for Canadian census data

## Contact

- **Author**: Dmitry Shkolnik
- **Email**: shkolnikd@gmail.com
- **Issues**: [GitHub Issues](https://github.com/mountainMath/pycansim/issues)

# Cross-Validation Framework: cansim vs pycansim

**Purpose**: Development testing and R-Python equivalence validation

This directory contains the cross-validation framework for ensuring equivalence between the R cansim library and the Python pycansim port.

## Overview

The cross-validation framework validates:
1. **API Response Equivalence** - Both libraries receive identical data from Statistics Canada
2. **Data Processing Equivalence** - Data transformation and normalization match
3. **Normalization Accuracy** - Scalar factors, percentages, dates handled identically
4. **Coordinate System** - Multi-dimensional coordinate parsing matches
5. **Metadata Handling** - Table metadata and dimension information equivalent

## Structure

```
cross_validation/
├── README.md                 # This file
├── requirements.txt          # Python dependencies for testing
├── install_r_deps.R         # R dependencies installation script
├── utils/
│   ├── r_python_bridge.py   # Utilities for running R from Python
│   ├── data_comparison.py   # Data comparison utilities
│   └── test_runner.py       # Test orchestration (if needed)
├── test_get_cansim.py       # Core function equivalence tests
├── test_get_cansim_vector.py # Vector function equivalence tests
├── test_normalization.py    # Normalization equivalence tests
└── results/                 # Test results and reports
```

## Lessons from pycancensus

This framework applies critical lessons learned from the pycancensus project:

### What Worked (Replicate)
- ✅ **Early cross-validation**: Build tests BEFORE implementation
- ✅ **Automated comparison**: R and Python run in single test
- ✅ **High precision**: 1e-10 tolerance for numerical comparison
- ✅ **Detailed reporting**: Show exactly where differences occur

### What Failed (Avoid)
- ❌ **Late testing**: Cross-validation in Week 2 caused 30% rewrite
- ❌ **Manual comparison**: Error-prone, not repeatable
- ❌ **Low tolerance**: Missed precision issues

## Running the Tests

### Prerequisites

1. Install R and the cansim package:
```bash
Rscript install_r_deps.R
```

2. Install Python dependencies:
```bash
pip install -r requirements.txt
```

### Running Tests

```bash
# Run all cross-validation tests
pytest tests/cross_validation/ -v

# Run specific test
pytest tests/cross_validation/test_get_cansim.py -v

# Run with detailed output
pytest tests/cross_validation/ -v -s
```

## Test Design Principles

1. **Test-Driven Development**: Write failing tests FIRST, then implement
2. **Full Equivalence**: Aim for 100% R equivalence, not just "close enough"
3. **Comprehensive Coverage**: Test main paths and edge cases
4. **Clear Failures**: When tests fail, show exactly what differs
5. **Realistic Data**: Use real Statistics Canada tables, not mocks

## Expected Coverage

### Phase 1: Core Functions (Week 1)
- [ ] `get_cansim()` - Basic table retrieval
- [ ] `get_cansim()` - With language parameter
- [ ] `get_cansim()` - Large tables

### Phase 2: Normalization (Week 2)
- [ ] Scalar factor normalization
- [ ] Percentage conversion
- [ ] Date parsing (year, month, day, ranges)
- [ ] Special NA values
- [ ] Factor/Categorical conversion

### Phase 3: Vectors (Week 2-3)
- [ ] `get_cansim_vector()` - Single vector
- [ ] `get_cansim_vector()` - Multiple vectors
- [ ] `get_cansim_vector()` - Date filtering
- [ ] `get_cansim_vector_info()`

### Phase 4: Metadata (Week 3)
- [ ] `list_cansim_cubes()`
- [ ] `search_cansim_cubes()`
- [ ] `get_cansim_table_info()`
- [ ] `get_cansim_cube_metadata()`
- [ ] Coordinate parsing

## Target Metrics

Based on pycancensus success:
- **Total tests**: 105+ cross-validation tests
- **Equivalence rate**: 95%+ R equivalence
- **Precision**: 1e-10 numerical tolerance
- **Coverage**: All exported functions

## Key Statistics Canada Quirks to Test

1. **Scalar Factors**: SCALAR_ID can be missing, 0, or various powers of 10
2. **Percentages**: UOM="Percent" needs /100 conversion
3. **Dates**: Multiple formats (year, year-month, year-month-day, year-range)
4. **NA Values**: "F", "x", "...", "-", status codes
5. **Unicode**: French column names with accents (É, é, etc.)
6. **Coordinates**: Dot-separated multi-dimensional (e.g., "1.2.3.4")

## Debugging Failed Tests

When a test fails:

1. **Check the comparison report**: Shows exactly which columns/values differ
2. **Run R code manually**: Use the generated R script to inspect R output
3. **Check CANSIM.md**: Review normalization rules and expected behavior
4. **Inspect raw API response**: May be API issue, not code issue
5. **Test with simpler table**: Isolate the problem

## Contributing

When adding new functions:
1. Write cross-validation test FIRST
2. Run test to confirm it fails (no implementation yet)
3. Implement function
4. Iterate until test passes
5. Add edge case tests

This ensures implementations match R behavior from the start.

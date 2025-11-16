# PYCANSIM ARCHITECTURAL GUIDE

**Purpose:** Python port of the R cansim package for accessing Statistics Canada data tables and vectors

**Version:** 0.1.0 (in development)

**Last Updated:** 2025-11-16

---

## Project Philosophy

### Core Principles

1. **R Compatibility:** Mirror R cansim function signatures and behavior where Pythonic
2. **Production Grade:** Enterprise error handling, retries, progress indicators from day 1
3. **Analysis Ready:** Return pandas/GeoPandas DataFrames
4. **Cross-Validation First:** Build equivalence tests BEFORE implementation
5. **No Surprises:** Match R output exactly for all core functions

### Lessons from Pycancensus

**What We're Replicating:**
- ✅ Cross-validation framework from Day 1 (not Week 2)
- ✅ Modular architecture with single responsibility
- ✅ Production-grade resilience from start (copy resilience.py)
- ✅ Sphinx/RTD setup in Week 1 (not Week 6)
- ✅ Test in Python 3.8 from start

**What We're Avoiding:**
- ❌ Late cross-validation (caused 30% rewrite in pycancensus)
- ❌ Trusting API documentation over R source code
- ❌ Late documentation setup (3 days of rendering issues)
- ❌ Python version compatibility issues

---

## API Endpoints (from R Source Code)

### Primary Data Retrieval

#### Get Table (CSV Format)
```
URL: https://www150.statcan.gc.ca/n1/tbl/csv/{file_path}.zip
Method: GET
Format: ZIP containing CSV + metadata CSV
Example: https://www150.statcan.gc.ca/n1/tbl/csv/17100005-eng.zip
Language: -eng or -fra suffix
```

#### Get Vector Data (by Reference Period)
```
URL: https://www150.statcan.gc.ca/t1/wds/rest/getDataFromVectorByReferencePeriodRange
Method: GET
Parameters:
  - vectorIds: comma-separated list (quoted)
  - startRefPeriod: YYYY-MM-DD
  - endReferencePeriod: YYYY-MM-DD
Format: JSON
Batch size: Max 300 vectors per request
```

#### Get Bulk Vector Data (by Release Date)
```
URL: https://www150.statcan.gc.ca/t1/wds/rest/getBulkVectorDataByRange
Method: POST
Body: JSON
  {
    "vectorIds": ["123", "456"],
    "startDataPointReleaseDate": "YYYY-MM-DDTHH:MM",
    "endDataPointReleaseDate": "YYYY-MM-DDTHH:MM"
  }
Format: JSON response
```

#### Get Vector Data for Latest N Periods
```
URL: https://www150.statcan.gc.ca/t1/wds/rest/getDataFromVectorsAndLatestNPeriods
Method: POST
Body: JSON
Format: JSON response
```

### Metadata Endpoints

#### Get Changed Tables
```
URL: https://www150.statcan.gc.ca/t1/wds/rest/getChangedCubeList/{YYYY-MM-DD}
Method: GET
Format: JSON
```

#### Get Table Metadata List
```
URL: https://www150.statcan.gc.ca/n1/en/metadata.json
Method: GET
Format: JSON (list of all tables)
```

#### Get Full Table Download Info
```
URL: https://www150.statcan.gc.ca/t1/wds/rest/getFullTableDownloadCSV/{table_number}/{language}
Method: GET
Format: JSON
```

#### Get Table Members
```
URL: https://www150.statcan.gc.ca/t1/tbl1/en/dtl!downloadDbLoadingData-nonTraduit.action
Method: POST
Parameters: pid={table_number}
Format: JSON
```

---

## Module Structure

Based on pycancensus success pattern and cansim complexity:

```
pycansim/
├── __init__.py                 # Package exports
├── core.py                     # get_cansim(), get_cansim_ndm() [~500 lines]
├── vectors.py                  # get_cansim_vector(), get_cansim_vector_info() [~400 lines]
├── tables.py                   # list_cansim_cubes(), search_cansim_cubes() [~300 lines]
├── metadata.py                 # Table metadata functions, coordinate parsing [~600 lines]
├── normalization.py            # normalize_cansim_values() [~400 lines]
├── coordinates.py              # Coordinate system parsing and validation [~300 lines]
├── cache.py                    # Cache management [~200 lines]
├── cache_sql.py                # SQLite caching and query builder [~500 lines]
├── resilience.py               # ERROR HANDLING - COPY from pycancensus [~334 lines]
├── settings.py                 # Config management - ADAPT from pycancensus [~200 lines]
├── progress.py                 # Progress indicators - ADAPT from pycancensus [~200 lines]
└── utils.py                    # Shared utilities [~200 lines]
```

**Total Estimated:** ~4,000 lines

### Module Responsibilities

**core.py** - Primary data retrieval
- `get_cansim(table_number, language='en', ...)` - Get full table via CSV
- `get_cansim_ndm(table_number, language='en', ...)` - Get table via Parquet (New Data Model)
- `get_cansim_connection(table_number, format='parquet', ...)` - Database connection
- `collect_and_normalize(connection)` - Collect from connection

**vectors.py** - Vector operations
- `get_cansim_vector(vectors, start_time, end_time, ...)` - Time series data
- `get_cansim_vector_for_latest_periods(vectors, periods, ...)` - Latest N periods
- `get_cansim_vector_info(vectors)` - Vector metadata

**tables.py** - Table discovery
- `list_cansim_cubes(lite=False, refresh=False)` - List all tables
- `search_cansim_cubes(search_term)` - Search tables by keyword
- `get_cansim_changed_tables()` - Recently updated tables

**metadata.py** - Rich metadata (12 functions)
- `get_cansim_table_info(table_number)` - Basic info
- `get_cansim_table_overview(table_number)` - Detailed overview
- `get_cansim_table_notes(table_number)` - Notes
- `get_cansim_table_subject(table_number)` - Subject classification
- `get_cansim_table_survey(table_number)` - Survey info
- `get_cansim_table_url(table_number)` - StatCan URL
- `get_cansim_table_last_release_date(table_number)` - Release date
- `get_cansim_cube_metadata(table_number, type)` - Full metadata
- `get_cansim_column_list(table_number)` - Column names
- `get_cansim_column_categories(table_number, column_name)` - Categories
- `get_cansim_series_info_cube_coord(table_number, coordinate)` - Series info
- `metadata_for_coordinate(table_number, coordinate, language)` - Parse coordinate to members

**normalization.py** - Data normalization (COMPLEX!)
- `normalize_cansim_values(data, ...)` - Normalize values with scalar factors
- Handle scalar factors (multiply by 10^n)
- Handle percentage conversion (divide by 100)
- Parse dates (year, year-month, year-month-day, year-range)
- Handle special NA values ("F", "x", "...", status codes)
- Convert dimensions to factors (pandas Categorical)

**coordinates.py** - Coordinate system
- `parse_coordinate(coordinate, metadata)` - Parse "1.2.3.4" to dimension members
- `validate_coordinate(coordinate, metadata)` - Validation
- `get_members_for_coordinate(table_number, coordinate)` - Member lookup

**cache_sql.py** - SQLite caching (DIFFERENT from pycancensus!)
- `cache_table(table_id, data)` - Cache to SQLite
- `get_cached_table(table_id, filters)` - Retrieve with filtering
- `build_sql_query(table_id, filters)` - SQL query builder
- `create_indexes(table_id)` - Index creation (CRITICAL for performance)

**cache.py** - Cache management
- `list_cansim_cached_tables()` - List cache
- `remove_cansim_cached_tables(table_number)` - Remove from cache
- `set_cansim_cache_path(path)` - Set cache location
- `show_cansim_cache_path()` - Show cache path

**resilience.py** - Production error handling (COPY from pycancensus)
- `ResilientSession` class with connection pooling
- `retry_with_backoff` decorator
- Custom exception hierarchy:
  - `CansimAPIError` (base)
  - `TableNotFoundError`
  - `VectorNotFoundError`
  - `CoordinateError`
  - `NormalizationError`
  - `RateLimitError`
  - `AuthenticationError` (not needed but keep for consistency)

**settings.py** - Configuration (ADAPT from pycancensus)
- `set_cache_path(path)` - Configure cache location
- `get_cache_path()` - Retrieve cache path
- Environment variable: `CANSIM_CACHE_PATH`
- Default: `~/.pycansim/cache/`

**progress.py** - User feedback (ADAPT from pycancensus)
- Progress bars for ZIP downloads
- Progress for large CSV parsing
- Progress for SQLite cache creation

**utils.py** - Shared utilities
- `add_provincial_abbreviations(data)` - Add province codes
- `categories_for_level(data, column_name, level)` - Hierarchy filtering
- `get_cansim_code_set(set_name)` - Code sets (survey, subject, symbol, frequency, scalar)
- `cansim_old_to_new(old_table_number)` - Legacy number conversion

---

## R Function Signatures & Expected Outputs

### Core Data Retrieval

#### get_cansim()
```r
# R signature
get_cansim(cansimTableNumber, language="english", refresh=FALSE, timeout=200,
           factors=TRUE, default_month="07", default_day="01")

# Returns: tibble with columns:
#   - REF_DATE or PÉRIODE DE RÉFÉRENCE (character)
#   - GEO or GÉO (character)
#   - VALUE or VALEUR (numeric)
#   - SCALAR_ID or IDENTIFICATEUR SCALAIRE (numeric)
#   - val_norm (numeric) - normalized value
#   - Date (Date object)
#   - COORDINATE or COORDONNÉES (character) - e.g., "1.2.3.4"
#   - Multiple dimension columns (factors if factors=TRUE)
#   - Status/Symbol columns
# Attributes:
#   - language: "eng" or "fra"
#   - cansimTableNumber: table number
```

**Python equivalent:**
```python
def get_cansim(table_number: str,
               language: str = 'en',
               refresh: bool = False,
               timeout: int = 200,
               factors: bool = True,
               default_month: str = '07',
               default_day: str = '01') -> pd.DataFrame:
    """
    Retrieve Statistics Canada data table.

    Parameters
    ----------
    table_number : str
        NDM table number (e.g., "17-10-0005-01" or "17-10-0005")
    language : str, default 'en'
        'en' for English, 'fra' for French
    refresh : bool, default False
        Force reload from API
    timeout : int, default 200
        Download timeout in seconds
    factors : bool, default True
        Convert dimensions to categorical
    default_month : str, default '07'
        Default month for annual dates
    default_day : str, default '01'
        Default day for monthly dates

    Returns
    -------
    pd.DataFrame
        Table data with normalized values and metadata

    Attributes
    ----------
    df.attrs['language'] : str
        'en' or 'fra'
    df.attrs['table_number'] : str
        Cleaned table number
    """
    pass
```

#### get_cansim_vector()
```r
# R signature
get_cansim_vector(vectors, start_time = as.Date("1800-01-01"),
                  end_time = Sys.time(), use_ref_date = TRUE,
                  language="english", refresh = FALSE, timeout = 200,
                  factors = TRUE, default_month = "07", default_day = "01")

# Returns: tibble with columns:
#   - REF_DATE (character)
#   - VALUE (numeric)
#   - DECIMALS (numeric)
#   - SCALAR_ID (numeric)
#   - SYMBOL (character)
#   - frequencyCode (character)
#   - COORDINATE (character)
#   - VECTOR (character) - e.g., "v41690973"
#   - val_norm (numeric)
#   - Date (Date object)
#   - Dimension columns (if metadata merged)
```

**Python equivalent:**
```python
def get_cansim_vector(vectors: Union[str, List[str]],
                      start_time: Union[str, datetime.date] = '1800-01-01',
                      end_time: Union[str, datetime.date] = None,
                      use_ref_date: bool = True,
                      language: str = 'en',
                      refresh: bool = False,
                      timeout: int = 200,
                      factors: bool = True) -> pd.DataFrame:
    """
    Retrieve time series data for specific vectors.

    Parameters
    ----------
    vectors : str or list of str
        Vector ID(s), with or without 'v' prefix (e.g., 'v41690973' or '41690973')
    start_time : str or date, default '1800-01-01'
        Start date (YYYY-MM-DD format)
    end_time : str or date, optional
        End date (defaults to current date)
    use_ref_date : bool, default True
        Filter by REF_DATE (True) or releaseTime (False)
    language : str, default 'en'
        'en' or 'fra'

    Returns
    -------
    pd.DataFrame
        Vector time series data

    Notes
    -----
    API batches requests in groups of 300 vectors
    """
    pass
```

### Table Discovery

#### list_cansim_cubes()
```r
# R signature
list_cansim_cubes(lite=FALSE, refresh=FALSE)

# Returns: tibble with columns:
#   - productId (character) - e.g., "17-10-0005-01"
#   - cubeTitleEn (character)
#   - cubeTitleFr (character)
#   - cansimId (character) - legacy ID if exists
#   - subjectCode (character)
#   - surveyCode (character)
#   - frequencyCode (character)
#   - (if lite=FALSE) additional metadata columns
```

**Python equivalent:**
```python
def list_cansim_cubes(lite: bool = False,
                      refresh: bool = False) -> pd.DataFrame:
    """
    List all available Statistics Canada data tables.

    Parameters
    ----------
    lite : bool, default False
        Return minimal columns if True
    refresh : bool, default False
        Force reload from API

    Returns
    -------
    pd.DataFrame
        Table list with metadata
    """
    pass
```

#### search_cansim_cubes()
```r
# R signature
search_cansim_cubes(search_term)

# Returns: filtered tibble from list_cansim_cubes()
#   matching search_term in title, subject, or notes
```

**Python equivalent:**
```python
def search_cansim_cubes(search_term: str) -> pd.DataFrame:
    """
    Search for tables by keyword.

    Parameters
    ----------
    search_term : str
        Search keyword

    Returns
    -------
    pd.DataFrame
        Matching tables
    """
    pass
```

---

## Data Normalization Rules (CRITICAL!)

### Scalar Factors

R cansim applies scalar factors during normalization:

```r
# SCALAR_ID values:
# 0 = units (multiply by 1)
# 3 = thousands (multiply by 1,000)
# 6 = millions (multiply by 1,000,000)
# 9 = billions (multiply by 1,000,000,000)

# Normalization formula:
val_norm = VALUE * (10 ^ SCALAR_ID)
```

**Python implementation:**
```python
df['val_norm'] = df['VALUE'] * (10 ** df['SCALAR_ID'])
```

### Percentage Conversion

When `UOM` (Unit of Measure) contains "Percent", convert to rate:

```r
# If UOM contains "Percent" or "Pourcent":
val_norm = val_norm / 100
UOM = "Rate"  # Update UOM field
```

**Python implementation:**
```python
mask = df['UOM'].str.contains('Percent', case=False, na=False)
df.loc[mask, 'val_norm'] = df.loc[mask, 'val_norm'] / 100
df.loc[mask, 'UOM'] = 'Rate'
```

### Date Parsing

REF_DATE can be in multiple formats - detect and parse:

```r
# Formats to handle:
# "2020" → Date("2020-07-01") [use default_month and default_day]
# "2020-01" → Date("2020-01-01") [use default_day]
# "2020-01-15" → Date("2020-01-15") [already complete]
# "2020/2021" → Date("2021-07-01") [use end year]
```

**Python implementation:**
```python
def parse_ref_date(ref_date: str, default_month='07', default_day='01') -> pd.Timestamp:
    if re.match(r'^\d{4}$', ref_date):  # Year only
        return pd.to_datetime(f"{ref_date}-{default_month}-{default_day}")
    elif re.match(r'^\d{4}/\d{4}$', ref_date):  # Year range
        end_year = ref_date.split('/')[1]
        return pd.to_datetime(f"{end_year}-{default_month}-{default_day}")
    elif re.match(r'^\d{4}-\d{2}$', ref_date):  # Year-month
        return pd.to_datetime(f"{ref_date}-{default_day}")
    elif re.match(r'^\d{4}-\d{2}-\d{2}$', ref_date):  # Complete date
        return pd.to_datetime(ref_date)
    else:
        return pd.NaT
```

### Special NA Values

Statistics Canada uses special codes for missing/suppressed values:

```r
# NA value codes:
# "F" - too unreliable to be published
# "x" - suppressed for confidentiality
# "..." - not available for a specific reference period
# "-" - nil or zero
# Status codes: "A", "B", "C", etc. (table-specific meanings)
```

**Python implementation:**
```python
NA_VALUES = ['<NA>', 'NA', '', 'F', 'x', '...', '-']

# When reading CSV:
df = pd.read_csv(file, na_values=NA_VALUES)
```

### Factor Conversion (Categorical)

R converts dimension columns to factors with ordered levels based on hierarchy:

```python
# Python equivalent using pandas Categorical:
dimension_levels = get_dimension_levels(table_number, dimension_name, language)
df[dimension_name] = pd.Categorical(
    df[dimension_name],
    categories=dimension_levels,
    ordered=True
)
```

---

## Coordinate System

### Structure

Coordinates are dot-separated dimension positions:

```
"1.2.3.4.5"
 │ │ │ │ │
 │ │ │ │ └─ Dimension 5, Member position 5
 │ │ │ └─── Dimension 4, Member position 4
 │ │ └───── Dimension 3, Member position 3
 │ └─────── Dimension 2, Member position 2
 └───────── Dimension 1, Member position 1
```

### Metadata Lookup

To convert coordinate to human-readable dimensions:

1. Get cube metadata (dimensions and members)
2. Split coordinate by "."
3. For each dimension position:
   - Look up dimension name (e.g., "Geography", "Age group")
   - Look up member name at that position (e.g., "Canada", "0 to 14 years")
4. Return dictionary mapping dimension names to member names

**Example:**
```python
coordinate = "1.2.3"
metadata = get_cansim_cube_metadata("17-10-0005-01", type="members")

# Parse:
# Dimension 1, position 1 → Geography: "Canada"
# Dimension 2, position 2 → Sex: "Both sexes"
# Dimension 3, position 3 → Age group: "All ages"

result = {
    "Geography": "Canada",
    "Sex": "Both sexes",
    "Age group": "All ages"
}
```

---

## Bilingual Support

### Language Parameter

```python
language = 'en'  # English
language = 'fra'  # French (note: 'fra' not 'fr')
```

### Column Name Mappings

| English | French |
|---------|--------|
| VALUE | VALEUR |
| REF_DATE | PÉRIODE DE RÉFÉRENCE |
| GEO | GÉO |
| COORDINATE | COORDONNÉES |
| UOM | UNITÉ DE MESURE |
| SCALAR_ID | IDENTIFICATEUR SCALAIRE |
| SCALAR_FACTOR | FACTEUR SCALAIRE |

### Unicode Handling

French uses accented characters:

```python
# Use UTF-8 encoding throughout
# Examples:
"PÉRIODE"  # \u00C9 = É
"Géographie"  # \u00E9 = é
"Coordonnées"  # \u00E9 = é
```

### API Language Suffix

URLs use `-eng` or `-fra` suffix:

```
English: https://www150.statcan.gc.ca/n1/tbl/csv/17100005-eng.zip
French:  https://www150.statcan.gc.ca/n1/tbl/csv/17100005-fra.zip
```

---

## Data Structures (R to Python)

### R tibble → Python pandas DataFrame

Direct mapping - no issues

### R factors → Python Categorical

```python
# R:
data$Geography <- factor(data$Geography, levels=c("Canada", "Alberta", "Ontario"))

# Python:
data['Geography'] = pd.Categorical(
    data['Geography'],
    categories=["Canada", "Alberta", "Ontario"],
    ordered=True
)
```

### R Date → Python datetime64

```python
# R:
as.Date("2020-01-01")

# Python:
pd.to_datetime("2020-01-01")
```

### R attributes → Python DataFrame.attrs

```python
# R:
attr(data, "language") <- "eng"
attr(data, "cansimTableNumber") <- "17-10-0005-01"

# Python:
data.attrs['language'] = 'en'
data.attrs['table_number'] = '17-10-0005-01'

# WARNING: attrs not preserved across many operations!
# Consider alternative: store in separate dict or use MultiIndex
```

---

## Dependencies

### Core Dependencies
```
pandas >= 1.0.0          # DataFrames
requests >= 2.25.0       # HTTP requests
pyarrow >= 10.0.0        # Parquet support
```

### Database
```
sqlalchemy >= 1.4.0      # SQL abstraction
```

### Development
```
pytest >= 6.0            # Testing
pytest-cov >= 2.10       # Coverage
black >= 20.0            # Formatting
flake8 >= 3.8            # Linting
```

### Cross-Validation (Optional)
```
rpy2 >= 3.5.0            # R-Python bridge
deepdiff >= 5.6.0        # Data comparison
```

---

## Testing Strategy

### Tier 1: Cross-Validation Tests (MOST IMPORTANT)

**Target:** 105+ tests achieving 95%+ R equivalence

```python
# tests/cross_validation/test_core.py
def test_get_cansim_equivalence():
    """Core function must match R exactly"""
    r_data = run_r('library(cansim); get_cansim("17-10-0005-01")')
    py_data = pycansim.get_cansim("17-10-0005-01")

    # Compare row counts
    assert len(r_data) == len(py_data)

    # Compare column names
    assert set(r_data.columns) == set(py_data.columns)

    # Compare data values
    pd.testing.assert_frame_equal(
        r_data.sort_values('REF_DATE').reset_index(drop=True),
        py_data.sort_values('REF_DATE').reset_index(drop=True),
        check_dtype=False,
        atol=1e-10
    )
```

### Tier 2: Integration Tests (REAL API)

**Target:** 50+ tests with real API calls (cached)

```python
# tests/integration/test_real_api.py
def test_gdp_time_series():
    """Real-world scenario: Get GDP data"""
    data = pycansim.get_cansim("36-10-0104-01",
                               start_date="2020-01-01",
                               end_date="2024-01-01")
    assert len(data) > 0
    assert 'GDP' in str(data.columns).lower() or 'pib' in str(data.columns).lower()
    assert data['val_norm'].notna().sum() > 0
```

### Tier 3: Unit Tests (MOCKED)

**Target:** 150+ tests with mocked API responses

```python
# tests/unit/test_normalization.py
def test_scalar_factor_millions():
    """Test SCALAR_ID=6 (millions)"""
    data = pd.DataFrame({
        'VALUE': [1.5],
        'SCALAR_ID': [6]
    })
    result = normalize_values(data)
    assert result['val_norm'].iloc[0] == 1_500_000
```

### Tier 4: Performance Tests

**Target:** 10+ benchmarks

```python
# tests/performance/test_large_tables.py
def test_5m_row_table_caching():
    """Ensure large tables cache efficiently"""
    start = time.time()
    cache_table("large-table", large_data)
    cache_time = time.time() - start
    assert cache_time < 60  # Should cache in under 60s

    start = time.time()
    result = get_cached_table("large-table", filters={'GEO': 'Canada'})
    query_time = time.time() - start
    assert query_time < 5  # Should query in under 5s with indexes
```

---

## Development Workflow

### Day 1-2: Setup
1. Create this CANSIM.md file ✓
2. Set up cross-validation framework
3. Set up Sphinx/RTD (minimal config)
4. Copy resilience.py from pycancensus
5. Adapt settings.py from pycancensus

### Day 3-7: Core Functions
1. Implement get_cansim() to pass cross-validation
2. Implement get_cansim_vector() to pass cross-validation
3. Implement metadata parsing

### Week 2: Normalization
1. Implement normalize_cansim_values() (200+ lines, complex!)
2. Test scalar factors, percentages, dates, NAs
3. 20+ cross-validation tests for normalization

### Week 3: Caching & Coordinates
1. Implement SQLite caching (not pickle!)
2. Implement coordinate parsing
3. Performance tests with large tables

### Week 4: Advanced Features
1. Parquet/Arrow support
2. Bilingual support throughout
3. Helper functions

### Week 5-6: Testing & Polish
1. Expand to 105+ cross-validation tests
2. Unit and integration tests
3. Error handling and progress indicators

### Week 7: Documentation
1. Tutorials (executable notebooks)
2. API reference
3. Migration guide

### Week 8: Publication
1. CI/CD setup
2. PyPI publication

---

## Common Pitfalls to Avoid

### 1. Scalar Factor Edge Cases
```python
# WRONG: Assume SCALAR_ID always exists
val_norm = VALUE * (10 ** SCALAR_ID)  # Fails if SCALAR_ID is NaN

# RIGHT: Handle missing SCALAR_ID
scalar = df['SCALAR_ID'].fillna(0)
val_norm = df['VALUE'] * (10 ** scalar)
```

### 2. Coordinate Validation
```python
# WRONG: Assume coordinate format is always valid
dims = coordinate.split('.')  # Fails on malformed coordinate

# RIGHT: Validate first
if not re.match(r'^\d+(\.\d+)*$', coordinate):
    raise CoordinateError(f"Invalid coordinate format: {coordinate}")
```

### 3. Date Format Detection
```python
# WRONG: Assume one date format
df['Date'] = pd.to_datetime(df['REF_DATE'])  # Fails on "2020" or "2020/2021"

# RIGHT: Detect format first (see normalization rules above)
```

### 4. Unicode in French
```python
# WRONG: Hardcode ASCII
column = "PERIODE DE REFERENCE"  # Missing accents

# RIGHT: Use proper Unicode
column = "PÉRIODE DE RÉFÉRENCE"  # \u00C9 and \u00E9
```

### 5. SQLite Index Creation
```python
# WRONG: Create table without indexes
df.to_sql('table_17_10_0005_01', conn)

# RIGHT: Create indexes IMMEDIATELY for query performance
df.to_sql('table_17_10_0005_01', conn)
conn.execute("CREATE INDEX idx_geo ON table_17_10_0005_01(GEO)")
conn.execute("CREATE INDEX idx_date ON table_17_10_0005_01(REF_DATE)")
conn.execute("CREATE INDEX idx_coord ON table_17_10_0005_01(COORDINATE)")
```

---

## Critical Success Factors

1. ✅ **Cross-validation from Day 1** - Build tests BEFORE implementation
2. ✅ **Network inspect R** - Use actual R HTTP traffic, not documentation
3. ✅ **SQLite caching** - Required for large tables, not optional
4. ✅ **Normalization correctness** - 20+ tests for edge cases
5. ✅ **Bilingual throughout** - Test French from day 1
6. ✅ **Production resilience** - Copy from pycancensus, don't rebuild

---

## Performance Targets

- **Small table (< 10k rows):** < 5 seconds to retrieve and normalize
- **Medium table (10k-100k rows):** < 30 seconds
- **Large table (> 100k rows):** < 2 minutes to cache
- **SQLite query (with filters):** < 5 seconds on 5M row table
- **Vector retrieval (< 10 vectors):** < 3 seconds
- **Vector retrieval (batched 300 vectors):** < 15 seconds per batch

---

## Error Messages Philosophy

Follow pycancensus pattern of helpful errors with suggestions:

```python
# GOOD
raise TableNotFoundError(
    f"Table {table_number} not found",
    suggestion="Search for tables using search_cansim_cubes('keyword')",
    status_code=404
)

# GOOD
raise CoordinateError(
    f"Invalid coordinate '{coordinate}' for table {table_number}",
    suggestion=f"Valid coordinates have {num_dimensions} dimensions. Example: '1.2.3.4'"
)

# BAD
raise Exception("Error")  # No context, no help
```

---

## Remember

- This document is the **source of truth** for architectural decisions
- Update this document when making significant changes
- Reference this document in all implementation sessions
- Cross-validation tests are **non-negotiable** - they catch bugs unit tests miss
- When in doubt, **check the R source code**, not the documentation

---

**Version History:**
- 0.1.0 (2025-11-16): Initial architecture document based on R cansim 0.4.4 analysis

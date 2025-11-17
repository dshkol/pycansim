# Migration Guide: R cansim → Python pycansim

This guide helps R cansim users transition to pycansim.

## Key Differences

### Data Structures

| R | Python | Notes |
|---|--------|-------|
| `tibble` / `data.frame` | `pandas.DataFrame` | Very similar usage |
| `factor` | `pandas.Categorical` | Ordered categories |
| `Date` | `datetime64` | Pandas datetime |
| `NA` | `pd.NA` or `np.nan` | Missing values |

### Function Naming

Most function names are identical:

```r
# R
library(cansim)
data <- get_cansim("17-10-0005-01")
```

```python
# Python
import pycansim as pc
data = pc.get_cansim("17-10-0005-01")
```

### Language Parameter

```r
# R uses full names
get_cansim("17-10-0005-01", language = "english")
get_cansim("17-10-0005-01", language = "french")
```

```python
# Python uses short codes
pc.get_cansim("17-10-0005-01", language='en')
pc.get_cansim("17-10-0005-01", language='fra')
```

### Boolean Parameters

```r
# R uses TRUE/FALSE
get_cansim("17-10-0005-01", refresh = TRUE)
```

```python
# Python uses True/False
pc.get_cansim("17-10-0005-01", refresh=True)
```

## Common Workflows

### Get and Filter Data

**R:**
```r
library(cansim)
library(dplyr)

data <- get_cansim("17-10-0005-01") %>%
  filter(GEO == "Canada", REF_DATE >= "2020-01-01")
```

**Python:**
```python
import pycansim as pc

data = pc.get_cansim("17-10-0005-01")
data_filtered = data[
    (data['GEO'] == 'Canada') &
    (data['REF_DATE'] >= '2020-01-01')
]
```

### Working with Vectors

**R:**
```r
vectors <- get_cansim_vector(
  c("v41690973", "v41690974"),
  start_time = "2020-01-01"
)
```

**Python:**
```python
vectors = pc.get_cansim_vector(
    vectors=["v41690973", "v41690974"],
    start_time="2020-01-01"
)
```

### Search and Discovery

**R:**
```r
# Search for tables
results <- search_cansim_cubes("GDP")

# List all tables
all_tables <- list_cansim_cubes()
```

**Python:**
```python
# Search for tables
results = pc.search_cansim_cubes("GDP")

# List all tables
all_tables = pc.list_cansim_cubes()
```

## Data Manipulation

### R dplyr → pandas

**Selecting columns:**
```r
# R
data %>% select(REF_DATE, GEO, VALUE)
```
```python
# Python
data[['REF_DATE', 'GEO', 'VALUE']]
```

**Filtering rows:**
```r
# R
data %>% filter(GEO == "Canada")
```
```python
# Python
data[data['GEO'] == 'Canada']
```

**Grouping and summarizing:**
```r
# R
data %>%
  group_by(GEO) %>%
  summarize(mean_value = mean(VALUE, na.rm = TRUE))
```
```python
# Python
data.groupby('GEO')['VALUE'].mean()
```

**Sorting:**
```r
# R
data %>% arrange(REF_DATE)
```
```python
# Python
data.sort_values('REF_DATE')
```

## No API Key Required

Unlike R cancensus, pycansim does not require an API key:

```r
# R cancensus required this
set_cancensus_api_key("your_key")
```

```python
# pycansim does NOT need an API key
# Statistics Canada data is public!
```

## Cache Management

**R:**
```r
# Show cache path
show_cansim_cache_path()

# Set cache path
set_cansim_cache_path("/path/to/cache")

# List cached tables
list_cansim_cached_tables()
```

**Python:**
```python
# Show cache path
pc.show_cansim_cache_path()

# Set cache path
pc.set_cansim_cache_path("/path/to/cache")

# List cached tables
pc.list_cansim_cached_tables()
```

## Tips for R Users

1. **Use pandas**: The pandas library is Python's equivalent to dplyr/tidyr
2. **Index from 0**: Python uses 0-based indexing (R uses 1-based)
3. **Method chaining**: Use `.pipe()` or backslash for multi-line chains
4. **NA handling**: Use `.isna()`, `.notna()`, `.fillna()`
5. **Plotting**: Use matplotlib, seaborn, or plotly instead of ggplot2

## Getting Help

- [pandas documentation](https://pandas.pydata.org/docs/)
- [pycansim API reference](api/index.md)
- [GitHub Issues](https://github.com/mountainMath/pycansim/issues)

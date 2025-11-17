# Quick Start Guide

## First Steps

```python
import pycansim as pc
```

No API key is required - Statistics Canada data is public!

## Getting a Data Table

```python
# Get a complete data table
data = pc.get_cansim("17-10-0005-01")

# View the first few rows
print(data.head())

# Check the shape
print(f"Table has {len(data)} rows and {len(data.columns)} columns")
```

## Getting Vector Time Series

```python
# Get data for specific vectors
vectors = pc.get_cansim_vector(
    vectors=["v41690973", "v41690974"],
    start_time="2020-01-01",
    end_time="2024-01-01"
)

print(vectors.head())
```

## Searching for Tables

```python
# Search for tables about GDP
gdp_tables = pc.search_cansim_cubes("GDP")

# List all available tables
all_tables = pc.list_cansim_cubes()
```

## Working with Bilingual Data

```python
# Get data in French
data_fr = pc.get_cansim("17-10-0005-01", language='fra')

# Column names will be in French
print(data_fr.columns.tolist())
```

## Caching

pycansim automatically caches data to speed up repeated requests:

```python
# First call downloads from Statistics Canada
data = pc.get_cansim("17-10-0005-01")  # ~10 seconds

# Second call uses cache
data = pc.get_cansim("17-10-0005-01")  # ~1 second

# Force refresh
data = pc.get_cansim("17-10-0005-01", refresh=True)
```

## Cache Management

```python
# Show cache location
pc.show_cansim_cache_path()

# Set custom cache path
pc.set_cansim_cache_path("/path/to/cache", install=True)

# List cached tables
cached = pc.list_cansim_cached_tables()

# Remove specific table from cache
pc.remove_cansim_cached_tables("17-10-0005-01")
```

## Next Steps

- See [Tutorials](tutorials/index.md) for detailed examples
- Check the [API Reference](api/index.md) for complete documentation
- Review the [Migration Guide](migration.md) if coming from R cansim

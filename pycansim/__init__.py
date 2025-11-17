"""
pycansim: Python port of the R cansim package for accessing Statistics Canada data.

A Python library for accessing Statistics Canada data tables and vectors.
This package provides Pythonic access to Statistics Canada's New Data Model (NDM).
"""

__version__ = "0.1.0"
__author__ = "Dmitry Shkolnik"
__email__ = "shkolnikd@gmail.com"

# Settings and configuration
from .settings import (
    set_cansim_cache_path,
    get_cache_path,
    show_cansim_cache_path,
    set_cache_path,  # Alias
    show_cache_path,  # Alias
)

# Core functions
from .core import get_cansim

# Vector functions
from .vectors import get_cansim_vector

# Cache management functions
from .cache import (
    list_cansim_cached_tables,
    remove_cansim_cached_tables,
    is_table_cached,
)

# Will be implemented in later phases:
# from .core import get_cansim_connection, collect_and_normalize
# from .vectors import get_cansim_vector_for_latest_periods, get_cansim_vector_info
# from .tables import list_cansim_cubes, search_cansim_cubes, get_cansim_changed_tables
# from .metadata import (
#     get_cansim_table_info,
#     get_cansim_table_overview,
#     get_cansim_table_notes,
#     get_cansim_table_subject,
#     get_cansim_table_survey,
#     get_cansim_table_url,
#     get_cansim_table_last_release_date,
#     get_cansim_cube_metadata,
#     get_cansim_column_list,
#     get_cansim_column_categories,
# )
# from .normalization import normalize_cansim_values
# from .utils import add_provincial_abbreviations, cansim_old_to_new, get_cansim_code_set

# Exceptions
from .resilience import (
    CansimAPIError,
    TableNotFoundError,
    VectorNotFoundError,
    DataNotFoundError,
    CoordinateError,
    NormalizationError,
    RateLimitError,
)

__all__ = [
    # Version
    "__version__",
    # Settings
    "set_cansim_cache_path",
    "get_cache_path",
    "show_cansim_cache_path",
    "set_cache_path",
    "show_cache_path",
    # Exceptions
    "CansimAPIError",
    "TableNotFoundError",
    "VectorNotFoundError",
    "DataNotFoundError",
    "CoordinateError",
    "NormalizationError",
    "RateLimitError",
    # Core functions
    "get_cansim",
    # "get_cansim_connection",  # TODO: Implement
    # "collect_and_normalize",  # TODO: Implement
    # Vector functions
    "get_cansim_vector",
    # "get_cansim_vector_for_latest_periods",
    # "get_cansim_vector_info",
    # Cache management
    "list_cansim_cached_tables",
    "remove_cansim_cached_tables",
    "is_table_cached",
    # "list_cansim_cubes",
    # "search_cansim_cubes",
    # "get_cansim_changed_tables",
    # "get_cansim_table_info",
    # "get_cansim_table_overview",
    # "get_cansim_table_notes",
    # "get_cansim_table_subject",
    # "get_cansim_table_survey",
    # "get_cansim_table_url",
    # "get_cansim_table_last_release_date",
    # "get_cansim_cube_metadata",
    # "get_cansim_column_list",
    # "get_cansim_column_categories",
    # "normalize_cansim_values",
    # "add_provincial_abbreviations",
    # "cansim_old_to_new",
    # "get_cansim_code_set",
]

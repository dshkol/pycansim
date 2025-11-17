"""
Cache management functions for pycansim.

This module implements functions for managing the local cache
of Statistics Canada data.
"""

import pandas as pd
from pathlib import Path
from typing import Optional, List
from datetime import datetime
import shutil

from .settings import get_cache_path


def _get_table_cache_dir(table_number: str, language: str = "eng") -> Path:
    """
    Get the cache directory path for a specific table.

    Parameters
    ----------
    table_number : str
        Normalized table number (XX-XX-XXXX-XX)
    language : str
        'eng' or 'fra'

    Returns
    -------
    Path
        Path to the table's cache directory
    """
    cache_path = Path(get_cache_path())
    # Create cache structure: cache_path/tables/XXXXXXXX/language/
    naked_number = table_number.replace("-", "")[:8]  # First 8 digits
    lang_suffix = language if language == "eng" else "fra"

    table_cache_dir = cache_path / "tables" / naked_number / lang_suffix
    return table_cache_dir


def is_table_cached(table_number: str, language: str = "eng") -> bool:
    """
    Check if a table is cached locally.

    Parameters
    ----------
    table_number : str
        NDM table number
    language : str
        'eng' or 'fra'

    Returns
    -------
    bool
        True if table is cached

    Examples
    --------
    >>> import pycansim as pc
    >>> pc.is_table_cached("17-10-0005-01")
    False
    """
    cache_dir = _get_table_cache_dir(table_number, language)
    if not cache_dir.exists():
        return False

    # Check if main CSV exists (use first 8 digits only)
    naked_number = table_number.replace("-", "")[:8]
    csv_file = cache_dir / f"{naked_number}.csv"

    return csv_file.exists()


def get_cached_table_path(table_number: str, language: str = "eng") -> Optional[Path]:
    """
    Get the path to a cached table's CSV file.

    Parameters
    ----------
    table_number : str
        NDM table number
    language : str
        'eng' or 'fra'

    Returns
    -------
    Path or None
        Path to cached CSV file, or None if not cached
    """
    if not is_table_cached(table_number, language):
        return None

    cache_dir = _get_table_cache_dir(table_number, language)
    naked_number = table_number.replace("-", "")
    csv_file = cache_dir / f"{naked_number}.csv"

    return csv_file


def save_table_to_cache(table_number: str, language: str, files_dict: dict) -> Path:
    """
    Save table files to cache.

    Parameters
    ----------
    table_number : str
        NDM table number
    language : str
        'eng' or 'fra'
    files_dict : dict
        Dictionary mapping filenames to file paths to copy to cache

    Returns
    -------
    Path
        Path to cache directory where files were saved
    """
    cache_dir = _get_table_cache_dir(table_number, language)
    cache_dir.mkdir(parents=True, exist_ok=True)

    # Copy files to cache
    for filename, source_path in files_dict.items():
        dest_path = cache_dir / filename
        if source_path.exists():
            shutil.copy2(source_path, dest_path)

    return cache_dir


def list_cansim_cached_tables(
    cache_path: Optional[str] = None,
    refresh: bool = False
) -> pd.DataFrame:
    """
    List all cached CANSIM tables.

    Parameters
    ----------
    cache_path : str, optional
        Custom cache path. If None, uses default from settings.
    refresh : bool, default False
        Refresh last updated date (currently not implemented)

    Returns
    -------
    pd.DataFrame
        DataFrame with columns:
        - table_number: NDM table number
        - language: Language ('eng' or 'fra')
        - cached_date: When table was cached
        - size_mb: Size in megabytes

    Examples
    --------
    >>> import pycansim as pc
    >>> cached = pc.list_cansim_cached_tables()
    >>> print(cached)
    """
    if cache_path is None:
        cache_path = get_cache_path()

    cache_root = Path(cache_path) / "tables"

    if not cache_root.exists():
        return pd.DataFrame(columns=['table_number', 'language', 'cached_date', 'size_mb'])

    records = []

    # Walk through cache directory structure
    for table_dir in cache_root.iterdir():
        if not table_dir.is_dir():
            continue

        # Table directories are 8-digit numbers
        if not table_dir.name.isdigit() or len(table_dir.name) != 8:
            continue

        # Format as NDM table number (XX-XX-XXXX-01)
        table_num_raw = table_dir.name
        table_number = f"{table_num_raw[0:2]}-{table_num_raw[2:4]}-{table_num_raw[4:8]}-01"

        # Check each language subdirectory
        for lang_dir in table_dir.iterdir():
            if not lang_dir.is_dir():
                continue

            language = lang_dir.name  # 'eng' or 'fra'

            # Find CSV file
            csv_files = list(lang_dir.glob("*.csv"))
            if not csv_files:
                continue

            # Get stats from first CSV file
            csv_file = csv_files[0]
            stat = csv_file.stat()

            records.append({
                'table_number': table_number,
                'language': language,
                'cached_date': datetime.fromtimestamp(stat.st_mtime),
                'size_mb': stat.st_size / (1024 * 1024)
            })

    df = pd.DataFrame(records)

    if not df.empty:
        df = df.sort_values(['table_number', 'language']).reset_index(drop=True)

    return df


def remove_cansim_cached_tables(
    table_numbers: Optional[List[str]] = None,
    language: Optional[str] = None,
    cache_path: Optional[str] = None
) -> int:
    """
    Remove cached CANSIM tables.

    Parameters
    ----------
    table_numbers : list of str, optional
        Table numbers to remove. If None, removes all cached tables.
    language : str, optional
        Remove only tables for this language ('eng' or 'fra').
        If None, removes both languages.
    cache_path : str, optional
        Custom cache path. If None, uses default from settings.

    Returns
    -------
    int
        Number of tables removed

    Examples
    --------
    >>> import pycansim as pc
    >>> # Remove a specific table
    >>> pc.remove_cansim_cached_tables(["17-10-0005-01"])
    >>> # Remove all cached tables
    >>> pc.remove_cansim_cached_tables()
    >>> # Remove all English tables
    >>> pc.remove_cansim_cached_tables(language="eng")

    Warnings
    --------
    Be careful when removing all tables - this cannot be undone!
    """
    if cache_path is None:
        cache_path = get_cache_path()

    cache_root = Path(cache_path) / "tables"

    if not cache_root.exists():
        return 0

    removed_count = 0

    # Get list of tables to remove
    if table_numbers is None:
        # Remove all tables - get list from cache
        cached = list_cansim_cached_tables(cache_path)
        tables_to_remove = cached['table_number'].unique().tolist()
    else:
        tables_to_remove = table_numbers

    # Remove each table
    for table_number in tables_to_remove:
        naked_number = table_number.replace("-", "")[:8]
        table_dir = cache_root / naked_number

        if not table_dir.exists():
            continue

        # If language specified, remove only that language
        if language is not None:
            lang_dir = table_dir / language
            if lang_dir.exists():
                shutil.rmtree(lang_dir)
                removed_count += 1

            # Remove table directory if empty
            if table_dir.exists() and not any(table_dir.iterdir()):
                table_dir.rmdir()
        else:
            # Remove entire table directory (all languages)
            if table_dir.exists():
                # Count language subdirectories
                lang_dirs = [d for d in table_dir.iterdir() if d.is_dir()]
                removed_count += len(lang_dirs)
                shutil.rmtree(table_dir)

    return removed_count

"""
Core data retrieval functions for pycansim.

This module implements the primary functions for retrieving Statistics Canada
data tables in various formats (CSV, Parquet/Arrow).
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Optional, Union
import tempfile
import zipfile
from io import StringIO
import re
import warnings

from .resilience import get_session, TableNotFoundError
from .cache import is_table_cached, get_cached_table_path, save_table_to_cache, _get_table_cache_dir
from .settings import get_cache_path


def cleaned_ndm_table_number(table_number: Union[str, int]) -> str:
    """
    Clean and normalize table number to NDM format.

    Parameters
    ----------
    table_number : str or int
        Table number in various formats

    Returns
    -------
    str
        Normalized table number in format XX-XX-XXXX-XX

    Examples
    --------
    >>> cleaned_ndm_table_number("17-10-0005-01")
    '17-10-0005-01'
    >>> cleaned_ndm_table_number("17100005")
    '17-10-0005-01'
    """
    if isinstance(table_number, (int, float)):
        warnings.warn(
            f"Table number {table_number} is numeric. "
            "It's safer to use strings to preserve leading zeros.",
            UserWarning
        )
        table_number = str(int(table_number))

    # Remove hyphens
    table_str = str(table_number).replace("-", "")

    # Check if legacy format (7 digits or less)
    if len(table_str) <= 7:
        # Convert legacy to NDM format (simplified - may need cansim_old_to_new)
        warnings.warn(
            f"Legacy table number {table_number} detected. "
            "Automatic conversion may not be accurate. "
            "Please use NDM format (XX-XX-XXXX-XX).",
            UserWarning
        )

    # Format as XX-XX-XXXX-XX
    if len(table_str) >= 8:
        formatted = f"{table_str[:2]}-{table_str[2:4]}-{table_str[4:8]}"
        if len(table_str) >= 10:
            formatted += f"-{table_str[8:10]}"
        else:
            formatted += "-01"  # Default to base table

        return formatted

    return table_number


def cleaned_ndm_language(language: str) -> str:
    """
    Normalize language parameter.

    Parameters
    ----------
    language : str
        Language code or name

    Returns
    -------
    str
        'eng' or 'fra'
    """
    lang_lower = language.lower()
    if lang_lower in ('english', 'eng', 'en'):
        return 'eng'
    elif lang_lower in ('french', 'fra', 'fr', 'français'):
        return 'fra'
    else:
        raise ValueError(f"Invalid language: {language}. Use 'en' or 'fra'.")


def file_path_for_table_language(table_number: str, language: str) -> str:
    """
    Construct file path component for table and language.

    Parameters
    ----------
    table_number : str
        Cleaned table number (format: XX-XX-XXXX-XX)
    language : str
        Cleaned language code

    Returns
    -------
    str
        File path component (format: XXXXXXXX-eng or XXXXXXXX-fra)

    Notes
    -----
    URL uses only the first 8 digits (base table), dropping the -XX suffix.
    For example, table "17-10-0005-01" becomes "17100005-eng.zip"
    """
    # Remove all hyphens and take only first 8 digits
    naked_number = table_number.replace("-", "")[:8]
    suffix = "eng" if language == "eng" else "fra"
    return f"{naked_number}-{suffix}"


def get_cansim(
    table_number: str,
    language: str = "en",
    refresh: bool = False,
    timeout: int = 200,
    factors: bool = True,
    default_month: str = "07",
    default_day: str = "01"
) -> pd.DataFrame:
    """
    Retrieve a Statistics Canada data table.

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
        Convert dimensions to categorical (pandas Categorical)
    default_month : str, default '07'
        Default month for annual dates
    default_day : str, default '01'
        Default day for monthly dates

    Returns
    -------
    pd.DataFrame
        Table data with normalized values and metadata

    Raises
    ------
    TableNotFoundError
        If table is not found
    ValueError
        If parameters are invalid

    Examples
    --------
    >>> import pycansim as pc
    >>> data = pc.get_cansim("17-10-0005-01")
    >>> data.head()

    Notes
    -----
    Data is automatically cached. Use refresh=True to force reload.
    """
    # Clean parameters
    cleaned_number = cleaned_ndm_table_number(table_number)
    cleaned_language = cleaned_ndm_language(language)

    # Construct URL
    file_path = file_path_for_table_language(cleaned_number, cleaned_language)
    base_url = "https://www150.statcan.gc.ca/n1/tbl/csv"
    url = f"{base_url}/{file_path}.zip"

    # Check if table is cached
    use_cache = not refresh and is_table_cached(cleaned_number, cleaned_language)

    # Message user
    if use_cache:
        if cleaned_language == "eng":
            print(f"Reading cached CANSIM NDM product {cleaned_number}")
        else:
            print(f"Lecture du produit {cleaned_number} CANSIM NDM en cache")
    else:
        if cleaned_language == "eng":
            print(f"Accessing CANSIM NDM product {cleaned_number} from Statistics Canada")
        else:
            print(f"Accéder au produit {cleaned_number} CANSIM NDM de Statistique Canada")

    # Get cache directory (will create if doesn't exist when saving)
    cache_dir = _get_table_cache_dir(cleaned_number, cleaned_language)

    # If not cached or refresh requested, download and cache
    if not use_cache:
        # Create temporary directory for download
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            zip_path = temp_path / "table.zip"

            # Download ZIP file
            session = get_session()
            try:
                response = session.get(url, timeout=timeout)

                # Save ZIP
                with open(zip_path, 'wb') as f:
                    f.write(response.content)

            except Exception as e:
                raise TableNotFoundError(cleaned_number) from e

            # Extract ZIP
            try:
                with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                    zip_ref.extractall(temp_path)
            except zipfile.BadZipFile as e:
                raise TableNotFoundError(
                    f"Invalid ZIP file for table {cleaned_number}. "
                    "Table may not exist or may be temporarily unavailable."
                ) from e

            # Find all files to cache (all CSV files)
            files_to_cache = {}
            for file_path in temp_path.iterdir():
                if file_path.is_file() and file_path.suffix.lower() == '.csv':
                    files_to_cache[file_path.name] = file_path

            # Save to cache
            if files_to_cache:
                save_table_to_cache(cleaned_number, cleaned_language, files_to_cache)
            else:
                warnings.warn(f"No CSV files found to cache for table {cleaned_number}")

    # Now read from cache
    # CSV files use only first 8 digits (base table number)
    naked_number_first8 = cleaned_number.replace("-", "")[:8]
    csv_file = cache_dir / f"{naked_number_first8}.csv"

    if not csv_file.exists():
        raise TableNotFoundError(
            f"No CSV file found for table {cleaned_number}"
        )

    # Find metadata CSV file
    metadata_file = cache_dir / f"{naked_number_first8}_MetaData.csv"

    # Parse CSV
    # Statistics Canada CSV has specific NA values
    na_values = ['<NA>', 'NA', '', 'F', 'x', '...', '-']

    # Read with appropriate settings for language
    if cleaned_language == 'eng':
        # English: standard CSV (comma-separated)
        df = pd.read_csv(
            csv_file,
            na_values=na_values,
            encoding='utf-8',
            dtype=str,  # Read all as string initially
            low_memory=False
        )
    else:
        # French: semicolon-separated, comma as decimal
        df = pd.read_csv(
            csv_file,
            sep=';',
            na_values=na_values,
            encoding='utf-8',
            dtype=str,
            decimal=',',
            low_memory=False
        )

    # Strip whitespace from column names (API quirk)
    df.columns = df.columns.str.strip()

    # Normalize COORDINATE column (strip trailing zeros from components)
    # R cansim does this: "2.10" -> "2.1", "2.100" -> "2.1", etc.
    coord_col = 'COORDINATE' if cleaned_language == 'eng' else 'COORDONNÉES'
    if coord_col in df.columns:
        def normalize_coordinate(coord):
            if pd.isna(coord):
                return coord
            # Split by '.', strip trailing zeros from each component
            parts = str(coord).split('.')
            normalized_parts = []
            for part in parts:
                # Strip trailing zeros (but keep at least one digit)
                normalized = part.rstrip('0') or '0'
                normalized_parts.append(normalized)
            return '.'.join(normalized_parts)

        df[coord_col] = df[coord_col].map(normalize_coordinate)

    # Convert numeric columns
    # Identify VALUE/VALEUR column
    value_col = 'VALUE' if cleaned_language == 'eng' else 'VALEUR'

    if value_col in df.columns:
        # Convert VALUE to numeric
        df[value_col] = pd.to_numeric(df[value_col], errors='coerce')

    # Convert SCALAR_ID/IDENTIFICATEUR SCALAIRE to numeric
    scalar_col = 'SCALAR_ID' if cleaned_language == 'eng' else 'IDENTIFICATEUR SCALAIRE'
    if scalar_col in df.columns:
        df[scalar_col] = pd.to_numeric(df[scalar_col], errors='coerce')

    # Apply normalization (scalar factors)
    # This creates val_norm column
    df = _normalize_values(df, cleaned_language, default_month, default_day)

    # Parse and add metadata columns (GeoUID, hierarchies, classification codes)
    if metadata_file.exists():
        try:
            metadata = _parse_metadata_csv(metadata_file, cleaned_language)
            df = _add_metadata_columns(df, metadata, cleaned_language)
        except Exception as e:
            warnings.warn(f"Could not parse metadata: {e}")

    # Store metadata as attributes
    df.attrs['language'] = cleaned_language
    df.attrs['table_number'] = cleaned_number

    return df


def _normalize_values(
    df: pd.DataFrame,
    language: str,
    default_month: str = "07",
    default_day: str = "01"
) -> pd.DataFrame:
    """
    Normalize values with scalar factors and create Date column.

    Parameters
    ----------
    df : pd.DataFrame
        Raw data
    language : str
        'eng' or 'fra'
    default_month : str
        Default month for annual dates
    default_day : str
        Default day for monthly dates

    Returns
    -------
    pd.DataFrame
        Normalized data with val_norm and Date columns
    """
    # Column names based on language
    value_col = 'VALUE' if language == 'eng' else 'VALEUR'
    scalar_col = 'SCALAR_ID' if language == 'eng' else 'IDENTIFICATEUR SCALAIRE'
    uom_col = 'UOM' if language == 'eng' else 'UNITÉ DE MESURE'
    date_col = 'REF_DATE' if language == 'eng' else 'PÉRIODE DE RÉFÉRENCE'

    # Apply scalar factors: val_norm = VALUE * (10 ^ SCALAR_ID)
    if value_col in df.columns and scalar_col in df.columns:
        # Fill missing SCALAR_ID with 0
        scalar = df[scalar_col].fillna(0)
        df['val_norm'] = df[value_col] * (10 ** scalar)
    elif value_col in df.columns:
        df['val_norm'] = df[value_col]

    # Normalize percentages (divide by 100 to get rate)
    if 'val_norm' in df.columns and uom_col in df.columns:
        percentage_pattern = '^Percent' if language == 'eng' else '^Pourcent'
        is_percent = df[uom_col].str.contains(percentage_pattern, case=False, na=False)
        df.loc[is_percent, 'val_norm'] = df.loc[is_percent, 'val_norm'] / 100

    # Parse dates
    if date_col in df.columns:
        df['Date'] = df[date_col].apply(
            lambda x: _parse_ref_date(x, default_month, default_day)
        )

    return df


def _parse_ref_date(
    ref_date: str,
    default_month: str = "07",
    default_day: str = "01"
) -> pd.Timestamp:
    """
    Parse REF_DATE in various formats.

    Parameters
    ----------
    ref_date : str
        Reference date in various formats
    default_month : str
        Default month for annual dates
    default_day : str
        Default day for monthly dates

    Returns
    -------
    pd.Timestamp
        Parsed date
    """
    if pd.isna(ref_date):
        return pd.NaT

    ref_date = str(ref_date).strip()

    # Year only: "2020"
    if re.match(r'^\d{4}$', ref_date):
        return pd.to_datetime(f"{ref_date}-{default_month}-{default_day}")

    # Year range: "2020/2021" - use end year
    if re.match(r'^\d{4}/\d{4}$', ref_date):
        end_year = ref_date.split('/')[1]
        return pd.to_datetime(f"{end_year}-{default_month}-{default_day}")

    # Year-month: "2020-01"
    if re.match(r'^\d{4}-\d{2}$', ref_date):
        return pd.to_datetime(f"{ref_date}-{default_day}")

    # Year-month-day: "2020-01-15"
    if re.match(r'^\d{4}-\d{2}-\d{2}$', ref_date):
        return pd.to_datetime(ref_date)

    # Unknown format
    return pd.NaT


def _parse_metadata_csv(metadata_path: Path, language: str) -> dict:
    """
    Parse _MetaData.csv file to extract dimension information.

    Parameters
    ----------
    metadata_path : Path
        Path to the _MetaData.csv file
    language : str
        'eng' or 'fra'

    Returns
    -------
    dict
        Dictionary mapping dimension names to their member information
    """
    import csv

    dimensions = {}
    dimension_names = {}
    current_section = None

    with open(metadata_path, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)

        for row in reader:
            # Skip empty rows
            if not row or not row[0]:
                continue

            # Check for dimension definition section
            if row[0] == 'Dimension ID' and len(row) > 1 and row[1] == 'Dimension name':
                current_section = 'dimensions'
                continue

            # Check for member data section
            if row[0] == 'Dimension ID' and len(row) > 1 and row[1] == 'Member Name':
                current_section = 'members'
                continue

            # Parse based on current section
            if current_section == 'dimensions':
                # Format: "Dimension ID","Dimension name","Dimension Notes","Dimension Definitions"
                if len(row) >= 2:
                    dim_id = row[0].strip()
                    dim_name = row[1].strip()
                    if dim_id.isdigit():
                        dimension_names[dim_id] = dim_name

            elif current_section == 'members':
                # Format: "Dimension ID","Member Name","Classification Code","Member ID","Parent Member ID",...
                if len(row) >= 5:
                    dim_id = row[0].strip()
                    member_name = row[1].strip()
                    classification_code = row[2].strip()
                    member_id = row[3].strip()
                    parent_id = row[4].strip()

                    if dim_id in dimension_names:
                        dim_name = dimension_names[dim_id]

                        if dim_name not in dimensions:
                            dimensions[dim_name] = {}

                        dimensions[dim_name][member_name] = {
                            'classification_code': classification_code,
                            'member_id': member_id,
                            'parent_id': parent_id
                        }

    return dimensions


def _build_hierarchy_path(member_name: str, dim_data: dict) -> str:
    """
    Build full hierarchical path for a member (e.g., "2.3.4").

    Parameters
    ----------
    member_name : str
        Name of the member
    dim_data : dict
        Dimension data with member information

    Returns
    -------
    str
        Dot-separated path from root to member
    """
    if member_name not in dim_data:
        return ''

    member_info = dim_data[member_name]
    member_id = member_info['member_id']
    parent_id = member_info['parent_id']

    # Build path by traversing up to root
    path = [member_id]

    # Find parent by parent_id
    current_parent_id = parent_id
    while current_parent_id:
        # Find member with this member_id
        found = False
        for name, info in dim_data.items():
            if info['member_id'] == current_parent_id:
                path.insert(0, current_parent_id)
                current_parent_id = info['parent_id']
                found = True
                break
        if not found:
            break

    return '.'.join(path)


def _add_metadata_columns(df: pd.DataFrame, metadata: dict, language: str) -> pd.DataFrame:
    """
    Add metadata columns (GeoUID, hierarchies, classification codes) to DataFrame.

    Parameters
    ----------
    df : pd.DataFrame
        Main data
    metadata : dict
        Parsed metadata from _parse_metadata_csv()
    language : str
        'eng' or 'fra'

    Returns
    -------
    pd.DataFrame
        Data with added metadata columns
    """
    # Identify dimension columns (exclude standard columns)
    standard_cols = {
        'REF_DATE', 'PÉRIODE DE RÉFÉRENCE',
        'VALUE', 'VALEUR',
        'UOM', 'UNITÉ DE MESURE',
        'UOM_ID',
        'SCALAR_FACTOR', 'FACTEUR SCALAIRE',
        'SCALAR_ID', 'IDENTIFICATEUR SCALAIRE',
        'VECTOR', 'VECTEUR',
        'COORDINATE', 'COORDONNÉES',
        'STATUS', 'STATUT',
        'SYMBOL', 'SYMBOLE',
        'TERMINATED', 'TERMINÉ',
        'DECIMALS', 'DÉCIMALES',
        'DGUID',
        'val_norm',
        'Date'
    }

    # Create a mapping from actual column names to dimension names
    # Handle case where column is "GEO" but dimension is "Geography"
    column_to_dimension = {}
    for col in df.columns:
        if col in metadata:
            column_to_dimension[col] = col
        # Check for Geography/GEO mismatch
        elif col == 'GEO' and 'Geography' in metadata:
            column_to_dimension[col] = 'Geography'
        elif col == 'Geography' and 'GEO' in metadata:
            column_to_dimension[col] = 'GEO'
        # Check for French variants
        elif col == 'GÉO' and 'Géographie' in metadata:
            column_to_dimension[col] = 'Géographie'
        elif col == 'Géographie' and 'GÉO' in metadata:
            column_to_dimension[col] = 'GÉO'

    # For each dimension column, add classification code and hierarchy
    # Use COLUMN name in the new column headers (not dimension name)
    for col_name, dim_name in column_to_dimension.items():
        dim_data = metadata[dim_name]

        # Special handling for Geography dimension - add GeoUID instead of classification code column
        if dim_name in ('Geography', 'Géographie'):
            # GeoUID: Extract numeric value from classification code and convert to float
            def extract_geoid(member_name):
                if pd.isna(member_name):
                    return np.nan
                code = dim_data.get(member_name, {}).get('classification_code', '').strip('[]')
                if not code:
                    return np.nan
                try:
                    return float(code)
                except (ValueError, TypeError):
                    return np.nan

            df['GeoUID'] = df[col_name].map(extract_geoid)
        else:
            # Add classification code column for non-geography dimensions
            # Use NaN for empty classification codes
            classification_col = f"Classification Code for {col_name}"
            def get_classification(member_name):
                if pd.isna(member_name):
                    return np.nan
                code = dim_data.get(member_name, {}).get('classification_code', '')
                return np.nan if code == '' else code

            df[classification_col] = df[col_name].map(get_classification)

        # Add hierarchy column (full hierarchical path) for all dimensions
        hierarchy_col = f"Hierarchy for {col_name}"
        df[hierarchy_col] = df[col_name].map(
            lambda x: _build_hierarchy_path(x, dim_data) if pd.notna(x) else ''
        )

    return df

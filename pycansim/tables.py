"""
Table discovery and search functions for pycansim.

This module implements functions for listing and searching
Statistics Canada data tables.
"""

import pandas as pd
import warnings
from typing import Optional
from datetime import datetime

from .resilience import get_session, CansimAPIError


# Cache for cube list to avoid repeated API calls
_cube_list_cache = None
_code_sets_cache = None


def _get_code_sets() -> dict:
    """
    Fetch code sets from Statistics Canada API.

    Returns mapping of codes to their descriptions (subjects, surveys, frequencies).

    Returns
    -------
    dict
        Dictionary with 'subject', 'survey', and 'frequency' mappings
    """
    global _code_sets_cache

    if _code_sets_cache is not None:
        return _code_sets_cache

    url = "https://www150.statcan.gc.ca/t1/wds/rest/getCodeSets"
    session = get_session()

    try:
        response = session.get(url, timeout=30)
        data = response.json()

        # Parse code sets into dictionaries
        code_sets = {
            'subject': {},
            'survey': {},
            'frequency': {}
        }

        # API returns {'status': 'SUCCESS', 'object': {...}}
        if 'object' not in data:
            warnings.warn("Unexpected API response structure for code sets")
            return code_sets

        obj = data['object']

        # Process subjects
        if 'subject' in obj and isinstance(obj['subject'], list):
            for item in obj['subject']:
                code = str(item.get('subjectCode', ''))
                name_en = item.get('subjectEn', '')
                name_fr = item.get('subjectFr', '')
                if code:
                    code_sets['subject'][code] = {
                        'en': name_en,
                        'fr': name_fr
                    }

        # Process surveys
        if 'survey' in obj and isinstance(obj['survey'], list):
            for item in obj['survey']:
                code = str(item.get('surveyCode', ''))
                name_en = item.get('surveyEn', '')
                name_fr = item.get('surveyFr', '')
                if code:
                    code_sets['survey'][code] = {
                        'en': name_en,
                        'fr': name_fr
                    }

        # Process frequencies
        if 'frequency' in obj and isinstance(obj['frequency'], list):
            for item in obj['frequency']:
                code = str(item.get('frequencyCode', ''))
                name_en = item.get('frequencyDescEn', '')
                name_fr = item.get('frequencyDescFr', '')
                if code:
                    code_sets['frequency'][code] = {
                        'en': name_en,
                        'fr': name_fr
                    }

        _code_sets_cache = code_sets
        return code_sets

    except Exception as e:
        warnings.warn(f"Failed to fetch code sets: {e}")
        return {'subject': {}, 'survey': {}, 'frequency': {}}


def list_cansim_cubes(
    lite: bool = False,
    refresh: bool = False,
    quiet: bool = False
) -> pd.DataFrame:
    """
    List all available Statistics Canada data tables.

    Retrieves metadata for all Statistics Canada NDM tables including
    table numbers, titles, date ranges, subjects, and surveys.

    Parameters
    ----------
    lite : bool, default False
        Get version without cube dimensions for faster retrieval
    refresh : bool, default False
        Force refresh from API (ignore cached data)
    quiet : bool, default False
        Suppress progress messages

    Returns
    -------
    pd.DataFrame
        DataFrame with columns:
        - cansim_table_number: NDM table number (e.g., "10-10-0001")
        - cubeTitleEn: English title
        - cubeTitleFr: French title
        - productId: 8-digit product ID
        - cansimId: Old CANSIM table number
        - cubeStartDate: Start date of data
        - cubeEndDate: End date of data
        - releaseTime: Last release date/time
        - archived: Whether table is archived
        - subjectCode: Subject code
        - surveyCode: Survey code
        - frequencyCode: Frequency code
        - corrections: Corrections information
        - issueDate: Issue date
        - surveyEn: Survey name (English)
        - surveyFr: Survey name (French)
        - subjectEn: Subject name (English)
        - subjectFr: Subject name (French)
        - (cubeDimensions: List of dimensions - only if lite=False)

    Raises
    ------
    CansimAPIError
        If API request fails

    Examples
    --------
    >>> import pycansim as pc
    >>> all_tables = pc.list_cansim_cubes(lite=True)
    >>> print(f"Found {len(all_tables)} tables")

    Notes
    -----
    - Results are cached for the session (unless refresh=True)
    - Use lite=True for faster retrieval if dimensions not needed
    """
    global _cube_list_cache

    # Use cache if available and not refreshing
    if not refresh and _cube_list_cache is not None:
        df = _cube_list_cache.copy()
        if lite and 'cubeDimensions' in df.columns:
            df = df.drop(columns=['cubeDimensions'])
        return df

    if not quiet:
        print("Retrieving cube information from StatCan servers...")

    url = "https://www150.statcan.gc.ca/t1/wds/rest/getAllCubesList"
    session = get_session()

    try:
        response = session.get(url, timeout=120)
        data = response.json()

        if not data:
            warnings.warn("No cube data returned from API")
            return pd.DataFrame()

        # Convert to DataFrame
        df = pd.DataFrame(data)

        # Rename columns to match R cansim
        column_mapping = {
            'productId': 'productId',
            'cansim_table_number': 'cansim_table_number',
            'cansimId': 'cansimId',
            'cubeTitleEn': 'cubeTitleEn',
            'cubeTitleFr': 'cubeTitleFr',
            'cubeStartDate': 'cubeStartDate',
            'cubeEndDate': 'cubeEndDate',
            'releaseTime': 'releaseTime',
            'archived': 'archived',
            'subjectCode': 'subjectCode',
            'surveyCode': 'surveyCode',
            'frequencyCode': 'frequencyCode',
            'corrections': 'corrections',
            'issueDate': 'issueDate'
        }

        # Only rename columns that exist
        existing_mappings = {k: v for k, v in column_mapping.items() if k in df.columns}
        df = df.rename(columns=existing_mappings)

        # Ensure cansim_table_number column exists
        if 'cansim_table_number' not in df.columns and 'productId' in df.columns:
            # Format productId as table number (XX-XX-XXXX-XX)
            def format_table_number(prod_id):
                prod_id = str(prod_id).zfill(8)
                return f"{prod_id[0:2]}-{prod_id[2:4]}-{prod_id[4:8]}-01"

            df['cansim_table_number'] = df['productId'].apply(format_table_number)

        # Convert date columns
        date_columns = ['cubeStartDate', 'cubeEndDate', 'issueDate']
        for col in date_columns:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors='coerce')

        # Convert releaseTime to datetime
        if 'releaseTime' in df.columns:
            df['releaseTime'] = pd.to_datetime(df['releaseTime'], errors='coerce')

        # Convert archived to boolean
        if 'archived' in df.columns:
            df['archived'] = df['archived'].astype(bool)

        # Convert list fields to scalars (take first element like R does)
        for col in ['surveyCode', 'subjectCode', 'frequencyCode']:
            if col in df.columns:
                def extract_first(x):
                    if isinstance(x, list):
                        return x[0] if len(x) > 0 else None
                    return x
                df[col] = df[col].apply(extract_first)

        # Fetch code sets to add descriptive names
        code_sets = _get_code_sets()

        # Add survey names
        if 'surveyCode' in df.columns:
            def get_survey_en(x):
                if pd.isna(x) or x == '' or x is None:
                    return ''
                return code_sets['survey'].get(str(x), {}).get('en', '')

            def get_survey_fr(x):
                if pd.isna(x) or x == '' or x is None:
                    return ''
                return code_sets['survey'].get(str(x), {}).get('fr', '')

            df['surveyEn'] = df['surveyCode'].apply(get_survey_en)
            df['surveyFr'] = df['surveyCode'].apply(get_survey_fr)

        # Add subject names
        if 'subjectCode' in df.columns:
            def get_subject_en(x):
                if pd.isna(x) or x == '' or x is None:
                    return ''
                return code_sets['subject'].get(str(x), {}).get('en', '')

            def get_subject_fr(x):
                if pd.isna(x) or x == '' or x is None:
                    return ''
                return code_sets['subject'].get(str(x), {}).get('fr', '')

            df['subjectEn'] = df['subjectCode'].apply(get_subject_en)
            df['subjectFr'] = df['subjectCode'].apply(get_subject_fr)

        # Reorder columns to match R cansim output
        preferred_order = [
            'cansim_table_number',
            'cubeTitleEn',
            'cubeTitleFr',
            'productId',
            'cansimId',
            'cubeStartDate',
            'cubeEndDate',
            'releaseTime',
            'archived',
            'subjectCode',
            'surveyCode',
            'frequencyCode',
            'corrections',
            'issueDate',
            'surveyEn',
            'surveyFr',
            'subjectEn',
            'subjectFr',
            'cubeDimensions'
        ]

        # Only include columns that exist
        existing_columns = [col for col in preferred_order if col in df.columns]
        other_columns = [col for col in df.columns if col not in preferred_order]
        df = df[existing_columns + other_columns]

        # Cache the full result
        _cube_list_cache = df.copy()

        # Remove dimensions if lite mode
        if lite and 'cubeDimensions' in df.columns:
            df = df.drop(columns=['cubeDimensions'])

        return df

    except Exception as e:
        raise CansimAPIError(f"Failed to retrieve cube list: {e}")


def search_cansim_cubes(
    search_term: str,
    refresh: bool = False
) -> pd.DataFrame:
    """
    Search for Statistics Canada data tables by keyword.

    Searches table titles, table numbers, subject codes, and survey codes
    for matches to the search term.

    Parameters
    ----------
    search_term : str
        Search term to match against table metadata
    refresh : bool, default False
        Force refresh cube list from API

    Returns
    -------
    pd.DataFrame
        DataFrame with matching tables (same format as list_cansim_cubes)

    Raises
    ------
    ValueError
        If search_term is empty
    CansimAPIError
        If API request fails

    Examples
    --------
    >>> import pycansim as pc
    >>> gdp_tables = pc.search_cansim_cubes("GDP")
    >>> labour_tables = pc.search_cansim_cubes("labour force")

    Notes
    -----
    - Search is case-insensitive
    - Matches partial strings in titles, table numbers, subjects, surveys
    - Results are sorted by relevance (table number)
    """
    if not search_term or not search_term.strip():
        raise ValueError("search_term cannot be empty")

    search_term = search_term.lower().strip()

    # Get full cube list
    cubes = list_cansim_cubes(lite=True, refresh=refresh, quiet=True)

    if cubes.empty:
        return cubes

    # Search in multiple columns
    mask = pd.Series([False] * len(cubes), index=cubes.index)

    # Search in table number
    if 'cansim_table_number' in cubes.columns:
        mask |= cubes['cansim_table_number'].astype(str).str.lower().str.contains(search_term, na=False)

    # Search in English title
    if 'cubeTitleEn' in cubes.columns:
        mask |= cubes['cubeTitleEn'].astype(str).str.lower().str.contains(search_term, na=False)

    # Search in French title
    if 'cubeTitleFr' in cubes.columns:
        mask |= cubes['cubeTitleFr'].astype(str).str.lower().str.contains(search_term, na=False)

    # Search in subject names
    if 'subjectEn' in cubes.columns:
        mask |= cubes['subjectEn'].astype(str).str.lower().str.contains(search_term, na=False)

    if 'subjectFr' in cubes.columns:
        mask |= cubes['subjectFr'].astype(str).str.lower().str.contains(search_term, na=False)

    # Search in survey names
    if 'surveyEn' in cubes.columns:
        mask |= cubes['surveyEn'].astype(str).str.lower().str.contains(search_term, na=False)

    if 'surveyFr' in cubes.columns:
        mask |= cubes['surveyFr'].astype(str).str.lower().str.contains(search_term, na=False)

    # Filter and return
    results = cubes[mask].copy()

    # Sort by table number for consistency
    if 'cansim_table_number' in results.columns:
        results = results.sort_values('cansim_table_number').reset_index(drop=True)

    return results


def get_cansim_changed_tables(
    since_date: Optional[str] = None
) -> pd.DataFrame:
    """
    Get list of Statistics Canada tables that have been updated.

    Parameters
    ----------
    since_date : str, optional
        Date in YYYY-MM-DD format. If not provided, returns tables
        changed in the last 30 days.

    Returns
    -------
    pd.DataFrame
        DataFrame with changed tables and their update dates

    Raises
    ------
    CansimAPIError
        If API request fails

    Examples
    --------
    >>> import pycansim as pc
    >>> recent = pc.get_cansim_changed_tables()
    >>> since_jan = pc.get_cansim_changed_tables("2024-01-01")

    Notes
    -----
    - Useful for monitoring data updates
    - Returns table number and last update date
    """
    # Default to 30 days ago if no date provided
    if since_date is None:
        since_date = (datetime.now() - pd.Timedelta(days=30)).strftime('%Y-%m-%d')

    url = f"https://www150.statcan.gc.ca/t1/wds/rest/getChangedCubeList/{since_date}"
    session = get_session()

    try:
        response = session.get(url, timeout=30)
        data = response.json()

        if not data:
            return pd.DataFrame(columns=['productId', 'releaseTime'])

        df = pd.DataFrame(data)

        # Convert releaseTime to datetime
        if 'releaseTime' in df.columns:
            df['releaseTime'] = pd.to_datetime(df['releaseTime'], errors='coerce')

        # Format productId as table number if needed
        if 'productId' in df.columns and 'cansim_table_number' not in df.columns:
            def format_table_number(prod_id):
                prod_id = str(prod_id).zfill(8)
                return f"{prod_id[0:2]}-{prod_id[2:4]}-{prod_id[4:8]}-01"

            df['cansim_table_number'] = df['productId'].apply(format_table_number)

        return df

    except Exception as e:
        raise CansimAPIError(f"Failed to retrieve changed tables: {e}")

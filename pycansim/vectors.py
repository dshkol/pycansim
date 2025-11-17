"""
Vector data retrieval functions for pycansim.

This module implements functions for retrieving time series data
for specific CANSIM vectors.
"""

import pandas as pd
import numpy as np
from typing import Union, List, Optional
from datetime import datetime, date
import warnings

from .resilience import get_session, VectorNotFoundError
from .core import _normalize_values


def normalize_vector_id(vector: Union[str, int]) -> str:
    """
    Normalize vector ID to numeric string format.

    Parameters
    ----------
    vector : str or int
        Vector ID with or without 'v' prefix

    Returns
    -------
    str
        Numeric vector ID (without 'v' prefix)

    Examples
    --------
    >>> normalize_vector_id('v41690973')
    '41690973'
    >>> normalize_vector_id(41690973)
    '41690973'
    """
    vector_str = str(vector).strip().lower()
    # Remove 'v' prefix if present
    if vector_str.startswith('v'):
        vector_str = vector_str[1:]
    return vector_str


def get_cansim_vector(
    vectors: Union[str, int, List[Union[str, int]]],
    start_time: Union[str, date] = '1800-01-01',
    end_time: Optional[Union[str, date]] = None,
    use_ref_date: bool = True,
    language: str = 'en',
    refresh: bool = False,
    timeout: int = 200
) -> pd.DataFrame:
    """
    Retrieve time series data for specific CANSIM vectors.

    Parameters
    ----------
    vectors : str, int, or list
        Vector ID(s), with or without 'v' prefix (e.g., 'v41690973' or 41690973)
    start_time : str or date, default '1800-01-01'
        Start date in YYYY-MM-DD format
    end_time : str or date, optional
        End date (defaults to current date)
    use_ref_date : bool, default True
        Filter by reference date (True) or release time (False)
    language : str, default 'en'
        'en' for English, 'fra' for French
    refresh : bool, default False
        Force reload from API (cache not yet implemented)
    timeout : int, default 200
        Request timeout in seconds

    Returns
    -------
    pd.DataFrame
        Vector time series data with columns:
        - REF_DATE: Reference period
        - Date: Parsed date
        - VECTOR: Vector ID
        - VALUE: Raw value
        - val_norm: Normalized value
        - SCALAR_ID: Scalar factor ID
        - DECIMALS: Number of decimals
        - SYMBOL: Data quality symbol
        - frequencyCode: Frequency of data

    Raises
    ------
    VectorNotFoundError
        If vector(s) not found
    ValueError
        If parameters are invalid

    Examples
    --------
    >>> import pycansim as pc
    >>> data = pc.get_cansim_vector('v41690973')
    >>> data.head()

    Notes
    -----
    - Maximum 300 vectors per request (automatically batched)
    - Date range filtering by reference period or release time
    """
    # Normalize end_time to current date if not provided
    if end_time is None:
        end_time = datetime.now().date()

    # Convert end_time to string if date object
    if isinstance(end_time, date):
        end_time = end_time.strftime('%Y-%m-%d')

    # Convert start_time to string if date object
    if isinstance(start_time, date):
        start_time = start_time.strftime('%Y-%m-%d')

    # Normalize vector IDs
    if isinstance(vectors, (str, int)):
        vector_list = [normalize_vector_id(vectors)]
    else:
        vector_list = [normalize_vector_id(v) for v in vectors]

    # Check batch size limit
    if len(vector_list) > 300:
        warnings.warn(
            f"Requesting {len(vector_list)} vectors. "
            "Batching into groups of 300 for API limits.",
            UserWarning
        )

    # Batch requests if needed (max 300 vectors per request)
    all_results = []
    for i in range(0, len(vector_list), 300):
        batch = vector_list[i:i+300]
        batch_result = _fetch_vector_batch(
            batch, start_time, end_time, use_ref_date, language, timeout
        )
        if batch_result is not None and not batch_result.empty:
            all_results.append(batch_result)

    # Combine results
    if not all_results:
        warnings.warn("No data returned for the specified vectors and date range.")
        return pd.DataFrame()

    df = pd.concat(all_results, ignore_index=True)

    # Apply normalization
    df = _normalize_values(df, language)

    return df


def _fetch_vector_batch(
    vector_ids: List[str],
    start_time: str,
    end_time: str,
    use_ref_date: bool,
    language: str,
    timeout: int
) -> Optional[pd.DataFrame]:
    """
    Fetch a batch of vectors from the Statistics Canada API.

    Parameters
    ----------
    vector_ids : list of str
        List of numeric vector IDs
    start_time : str
        Start date (YYYY-MM-DD)
    end_time : str
        End date (YYYY-MM-DD)
    use_ref_date : bool
        Filter by reference date (True) or release time (False)
    language : str
        'en' or 'fra'
    timeout : int
        Request timeout

    Returns
    -------
    pd.DataFrame or None
        Vector data or None if request fails
    """
    # Construct API URL based on use_ref_date
    if use_ref_date:
        # Use reference period endpoint
        url = "https://www150.statcan.gc.ca/t1/wds/rest/getDataFromVectorByReferencePeriodRange"
        params = {
            'vectorIds': ','.join(vector_ids),
            'startRefPeriod': start_time,
            'endReferencePeriod': end_time
        }
    else:
        # Use release time endpoint (POST request)
        url = "https://www150.statcan.gc.ca/t1/wds/rest/getBulkVectorDataByRange"
        params = None  # Will use JSON body for POST

    # Get session
    session = get_session()

    try:
        if use_ref_date:
            # GET request
            response = session.get(url, params=params, timeout=timeout)
        else:
            # POST request
            json_body = {
                'vectorIds': vector_ids,
                'startDataPointReleaseDate': f"{start_time}T00:00",
                'endDataPointReleaseDate': f"{end_time}T23:59"
            }
            response = session.post(url, json=json_body, timeout=timeout)

        # Parse JSON response
        data = response.json()

        # Check if response contains data
        if not data or len(data) == 0:
            return None

        # Convert to DataFrame
        # The API returns a list of objects with vector data
        records = []
        for item in data:
            # Extract vector info
            vector_id = item.get('vectorId', '')

            # Extract data points
            for point in item.get('vectorDataPoints', []):
                record = {
                    'REF_DATE': point.get('refPer', ''),
                    'VECTOR': f"v{vector_id}",
                    'VALUE': point.get('value'),
                    'DECIMALS': point.get('decimals'),
                    'SCALAR_ID': point.get('scalarFactorCode'),
                    'SYMBOL': point.get('symbolCode', ''),
                    'frequencyCode': item.get('frequencyCode', '')
                }
                records.append(record)

        if not records:
            return None

        df = pd.DataFrame(records)

        # Convert VALUE to numeric
        df['VALUE'] = pd.to_numeric(df['VALUE'], errors='coerce')
        df['DECIMALS'] = pd.to_numeric(df['DECIMALS'], errors='coerce')
        df['SCALAR_ID'] = pd.to_numeric(df['SCALAR_ID'], errors='coerce')

        return df

    except Exception as e:
        warnings.warn(f"Failed to fetch vectors {vector_ids[:5]}...: {e}")
        return None

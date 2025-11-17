"""Data comparison utilities for cross-validation testing.

Provides detailed comparison functions for validating equivalence
between R cansim and Python pycansim outputs.
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional


def assert_frame_equal(df_python: pd.DataFrame, df_r: pd.DataFrame,
                       tolerance: float = 1e-10,
                       check_dtype: bool = False,
                       check_column_order: bool = False) -> None:
    """
    Assert that two DataFrames are equal within tolerance.

    Parameters
    ----------
    df_python : pd.DataFrame
        Python pycansim DataFrame
    df_r : pd.DataFrame
        R cansim DataFrame
    tolerance : float
        Numerical tolerance for comparison
    check_dtype : bool
        Whether to check dtype equality
    check_column_order : bool
        Whether column order must match

    Raises
    ------
    AssertionError
        If DataFrames are not equivalent
    """
    # Check shapes
    assert df_python.shape == df_r.shape, \
        f"Shape mismatch: Python {df_python.shape} vs R {df_r.shape}"

    # Check columns
    py_cols = set(df_python.columns)
    r_cols = set(df_r.columns)

    if check_column_order:
        assert list(df_python.columns) == list(df_r.columns), \
            f"Column order mismatch"
    else:
        assert py_cols == r_cols, \
            f"Columns mismatch. Missing in Python: {r_cols - py_cols}, Missing in R: {py_cols - r_cols}"

    # Sort both by same columns for comparison
    common_cols = sorted(py_cols & r_cols)
    if len(common_cols) > 0 and len(df_python) > 0:
        # Try to sort by REF_DATE if available for consistent comparison
        if 'REF_DATE' in common_cols:
            df_python = df_python.sort_values('REF_DATE').reset_index(drop=True)
            df_r = df_r.sort_values('REF_DATE').reset_index(drop=True)

    # Compare each column
    for col in common_cols:
        py_vals = df_python[col]
        r_vals = df_r[col]

        # Numeric comparison
        if pd.api.types.is_numeric_dtype(py_vals) and pd.api.types.is_numeric_dtype(r_vals):
            # Check NaN alignment
            assert (py_vals.isna() == r_vals.isna()).all(), \
                f"NaN mismatch in column '{col}': Python {py_vals.isna().sum()} vs R {r_vals.isna().sum()}"

            # Compare non-NaN values
            mask = ~(py_vals.isna() | r_vals.isna())
            if mask.any():
                max_diff = np.abs(py_vals[mask] - r_vals[mask]).max()
                assert max_diff <= tolerance, \
                    f"Numeric difference in column '{col}': max diff {max_diff} > tolerance {tolerance}"

        # String comparison
        else:
            py_str = py_vals.astype(str).fillna('')
            r_str = r_vals.astype(str).fillna('')

            mismatches = (py_str != r_str).sum()
            if mismatches > 0:
                # Show first mismatch for debugging
                first_mismatch_idx = (py_str != r_str).to_numpy().nonzero()[0][0]
                raise AssertionError(
                    f"String mismatch in column '{col}': {mismatches} mismatches. "
                    f"First at index {first_mismatch_idx}: "
                    f"Python='{py_str.iloc[first_mismatch_idx]}' vs R='{r_str.iloc[first_mismatch_idx]}'"
                )


def compare_table_data(df_python: pd.DataFrame, df_r: pd.DataFrame) -> Dict[str, Any]:
    """
    Detailed comparison of table data with diagnostics.

    Returns detailed comparison report without raising exceptions.
    """
    report = {
        "equivalent": True,
        "python_shape": df_python.shape,
        "r_shape": df_r.shape,
        "issues": []
    }

    # Shape check
    if df_python.shape != df_r.shape:
        report["equivalent"] = False
        report["issues"].append({
            "type": "shape_mismatch",
            "python": df_python.shape,
            "r": df_r.shape
        })
        return report

    # Column check
    py_cols = set(df_python.columns)
    r_cols = set(df_r.columns)

    if py_cols != r_cols:
        report["equivalent"] = False
        report["issues"].append({
            "type": "column_mismatch",
            "missing_in_python": list(r_cols - py_cols),
            "missing_in_r": list(py_cols - r_cols)
        })
        return report

    # Value comparisons
    for col in df_python.columns:
        py_vals = df_python[col]
        r_vals = df_r[col]

        if pd.api.types.is_numeric_dtype(py_vals):
            # NaN check
            if (py_vals.isna() != r_vals.isna()).any():
                report["equivalent"] = False
                report["issues"].append({
                    "type": "nan_mismatch",
                    "column": col,
                    "python_nan_count": int(py_vals.isna().sum()),
                    "r_nan_count": int(r_vals.isna().sum())
                })

            # Numeric difference
            mask = ~(py_vals.isna() | r_vals.isna())
            if mask.any():
                max_diff = np.abs(py_vals[mask] - r_vals[mask]).max()
                if max_diff > 1e-10:
                    report["equivalent"] = False
                    report["issues"].append({
                        "type": "numeric_difference",
                        "column": col,
                        "max_difference": float(max_diff)
                    })
        else:
            # String comparison
            mismatches = (py_vals.astype(str) != r_vals.astype(str)).sum()
            if mismatches > 0:
                report["equivalent"] = False
                report["issues"].append({
                    "type": "string_mismatch",
                    "column": col,
                    "mismatch_count": int(mismatches),
                    "percentage": float(mismatches / len(py_vals) * 100)
                })

    return report


def format_comparison_report(report: Dict[str, Any]) -> str:
    """Format comparison report as readable string."""
    if report["equivalent"]:
        return "✓ DataFrames are equivalent"

    lines = ["✗ DataFrames are NOT equivalent", ""]
    lines.append(f"Python shape: {report['python_shape']}")
    lines.append(f"R shape: {report['r_shape']}")
    lines.append("")

    if report["issues"]:
        lines.append("Issues found:")
        for i, issue in enumerate(report["issues"], 1):
            lines.append(f"\n{i}. {issue['type']}:")
            for key, value in issue.items():
                if key != 'type':
                    lines.append(f"   {key}: {value}")

    return "\n".join(lines)

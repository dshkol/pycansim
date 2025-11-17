"""Utilities for running R code from Python and comparing results.

Adapted from pycancensus cross-validation framework.
"""

import subprocess
import json
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Any, List, Optional, Union
import tempfile
import os


class RPythonBridge:
    """Bridge for running R cansim code and comparing results with Python pycansim."""

    def __init__(self):
        self.temp_dir = tempfile.mkdtemp()

    def run_r_code(self, r_code: str, return_type: str = "csv") -> Any:
        """
        Run R code and return results.

        Parameters
        ----------
        r_code : str
            R code to execute
        return_type : str
            Type of return value: 'json', 'csv', 'raw'

        Returns
        -------
        Any
            Results from R execution
        """
        # Create temporary R script
        r_script_path = Path(self.temp_dir) / "temp_script.R"
        output_path = Path(self.temp_dir) / f"output.{return_type}"

        # Wrap R code to save output
        wrapped_code = self._wrap_r_code(r_code, output_path, return_type)

        with open(r_script_path, 'w') as f:
            f.write(wrapped_code)

        # Run R script
        try:
            result = subprocess.run(
                ['Rscript', str(r_script_path)],
                capture_output=True,
                text=True,
                check=True,
                timeout=300  # 5 minute timeout
            )

            # Parse output based on type
            if return_type == "json" and output_path.exists():
                with open(output_path, 'r') as f:
                    return json.load(f)
            elif return_type == "csv" and output_path.exists():
                return pd.read_csv(output_path)
            else:
                return result.stdout

        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"R execution failed: {e.stderr}")
        except subprocess.TimeoutExpired as e:
            raise RuntimeError(f"R execution timed out after 5 minutes")
        finally:
            # Cleanup
            if r_script_path.exists():
                r_script_path.unlink()
            if output_path.exists():
                output_path.unlink()

    def _wrap_r_code(self, r_code: str, output_path: Path, return_type: str) -> str:
        """Wrap R code to save output in specified format."""
        if return_type == "json":
            wrapper = f"""
library(jsonlite)
result <- {{
{r_code}
}}
write_json(result, "{output_path}", auto_unbox = TRUE, pretty = TRUE)
"""
        elif return_type == "csv":
            wrapper = f"""
result <- {{
{r_code}
}}
write.csv(result, "{output_path}", row.names = FALSE)
"""
        else:
            wrapper = r_code

        return wrapper

    def compare_dataframes(self, df_python: pd.DataFrame, df_r: pd.DataFrame,
                          tolerance: float = 1e-10) -> Dict[str, Any]:
        """
        Compare dataframes from Python and R.

        Parameters
        ----------
        df_python : pd.DataFrame
            DataFrame from Python
        df_r : pd.DataFrame
            DataFrame from R
        tolerance : float
            Numerical tolerance for comparison (default 1e-10 for cansim precision)

        Returns
        -------
        Dict[str, Any]
            Comparison results
        """
        results = {
            "shapes_match": df_python.shape == df_r.shape,
            "python_shape": df_python.shape,
            "r_shape": df_r.shape,
            "columns_match": set(df_python.columns) == set(df_r.columns),
            "python_columns": sorted(df_python.columns),
            "r_columns": sorted(df_r.columns),
            "differences": []
        }

        if not results["shapes_match"]:
            results["match"] = False
            return results

        if not results["columns_match"]:
            missing_in_python = set(df_r.columns) - set(df_python.columns)
            missing_in_r = set(df_python.columns) - set(df_r.columns)
            results["differences"].append({
                "type": "column_mismatch",
                "missing_in_python": list(missing_in_python),
                "missing_in_r": list(missing_in_r)
            })
            results["match"] = False
            return results

        # Compare values column by column
        for col in df_python.columns:
            if col not in df_r.columns:
                continue

            py_vals = df_python[col]
            r_vals = df_r[col]

            # Handle numeric columns
            if pd.api.types.is_numeric_dtype(py_vals) and pd.api.types.is_numeric_dtype(r_vals):
                # Check for NaN alignment
                nan_match = (py_vals.isna() == r_vals.isna()).all()
                if not nan_match:
                    results["differences"].append({
                        "column": col,
                        "type": "nan_mismatch",
                        "python_nan_count": int(py_vals.isna().sum()),
                        "r_nan_count": int(r_vals.isna().sum())
                    })

                # Compare non-NaN values
                mask = ~(py_vals.isna() | r_vals.isna())
                if mask.any():
                    max_diff = np.abs(py_vals[mask] - r_vals[mask]).max()
                    if max_diff > tolerance:
                        results["differences"].append({
                            "column": col,
                            "type": "numeric_difference",
                            "max_difference": float(max_diff),
                            "tolerance": tolerance
                        })

            # Handle string columns
            elif pd.api.types.is_string_dtype(py_vals) or pd.api.types.is_string_dtype(r_vals):
                # Convert to string for comparison
                py_str = py_vals.astype(str)
                r_str = r_vals.astype(str)

                mismatches = (py_str != r_str).sum()
                if mismatches > 0:
                    # Show first few mismatches for debugging
                    mismatch_indices = (py_str != r_str).to_numpy().nonzero()[0][:5]
                    examples = [
                        {
                            "index": int(idx),
                            "python": str(py_str.iloc[idx]),
                            "r": str(r_str.iloc[idx])
                        }
                        for idx in mismatch_indices
                    ]
                    results["differences"].append({
                        "column": col,
                        "type": "string_mismatch",
                        "mismatch_count": int(mismatches),
                        "total_rows": len(py_vals),
                        "examples": examples
                    })

        results["match"] = len(results["differences"]) == 0
        return results

    def run_cansim_function(self, function_name: str, table_number: str = None, **kwargs) -> pd.DataFrame:
        """
        Run a cansim function with given parameters.

        Parameters
        ----------
        function_name : str
            Name of cansim function to run (e.g., 'get_cansim', 'get_cansim_vector')
        table_number : str, optional
            Table number if applicable
        **kwargs : dict
            Additional arguments to pass to the function

        Returns
        -------
        pd.DataFrame
            Function results
        """
        # Build R code
        if function_name == "get_cansim":
            r_code = f"""
library(cansim)

# Get table
result <- get_cansim("{table_number}"
"""
            # Add optional parameters
            if 'language' in kwargs:
                r_code += f', language="{kwargs["language"]}"'
            if 'refresh' in kwargs:
                r_code += f', refresh={str(kwargs["refresh"]).upper()}'

            r_code += ")\n"

        elif function_name == "get_cansim_vector":
            vectors = kwargs.get('vectors', [])
            if isinstance(vectors, str):
                vectors = [vectors]
            vectors_str = ', '.join([f'"{v}"' for v in vectors])

            r_code = f"""
library(cansim)

# Get vectors
result <- get_cansim_vector(c({vectors_str})
"""
            if 'start_time' in kwargs:
                r_code += f', start_time="{kwargs["start_time"]}"'
            if 'end_time' in kwargs:
                r_code += f', end_time="{kwargs["end_time"]}"'

            r_code += ")\n"

        else:
            raise ValueError(f"Unsupported function: {function_name}")

        # Run R code and return CSV
        return self.run_r_code(r_code, return_type="csv")

    def cleanup(self):
        """Clean up temporary directory."""
        import shutil
        if Path(self.temp_dir).exists():
            shutil.rmtree(self.temp_dir)

    def __del__(self):
        """Cleanup on deletion."""
        self.cleanup()

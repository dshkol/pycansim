"""
Cross-validation tests for table discovery functions.

Compares pycansim table listing with R cansim equivalents.
"""

import pytest
import pandas as pd
import numpy as np

# Import the cross-validation utilities
from .utils.r_python_bridge import RBridge


class TestListCansimCubes:
    """Test list_cansim_cubes against R cansim."""

    @pytest.fixture(scope="class")
    def r_bridge(self):
        """Create R bridge for running R cansim code."""
        return RBridge()

    def test_list_cubes_basic(self, r_bridge):
        """Test basic table listing matches R."""
        import pycansim

        # Get R result
        r_result = r_bridge.run_cansim_function(
            "list_cansim_cubes",
            lite=True
        )

        # Get Python result
        py_result = pycansim.list_cansim_cubes(lite=True)

        # Compare row counts (should be identical)
        assert len(py_result) == len(r_result), \
            f"Row count mismatch: Python={len(py_result)}, R={len(r_result)}"

        # Check column presence (some columns may differ slightly in naming)
        expected_columns = [
            'cansim_table_number',
            'cubeTitleEn',
            'cubeTitleFr',
            'productId',
            'archived',
            'surveyEn',
            'subjectEn'
        ]

        for col in expected_columns:
            assert col in py_result.columns, f"Missing column: {col}"

        # Verify table numbers match
        py_tables = set(py_result['cansim_table_number'])
        r_tables = set(r_result['cansim_table_number'])

        missing_in_py = r_tables - py_tables
        extra_in_py = py_tables - r_tables

        assert len(missing_in_py) == 0, f"Python missing {len(missing_in_py)} tables"
        assert len(extra_in_py) == 0, f"Python has {len(extra_in_py)} extra tables"

    def test_search_cubes(self, r_bridge):
        """Test search_cansim_cubes against R."""
        import pycansim

        search_term = "GDP"

        # Get R result
        r_result = r_bridge.run_cansim_function(
            "search_cansim_cubes",
            search_term=search_term
        )

        # Get Python result
        py_result = pycansim.search_cansim_cubes(search_term)

        # Results should be similar (may not be exactly identical due to search differences)
        # Check that both found tables
        assert len(r_result) > 0, "R found no tables"
        assert len(py_result) > 0, "Python found no tables"

        # Check overlap in results
        py_tables = set(py_result['cansim_table_number'])
        r_tables = set(r_result['cansim_table_number'])

        overlap = py_tables & r_tables
        overlap_ratio = len(overlap) / max(len(py_tables), len(r_tables))

        # At least 80% overlap expected
        assert overlap_ratio >= 0.8, \
            f"Low overlap in search results: {overlap_ratio:.1%}"

    def test_list_cubes_metadata(self, r_bridge):
        """Test that metadata columns are populated correctly."""
        import pycansim

        # Get Python result
        py_result = pycansim.list_cansim_cubes(lite=True)

        # Check that subject/survey names are populated for most tables
        non_empty_subjects = py_result['subjectEn'].notna().sum()
        non_empty_surveys = py_result['surveyEn'].notna().sum()

        # At least 90% should have subject/survey names
        assert non_empty_subjects / len(py_result) >= 0.9, \
            f"Only {non_empty_subjects}/{len(py_result)} have subject names"

        assert non_empty_surveys / len(py_result) >= 0.9, \
            f"Only {non_empty_surveys}/{len(py_result)} have survey names"

    def test_table_number_format(self):
        """Test that table numbers are in correct format."""
        import pycansim

        cubes = pycansim.list_cansim_cubes(lite=True)

        # Check table number format (XX-XX-XXXX-XX)
        import re
        pattern = r'^\d{2}-\d{2}-\d{4}-\d{2}$'

        for table_num in cubes['cansim_table_number'].head(100):
            assert re.match(pattern, table_num), \
                f"Invalid table number format: {table_num}"

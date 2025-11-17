"""
Cross-validation tests for get_cansim() function.

These tests compare pycansim output directly against R cansim output
to ensure equivalence.

IMPORTANT: These tests will FAIL initially - that's expected!
They drive the implementation of get_cansim().
"""

import pytest
import pandas as pd
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from tests.cross_validation.utils.r_python_bridge import RPythonBridge
from tests.cross_validation.utils.data_comparison import assert_frame_equal, compare_table_data, format_comparison_report

# Skip if rpy2 not installed
pytest.importorskip("rpy2")


@pytest.fixture(scope="module")
def r_bridge():
    """Create R-Python bridge for testing."""
    bridge = RPythonBridge()
    yield bridge
    bridge.cleanup()


class TestGetCansimBasic:
    """Basic get_cansim() equivalence tests."""

    def test_small_table_basic(self, r_bridge):
        """
        Test basic table retrieval with a small table.

        This is the FIRST test to pass - drives initial implementation.
        """
        table_number = "18-10-0005-01"  # Small table for testing

        # Get R result
        print(f"\n🔵 Running R cansim::get_cansim('{table_number}')...")
        r_result = r_bridge.run_cansim_function("get_cansim", table_number=table_number)
        print(f"   R returned: {r_result.shape[0]} rows × {r_result.shape[1]} columns")

        # Get Python result (will fail initially - not implemented yet!)
        print(f"\n🔵 Running Python pycansim.get_cansim('{table_number}')...")
        try:
            import pycansim
            py_result = pycansim.get_cansim(table_number)
            print(f"   Python returned: {py_result.shape[0]} rows × {py_result.shape[1]} columns")
        except (ImportError, AttributeError, NotImplementedError) as e:
            pytest.skip(f"get_cansim() not implemented yet: {e}")

        # Compare results
        print(f"\n🔵 Comparing results...")
        report = compare_table_data(py_result, r_result)

        if not report["equivalent"]:
            print(f"\n❌ EQUIVALENCE TEST FAILED")
            print(format_comparison_report(report))
            pytest.fail(format_comparison_report(report))

        print(f"\n✅ EQUIVALENCE TEST PASSED")

        # Strict assertion for CI
        assert_frame_equal(py_result, r_result, tolerance=1e-10)

    def test_table_with_english_language(self, r_bridge):
        """Test with explicit English language parameter."""
        table_number = "18-10-0005-01"

        # R result
        r_result = r_bridge.run_cansim_function("get_cansim",
                                                 table_number=table_number,
                                                 language="english")

        # Python result
        try:
            import pycansim
            py_result = pycansim.get_cansim(table_number, language='en')
        except (ImportError, AttributeError, NotImplementedError) as e:
            pytest.skip(f"get_cansim() not implemented yet: {e}")

        # Compare
        assert_frame_equal(py_result, r_result, tolerance=1e-10)

    @pytest.mark.skip(reason="French support - implement after English works")
    def test_table_with_french_language(self, r_bridge):
        """Test with French language parameter."""
        table_number = "18-10-0005-01"

        # R result
        r_result = r_bridge.run_cansim_function("get_cansim",
                                                 table_number=table_number,
                                                 language="french")

        # Python result
        import pycansim
        py_result = pycansim.get_cansim(table_number, language='fra')

        # Compare
        assert_frame_equal(py_result, r_result, tolerance=1e-10)


class TestGetCansimNormalization:
    """Test data normalization equivalence."""

    @pytest.mark.skip(reason="Normalization - implement after basic retrieval")
    def test_scalar_factor_normalization(self, r_bridge):
        """Test that scalar factors are applied correctly."""
        table_number = "17-10-0005-01"  # Has various scalar factors

        # R and Python results
        r_result = r_bridge.run_cansim_function("get_cansim", table_number=table_number)

        import pycansim
        py_result = pycansim.get_cansim(table_number)

        # Check val_norm column exists and values match
        assert 'val_norm' in py_result.columns
        assert 'val_norm' in r_result.columns

        # Compare normalized values
        assert_frame_equal(py_result, r_result, tolerance=1e-10)

    @pytest.mark.skip(reason="Date parsing - implement after basic retrieval")
    def test_date_parsing(self, r_bridge):
        """Test that dates are parsed correctly."""
        table_number = "18-10-0005-01"

        r_result = r_bridge.run_cansim_function("get_cansim", table_number=table_number)

        import pycansim
        py_result = pycansim.get_cansim(table_number)

        # Check Date column exists
        assert 'Date' in py_result.columns
        assert 'Date' in r_result.columns

        # Compare dates
        assert_frame_equal(py_result, r_result, tolerance=1e-10)


if __name__ == "__main__":
    # Allow running this test file directly for debugging
    pytest.main([__file__, "-v", "-s"])

# Installation

## Requirements

- Python 3.8 or higher
- pip

## Basic Installation

```bash
pip install pycansim
```

## Development Installation

If you want to contribute to pycansim or run the cross-validation tests:

```bash
# Clone the repository
git clone https://github.com/mountainMath/pycansim.git
cd pycansim

# Install in development mode with all dependencies
pip install -e ".[all]"
```

## Optional Dependencies

### Cross-Validation (for development)

To run cross-validation tests against the R cansim package:

```bash
pip install pycansim[cross-validation]
```

This requires R to be installed with the cansim package.

### Documentation (for development)

To build the documentation:

```bash
pip install pycansim[docs]
```

## Verifying Installation

```python
import pycansim as pc
print(pc.__version__)
```

## No API Key Required

Unlike some census data packages, pycansim does not require an API key because Statistics Canada data is publicly accessible.

## Troubleshooting

### ImportError: No module named 'pycansim'

Make sure you have installed the package:
```bash
pip install pycansim
```

### Issues with dependencies

Try upgrading pip:
```bash
pip install --upgrade pip
pip install pycansim
```

For development issues, see the [GitHub Issues](https://github.com/mountainMath/pycansim/issues).

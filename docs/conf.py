"""Sphinx configuration for pycansim documentation.

Minimal configuration following pycancensus lessons:
- Start with minimal extensions
- Test builds BEFORE adding more extensions
- Add complexity only after verifying base works
"""

import os
import sys
from pathlib import Path

# Add package to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# -- Project information -----------------------------------------------------

project = 'pycansim'
copyright = '2025, Dmitry Shkolnik'
author = 'Dmitry Shkolnik'

# The version info
# Read from package
try:
    from pycansim import __version__
    version = __version__
    release = __version__
except ImportError:
    version = '0.1.0'
    release = '0.1.0'

# -- General configuration ---------------------------------------------------

# Minimal extensions to start
# Add more ONLY after verifying these work
extensions = [
    'sphinx.ext.autodoc',      # Auto-generate API docs
    'sphinx.ext.napoleon',     # NumPy/Google style docstrings
    'sphinx.ext.viewcode',     # Add links to source code
    'myst_parser',             # Markdown support
]

# Add myst_nb ONLY after verifying base works
# 'myst_nb',  # Executable notebooks - ADD LATER

# Templates path
templates_path = ['_templates']

# List of patterns to exclude
exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store']

# -- Options for HTML output -------------------------------------------------

html_theme = 'sphinx_rtd_theme'
html_static_path = ['_static']

# Theme options
html_theme_options = {
    'navigation_depth': 4,
    'collapse_navigation': False,
    'sticky_navigation': True,
    'includehidden': True,
}

# -- Extension configuration -------------------------------------------------

# Napoleon settings (for Google/NumPy style docstrings)
napoleon_google_docstring = True
napoleon_numpy_docstring = True
napoleon_include_init_with_doc = True
napoleon_include_private_with_doc = False
napoleon_include_special_with_doc = True
napoleon_use_admonition_for_examples = False
napoleon_use_admonition_for_notes = False
napoleon_use_admonition_for_references = False
napoleon_use_ivar = False
napoleon_use_param = True
napoleon_use_rtype = True
napoleon_type_aliases = None

# Autodoc settings
autodoc_member_order = 'bysource'
autodoc_typehints = 'description'

# MyST parser settings
myst_enable_extensions = [
    "colon_fence",      # ::: fences
    "deflist",          # Definition lists
]

# Source suffix
source_suffix = {
    '.rst': 'restructuredtext',
    '.md': 'markdown',
}

# Master document
master_doc = 'index'

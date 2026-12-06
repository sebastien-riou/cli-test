import os
import sys

sys.path.insert(0, os.path.abspath(".."))

try:
    from importlib.metadata import version as _pkg_version

    release = _pkg_version("doc-cli-test")
except Exception:
    from cli_test import __version__ as release

project = "cli-test"
author = "cli-test contributors"
version = release

extensions = ["cli_test.sphinxext"]

exclude_patterns = ["_build"]
html_theme = "sphinx_rtd_theme"

import os
import sys

sys.path.insert(0, os.path.abspath(".."))

project = "cli-test"
author = "cli-test contributors"

extensions = ["cli_test.sphinxext"]

exclude_patterns = ["_build"]
html_theme = "alabaster"

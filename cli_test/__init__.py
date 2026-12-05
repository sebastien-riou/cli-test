from .config import Config, default_config, merge_config
from .parser import parse_file
from .runner import run_example

try:
    from ._version import __version__
except ImportError:  # plain source checkout, no build has generated _version.py yet
    __version__ = "0.0.0"

__all__ = ["Config", "default_config", "merge_config", "parse_file", "run_example"]

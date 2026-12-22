"""Portable animated desktop companion."""
from functools import lru_cache
from pathlib import Path

__version__ = "3.1.0"


@lru_cache(maxsize=1)
def trial_build():
    return (Path(__file__).parent / "assets" / "trial.flag").is_file()

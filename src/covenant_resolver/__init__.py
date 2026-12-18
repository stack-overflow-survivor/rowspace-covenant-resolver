"""Covenant conflict resolution with cited evidence and measured abstention."""

from .agent import CovenantAgent
from .dataset import build_dataset
from .resolve import resolve_field

__all__ = ["CovenantAgent", "build_dataset", "resolve_field"]
__version__ = "0.1.0"

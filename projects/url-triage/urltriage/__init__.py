"""Offline URL inspection. Importing this package performs no I/O."""

__version__ = "0.1.0"

from .core import Finding, Report, analyze_url

__all__ = ["Finding", "Report", "analyze_url", "__version__"]


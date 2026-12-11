"""Cryptographic discovery without importing or executing scanned code."""

__version__ = "0.3.0"

from .scanner import scan_directory, scan_source

__all__ = ["scan_directory", "scan_source", "__version__"]


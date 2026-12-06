"""Dataset validation and evaluation tools for Nepali OCR."""

from .manifest import load_manifest, validate_manifest
from .metrics import character_error_rate, corpus_cer

__version__ = "0.1.0"

__all__ = [
    "load_manifest",
    "validate_manifest",
    "character_error_rate",
    "corpus_cer",
]

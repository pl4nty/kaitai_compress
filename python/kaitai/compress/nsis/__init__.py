"""Processes for the variants of compression formats that NSIS installers use.

Classes are imported lazily on first access, like in kaitai.compress.
"""

from .._lazy import lazy_classes

__all__, __getattr__, __dir__ = lazy_classes(globals(), {
    "Bzip2": "bzip2",
    "Deflate": "deflate",
    "Lzma": "lzma",
})

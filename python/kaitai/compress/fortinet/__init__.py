"""Processes for the framing that Fortinet firmware images use.

Classes are imported lazily on first access, like in kaitai.compress.
"""

from .._lazy import lazy_classes

__all__, __getattr__, __dir__ = lazy_classes(globals(), {
    "Crc32Trailer": "crc32_trailer",
})

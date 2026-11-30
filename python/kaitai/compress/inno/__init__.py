"""Processes for the framing that Inno Setup installers use.

Classes are imported lazily on first access, like in kaitai.compress.
"""

from .._lazy import lazy_classes

__all__, __getattr__, __dir__ = lazy_classes(globals(), {
    "Crc32Chunks": "crc32_chunks",
})

"""Processes for the obfuscation that InstallShield setup launchers use.

Classes are imported lazily on first access, like in kaitai.compress.
"""

from .._lazy import lazy_classes

__all__, __getattr__, __dir__ = lazy_classes(globals(), {
    "Deobfuscate": "deobfuscate",
})

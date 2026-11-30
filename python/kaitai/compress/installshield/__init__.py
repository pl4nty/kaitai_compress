"""Processes for the obfuscation that InstallShield setup launchers use.

Classes are imported lazily on first access, like in kaitai.compress.
"""

import importlib

_MODULES = {
    "Deobfuscate": "deobfuscate",
}

__all__ = sorted(_MODULES)


def __getattr__(name):
    try:
        module = _MODULES[name]
    except KeyError:
        raise AttributeError("module %r has no attribute %r" % (__name__, name)) from None
    cls = getattr(importlib.import_module("." + module, __name__), name)
    globals()[name] = cls
    return cls


def __dir__():
    return sorted(set(globals()) | set(__all__))

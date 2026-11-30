import importlib


def lazy_classes(namespace, modules, subpackages=()):
    """Makes a package load its process classes on first access.

    `namespace` is the package's globals(), `modules` maps each class name to
    the submodule that defines it, and `subpackages` are submodules reachable
    as attributes without an import of their own. Returns the package's
    (__all__, __getattr__, __dir__).
    """
    package = namespace["__name__"]
    names = sorted(modules) + list(subpackages)

    def __getattr__(name):
        if name in subpackages:
            return importlib.import_module("." + name, package)
        try:
            module = modules[name]
        except KeyError:
            raise AttributeError("module %r has no attribute %r" % (package, name)) from None
        cls = getattr(importlib.import_module("." + module, package), name)
        namespace[name] = cls
        return cls

    def __dir__():
        return sorted(set(namespace) | set(names))

    return names, __getattr__, __dir__

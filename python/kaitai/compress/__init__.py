"""Compression, checksum and encryption processes for Kaitai Struct.

Classes are imported lazily on first access, so that using one process does
not require installing the libraries every other process depends on.

Format-specific processes (variants and obfuscations used by one format
family) live in subpackages: kaitai.compress.fortinet, kaitai.compress.nsis,
kaitai.compress.inno and kaitai.compress.installshield.
"""

from ._lazy import lazy_classes

__all__, __getattr__, __dir__ = lazy_classes(globals(), {
    "BlockCipher": "block_cipher",
    "Brotli": "brotli",
    "Bz2": "bz2",
    "Deflate": "deflate",
    "Gzip": "gzip",
    "Implode": "implode",
    "Lz4": "lz4",
    "Lz4Block": "lz4_block",
    "LzmaLzma": "lzma_lzma",
    "LzmaProps": "lzma_props",
    "LzmaRaw": "lzma_raw",
    "LzmaXz": "lzma_xz",
    "Snappy": "snappy",
    "SnappyFramed": "snappy_framed",
    "Zlib": "zlib",
    "Zstd": "zstd",
}, subpackages=("fortinet", "inno", "installshield", "nsis"))

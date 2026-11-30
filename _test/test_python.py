#!/usr/bin/env python3
"""Tests for the Python kaitai.compress processes.

For every process and every input in uncompressed/*.dat:
- parse the compressed test file with the compiled class, compare body;
- (where encode exists) write body back with the --read-write code, re-parse.

Run from _test/: see run-python.
"""

import importlib
import lzma
import itertools
import os
import unittest
from glob import glob

from kaitaistruct import KaitaiStream, BytesIO

import kaitai.compress as kc

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = sorted(os.path.basename(f)[:-len(".dat")] for f in glob(os.path.join(HERE, "uncompressed", "*.dat")))

# compiled module -> (test file extension, equivalent process or None if it cannot encode)
CASES = {
    "test_brotli": ("br", kc.Brotli()),
    "test_bz2": ("bz2", kc.Bz2()),
    "test_deflate": ("deflate", kc.Deflate()),
    "test_gzip": ("gz", kc.Gzip()),
    "test_lz4": ("lz4", kc.Lz4()),
    # the process argument is the body size; the 4-byte size prefix is added below
    "test_lz4_block": ("lz4_block", None),
    "test_lzma_lzma": ("lzma", kc.LzmaLzma()),
    "test_lzma_raw": ("lzma_raw", kc.LzmaRaw()),
    "test_lzma_xz": ("xz", kc.LzmaXz()),
    "test_snappy": ("raw.sz", kc.Snappy()),
    "test_snappy_framed": ("framing2.sz", kc.SnappyFramed()),
    "test_zlib": ("zlib", kc.Zlib()),
    "test_zstd": ("zst", kc.Zstd()),
    "test_implode_ascii": ("ascii.implode", None),
    "test_lzma_props": ("lzma_props", kc.LzmaProps()),
    "test_nsis_deflate": ("nsis.deflate", kc.nsis.Deflate()),
    "test_nsis_deflate2": ("nsis2.deflate", kc.nsis.Deflate()),
    "test_nsis_bzip2": ("nsis.bz2", None),
    "test_nsis_lzma": ("lzma_props", kc.nsis.Lzma()),
    "test_inno_crc32_chunks": ("crc32_chunks", kc.inno.Crc32Chunks(4096)),
    "test_installshield_deobfuscate": ("installshield", kc.installshield.Deobfuscate("Setup.ini", True)),
    "test_implode_binary": ("binary.implode", None),
    "test_des_cbc": ("des_cbc", kc.BlockCipher("des", "cbc", "S3crtMsG", "S3crtMsG")),
    "test_aes_cbc": ("aes_cbc", kc.BlockCipher("aes", "cbc", "0123456789abcdef", "fedcba9876543210", "pkcs7")),
    "test_aes_ecb": ("aes_ecb", kc.BlockCipher("aes", "ecb", bytes(range(32)))),
}


def read(*path):
    with open(os.path.join(HERE, *path), "rb") as f:
        return f.read()


def compiled_class(module):
    return getattr(importlib.import_module(module), module.title().replace("_", ""))


def parse(cls, data):
    obj = cls.from_bytes(data)
    obj._read()
    return obj


def write(obj, size):
    obj._check()
    io = KaitaiStream(BytesIO(bytearray(size)))
    obj._write(io)
    return io.to_byte_array()


class TestProcesses(unittest.TestCase):
    def test_inputs_present(self):
        self.assertEqual(NAMES, ["25k_uuids", "90_a", "ascii_text"])

    def test_all_classes_listed(self):
        for package in (kc, kc.fortinet, kc.nsis, kc.inno, kc.installshield):
            for name in package.__all__:
                with self.subTest(package=package.__name__, name=name):
                    attr = getattr(package, name)
                    if isinstance(attr, type(kc)):  # format-specific subpackage
                        self.assertEqual(attr.__name__, "%s.%s" % (package.__name__, name))
                    else:
                        self.assertEqual(attr.__name__, name)
                    self.assertIn(name, dir(package))
            with self.assertRaises(AttributeError):
                package.NoSuchProcess
        for old in ("DeflateNsis", "Bz2Nsis", "Crc32Chunks", "Installshield"):
            self.assertFalse(hasattr(kc, old), old)

    def test_read_and_write(self):
        for (module, (ext, process)), name in itertools.product(CASES.items(), NAMES):
            with self.subTest(file="%s.%s" % (name, ext)):
                cls = compiled_class(module)
                expected = read("uncompressed", name + ".dat")
                compressed = read("compressed", "%s.%s" % (name, ext))
                self.assertEqual(parse(cls, compressed).body, expected)
                if process is None:
                    continue

                obj = cls()
                obj.body = expected
                # The stream has a fixed size: learn it from a dry run of the same encoder.
                written = write(obj, len(process.encode(expected)))
                self.assertEqual(parse(cls, written).body, expected)
                if isinstance(process, (kc.BlockCipher, kc.inno.Crc32Chunks, kc.installshield.Deobfuscate)):  # deterministic
                    self.assertEqual(written, compressed)

    def test_lz4_block(self):
        cls = compiled_class("test_lz4_block")
        for name in NAMES:
            with self.subTest(file=name):
                expected = read("uncompressed", name + ".dat")
                obj = cls()
                obj.len_uncompressed = len(expected)
                obj.body = expected
                written = write(obj, 4 + len(kc.Lz4Block(len(expected)).encode(expected)))
                self.assertEqual(parse(cls, written).body, expected)
                self.assertEqual(written[:4], len(expected).to_bytes(4, "little"))

    def test_crc32_trailer(self):
        cls = compiled_class("test_fortinet_crc32_trailer")
        for name in NAMES:
            with self.subTest(file=name):
                expected = read("uncompressed", name + ".dat")
                framed_file = read("compressed", name + ".crc32_trailer")
                self.assertEqual(parse(cls, framed_file).body, expected)

                obj = cls()
                obj.framed = cls.Framed(None, obj, obj)
                obj.framed.body = expected
                obj.framed.crc = 0  # replaced by encode
                obj.framed._check()
                obj.framed__inner_size = len(expected) + 4
                written = write(obj, len(expected) + 4)
                self.assertEqual(written, framed_file)
                self.assertEqual(parse(cls, written).body, expected)


class TestErrors(unittest.TestCase):
    def test_crc32_trailer_mismatch(self):
        data = bytearray(read("compressed", "ascii_text.crc32_trailer"))
        data[0] ^= 1
        with self.assertRaises(ValueError):
            kc.fortinet.Crc32Trailer("B1gS").decode(bytes(data))
        with self.assertRaises(ValueError):
            kc.fortinet.Crc32Trailer().decode(read("compressed", "ascii_text.crc32_trailer"))
        with self.assertRaises(ValueError):
            kc.fortinet.Crc32Trailer().decode(b"abc")

    def test_crc32_trailer_salt_types(self):
        data = read("compressed", "90_a.crc32_trailer")
        self.assertEqual(kc.fortinet.Crc32Trailer(b"B1gS").decode(data), data)

    def test_block_cipher_bad_padding(self):
        key = bytes(range(16))
        raw = kc.BlockCipher("aes", "ecb", key, padding="none")
        # 0x00 and 0x11 are never valid padding lengths; 0x02 needs two equal bytes
        bad = [raw.encode(b"x" * 15 + bytes([last])) for last in (0x00, 0x11, 0x02)]
        for data in bad + [b"", b"x" * 15]:
            with self.subTest(data=data):
                with self.assertRaises(ValueError):
                    kc.BlockCipher("aes", "ecb", key).decode(data)
        for data in (b"x" * 15, b"x" * 17):
            with self.subTest(unpadded=data):
                with self.assertRaises(ValueError):
                    raw.encode(data)
                with self.assertRaises(ValueError):
                    raw.decode(data)

    def test_nsis_bzip2(self):
        with self.assertRaisesRegex(NotImplementedError, "nsis.bzip2"):
            kc.nsis.Bzip2().encode(b"data")
        data = read("compressed", "ascii_text.nsis.bz2")
        self.assertEqual(kc.nsis.Bzip2().decode(data + b"trailing"), read("uncompressed", "ascii_text.dat"))
        for bad in (b"", b"\x42", data[:-2]):
            with self.assertRaises(ValueError):
                kc.nsis.Bzip2().decode(bad)
        self.assertEqual(kc.nsis.Bzip2().decode(b"\x17"), b"")
        # a block with only an end-of-block symbol
        self.assertEqual(kc.nsis.Bzip2().decode(bytes.fromhex("3100000080008000400080a028c5c0")), b"")
        # runs longer than a block are rejected before they are written out
        for bomb in ("3100000080008000400080a028aaaaaaaaaaaaaab170", "3100000080008000400080a028aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaac5c"):
            with self.assertRaisesRegex(ValueError, "too big"):
                kc.nsis.Bzip2().decode(bytes.fromhex(bomb))

    def test_nsis_deflate(self):
        # NSIS 2 stored block (no NLEN), then a fixed-Huffman final block
        self.assertEqual(kc.nsis.Deflate().decode(b"\x00\x03\x00abc\x03\x00"), b"abc")
        # bytes after the final block are ignored
        self.assertEqual(kc.nsis.Deflate().decode(read("compressed", "90_a.nsis.deflate") + b"xx"),
                         read("uncompressed", "90_a.dat"))
        for bad in (b"", b"\x07", b"\x01\x05\x00ab", read("compressed", "ascii_text.nsis.deflate")[:-3]):
            with self.subTest(data=bad):
                with self.assertRaises(ValueError):
                    kc.nsis.Deflate().decode(bad)

    def test_lzma_props(self):
        data = read("uncompressed", "ascii_text.dat")
        stream = read("compressed", "ascii_text.lzma_props")
        # stops at the end marker, ignoring what follows
        self.assertEqual(kc.LzmaProps().decode(stream + b"\xff" * 8), data)
        props = bytes([93]) + (1 << 16).to_bytes(4, "little")
        raw = lzma.compress(data, lzma.FORMAT_RAW, filters=[{"id": lzma.FILTER_LZMA1, "dict_size": 1 << 16}])
        self.assertEqual(kc.LzmaProps().decode(props + raw), data)
        # truncated (no end marker)
        with self.assertRaisesRegex(ValueError, "truncated"):
            kc.LzmaProps().decode(props + raw[:-1])
        with self.assertRaisesRegex(ValueError, "truncated"):
            kc.LzmaProps().decode(props + raw[:3])
        # lc + lp > 4
        with self.assertRaisesRegex(ValueError, "lc \\+ lp"):
            kc.LzmaProps().decode(b"\x2c" + stream[1:])
        for bad in (b"", b"\x5d\x00", b"\xff" + stream[1:]):
            with self.subTest(data=bad):
                with self.assertRaises(ValueError):
                    kc.LzmaProps().decode(bad)

    def test_nsis_lzma(self):
        data = read("uncompressed", "ascii_text.dat")
        stream = read("compressed", "ascii_text.lzma_props")
        self.assertEqual(kc.nsis.Lzma().decode(stream), data)
        # BCJ x86 filter flag (NSIS): 0 = none, 1 = x86
        self.assertEqual(kc.nsis.Lzma(True).decode(b"\x00" + stream), data)
        bcj = read("bcj", "x86_code.lzma_props")
        self.assertEqual(kc.nsis.Lzma(True).decode(bcj), read("bcj", "x86_code.bin"))
        self.assertNotEqual(kc.nsis.Lzma(True).decode(b"\x00" + bcj[1:]), read("bcj", "x86_code.bin"))
        self.assertEqual(parse(compiled_class("test_nsis_lzma_x86"), bcj).body, read("bcj", "x86_code.bin"))
        self.assertEqual(kc.nsis.Lzma(True).encode(data)[:1], b"\x00")
        self.assertEqual(kc.nsis.Lzma(True).decode(kc.nsis.Lzma(True).encode(data)), data)
        for bad in (b"", b"\x02" + stream):
            with self.subTest(data=bad):
                with self.assertRaisesRegex(ValueError, "filter flag"):
                    kc.nsis.Lzma(True).decode(bad)
        with self.assertRaisesRegex(ValueError, "truncated"):
            kc.nsis.Lzma(True).decode(b"\x01\x5d\x00")

    def test_inno_crc32_chunks(self):
        data = bytearray(read("compressed", "25k_uuids.crc32_chunks"))
        self.assertEqual(kc.inno.Crc32Chunks(4096).decode(b""), b"")
        data[5000] ^= 1
        with self.assertRaisesRegex(ValueError, "offset 4100"):
            kc.inno.Crc32Chunks(4096).decode(bytes(data))
        with self.assertRaisesRegex(ValueError, "truncated"):
            kc.inno.Crc32Chunks(4096).decode(b"\x00\x00\x00\x00")
        for bad in (0, -1, 1.5, "4096", None, True):
            with self.subTest(size=bad):
                with self.assertRaises(ValueError):
                    kc.inno.Crc32Chunks(bad)

    def test_installshield_deobfuscate(self):
        data = read("uncompressed", "25k_uuids.dat")
        unchunked = kc.installshield.Deobfuscate(b"Setup.ini")
        self.assertNotEqual(unchunked.decode(read("compressed", "25k_uuids.installshield")), data)
        self.assertEqual(unchunked.decode(unchunked.encode(data)), data)
        # the key is the UTF-8 name
        self.assertEqual(kc.installshield.Deobfuscate("\u00e9t\u00e9.ini").key, kc.installshield.Deobfuscate("\u00e9t\u00e9.ini".encode()).key)
        with self.assertRaises(ValueError):
            kc.installshield.Deobfuscate("")

    def test_implode_cannot_encode(self):
        with self.assertRaisesRegex(NotImplementedError, "implode"):
            kc.Implode().encode(b"data")

    def test_block_cipher_variants(self):
        data = b"hello, world"
        for args in [("des3", "cbc", b"0123456789abcdefABCDEFGH", b"12345678"),
                     ("3des", "ecb", "0123456789abcdefABCDEFGH"),
                     ("aes", "cbc", b"k" * 24, b"i" * 16),
                     ("aes", "ecb", b"k" * 32, None, "none")]:
            with self.subTest(args=args):
                c = kc.BlockCipher(*args)
                plain = data.ljust(16, b"\x00") if args[-1] == "none" else data
                self.assertEqual(c.decode(c.encode(plain)), plain)

    def test_block_cipher_bad_args(self):
        bc = kc.BlockCipher
        for args in [("rc4", "ecb", b"k" * 16), ("aes", "ctr", b"k" * 16), ("aes", "ecb", b"k" * 16, None, "zero"),
                     ("aes", "ecb", b"k" * 15), ("des", "ecb", b"k" * 16), ("aes", "cbc", b"k" * 16),
                     ("aes", "cbc", b"k" * 16, b"i" * 8)]:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    bc(*args)

    def test_snappy_framed_bad_crc(self):
        data = bytearray(read("compressed", "ascii_text.framing2.sz"))
        data[14] ^= 1
        with self.assertRaises(ValueError):
            kc.SnappyFramed().decode(bytes(data))
        with self.assertRaises(ValueError):
            kc.SnappyFramed().decode(read("compressed", "25k_uuids.framing2.sz")[:-5])

    def test_zstd_without_content_size(self):
        import zstandard
        data = b"no content size " * 1000
        frame = zstandard.ZstdCompressor(write_content_size=False).compress(data)
        self.assertEqual(kc.Zstd().decode(frame + frame), data + data)
        with self.assertRaises(ValueError):
            kc.Zstd().decode(frame[:-3])

    def test_lz4_block_padding_and_errors(self):
        for name in NAMES:
            with self.subTest(file=name):
                expected = read("uncompressed", name + ".dat")
                block = read("compressed", name + ".lz4_block")[4:]
                p = kc.Lz4Block(len(expected))
                # trailing padding after the last sequence is ignored
                self.assertEqual(p.decode(block + b"\x00" * 2048), expected)
                self.assertEqual(p.decode(block + b"\xff" * 3), expected)
                # a smaller size stops early, mid-literals, or fails mid-match
                if len(expected) > 20:
                    try:
                        self.assertEqual(kc.Lz4Block(20).decode(block), expected[:20])
                    except ValueError as e:
                        self.assertIn("more than 20", str(e))
                with self.assertRaises(ValueError):
                    p.decode(block[:-1])  # cuts the last literal
        # literals then a match that refers before the start of the output
        with self.assertRaises(ValueError):
            kc.Lz4Block(100).decode(b"\x10a\x05\x00")
        with self.assertRaises(ValueError):
            kc.Lz4Block(100).decode(b"\x10a\x00\x00")
        # overlapping match: "ab" then copy 10 bytes at offset 2, then 1 literal
        self.assertEqual(kc.Lz4Block(13).decode(b"\x26ab\x02\x00\x10z"), b"ab" * 6 + b"z")
        # a block that ends early decodes to fewer bytes
        self.assertEqual(kc.Lz4Block(100).decode(b"\x30abc"), b"abc")
        self.assertEqual(kc.Lz4Block(0).decode(b""), b"")
        p = kc.Lz4Block(0)
        self.assertEqual(p.decode(p.encode(b"")), b"")
        # output beyond the size (literals or a match) is an error
        for size in (2, 5):
            with self.assertRaisesRegex(ValueError, "more than %d" % size):
                kc.Lz4Block(size).decode(b"\x26ab\x02\x00\x10z" if size == 5 else b"\x30abc")
        # a short block followed by padding: the padding is read as sequences
        with self.assertRaises(ValueError):
            kc.Lz4Block(100).decode(b"\x30abc" + b"\x00" * 16)
        for bad in (-1, 1.5, "10", None, True):
            with self.subTest(size=bad):
                with self.assertRaises(ValueError):
                    kc.Lz4Block(bad)

    def test_lz4_block_literal_encoder(self):
        from kaitai.compress.lz4_block import _encode_literals
        import lz4.block
        for n in (0, 1, 14, 15, 16, 269, 270, 271, 1000, 70000):
            with self.subTest(n=n):
                data = bytes((i * 37) & 0xFF for i in range(n))
                enc = _encode_literals(data)
                self.assertEqual(kc.Lz4Block(n).decode(enc), data)
                self.assertEqual(lz4.block.decompress(enc, uncompressed_size=n), data)

    def test_gzip_concatenated_members(self):
        g = kc.Gzip()
        self.assertEqual(g.decode(g.encode(b"ab") + g.encode(b"cd")), b"abcd")

    def test_reuse(self):
        for name in ("LzmaRaw", "LzmaLzma", "LzmaXz", "Zstd", "Deflate"):
            with self.subTest(name=name):
                p = getattr(kc, name)()
                for data in (b"first", b"second"):
                    self.assertEqual(p.decode(p.encode(data)), data)


if __name__ == "__main__":
    unittest.main()

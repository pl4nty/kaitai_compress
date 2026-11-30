import lzma


class LzmaProps:
    """LZMA1 data after its 5 property bytes (lc/lp/pb, then the u4le
    dictionary size), with no uncompressed size: the "properties + stream"
    form that NSIS and Inno Setup store, and 7-Zip calls LZMA.

    The stream must end with an end marker, as NSIS and Inno Setup write
    it; bytes after the end marker are ignored. For NSIS's optional BCJ x86
    filter flag byte, see kaitai.compress.nsis.Lzma.
    """

    # lc=3 lp=0 pb=2, 8 MiB: liblzma preset 6
    PROPS = bytes([93]) + (1 << 23).to_bytes(4, "little")

    @staticmethod
    def _filters(props, pre_filters=(), name="lzma_props"):
        lc, lp, pb = props[0] % 9, props[0] // 9 % 5, props[0] // 45
        if props[0] >= 9 * 5 * 5:
            raise ValueError("%s: invalid properties byte 0x%02x" % (name, props[0]))
        if lc + lp > 4:
            raise ValueError("%s: lc + lp > 4 is not supported (properties byte 0x%02x)" % (name, props[0]))
        lzma1 = {"id": lzma.FILTER_LZMA1, "lc": lc, "lp": lp, "pb": pb,
                 "dict_size": max(int.from_bytes(props[1:5], "little"), 4096)}
        return list(pre_filters) + [lzma1]

    @classmethod
    def _decode(cls, data, pre_filters=(), name="lzma_props"):
        """Decodes properties + stream; `pre_filters` (liblzma filter dicts)
        are the filters that ran before LZMA1 when the data was encoded."""
        if len(data) < 5:
            raise ValueError("%s: truncated properties" % name)
        d = lzma.LZMADecompressor(lzma.FORMAT_RAW, filters=cls._filters(data, pre_filters, name))
        try:
            out = d.decompress(data[5:])
        except lzma.LZMAError as e:
            raise ValueError("%s: %s" % (name, e)) from None
        if not d.eof:
            raise ValueError("%s: truncated input (no end marker)" % name)
        return out

    def decode(self, data):
        return self._decode(bytes(data))

    def encode(self, data):
        return self.PROPS + lzma.compress(data, lzma.FORMAT_RAW, filters=self._filters(self.PROPS))

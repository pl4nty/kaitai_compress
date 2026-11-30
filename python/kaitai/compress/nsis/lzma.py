import lzma

from ..lzma_props import LzmaProps


class Lzma:
    """LZMA as NSIS stores it: kaitai.compress.LzmaProps (5 LZMA1 property
    bytes, then a raw stream ending with an end marker), optionally after a
    filter flag byte.

    With `filter_flag` (set when the installer's header says so), a byte
    before the properties says whether the BCJ x86 filter was applied: 0 for
    no, 1 for yes. encode writes 0 there (no filter).
    """

    def __init__(self, filter_flag=False):
        self.filter_flag = filter_flag

    def decode(self, data):
        data = bytes(data)
        x86 = False
        if self.filter_flag:
            if not data or data[0] > 1:
                raise ValueError("nsis.lzma: invalid filter flag")
            x86, data = data[0] == 1, data[1:]
        return LzmaProps._decode(data, [{"id": lzma.FILTER_X86}] if x86 else [], "nsis.lzma")

    def encode(self, data):
        out = LzmaProps().encode(data)
        return b"\x00" + out if self.filter_flag else out

// No third-party library: decoding uses kaitai-compress/LzmaProps, and the
// BCJ x86 filter is implemented here (after the public domain XZ Embedded by
// Lasse Collin and Igor Pavlov). Decode only: encode() throws.
//
// LZMA as NSIS stores it: kaitai-compress/LzmaProps (5 LZMA1 property bytes,
// then a raw stream ending with an end marker), optionally after a filter
// flag byte. With `filterFlag` (set when the installer's header says so), a
// byte before the properties says whether the BCJ x86 filter was applied: 0
// for no, 1 for yes.
(function (root, factory) {
    if (typeof define === 'function' && define.amd) {
        define(['../kaitai-compress/LzmaProps'], factory);
    } else if (typeof module === 'object' && module.exports) {
        module.exports = factory(require('../kaitai-compress/LzmaProps'));
    } else {
        root.Lzma = factory(root.LzmaProps);
    }
}(typeof self !== 'undefined' ? self : this, function (LzmaProps) {
    var ALLOWED = [true, true, true, false, true, false, false, false];
    var BIT_NUM = [0, 1, 2, 2, 3, 3, 3, 3];

    function isMsByte(b) {
        return b === 0x00 || b === 0xFF;
    }

    // Undoes the BCJ x86 filter in place, for a stream that starts at 0.
    function bcjX86Decode(buf) {
        var prevPos = -1;
        var prevMask = 0;
        var size = buf.length - 4;
        for (var i = 0; i < size; i++) {
            if ((buf[i] & 0xFE) !== 0xE8) {
                continue;
            }
            var d = i - prevPos;
            if (d > 3) {
                prevMask = 0;
            } else {
                prevMask = (prevMask << (d - 1)) & 7;
                if (prevMask !== 0) {
                    var b = buf[i + 4 - BIT_NUM[prevMask]];
                    if (!ALLOWED[prevMask] || isMsByte(b)) {
                        prevPos = i;
                        prevMask = (prevMask << 1) | 1;
                        continue;
                    }
                }
            }
            prevPos = i;
            if (isMsByte(buf[i + 4])) {
                var src = (buf[i + 1] | (buf[i + 2] << 8) | (buf[i + 3] << 16) | (buf[i + 4] << 24)) >>> 0;
                var dest;
                while (true) {
                    dest = (src - (i + 5)) >>> 0;
                    if (prevMask === 0) {
                        break;
                    }
                    var j = BIT_NUM[prevMask] * 8;
                    if (!isMsByte((dest >>> (24 - j)) & 0xFF)) {
                        break;
                    }
                    src = (dest ^ (Math.pow(2, 32 - j) - 1)) >>> 0;
                }
                dest &= 0x01FFFFFF;
                dest |= -(dest & 0x01000000);
                buf[i + 1] = dest & 0xFF;
                buf[i + 2] = (dest >>> 8) & 0xFF;
                buf[i + 3] = (dest >>> 16) & 0xFF;
                buf[i + 4] = (dest >>> 24) & 0xFF;
                i += 4;
            } else {
                prevMask = (prevMask << 1) | 1;
            }
        }
        return buf;
    }

    function Lzma(filterFlag) {
        this.filterFlag = !!filterFlag;
    }

    Lzma.prototype.decode = function(data) {
        var pos = 0;
        var x86 = false;
        if (this.filterFlag) {
            if (data.length < 1 || data[0] > 1) {
                throw new Error("nsis/Lzma: invalid filter flag");
            }
            x86 = data[0] === 1;
            pos = 1;
        }
        var out = new LzmaProps().decode(pos ? data.subarray(pos) : data);
        return x86 ? bcjX86Decode(out) : out;
    };

    Lzma.prototype.encode = function(data) {
        throw new Error("nsis/Lzma: encoding is not supported");
    };

    // ksc >= 0.11 generated code does `new Lzma_.Lzma()`, older code does `new Lzma()`
    Lzma.Lzma = Lzma;
    Lzma.bcjX86Decode = bcjX86Decode;
    return Lzma;
}));

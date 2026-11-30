// No third-party library: decoding uses ./LzmaDecoder. Decode only:
// encode() throws.
//
// LZMA1 data after its 5 property bytes (lc/lp/pb, then the u4le dictionary
// size), with no uncompressed size: the "properties + stream" form that NSIS
// and Inno Setup store. The stream must end with an end marker. For NSIS's
// optional BCJ x86 filter flag byte, see kaitai-compress-nsis/Lzma.
(function (root, factory) {
    if (typeof define === 'function' && define.amd) {
        define(['./LzmaDecoder'], factory);
    } else if (typeof module === 'object' && module.exports) {
        module.exports = factory(require('./LzmaDecoder'));
    } else {
        root.LzmaProps = factory(root.LzmaDecoder);
    }
}(typeof self !== 'undefined' ? self : this, function (LzmaDecoder) {
    function LzmaProps() {
    }

    LzmaProps.prototype.decode = function(data) {
        return LzmaDecoder.decodeLzmaProps(data, 0);
    };

    LzmaProps.prototype.encode = function(data) {
        throw new Error("LzmaProps: encoding is not supported");
    };

    // ksc >= 0.11 generated code does `new LzmaProps_.LzmaProps()`, older code does `new LzmaProps()`
    LzmaProps.LzmaProps = LzmaProps;
    return LzmaProps;
}));

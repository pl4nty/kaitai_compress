# RubyGems: ruby-xz >= 1
require 'kaitai/compress/liblzma'

module Kaitai
  module Compress
    # LZMA1 data after its 5 property bytes (lc/lp/pb, then the u4le
    # dictionary size), with no uncompressed size: the "properties + stream"
    # form that NSIS and Inno Setup store.
    #
    # The stream must end with an end marker. For NSIS's optional BCJ x86
    # filter flag byte, see Nsis::Lzma.
    class LzmaProps
      PROPS = [93, 1 << 23].pack('CV') # lc=3 lp=0 pb=2, 8 MiB: liblzma preset 6

      # Decodes properties + stream; `pre_filters` are the ids of the
      # option-less liblzma filters that ran before LZMA1 when the data was
      # encoded. `name` prefixes error messages.
      def self.decode_stream(data, pre_filters = [], name = 'lzma_props')
        raise Error, "#{name}: truncated properties" if data.bytesize < 5
        props, dict_size = data.unpack('CV')
        raise Error, format("%s: invalid properties byte 0x%02x", name, props) if props >= 9 * 5 * 5
        lc, lp = props % 9, props / 9 % 5
        raise Error, format("%s: lc + lp > 4 is not supported (properties byte 0x%02x)", name, props) if lc + lp > 4
        LibLzma.lzma1_decode(data.byteslice(5..), props, [dict_size, 4096].max, pre_filters)
      end

      def decode(data)
        LzmaProps.decode_stream(data)
      end

      def encode(data)
        PROPS + LibLzma.lzma1_encode(data)
      end
    end
  end
end

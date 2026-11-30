# RubyGems: ruby-xz >= 1
require 'kaitai/compress/nsis'
require 'kaitai/compress/lzma_props'

module Kaitai
  module Compress
    module Nsis
      # LZMA as NSIS stores it: Kaitai::Compress::LzmaProps (5 LZMA1
      # property bytes, then a raw stream ending with an end marker),
      # optionally after a filter flag byte.
      #
      # With `filter_flag` (set when the installer's header says so), a byte
      # before the properties says whether the BCJ x86 filter was applied: 0
      # for no, 1 for yes. encode writes 0 there (no filter).
      class Lzma
        FILTER_X86 = 0x04 # liblzma's id for the BCJ x86 filter

        def initialize(filter_flag = false)
          @filter_flag = filter_flag
        end

        def decode(data)
          x86 = false
          if @filter_flag
            flag = data.getbyte(0)
            raise Error, "nsis.lzma: invalid filter flag" if flag.nil? || flag > 1
            x86 = flag == 1
            data = data.byteslice(1..)
          end
          LzmaProps.decode_stream(data, x86 ? [FILTER_X86] : [], 'nsis.lzma')
        end

        def encode(data)
          out = LzmaProps.new.encode(data)
          @filter_flag ? "\0".b + out : out
        end
      end
    end
  end
end

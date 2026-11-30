module Kaitai
  module Compress
    # Processes for the framing that Inno Setup installers use.
    module Inno
      {
        Crc32Chunks: 'crc32_chunks',
      }.each { |name, file| autoload name, "kaitai/compress/inno/#{file}" }
    end
  end
end

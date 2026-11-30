module Kaitai
  module Compress
    # Processes for the framing that Fortinet firmware images use.
    module Fortinet
      {
        Crc32Trailer: 'crc32_trailer',
      }.each { |name, file| autoload name, "kaitai/compress/fortinet/#{file}" }
    end
  end
end

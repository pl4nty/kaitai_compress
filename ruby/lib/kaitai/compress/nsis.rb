module Kaitai
  module Compress
    # Processes for the variants of compression formats that NSIS installers use.
    module Nsis
      {
        Bzip2: 'bzip2',
        Deflate: 'deflate',
        Lzma: 'lzma',
      }.each { |name, file| autoload name, "kaitai/compress/nsis/#{file}" }
    end
  end
end

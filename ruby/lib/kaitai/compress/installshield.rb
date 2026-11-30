module Kaitai
  module Compress
    # Processes for the obfuscation that InstallShield setup launchers use.
    module Installshield
      {
        Deobfuscate: 'deobfuscate',
      }.each { |name, file| autoload name, "kaitai/compress/installshield/#{file}" }
    end
  end
end

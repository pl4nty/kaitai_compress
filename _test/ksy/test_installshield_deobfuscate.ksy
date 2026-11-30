meta:
  id: test_installshield_deobfuscate
seq:
  - id: body
    size-eos: true
    process: kaitai.compress.installshield.deobfuscate("Setup.ini", true)

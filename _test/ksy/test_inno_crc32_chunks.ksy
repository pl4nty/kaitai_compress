meta:
  id: test_inno_crc32_chunks
seq:
  - id: body
    size-eos: true
    process: kaitai.compress.inno.crc32_chunks(4096)

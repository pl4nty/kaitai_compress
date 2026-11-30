# _test/bcj/x86_code.lzma_props: filter flag 1, then BCJ x86 filtered LZMA
meta:
  id: test_nsis_lzma_x86
seq:
  - id: body
    size-eos: true
    process: kaitai.compress.nsis.lzma(true)

# Sumber / Sources

Font ini dibangun otomatis dari Noto Sans Sundanese dengan skrip Python (fontTools).
These fonts are generated from Noto Sans Sundanese with Python scripts (fontTools).

| Berkas / File | Isi / Contents |
|---|---|
| `noto/NotoSansSundanese[wght].ttf` | Noto Sans Sundanese 2.005, variable (wght 400–700), OFL 1.1 — from [google/fonts](https://github.com/google/fonts/tree/main/ofl/notosanssundanese) |
| `build_font.py` | Builds one weight: pasangan glyphs, GSUB/GPOS rules, optical kerning, mark collision fixes |
| `build_all.py` | Builds the four static weights (Regular, Medium, SemiBold, Bold) |
| `build_variable.py` | Combines the four weights into the variable font |
| `specimen.swift` | Renders the sample images in `images/` (macOS, CoreText) |

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install fonttools brotli
cd sources
python build_all.py "noto/NotoSansSundanese[wght].ttf" ../fonts/ttf
python build_variable.py ../fonts/ttf ../fonts/variable/SundaPasanganVariable.ttf
pyftsubset ../fonts/variable/SundaPasanganVariable.ttf --unicodes=U+0020,U+00A0,U+200C,U+200D,U+25CC,U+1B80-1BBF,U+1CC0-1CC7 \
  --layout-features='*' --flavor=woff2 --output-file=../fonts/webfonts/SundaPasanganVariable.woff2
```

Membangun keempat ketebalan butuh beberapa menit per ketebalan.
Building all four weights takes a few minutes per weight.

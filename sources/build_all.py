"""Buat Sunda Pasangan dalam 4 ketebalan (Regular, Medium, SemiBold, Bold).

Sumber: Noto Sans Sundanese variabel (sumbu wght 400–700) dari
https://github.com/google/fonts/tree/main/ofl/notosanssundanese
(tersimpan di noto/NotoSansSundanese[wght].ttf)

Dua tahap: (1) tiap ketebalan dibangun dan mencatat koreksi rarangkén yang
dibutuhkannya; (2) semua dibangun ulang dengan daftar koreksi gabungan, supaya
struktur GPOS keempatnya sama dan bisa digabung menjadi font variabel
(build_variable.py).

Pakai:  python build_all.py <NotoSansSundanese[wght].ttf> [folder keluaran]
"""
import json
import os
import subprocess
import sys
import tempfile

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

src = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.abspath(__file__))
here = os.path.dirname(os.path.abspath(__file__))
styles = {"Regular": 400, "Medium": 500, "SemiBold": 600, "Bold": 700}

with tempfile.TemporaryDirectory() as tmp:
    inst = {}
    for style, wght in styles.items():
        inst[style] = os.path.join(tmp, f"inst-{style}.ttf")
        instantiateVariableFont(TTFont(src), {"wght": wght}).save(inst[style])

    def build(style, union=None, quiet=False):
        dst = os.path.join(out, f"SundaPasangan-{style}.ttf")
        cmd = [sys.executable, os.path.join(here, "build_font.py"), inst[style], dst, style]
        if union:
            cmd.append(union)
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL if quiet else None)
        return dst

    union = set()
    for style in styles:                       # tahap 1
        dst = build(style, quiet=True)
        with open(dst + ".koreksi.json") as fh:
            union |= {tuple(x) for x in json.load(fh)}
    union_path = os.path.join(tmp, "koreksi.json")
    with open(union_path, "w") as fh:
        json.dump(sorted(union), fh)
    for style in styles:                       # tahap 2
        dst = build(style, union_path)
        os.remove(dst + ".koreksi.json")

"""Bangun font "Sunda Pasangan" dari Noto Sans Sundanese (SIL OFL 1.1).

Aturan pasangan mengikuti "Panduan Baca Tulis Aksara Sunda" hlm. 63:
  pasangan berukuran sama dengan ngalagena, terletak di kanan-bawah huruf
  sebelumnya. "3:4 (bawah)" dibaca sebagai perbandingan bagian: 3 bagian sejajar
  huruf sebelumnya, 4 bagian di bawahnya, jadi pasangan turun 3/7 tinggi huruf.
  Diukur dari contoh di buku (kka, ppa, ssa, wwa, bba): turun 0,42–0,51 tinggi
  huruf, dan pasangan mulai tepat setelah huruf sebelumnya dengan celah kecil
  (termasuk /ba/; perbedaan 1:4 dan 1:6 tidak terlihat di contoh).

Tambahan pada font asli:
  * glyph uniXXXX.pas: salinan tiap konsonan, digeser turun 3/4 tinggi huruf;
  * GSUB ccmp: ᮫ (U+1BAB) + konsonan → konsonan.pas;
  * GSUB calt/pres: panéléng ᮦ dipindah ke depan pasangan (bukan ke awal
    kluster), dan ᮦ ᮧ ᮂ ᮪ yang menempel pada pasangan ikut turun;
  * GPOS mark: rarangkén di atas/bawah ikut menempel pada pasangan;
  * GPOS kern optis: setiap dua huruf berurutan (huruf biasa maupun pasangan)
    digeser agar jarak tintanya sama dengan median jarak antar-huruf biasa;
    rarangkén yang menempel dijaga agar tidak terlalu dekat;
    panéléng sesudah pamingkal diberi jarak (ᮞᮡᮔᮦ tidak bertabrakan);
  * descent baris diperbesar agar pasangan tidak terpotong.

Pakai:  python build_font.py <NotoSansSundanese-*.ttf statis> <output.ttf> [Regular|Medium|SemiBold|Bold]
Untuk keempat ketebalan sekaligus dari font variabel Noto: python build_all.py
"""
import json
import os
import sys
from copy import deepcopy

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.basePen import BasePen
from fontTools.otlLib.builder import buildLookup, buildPairPosGlyphs, buildValue
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphComponent

LETTER_H = 714                     # tinggi huruf ngalagena di Noto Sans Sundanese
DROP = round(LETTER_H * 3 / 7)     # 3:4 (bawah) = 3 bagian sejajar : 4 bagian di bawah
TUCK = 0                           # geser ke kiri (pecahan lebar huruf sebelumnya)
TUCK_EXCEPT = {}                   # pengecualian per huruf, mis. {0x1B98: 1 / 6}
# Kerning optis: jarak tinta terdekat antara dua huruf bergantung pada bentuk
# keduanya (mis. ᮙᮜ renggang, ᮞᮙ rapat, ᮜ᮫ᮜ jauh). Setiap pasangan huruf —
# huruf biasa maupun pasangan — digeser agar jaraknya sama dengan nilai tengah
# (median) jarak antar-huruf biasa di ketebalan yang sama.
OPTICAL_TIGHTEN = 250              # rapatkan paling banyak (unit)
OPTICAL_LOOSEN = 80                # longgarkan paling banyak (unit)
ALIGN_GAP = 1.6                    # pasangan: garis yang segaris mendatar dengan huruf
                                   # sebelumnya butuh jarak ≥ ALIGN_GAP × target, agar
                                   # tidak terbaca menyambung (mis. tonjolan kiri ᮙ)
MARK_CLEAR = 0.5                   # jarak minimum dengan rarangkén (× target)
MARK_CLEAR_WIDE = 0.5              # rarangkén lebar (ᮨᮀ, ᮩᮀ, ᮤᮀ, ᮬ, ᮭ): koreksinya kontekstual, jadi sama amannya
MARK_SLIDE = 0.25                  # rarangkén boleh digeser ke kanan s.d. ¼ lebar tinta hurufnya
                                   # (huruf yang sangat lebar seperti ᮯ: ¼ lebar huruf biasa)
                                   # sebelum hurufnya sendiri yang dijauhkan
DESCENT = 650                      # ruang bawah baris
PAMINGKAL_GAP = 60  # jarak tambahan pamingkal ᮡ → panéléng ᮦ

FAMILY = "Sunda Pasangan"
WEIGHTS = {"Regular": 400, "Medium": 500, "SemiBold": 600, "Bold": 700}
VERSION = "1.102"

CONSONANTS = list(range(0x1B8A, 0x1BA1)) + [0x1BAE, 0x1BAF, 0x1BBD]
# huruf lain yang ikut dikerning optis dengan huruf dan pasangan: vokal mandiri
# ᮃ–ᮉ serta reu ᮻ dan leu ᮼ (tidak punya pasangan sendiri)
OTHER_LETTERS = list(range(0x1B83, 0x1B8A)) + [0x1BBB, 0x1BBC]
VIRAMA = 0x1BAB
PANELENG = 0x1BA6
# rarangkén berdiri (bukan mark ber-anchor) yang ikut turun setelah pasangan
SPACING_SIGNS = [0x1BA6, 0x1BA7, 0x1B82, 0x1BAA]   # é, o, pangwisad, pamaéh

src, dst = sys.argv[1], sys.argv[2]
STYLE = sys.argv[3] if len(sys.argv) > 3 else "Regular"
UNION = sys.argv[4] if len(sys.argv) > 4 else None   # daftar koreksi gabungan (build_all.py)
PS_NAME = f"SundaPasangan-{STYLE}"
f = TTFont(src)
src_version = f["name"].getDebugName(5).split(";")[0].replace("Version ", "")
src_copyright = f["name"].getDebugName(0)
cmap = f.getBestCmap()
glyf, hmtx = f["glyf"], f["hmtx"]
order = list(f.getGlyphOrder())
gdef = f["GDEF"].table


def add_feature(table, tag, lookup_indices, scripts=("sund", "DFLT")):
    """Tambahkan lookup ke fitur `tag` di skrip `scripts` tanpa mengganggu fitur lain.

    Fitur `tag` yang sudah dipakai skrip itu diperluas; kalau belum ada,
    dibuat FeatureRecord baru. FeatureList tetap terurut menurut tag."""
    fl = table.FeatureList
    langsyses = [ls for sr in table.ScriptList.ScriptRecord if sr.ScriptTag in scripts
                 for ls in [sr.Script.DefaultLangSys] + [r.LangSys for r in sr.Script.LangSysRecord]
                 if ls is not None]
    for ls in langsyses:
        own = [i for i in ls.FeatureIndex if fl.FeatureRecord[i].FeatureTag == tag]
        if own:
            for i in own:
                feat = fl.FeatureRecord[i].Feature
                feat.LookupListIndex = sorted(set(feat.LookupListIndex) | set(lookup_indices))
                feat.LookupCount = len(feat.LookupListIndex)
            continue
        rec = ot.FeatureRecord()
        rec.FeatureTag = tag
        rec.Feature = ot.Feature()
        rec.Feature.FeatureParams = None
        rec.Feature.LookupListIndex = list(lookup_indices)
        rec.Feature.LookupCount = len(lookup_indices)
        fl.FeatureRecord.append(rec)
        ls.FeatureIndex = list(ls.FeatureIndex) + [len(fl.FeatureRecord) - 1]
    # urutkan FeatureList menurut tag dan sesuaikan semua indeks
    order_ = sorted(range(len(fl.FeatureRecord)), key=lambda i: (fl.FeatureRecord[i].FeatureTag, i))
    remap = {old: new for new, old in enumerate(order_)}
    fl.FeatureRecord = [fl.FeatureRecord[i] for i in order_]
    fl.FeatureCount = len(fl.FeatureRecord)
    for sr in table.ScriptList.ScriptRecord:
        for ls in [sr.Script.DefaultLangSys] + [r.LangSys for r in sr.Script.LangSysRecord]:
            if ls is not None:
                ls.FeatureIndex = sorted(remap[i] for i in ls.FeatureIndex)
                ls.FeatureCount = len(ls.FeatureIndex)


def add_glyph(name, components, adv):
    """Tambah glyph komposit: components = [(glyph, dx, dy), ...]."""
    g = Glyph()
    g.numberOfContours = -1
    g.components = []
    for base, dx, dy in components:
        c = GlyphComponent()
        c.glyphName, c.x, c.y, c.flags = base, dx, dy, 0x4
        g.components.append(c)
    glyf.glyphs[name] = g
    hmtx.metrics[name] = (adv, 0)
    order.append(name)
    gdef.GlyphClassDef.classDefs[name] = 1


# --- 1. glyph baru
pas = {}      # konsonan → pasangan
for cp in CONSONANTS:
    b = cmap[cp]
    pas[b] = b + ".pas"
    add_glyph(pas[b], [(b, 0, -DROP)], hmtx[b][0])

low = {}      # rarangkén berdiri → versi turun
for cp in SPACING_SIGNS:
    s = cmap[cp]
    low[s] = s + ".pas"
    add_glyph(low[s], [(s, 0, -DROP)], hmtx[s][0])

epre = {}     # glyph sementara untuk memindah panéléng: konsonan+ᮦ
for cp in CONSONANTS:
    b = cmap[cp]
    epre[b] = b + ".epre"
    add_glyph(epre[b], [(b, 0, 0)], hmtx[b][0])

f.setGlyphOrder(order)
glyf.glyphOrder = order
# Uraikan komposit menjadi kontur biasa. WebKit (Safari) memotong glyph
# komposit di font variabel pada kotak batas ketebalan default (Regular), jadi
# pasangan yang lebih lebar di Bold terpotong di pojok kanan atas.
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
_gs = f.getGlyphSet()
for n in list(pas.values()) + list(low.values()) + list(epre.values()):
    rec = DecomposingRecordingPen(_gs)
    _gs[n].draw(rec)
    pen = TTGlyphPen(None)
    rec.replay(pen)
    glyf.glyphs[n] = pen.glyph()
    glyf[n].recalcBounds(glyf)
f["maxp"].numGlyphs = len(order)
f["post"].extraNames = []

# --- 2. GSUB: lookup pasangan ditambahkan ke GSUB asli (aturan bawaan
# Noto, termasuk ligatur dan aturan kontekstualnya, tetap utuh)
virama, paneleng = cmap[VIRAMA], cmap[PANELENG]
cons = " ".join(pas)
pasg = " ".join(pas.values())
post = " ".join(cmap[cp] for cp in SPACING_SIGNS if cp != PANELENG)
postlow = " ".join(low[cmap[cp]] for cp in SPACING_SIGNS if cp != PANELENG)

fea = [
    "languagesystem DFLT dflt;",
    f"@CONS = [{cons}];",
    f"@PAS = [{pasg}];",
    f"@POST = [{post}];",
    f"@POSTLOW = [{postlow}];",
    "lookup pasangan {",
    *[f"    sub {virama} {b} by {p};" for b, p in pas.items()],
    "} pasangan;",
    # Mesin teks memindah panéléng ke awal kluster: ᮦ C P.pas.
    # Gabungkan ᮦ+C lalu pecah lagi menjadi C ᮦ.pas  →  C ᮦ.pas P.pas
    "lookup e_gabung {",
    *[f"    sub {paneleng}' {b}' @PAS by {epre[b]};" for b in pas],
    "} e_gabung;",
    "lookup e_pecah {",
    *[f"    sub {epre[b]} by {b} {low[paneleng]};" for b in pas],
    "} e_pecah;",
    # o, pangwisad, pamaéh setelah pasangan ikut turun
    "lookup turun {",
    "    lookupflag IgnoreMarks;",
    "    sub [@PAS @POSTLOW] @POST' by @POSTLOW;",
    "} turun;",
    "feature ccmp { lookup pasangan; } ccmp;",
    "feature pres { lookup e_gabung; lookup e_pecah; lookup turun; } pres;",
]
tmp = TTFont()
tmp.setGlyphOrder(order)
tmp["GDEF"] = deepcopy(f["GDEF"])
addOpenTypeFeaturesFromString(tmp, "\n".join(fea), tables=["GSUB"])
gsub, new = f["GSUB"].table, tmp["GSUB"].table
base_i = len(gsub.LookupList.Lookup)
def shift_lookup_refs(obj, by, seen=None):
    """Geser semua SubstLookupRecord.LookupListIndex di dalam obj (semua format)."""
    seen = seen if seen is not None else set()
    if id(obj) in seen:
        return
    seen.add(id(obj))
    if isinstance(obj, ot.SubstLookupRecord):
        obj.LookupListIndex += by
        return
    if isinstance(obj, list):
        for x in obj:
            shift_lookup_refs(x, by, seen)
    elif hasattr(obj, "__dict__") and type(obj).__module__.startswith("fontTools.ttLib.tables"):
        for v in vars(obj).values():
            if isinstance(v, (list, ot.BaseTable)) or hasattr(v, "__dict__"):
                shift_lookup_refs(v, by, seen)


for lk in new.LookupList.Lookup:   # rujukan lookup di aturan kontekstual ikut digeser
    shift_lookup_refs(lk, base_i)
gsub.LookupList.Lookup += new.LookupList.Lookup
gsub.LookupList.LookupCount = len(gsub.LookupList.Lookup)
for rec in new.FeatureList.FeatureRecord:
    idx = [base_i + i for i in rec.Feature.LookupListIndex]
    if rec.FeatureTag == "pres":
        add_feature(gsub, "pres", idx)
        add_feature(gsub, "calt", idx)
    else:
        add_feature(gsub, rec.FeatureTag, idx)

# --- 3. GPOS mark: salin anchor huruf asli ke pasangan, digeser ke bawah
gpos = f["GPOS"].table
for lk in gpos.LookupList.Lookup:
    if lk.LookupType != 4:  # MarkBasePos
        continue
    for st in lk.SubTable:
        glyphs = st.BaseCoverage.glyphs
        records = st.BaseArray.BaseRecord
        for base, name in pas.items():
            if base in glyphs:
                rec = deepcopy(records[glyphs.index(base)])
                for a in rec.BaseAnchor:
                    if a:
                        a.YCoordinate -= DROP
                glyphs.append(name)
                records.append(rec)
        st.BaseArray.BaseCount = len(records)

# --- 4a. ukur jarak tinta (untuk kerning optis)
class _EdgePen(BasePen):
    """Kumpulkan titik-titik di sepanjang garis luar glyph (tiap ±6 unit)."""
    def __init__(self, gs):
        super().__init__(gs)
        self.pts, self.cur = [], None
    def _add(self, p):
        if self.cur is not None:
            (x0, y0), (x1, y1) = self.cur, p
            n = max(1, int(((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5 / 6))
            self.pts += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(1, n + 1)]
        self.cur = p
    def _moveTo(self, p):
        self.cur, self.start = p, p
        self.pts.append(p)
    def _lineTo(self, p):
        self._add(p)
    def _curveToOne(self, a, b, c):
        p0 = self.cur
        for i in range(1, 9):
            t = i / 8; m = 1 - t
            self._add((m**3*p0[0] + 3*m*m*t*a[0] + 3*m*t*t*b[0] + t**3*c[0],
                       m**3*p0[1] + 3*m*m*t*a[1] + 3*m*t*t*b[1] + t**3*c[1]))
    def _qCurveToOne(self, a, b):
        p0 = self.cur
        for i in range(1, 9):
            t = i / 8; m = 1 - t
            self._add((m*m*p0[0] + 2*m*t*a[0] + t*t*b[0], m*m*p0[1] + 2*m*t*a[1] + t*t*b[1]))
    def _closePath(self):
        if self.cur != self.start:
            self._add(self.start)
        self.cur = None
    _endPath = _closePath


_glyphset = f.getGlyphSet()
_pts_cache = {}
def _points(g):
    if g not in _pts_cache:
        pen = _EdgePen(_glyphset)
        _glyphset[g].draw(pen)
        _pts_cache[g] = pen.pts
    return _pts_cache[g]


def ink_gap(left, right, right_dy=0, left_dy=0, dx=0):
    """Jarak terdekat tinta `left` dan `right` yang diletakkan sesudahnya (+dx)."""
    adv = hmtx[left][0] + dx
    A = [(x, y + left_dy) for x, y in _points(left)]
    B = [(x + adv, y + right_dy) for x, y in _points(right)]
    if not A or not B:
        return None
    ax = max(x for x, _ in A)
    bx = min(x for x, _ in B)
    A = [p for p in A if p[0] > ax - 450]
    B = [p for p in B if p[0] < bx + 450]
    return min(((x1 - x2) ** 2 + (y1 - y2) ** 2) for x1, y1 in A for x2, y2 in B) ** 0.5


# rarangkén yang menempel (atas/bawah), dari lookup MarkBasePos: base → [(mark, dx, dy)]
_attach = {}
for lk in gpos.LookupList.Lookup:
    if lk.LookupType != 4:
        continue
    for st in lk.SubTable:
        # pamingkal (dan ligaturnya) sudah ber-lebar sendiri (kelas base), jadi
        # huruf berikutnya selalu sesudahnya: tidak perlu diperhitungkan
        marks = [(m, r) for m, r in zip(st.MarkCoverage.glyphs, st.MarkArray.MarkRecord)
                 if m.startswith("uni1B") and not m.startswith(cmap[0x1BA1])]
        for b_, rec in zip(st.BaseCoverage.glyphs, st.BaseArray.BaseRecord):
            for m, mr in marks:
                ba = rec.BaseAnchor[mr.Class]
                if ba is not None:
                    _attach.setdefault(b_, []).append(
                        (m, ba.XCoordinate - mr.MarkAnchor.XCoordinate, ba.YCoordinate - mr.MarkAnchor.YCoordinate))


def _wide(m):
    """Rarangkén lebar dan jarang: ligatur + panyecek (mis. uni1BA81B80 = ᮨᮀ)
    dan MA/WA tumpuk Sunda Kuno (ᮬ ᮭ)."""
    return len(m) > 7 or m in (cmap[0x1BAC], cmap[0x1BAD])


def _points_marked(g, wide=False):
    """Garis luar glyph ditambah rarangkén yang mungkin menempel (terburuk):
    rarangkén biasa (wide=False) atau ligatur lebar saja (wide=True)."""
    key = ("m", g, wide)
    if key not in _pts_cache:
        pts = list(_points(g))
        for m, dx, dy in _attach.get(g, []):
            if _wide(m) == wide:
                pts += [(x + dx, y + dy) for x, y in _points(m)]
        _pts_cache[key] = pts
    return _pts_cache[key]


def _gap(A, B):
    ax = max(x for x, _ in A)
    bx = min(x for x, _ in B)
    A = [p for p in A if p[0] > ax - 450]
    B = [p for p in B if p[0] < bx + 450]
    # per baris (ember 8 unit): titik paling kanan A dan paling kiri B saja
    ra, rb = {}, {}
    for x, y in A:
        k = int(y // 8)
        if x > ra.get(k, (-1e9,))[0]:
            ra[k] = (x, y)
    for x, y in B:
        k = int(y // 8)
        if x < rb.get(k, (1e9,))[0]:
            rb[k] = (x, y)
    # tumpang-tindih (tinta B di kiri tinta A pada baris yang sama): jarak negatif
    overlap = min((rb[k][0] - ra[k][0] for k in ra if k in rb), default=0)
    if overlap < 0:
        return overlap
    return min(((x1 - x2) ** 2 + (y1 - y2) ** 2) for x1, y1 in ra.values() for x2, y2 in rb.values()) ** 0.5


def ink_gap(left, right, right_dy=0, left_dy=0, dx=0, marks=None, left_marks=True):
    """Jarak terdekat tinta `left` dan `right` yang diletakkan sesudahnya (+dx).
    marks: None (huruf saja), "biasa" atau "lebar" (ikut rarangkén);
    left_marks=False: rarangkén hanya pada `right`."""
    pf = _points if marks is None else (lambda g: _points_marked(g, marks == "lebar"))
    adv = hmtx[left][0] + dx
    A = [(x, y + left_dy) for x, y in (pf(left) if left_marks else _points(left))]
    B = [(x + adv, y + right_dy) for x, y in pf(right)]
    if not A or not B:
        return None
    return _gap(A, B)


bases = [cmap[cp] for cp in CONSONANTS]
_normal = sorted(d for d in (ink_gap(a, b) for a in bases for b in bases) if d is not None)
TARGET = _normal[len(_normal) // 2]     # median jarak antar-huruf biasa


def row_gap(first, second):
    """Jarak mendatar terkecil antara tinta yang berada di ketinggian yang sama."""
    adv = hmtx[first][0]
    ra, rb = {}, {}
    for x, y in _points(first):
        k = int(y // 8)
        ra[k] = max(ra.get(k, -1e9), x)
    for x, y in _points(second):
        k = int(y // 8)
        rb[k] = min(rb.get(k, 1e9), x + adv)
    rows = [rb[k] - ra[k] for k in ra if k in rb]
    return min(rows) if rows else None


def optical(first, second):
    """Geseran X (kerning dasar) untuk `second` sesudah `first`."""
    d = ink_gap(first, second)      # glyph .pas sudah turun di dalam bentuknya
    if d is None:
        return 0
    shift = round(TARGET - d)
    if second.endswith(".pas") and first != low[paneleng]:   # ᮦ turun sejajar pasangan: wajar
        h = row_gap(first, second)
        if h is not None:
            shift = max(shift, round(ALIGN_GAP * TARGET - h))
    return max(-OPTICAL_TIGHTEN, min(OPTICAL_LOOSEN, shift))


def _ink_width(g):
    xs = [x for x, _ in _points(g)]
    return (max(xs) - min(xs)) if xs else 0


def _mark_gap(first, second, m, side, shift, slide=0):
    """Jarak tinta bila rarangkén m menempel pada `second` (R) atau `first` (L);
    `slide` = geseran rarangkén saja ke kanan (hanya R)."""
    owner = second if side == "R" else first
    only = [(dx, dy) for mm, dx, dy in _attach[owner] if mm == m]
    pts_m = list(_points(owner)) + [(x + dx + slide, y + dy) for dx, dy in only for x, y in _points(m)]
    adv = hmtx[first][0] + shift
    A = pts_m if side == "L" else _points(first)
    B = [(x + adv, y) for x, y in (pts_m if side == "R" else _points(second))]
    return _gap(A, B)


def _clear(m):
    return (MARK_CLEAR_WIDE if _wide(m) else MARK_CLEAR) * TARGET


_MEDIAN_W = sorted(_ink_width(cmap[cp]) for cp in CONSONANTS)[len(CONSONANTS) // 2]


def mark_slides(first, second, shift):
    """Geseran rarangkén (ke kanan, menjauhi huruf sebelumnya) yang dibutuhkan
    tiap rarangkén m pada `second`: {m: unit}, dibatasi MARK_SLIDE × lebar huruf."""
    out = {}
    cap = round(MARK_SLIDE * min(_ink_width(second), _MEDIAN_W))
    for m in sorted({m for m, _, _ in _attach.get(second, [])}):
        if _mark_gap(first, second, m, "R", shift) >= _clear(m):
            continue
        s = 4
        while s < cap and _mark_gap(first, second, m, "R", shift, s) < _clear(m):
            s += 4
        out[m] = min(s, cap)
    return out


def mark_corrections(first, second, shift, slides=None, sides=("R", "L")):
    """Koreksi jarak huruf bila rarangkén m benar-benar ada: {(m, "R"|"L"): +unit}.
    R = rarangkén pada `second` (sesudah rarangkén digeser `slides[m]`); L = pada
    `first` (tidak untuk pasangan: huruf sebelum pasangan adalah huruf mati, tanpa
    rarangkén vokal)."""
    out = {}
    slides = slides or {}
    todo = [("R", second)] + ([] if second.endswith(".pas") else [("L", first)])
    for side, owner in todo:
        if side not in sides:
            continue
        for m in sorted({m for m, _, _ in _attach.get(owner, [])}):
            s = slides.get(m, 0) if side == "R" else 0
            if s and _mark_gap(first, second, m, side, shift) >= _clear(m):
                continue      # konteks ini tidak menabrak: rarangkén tetap di tempatnya
            need = _clear(m) - _mark_gap(first, second, m, side, shift, s)
            if need > 0:
                out[(m, side)] = min(400, round(need) + 1)   # boleh melebihi perapatan: rarangkén lebar bisa menabrak walau tanpa kerning
            elif s:
                out[(m, side)] = 0    # cukup rarangkénnya yang bergeser
    return out


# --- 4. GPOS kern optis (huruf biasa dan pasangan)
# Semua ketebalan harus punya struktur aturan yang sama agar bisa digabung
# menjadi font variabel: build_all.py menyatukan kebutuhan koreksi semua
# ketebalan (berkas JSON) lalu membangun ulang dengan daftar gabungan itu.
others = [cmap[cp] for cp in OTHER_LETTERS]
firsts = list(pas) + list(pas.values()) + others
pairs, corrections, slides, shifts = {}, {}, {}, {}
for cp in CONSONANTS:
    ratio = TUCK_EXCEPT.get(cp, TUCK)
    for first in firsts:
        base_tuck = -round(hmtx[first][0] * ratio)
        for second in (pas[cmap[cp]], cmap[cp]):
            shift = optical(first, second)
            shifts[(first, second)] = shift
            x = (base_tuck if second.endswith(".pas") else 0) + shift
            pairs[(first, second)] = (buildValue({"XAdvance": x}), None)
            for m, s in mark_slides(first, second, shift).items():
                slides[(second, m)] = max(slides.get((second, m), 0), s)
# huruf atau pasangan → vokal mandiri / ᮻ ᮼ (tanpa ini jarak sesudah pasangan
# memakai lebar bawaan Noto dan terlalu jauh)
for second in others:
    for first in firsts:
        shift = optical(first, second)
        shifts[(first, second)] = shift
        pairs[(first, second)] = (buildValue({"XAdvance": shift}), None)
        for m, s in mark_slides(first, second, shift).items():
            slides[(second, m)] = max(slides.get((second, m), 0), s)
# panéléng ᮦ (tampil di depan hurufnya) → hurufnya: bawaan Noto sangat tidak
# rata (36–240 unit, ᮦᮔ paling jauh). Samakan dengan jarak huruf biasa; juga
# ᮦ yang turun di pasangan → pasangannya.
for cp in CONSONANTS:
    for first, second in ((paneleng, cmap[cp]), (low[paneleng], pas[cmap[cp]])):
        shift = optical(first, second)
        shifts[(first, second)] = shift
        pairs[(first, second)] = (buildValue({"XAdvance": shift}), None)
        for m, s in mark_slides(first, second, shift).items():
            slides[(second, m)] = max(slides.get((second, m), 0), s)
# pasangan → panéléng suku kata berikutnya (C P.pas ᮦ C2): pasangan sudah
# diselipkan ke kiri, jadi tanpa ini ᮦ menabrak pucuk pasangan
for p_ in pas.values():
    shift = optical(p_, paneleng)
    shifts[(p_, paneleng)] = shift
    pairs[(p_, paneleng)] = (buildValue({"XAdvance": shift}), None)
# o / h / pamaéh yang turun mengikuti pasangan → huruf berikutnya: tanda yang
# turun membuat huruf berikutnya terlalu jauh; samakan dengan jarak bila tanda
# itu tidak turun (jarak bawaan Noto sesudah ᮧ ᮂ ᮪)
for cp in (0x1BA7, 0x1B82, 0x1BAA):
    s_, ls_ = cmap[cp], low[cmap[cp]]
    for second in [cmap[c] for c in CONSONANTS] + others:
        want, d = ink_gap(s_, second), ink_gap(ls_, second)
        shift = max(-OPTICAL_TIGHTEN, min(OPTICAL_LOOSEN, round(want - d)))
        shifts[(ls_, second)] = shift
        pairs[(ls_, second)] = (buildValue({"XAdvance": shift}), None)
        for m, sl_ in mark_slides(ls_, second, shift).items():
            slides[(second, m)] = max(slides.get((second, m), 0), sl_)
# angka ᮰–᮹: jarak bawaan Noto tidak rata (᮵᮷ bertumpuk, ᮱᮹ renggang);
# ratakan ke median jarak antar-angka
digits = [cmap[c] for c in range(0x1BB0, 0x1BBA)]
_dg = sorted(ink_gap(a_, b_) for a_ in digits for b_ in digits)
DIGIT_TARGET = _dg[len(_dg) // 2]
for a_ in digits:
    for b_ in digits:
        shift = max(-OPTICAL_TIGHTEN, min(OPTICAL_LOOSEN, round(DIGIT_TARGET - ink_gap(a_, b_))))
        pairs[(a_, b_)] = (buildValue({"XAdvance": shift}), None)
# koreksi L (rarangkén huruf kiri vs huruf kanan) tidak bergantung pada geseran
left_corr = {}
for (first, second), shift in shifts.items():
    for (m, side), v in mark_corrections(first, second, shift, sides=("L",)).items():
        left_corr[(m, first, second)] = v
# rarangkén hanya boleh bergeser sejauh ruang kosong di kanannya: huruf
# sesudahnya (yang terdekat) tidak boleh jadi lebih dekat dari batas
for (b_, m), want in list(slides.items()):
    s = want
    for c_ in (cmap[cp] for cp in CONSONANTS):
        sh = shifts[(b_, c_)] + left_corr.get((m, b_, c_), 0)
        lim = min(_clear(m), _mark_gap(b_, c_, m, "L", sh))
        if _mark_gap(b_, c_, m, "L", sh, s) >= lim:
            continue
        lo, hi = 0, s            # geseran terbesar yang masih aman: pencarian biner
        while hi - lo > 4:
            mid = (lo + hi) // 2
            if _mark_gap(b_, c_, m, "L", sh, mid) >= lim:
                lo = mid
            else:
                hi = mid
        s = lo
        if s == 0:
            break
    slides[(b_, m)] = s
slides = {k: v for k, v in slides.items() if v > 0}
# rarangkén pada huruf yang sama selalu bergeser sama jauh (di konteks yang
# menabrak); sisanya ditutup dengan menjauhkan huruf
for (m, first, second), v in left_corr.items():
    corrections.setdefault((m, "L"), {})[(first, second)] = v
for (first, second), shift in shifts.items():
    sl = {m: s for (b_, m), s in slides.items() if b_ == second}
    for key, v in mark_corrections(first, second, shift, sl, sides=("R",)).items():
        corrections.setdefault(key, {})[(first, second)] = v
for first in firsts:   # C ᮦ.pas P.pas: ᮦ yang turun menyelip di bawah C
    pairs[(first, low[paneleng])] = (buildValue({"XAdvance": -round(hmtx[first][0] * TUCK)}), None)
glyph_map = {g: i for i, g in enumerate(order)}
gpos.LookupList.Lookup.append(buildLookup(buildPairPosGlyphs(pairs, glyph_map), flags=0x8))
gpos.LookupList.LookupCount = len(gpos.LookupList.Lookup)
kern_lookups = [len(gpos.LookupList.Lookup) - 1]

# kebutuhan koreksi: simpan untuk build_all.py, dan pakai daftar gabungan bila ada
with open(dst + ".koreksi.json", "w") as fh:
    json.dump(sorted([m, side, a_, b_] for (m, side), d in corrections.items() for (a_, b_) in d), fh)
if UNION:
    with open(UNION) as fh:
        for m, side, a_, b_ in json.load(fh):
            corrections.setdefault((m, side), {}).setdefault((a_, b_), 0)

# Koreksi kontekstual: per rarangkén m, lookup ChainContextPos (hanya "melihat"
# rarangkén m lewat mark filtering set) yang menerapkan PairPos koreksi pada
# urutan  first second m  (R) atau  first m second  (L).
gdef_t = f["GDEF"].table
if corrections:
    if not getattr(gdef_t, "MarkGlyphSetsDef", None):
        gdef_t.Version = 0x00010002
        gdef_t.MarkGlyphSetsDef = ot.MarkGlyphSetsDef()
        gdef_t.MarkGlyphSetsDef.MarkSetTableFormat = 1
        gdef_t.MarkGlyphSetsDef.Coverage = []
for (m, side), table in sorted(corrections.items()):
    cov = ot.Coverage()
    cov.glyphs = [m]
    gdef_t.MarkGlyphSetsDef.Coverage.append(cov)
    gdef_t.MarkGlyphSetsDef.MarkSetCount = len(gdef_t.MarkGlyphSetsDef.Coverage)
    set_index = gdef_t.MarkGlyphSetsDef.MarkSetCount - 1
    corr = {k: (buildValue({"XAdvance": v}), None) for k, v in table.items()}
    gpos.LookupList.Lookup.append(buildLookup(buildPairPosGlyphs(corr, glyph_map), flags=0x8))
    corr_index = len(gpos.LookupList.Lookup) - 1
    slide_index = None
    if side == "R":
        # geser rarangkén m saja (XPlacement) pada urutan  second m
        sl = {(b_, m): (None, buildValue({"XPlacement": slides.get((b_, m), 0)}))
              for b_ in sorted({b_ for _, b_ in table})}
        lk_s = buildLookup(buildPairPosGlyphs(sl, glyph_map), flags=0x10, markFilterSet=set_index)
        gpos.LookupList.Lookup.append(lk_s)
        slide_index = len(gpos.LookupList.Lookup) - 1
    st = ot.ChainContextPos()
    st.Format = 1
    by_first = {}
    for (a_, b_) in table:
        by_first.setdefault(a_, []).append(b_)
    st.Coverage = ot.Coverage()
    st.Coverage.glyphs = sorted(by_first, key=glyph_map.get)
    st.ChainPosRuleSet = []
    for a_ in st.Coverage.glyphs:
        rs = ot.ChainPosRuleSet()
        rs.ChainPosRule = []
        for b_ in sorted(by_first[a_], key=glyph_map.get):
            r = ot.ChainPosRule()
            r.Backtrack, r.BacktrackGlyphCount = [], 0
            r.Input = [b_, m] if side == "R" else [m, b_]
            r.InputGlyphCount = 3
            r.LookAhead, r.LookAheadGlyphCount = [], 0
            rec = ot.PosLookupRecord()
            rec.SequenceIndex, rec.LookupListIndex = 0, corr_index
            r.PosLookupRecord = [rec]
            if slide_index is not None:
                rec2 = ot.PosLookupRecord()
                rec2.SequenceIndex, rec2.LookupListIndex = 1, slide_index
                r.PosLookupRecord.append(rec2)
            r.PosCount = len(r.PosLookupRecord)
            rs.ChainPosRule.append(r)
        rs.ChainPosRuleCount = len(rs.ChainPosRule)
        st.ChainPosRuleSet.append(rs)
    st.ChainPosRuleSetCount = len(st.ChainPosRuleSet)
    lk = ot.Lookup()
    lk.LookupType, lk.LookupFlag = 8, 0x10
    lk.MarkFilteringSet = set_index
    lk.SubTable, lk.SubTableCount = [st], 1
    gpos.LookupList.Lookup.append(lk)
    kern_lookups.append(len(gpos.LookupList.Lookup) - 1)
gpos.LookupList.LookupCount = len(gpos.LookupList.Lookup)

# Pamingkal ᮡ menjorok ke kanan; ᮦ sesudahnya (mis. ᮞᮡᮔᮦ) hampir menempel
# (jarak 16 unit; di HarfBuzz malah bertumpuk karena lebar mark dijadikan 0). Beri jarak seperti antarhuruf biasa. Lookup terpisah tanpa
# IgnoreMarks karena pamingkal ber-kelas mark di GDEF.
pamingkal = cmap[0x1BA1]
# HarfBuzz (Chrome, VSCodium) membuat lebar glyph ber-kelas mark menjadi 0,
# sedangkan CoreText (TextEdit, Notes) memakai lebar aslinya (212). Jadikan
# pamingkal kelas base agar lebarnya sama di kedua mesin.
for g in order:   # termasuk ligatur pamingkal + rarangkén (mis. ᮡᮥ)
    if g.startswith(pamingkal):
        gdef.GlyphClassDef.classDefs[g] = 1
# Noto 2.005+ menambah lebar pamingkal lewat GPOS SinglePos (XAdvance +212 di
# fitur mark) untuk mengganti lebar mark yang dinolkan HarfBuzz. Karena di sini
# pamingkal sudah kelas base, tambahan itu membuat lebarnya dobel: nolkan.
for lk in gpos.LookupList.Lookup:
    if lk.LookupType != 1:
        continue
    for st in lk.SubTable:
        vals = [st.Value] * len(st.Coverage.glyphs) if st.Format == 1 else st.Value
        for g, v in zip(st.Coverage.glyphs, vals):
            if g.startswith(pamingkal) and getattr(v, "XAdvance", 0):
                if st.Format == 1:   # nilai bersama: pisahkan dulu
                    st.Format, st.Value = 2, [deepcopy(st.Value) for _ in st.Coverage.glyphs]
                    st.ValueCount = len(st.Value)
                    v = st.Value[st.Coverage.glyphs.index(g)]
                v.XAdvance = 0
jarak = {(g, paneleng): (buildValue({"XAdvance": PAMINGKAL_GAP}), None) for g in order if g.startswith(pamingkal)}
gpos.LookupList.Lookup.append(buildLookup(buildPairPosGlyphs(jarak, glyph_map), flags=0))
gpos.LookupList.LookupCount = len(gpos.LookupList.Lookup)
kern_lookups.append(len(gpos.LookupList.Lookup) - 1)
add_feature(gpos, "kern", kern_lookups)

# --- 5. tinggi baris
f["hhea"].descent = -DESCENT
f["OS/2"].usWinDescent = DESCENT
f["OS/2"].sTypoDescender = -DESCENT

# --- 6. nama font (OFL: font turunan wajib berganti nama)
# Regular/Bold: keluarga "Sunda Pasangan" (gaya RIBBI). Medium/SemiBold: keluarga
# lama "Sunda Pasangan Medium" + nama keluarga tipografis (16/17) "Sunda Pasangan",
# supaya keempatnya tampil sebagai satu keluarga di menu font.
weight = WEIGHTS[STYLE]
ribbi = STYLE in ("Regular", "Bold")
name_tbl = f["name"]
for nid in (1, 2, 3, 4, 6, 7, 16, 17, 25):
    name_tbl.removeNames(nameID=nid)
name_tbl.names = [n for n in name_tbl.names if n.nameID < 256]   # sisa nama sumbu/instance font variabel
def setn(text, nid):
    name_tbl.setName(text, nid, 3, 1, 0x409)
setn(FAMILY if ribbi else f"{FAMILY} {STYLE}", 1)
setn(STYLE if ribbi else "Regular", 2)
setn(f"{VERSION};{PS_NAME}", 3)
setn(f"{FAMILY} {STYLE}", 4)
setn(f"Version {VERSION}; berbasis Noto Sans Sundanese {src_version}", 5)
setn(PS_NAME, 6)
if not ribbi:
    setn(FAMILY, 16)
    setn(STYLE, 17)
setn(f"{src_copyright.rstrip('.')}. Pasangan modifications Copyright 2026 Mahesa Muhammad Elba.", 0)
setn("Mahesa Muhammad Elba", 9)   # designer (modifikasi)
os2 = f["OS/2"]
os2.usWeightClass = weight
os2.fsSelection = (os2.fsSelection & ~0b1100001) | (0b100000 if STYLE == "Bold" else 0b1000000 if ribbi else 0)
f["head"].macStyle = 1 if STYLE == "Bold" else 0
f["head"].fontRevision = float(VERSION)
for t in ("STAT", "fvar", "avar", "gvar", "HVAR", "MVAR"):
    if t in f:
        del f[t]

f.save(dst)
_shifts = [v[0].XAdvance for k, v in pairs.items() if getattr(v[0], "XAdvance", 0)]
_ncorr = sum(len(t) for t in corrections.values())
print(f"{dst} ({STYLE} {weight}): {len(pas)} pasangan, turun {DROP} ({DROP / LETTER_H:.2f} tinggi huruf); "
      f"kerning optis: target {TARGET:.0f}, {len(_shifts)} pasangan huruf digeser "
      f"(rapat s.d. {min(_shifts, default=0)}, longgar s.d. {max(_shifts, default=0)}); "
      f"{_ncorr} koreksi rarangkén dalam {len(corrections)} lookup kontekstual; "
      f"{sum(1 for v in slides.values() if v)} rarangkén digeser (s.d. {max(slides.values(), default=0)})")

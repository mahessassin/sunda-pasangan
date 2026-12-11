"""Gabungkan keempat ketebalan statis Sunda Pasangan menjadi satu font variabel
(sumbu wght 400–700): SundaPasanganVariable.ttf — dipakai untuk web.

Pakai:  python build_variable.py [folder berisi SundaPasangan-*.ttf] [keluaran.ttf]
"""
import os
import sys

from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, InstanceDescriptor, SourceDescriptor
from fontTools.ttLib import TTFont
from fontTools import varLib

here = os.path.dirname(os.path.abspath(__file__))
folder = sys.argv[1] if len(sys.argv) > 1 else here
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, "SundaPasanganVariable.ttf")
weights = {"Regular": 400, "Medium": 500, "SemiBold": 600, "Bold": 700}

ds = DesignSpaceDocument()
ax = AxisDescriptor()
ax.tag, ax.name, ax.minimum, ax.default, ax.maximum = "wght", "Weight", 400, 400, 700
ds.addAxis(ax)
for style, w in weights.items():
    src = SourceDescriptor()
    src.path = os.path.join(folder, f"SundaPasangan-{style}.ttf")
    src.location = {"Weight": w}
    src.styleName = style
    ds.addSource(src)
    inst = InstanceDescriptor()
    inst.familyName, inst.styleName, inst.location = "Sunda Pasangan", style, {"Weight": w}
    ds.addInstance(inst)

vf, _, _ = varLib.build(ds)
name = vf["name"]
for nid in (1, 2, 3, 4, 6, 16, 17):
    name.removeNames(nameID=nid)
version = f"{vf['head'].fontRevision:.3f}"
name.setName("Sunda Pasangan", 1, 3, 1, 0x409)
name.setName("Regular", 2, 3, 1, 0x409)
name.setName(f"{version};SundaPasangan-Variable", 3, 3, 1, 0x409)
name.setName("Sunda Pasangan", 4, 3, 1, 0x409)
name.setName("SundaPasangan-Variable", 6, 3, 1, 0x409)
vf.save(out)
print(out, "sumbu", [(a.axisTag, a.minValue, a.maxValue) for a in vf["fvar"].axes],
      "instance", [name.getDebugName(i.subfamilyNameID) for i in vf["fvar"].instances])

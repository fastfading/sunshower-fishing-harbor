# -*- coding: utf-8 -*-
"""Render selected cameras from the saved .blend (for previews or final stills).
Usage: blender -b sunshower_fishing_harbor.blend -P scripts/render_only.py -- [keys...] [--final]
Keys: hero market pier lighthouse boats overview. Without --final renders low-sample previews into previews/.
"""
import sys, os, bpy
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
final = "--final" in args
args = [a for a in args if not a.startswith("--")]
import sh_08_render as RD
if final:
    RD.render_final_all(which=args or None)
else:
    keys = args or ["hero"]
    for key in keys:
        cam = bpy.data.objects.get(RD.CAM_DEFS[key][0])
        if cam is None:
            print("missing cam", key); continue
        RD.render_shot(cam, ROOT + "/previews/%s_preview.png" % key, w=960, h=600, samples=24)

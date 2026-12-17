# -*- coding: utf-8 -*-
"""Build the complete Sunshower Fishing Harbor scene from scratch."""
import sys, os, time, importlib
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (ROOT, os.path.join(ROOT, "scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)
import bpy
import blender_kit as k
import sh_helpers as H

def run_build(save=True):
    t0 = time.time()
    importlib.reload(H)
    k.reset_scene()
    H._COLLS.clear()
    H.MATS.clear()
    H.init_materials()
    import sh_01_harbor_base as B
    import sh_02_market as MK
    import sh_03_town as TW
    import sh_04_lighthouse as LH
    import sh_05_boats as BT
    import sh_06_props_people as PP
    import sh_07_weather as WX
    import sh_08_render as RD
    for m in (B, MK, TW, LH, BT, PP, WX, RD):
        importlib.reload(m)
    print("[BUILD] scene reset + materials", round(time.time() - t0, 2))
    def step(label, fn):
        ts = time.time(); fn(); print("[BUILD] %-28s %6.2fs  objects=%d" % (label, time.time() - ts, len(bpy.data.objects)))
    step("harbor base", B.build_harbor_base)
    step("fish market", MK.build_market)
    step("town buildings", TW.build_town)
    step("town environment", TW.build_town_environment)
    step("lighthouse + beacon", LH.build_lighthouse_module)
    step("boats + buoys", BT.build_boats_module)
    step("props + people + gulls", PP.build_props_people_module)
    step("rainbow + rain", WX.build_weather_module)
    cams = RD.build_render_scene(save=save)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    tris = 0
    for o in meshes:
        try:
            o.data.calc_loop_triangles(); tris += len(o.data.loop_triangles)
        except Exception:
            pass
    print("[BUILD] DONE in %.2fs | objects=%d meshes=%d materials=%d approx_tris=%d lights=%d cams=%d" % (
        time.time() - t0, len(bpy.data.objects), len(meshes), len(bpy.data.materials), tris,
        len([o for o in bpy.data.objects if o.type == 'LIGHT']), len([o for o in bpy.data.objects if o.type == 'CAMERA'])))
    return cams

if __name__ == "__main__":
    import sh_08_render as RD
    run_build(save=True)
    if os.environ.get("SH_RENDER", "0") == "1":
        RD.render_final_all()
    elif os.environ.get("SH_PREVIEW", "0") == "1":
        RD.render_shot(bpy.data.objects["CAM_Hero"], ROOT + "/previews/hero_preview.png", w=1280, h=800, samples=32)

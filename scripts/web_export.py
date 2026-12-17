# -*- coding: utf-8 -*-
"""Create a lightweight, web-friendly GLB from sunshower_fishing_harbor.blend.
Run:  blender -b sunshower_fishing_harbor.blend -P scripts/web_export.py
- joins ~660 meshes into ~25 logical groups and decimates to a web-friendly budget
- replaces procedural shaders with simple PBR/emissive materials glTF understands
- boats & flying gulls keep an origin at their bounding-box centre so the viewer can bob them
- excludes weather mesh (rain/rainbow/ripples are rebuilt at runtime in Three.js)
"""
import bpy, os, sys, time, math
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VARIANT = os.environ.get("SH_WEB_VARIANT", "desktop").strip().lower()
RAW_GLB = os.path.join(ROOT, "web", "_raw_mobile.glb" if VARIANT == "mobile" else "_raw_scene.glb")
os.makedirs(os.path.join(ROOT, "web"), exist_ok=True)

def s2l(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

# procedural materials whose real look lives in Blender node graphs (sRGB colours here)
OVERRIDES = {
    "MAT_SeaWater":        dict(base=(0.05, 0.22, 0.25), rough=0.08, metal=0.05),
    "MAT_QuayStone":       dict(base=(0.47, 0.43, 0.37), rough=0.36, metal=0.03),
    "MAT_QuayWall":        dict(base=(0.36, 0.33, 0.28), rough=0.52, metal=0.0),
    "MAT_TerrainGrass":    dict(base=(0.33, 0.42, 0.17), rough=0.86, metal=0.0),
    "MAT_WoodPier":        dict(base=(0.48, 0.33, 0.19), rough=0.36, metal=0.0),
    "MAT_WoodDockDark":    dict(base=(0.20, 0.12, 0.07), rough=0.42, metal=0.0),
    "MAT_WoodLight":       dict(base=(0.64, 0.47, 0.28), rough=0.38, metal=0.0),
    "MAT_WoodTeal":        dict(base=(0.07, 0.29, 0.31), rough=0.40, metal=0.0),
    "MAT_WoodCream":       dict(base=(0.78, 0.71, 0.56), rough=0.46, metal=0.0),
    "MAT_WoodRed":         dict(base=(0.52, 0.14, 0.09), rough=0.40, metal=0.0),
    "MAT_WoodBlue":        dict(base=(0.09, 0.23, 0.39), rough=0.42, metal=0.0),
    "MAT_RoofTin":         dict(base=(0.44, 0.30, 0.19), rough=0.48, metal=0.0),
    "MAT_RoofRust":        dict(base=(0.52, 0.24, 0.12), rough=0.50, metal=0.0),
    "MAT_RoofTerracotta":  dict(base=(0.68, 0.30, 0.14), rough=0.46, metal=0.0),
    "MAT_RoofRed":         dict(base=(0.70, 0.19, 0.11), rough=0.45, metal=0.0),
    "MAT_RoofSlate":       dict(base=(0.20, 0.26, 0.32), rough=0.48, metal=0.0),
    "MAT_RoofTeal":        dict(base=(0.07, 0.36, 0.37), rough=0.45, metal=0.0),
    "MAT_RoofBrown":       dict(base=(0.31, 0.19, 0.11), rough=0.48, metal=0.0),
    "MAT_BarrelWood":      dict(base=(0.35, 0.22, 0.12), rough=0.42, metal=0.0),
    "MAT_BoatDeck":        dict(base=(0.55, 0.41, 0.25), rough=0.44, metal=0.0),
    "MAT_FarRidge":        dict(base=(0.35, 0.47, 0.50), rough=0.92, metal=0.0),
}

def build_web_material(orig):
    short = orig.name[4:] if orig.name.startswith("MAT_") else orig.name
    name = "WEB_" + short
    wm = bpy.data.materials.get(name)
    if wm is not None:
        return wm
    base = (0.60, 0.60, 0.60, 1.0); rough = 0.5; metal = 0.0; alpha = 1.0
    emit = (0.0, 0.0, 0.0); estr = 0.0
    if orig.use_nodes:
        for nd in orig.node_tree.nodes:
            if nd.type == 'BSDF_PRINCIPLED':
                bc = nd.inputs.get('Base Color')
                if bc is not None:
                    try: base = tuple(bc.default_value[:3]) + (1.0,)
                    except Exception: pass
                rough = float(nd.inputs['Roughness'].default_value)
                metal = float(nd.inputs['Metallic'].default_value)
                try: alpha = float(nd.inputs['Alpha'].default_value)
                except Exception: alpha = 1.0
                em = nd.inputs.get('Emission Color'); es = nd.inputs.get('Emission Strength')
                if em is not None and es is not None:
                    emit = tuple(em.default_value[:3]); estr = float(es.default_value)
                break
    ov = OVERRIDES.get(orig.name)
    if ov:
        base = tuple(s2l(c) for c in ov['base']) + (1.0,)
        rough = ov['rough']; metal = ov.get('metal', 0.0)
        emit = (0.0, 0.0, 0.0); estr = 0.0
    # glass / clear umbrella: force transparency
    if short in ('Glass', 'GlassClear'):
        rough = 0.05
        base = (base[0], base[1], base[2], 1.0)
        alpha = 0.14 if short == 'Glass' else 0.10
    elif short == 'UmbrellaClear':
        rough = 0.06
        alpha = 0.36
    if estr > 0.01:
        # keep emission, slightly darken base so emissive parts read like light sources
        base = (base[0] * 0.25, base[1] * 0.25, base[2] * 0.25, 1.0)
        alpha = 1.0
    wm = bpy.data.materials.new(name)
    wm.use_nodes = True
    nt = wm.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = base
    b.inputs['Roughness'].default_value = max(0.02, min(1.0, rough))
    b.inputs['Metallic'].default_value = max(0.0, min(1.0, metal))
    b.inputs['IOR'].default_value = 1.45
    if alpha < 0.995:
        b.inputs['Alpha'].default_value = float(alpha)
        try: wm.surface_render_method = 'BLENDED'
        except Exception: pass
        try: wm.blend_method = 'BLEND'
        except Exception: pass
    if estr > 0.01:
        b.inputs['Emission Color'].default_value = (emit[0], emit[1], emit[2], 1.0)
        b.inputs['Emission Strength'].default_value = float(estr)
    wm.use_backface_culling = False
    wm.diffuse_color = (base[0], base[1], base[2], float(alpha))
    return wm

GROUPS = [
    ("Terrain_Quay",    ["01_Terrain"], 1.0),
    ("Breakwaters",     ["02_Breakwaters"], 0.34),
    ("Pier",            ["03_Pier"], 0.45),
    ("Market",          ["04_Market"], 0.38),
    ("Market_Goods",    ["05_Market_Goods"], 0.23),
    ("Town_Buildings",  ["06_Town_Buildings"], 0.22),
    ("Town_Landmarks",  ["07_Town_Landmarks"], 0.46),
    ("Lighthouse",      ["08_Lighthouse"], 0.42),
    ("Vegetation",      ["09_Vegetation"], 0.24),
    ("People",          ["10_People"], 0.3),
    ("Gulls_Perched",   ["11_Seagulls_Static"], 0.5),
    ("Quay_Props",      ["12_Quay_Props"], 0.32),
    ("Boat_Trawler",    ["20_Boat_Trawler"], 0.42),
    ("Boat_Red",        ["21_Boat_Red"], 0.42),
    ("Boat_Teal",       ["22_Boat_Teal"], 0.42),
    ("Boat_Orange",     ["23_Boat_Orange"], 0.42),
    ("Boat_Yellow",     ["24_Boat_Yellow"], 0.42),
    ("Boat_Blue",       ["25_Boat_Blue"], 0.42),
    ("Boat_Coral",      ["25b_Boat_Coral"], 0.42),
    ("Boat_Far",        ["26_Boat_Far"], 0.42),
    ("Gulls_FlyA",      ["27_Gulls_FlyA"], 0.5),
    ("Gulls_FlyB",      ["28_Gulls_FlyB"], 0.5),
    ("Sea_Buoys",       ["29_Sea_Buoys"], 0.4),
    ("Sea",             ["30_Sea"], 1.0),
    ("SeaFoam",         ["31_SeaFoam"], 0.5),
]

# Mobile / low-power variant: much lighter geometry, same logical groups & materials.
MOBILE_RATIOS = {
    "Terrain_Quay": 0.80, "Breakwaters": 0.18, "Pier": 0.28, "Market": 0.18,
    "Market_Goods": 0.085, "Town_Buildings": 0.09, "Town_Landmarks": 0.34,
    "Lighthouse": 0.22, "Vegetation": 0.10, "People": 0.16, "Gulls_Perched": 0.30,
    "Quay_Props": 0.13,
    "Boat_Trawler": 0.18, "Boat_Red": 0.18, "Boat_Teal": 0.22, "Boat_Orange": 0.20,
    "Boat_Yellow": 0.20, "Boat_Blue": 0.20, "Boat_Coral": 0.20, "Boat_Far": 0.22,
    "Gulls_FlyA": 0.35, "Gulls_FlyB": 0.35, "Sea_Buoys": 0.25, "Sea": 1.0, "SeaFoam": 0.35,
}
if VARIANT == "mobile":
    GROUPS = [(n, c, MOBILE_RATIOS.get(n, r)) for n, c, r in GROUPS]

def main():
    t0 = time.time()
    scene = bpy.context.scene
    try:
        if bpy.context.object and bpy.context.object.mode != 'OBJECT':
            bpy.ops.object.mode_set(mode='OBJECT')
    except Exception:
        pass
    for c in scene.collection.children_recursive:
        try:
            c.hide_select = False; c.hide_viewport = False
        except Exception:
            pass
    # remove weather-only meshes (rebuilt at runtime)
    for o in list(bpy.data.objects):
        if o.type != 'MESH':
            continue
        cname = o.users_collection[0].name if o.users_collection else ""
        if cname == "16_Weather" or o.name.startswith("Rain_") or o.name.startswith("Rainbow_") or o.name.startswith("Rainbow"):
            bpy.data.objects.remove(o, do_unlink=True)
    # map materials -> web materials
    mapping = {}
    mesh_objs = [o for o in bpy.data.objects if o.type == 'MESH']
    for o in mesh_objs:
        me = o.data
        for i, mat in enumerate(list(me.materials)):
            if mat is None:
                continue
            if mat.name not in mapping:
                mapping[mat.name] = build_web_material(mat)
            me.materials[i] = mapping[mat.name]
    print("[WEB] variant:", VARIANT, "mapped materials:", len(mapping))
    final_objs = []
    for gname, colls, ratio in GROUPS:
        collset = set(colls)
        objs = [o for o in bpy.data.objects if o.type == 'MESH' and o.users_collection and o.users_collection[0].name in collset]
        if not objs:
            print("[WEB] empty group", gname); continue
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs:
            o.hide_set(False); o.hide_viewport = False; o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        try:
            bpy.ops.object.join()
        except Exception as e:
            print("[WEB] join failed", gname, e); continue
        j = bpy.context.view_layer.objects.active
        j.name = "WEB_" + gname
        j.data.name = "WEB_" + gname
        j.modifiers.clear()
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        if ratio < 0.999:
            mod = j.modifiers.new("DecimateWeb", 'DECIMATE')
            mod.decimate_type = 'COLLAPSE'; mod.ratio = ratio; mod.use_collapse_triangulate = True
            try: mod.use_symmetry = False
            except Exception: pass
            bpy.ops.object.modifier_apply(modifier=mod.name)
        if gname.startswith("Boat_") or gname.startswith("Gulls_"):
            bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
        try:
            j.data.calc_loop_triangles(); tris = len(j.data.loop_triangles)
        except Exception:
            tris = len(j.data.polygons)
        print("[WEB] group %-16s objs=%4d tris=%6d mats=%3d loc=(%.1f,%.1f,%.1f)" % (gname, len(objs), tris, len(j.data.materials), j.location.x, j.location.y, j.location.z))
        final_objs.append(j)
    keep = set(o.name for o in final_objs)
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and o.name not in keep:
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in final_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = final_objs[0]
    total_tris = 0
    for o in final_objs:
        try:
            o.data.calc_loop_triangles(); total_tris += len(o.data.loop_triangles)
        except Exception:
            total_tris += len(o.data.polygons)
    print("[WEB] export objects=%d total_tris=%d" % (len(final_objs), total_tris))
    kwargs = dict(
        filepath=RAW_GLB, export_format='GLB', use_selection=True, export_apply=True,
        export_materials='EXPORT', export_cameras=False, export_lights=False,
        export_animations=False, export_extras=False, export_yup=True,
        export_texcoords=False, export_tangents=False,
        export_normals=True, export_skins=False, export_morph=False,
    )
    try:
        bpy.ops.export_scene.gltf(**kwargs)
    except TypeError as e:
        print("[WEB] exporter arg warning:", e)
        bpy.ops.export_scene.gltf(filepath=RAW_GLB, export_format='GLB', use_selection=True, export_apply=True, export_materials='EXPORT', export_yup=True)
    print("[WEB] raw glb:", RAW_GLB, round(os.path.getsize(RAW_GLB) / 1024 / 1024, 2), "MB", "in", round(time.time() - t0, 1), "s")

if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""Shared helpers + material library for the Rainy Night Convenience Store scene."""
import bpy, bmesh, math, random, os, sys
from math import radians, sin, cos, pi
from mathutils import Vector, Matrix, Euler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
if os.path.join(ROOT, "scripts") not in sys.path:
    sys.path.insert(0, os.path.join(ROOT, "scripts"))

import blender_kit as k

# ------------------------------------------------------------------
#  Layout constants (metres, +Y north, +X east, +Z up)
# ------------------------------------------------------------------
SW_Z = 0.16            # sidewalk top
FLOOR_Z = 0.22         # store interior floor top
SX0, SX1 = -10.4, 2.8  # store footprint X
SY0, SY1 = -2.2, 6.8   # store footprint Y
CEIL_Z = 3.62
EAVE_Z = 4.06
PARAPET_Z = 4.62

# Roads: East-West road (Road A) and North-South road (Road B)
EW_Y0, EW_Y1 = -13.6, -6.0       # carriageway Y range
NS_X0, NS_X1 = 6.0, 13.6         # carriageway X range
EW_XMIN, EW_XMAX = -34.0, 38.0
NS_YMIN, NS_YMAX = -38.0, 34.0
EW_MID = (EW_Y0 + EW_Y1) / 2.0   # -9.8
NS_MID = (NS_X0 + NS_X1) / 2.0   # 9.8

MATS = {}
_COLLS = {}
_LOGS = []

def log(*a):
    s = " ".join(str(x) for x in a)
    _LOGS.append(s)
    print("[NM]", s)

def get_coll(name):
    if isinstance(name, bpy.types.Collection):
        return name
    if name in _COLLS:
        return _COLLS[name]
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    _COLLS[name] = c
    return c

def purge_collections(prefix_list):
    for c in list(bpy.data.collections):
        if c.name in prefix_list:
            for o in list(c.objects):
                try: bpy.data.objects.remove(o, do_unlink=True)
                except Exception: pass
            try: bpy.data.collections.remove(c)
            except Exception: pass
    for n in prefix_list:
        _COLLS.pop(n, None)

# ------------------------------------------------------------------
#  Material helpers
# ------------------------------------------------------------------
def rgb_lin(rgb):
    return k.col(*rgb)

def new_mat(name, base=(0.8, 0.8, 0.8), rough=0.45, metal=0.0, emit=None, strength=0.0,
            alpha=1.0, coat=0.0, coat_rough=0.04, trans=0.0, ior=1.45, spec=0.5):
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*rgb_lin(base), 1.0)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['IOR'].default_value = ior
    b.inputs['Specular IOR Level'].default_value = spec
    if coat > 0:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = coat_rough
    if trans > 0:
        b.inputs['Transmission Weight'].default_value = trans
    if alpha < 1.0:
        b.inputs['Alpha'].default_value = alpha
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    if emit is not None:
        b.inputs['Emission Color'].default_value = (*rgb_lin(emit), 1.0)
        b.inputs['Emission Strength'].default_value = strength
    show = emit if (emit is not None and strength > 0) else base
    m.diffuse_color = (*rgb_lin(show), alpha)
    m.metallic = metal
    m.roughness = rough
    return m

def emit_mat(name, rgb, strength=5.0):
    return new_mat(name, base=rgb, rough=0.3, emit=rgb, strength=strength)

def pmat(name, rgb, rough=0.42, metal=0.0, coat=0.25):
    """Product / prop plastic-style coloured material."""
    if name in MATS:
        return MATS[name]
    m = new_mat(name, base=rgb, rough=rough, metal=metal, coat=coat, coat_rough=0.12)
    MATS[name] = m
    return m

def col_mat(name, rgb, rough=0.45, metal=0.0, coat=0.2):
    if name in MATS:
        return MATS[name]
    m = new_mat(name, base=rgb, rough=rough, metal=metal, coat=coat, coat_rough=0.1)
    MATS[name] = m
    return m

def make_wet_asphalt():
    m = bpy.data.materials.new("MAT_WetAsphalt")
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tc = nt.nodes.new("ShaderNodeTexCoord")
    # large-scale wetness variation (puddly films)
    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.noise_dimensions = '3D'
    n1.inputs['Scale'].default_value = 0.22
    n1.inputs['Detail'].default_value = 4.0
    n1.inputs['Roughness'].default_value = 0.6
    nt.links.new(tc.outputs['Object'], n1.inputs['Vector'])
    r1 = nt.nodes.new("ShaderNodeValToRGB")
    r1.color_ramp.elements[0].position = 0.36
    r1.color_ramp.elements[0].color = (0.025, 0.025, 0.03, 1)
    r1.color_ramp.elements[1].position = 0.66
    r1.color_ramp.elements[1].color = (0.26, 0.26, 0.28, 1)
    nt.links.new(n1.outputs['Fac'], r1.inputs['Fac'])
    nt.links.new(r1.outputs['Color'], b.inputs['Roughness'])
    # base colour grain
    n3 = nt.nodes.new("ShaderNodeTexNoise"); n3.noise_dimensions = '3D'
    n3.inputs['Scale'].default_value = 1.6
    n3.inputs['Detail'].default_value = 3.0
    nt.links.new(tc.outputs['Object'], n3.inputs['Vector'])
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.3
    cr.color_ramp.elements[0].color = (0.006, 0.007, 0.010, 1)
    cr.color_ramp.elements[1].position = 0.8
    cr.color_ramp.elements[1].color = (0.022, 0.025, 0.032, 1)
    nt.links.new(n3.outputs['Fac'], cr.inputs['Fac'])
    nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    # micro bump from fine noise
    n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.noise_dimensions = '3D'
    n2.inputs['Scale'].default_value = 34.0
    n2.inputs['Detail'].default_value = 3.0
    n2.inputs['Roughness'].default_value = 0.7
    nt.links.new(tc.outputs['Object'], n2.inputs['Vector'])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs['Strength'].default_value = 0.18
    bump.inputs['Distance'].default_value = 0.012
    nt.links.new(n2.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Metallic'].default_value = 0.0
    b.inputs['IOR'].default_value = 1.46
    b.inputs['Specular IOR Level'].default_value = 0.55
    b.inputs['Coat Weight'].default_value = 0.75
    b.inputs['Coat Roughness'].default_value = 0.06
    m.diffuse_color = (0.02, 0.022, 0.028, 1)
    return m

def make_wet_sidewalk():
    m = bpy.data.materials.new("MAT_WetSidewalk")
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tc = nt.nodes.new("ShaderNodeTexCoord")
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset = 0.5
    br.inputs['Color1'].default_value = (0.095, 0.10, 0.105, 1)
    br.inputs['Color2'].default_value = (0.12, 0.125, 0.13, 1)
    br.inputs['Mortar'].default_value = (0.025, 0.026, 0.03, 1)
    br.inputs['Scale'].default_value = 1.0
    br.inputs['Mortar Size'].default_value = 0.012
    br.inputs['Mortar Smooth'].default_value = 0.15
    br.inputs['Brick Width'].default_value = 1.0
    br.inputs['Row Height'].default_value = 0.5
    nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
    nt.links.new(br.outputs['Color'], b.inputs['Base Color'])
    n = nt.nodes.new("ShaderNodeTexNoise"); n.noise_dimensions = '3D'
    n.inputs['Scale'].default_value = 0.35
    n.inputs['Detail'].default_value = 3.0
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    rr = nt.nodes.new("ShaderNodeValToRGB")
    rr.color_ramp.elements[0].position = 0.35
    rr.color_ramp.elements[0].color = (0.07, 0.07, 0.08, 1)
    rr.color_ramp.elements[1].position = 0.7
    rr.color_ramp.elements[1].color = (0.36, 0.36, 0.38, 1)
    nt.links.new(n.outputs['Fac'], rr.inputs['Fac'])
    nt.links.new(rr.outputs['Color'], b.inputs['Roughness'])
    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs['Scale'].default_value = 55.0
    n2.inputs['Detail'].default_value = 2.0
    nt.links.new(tc.outputs['Object'], n2.inputs['Vector'])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs['Strength'].default_value = 0.12
    bump.inputs['Distance'].default_value = 0.008
    nt.links.new(n2.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Coat Weight'].default_value = 0.55
    b.inputs['Coat Roughness'].default_value = 0.08
    m.diffuse_color = (0.1, 0.105, 0.11, 1)
    return m

def make_floor_tile():
    m = bpy.data.materials.new("MAT_StoreFloorTile")
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs['Scale'].default_value = (1.65, 1.65, 1.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    ck = nt.nodes.new("ShaderNodeTexChecker")
    ck.inputs['Color1'].default_value = (0.58, 0.55, 0.50, 1)
    ck.inputs['Color2'].default_value = (0.42, 0.49, 0.48, 1)
    ck.inputs['Scale'].default_value = 1.0
    nt.links.new(mp.outputs['Vector'], ck.inputs['Vector'])
    nt.links.new(ck.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.25
    b.inputs['Coat Weight'].default_value = 0.22
    b.inputs['Coat Roughness'].default_value = 0.08
    m.diffuse_color = (0.5, 0.52, 0.5, 1)
    return m

def make_wood(name, c1=(0.38, 0.23, 0.12), c2=(0.58, 0.39, 0.22)):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs['Scale'].default_value = (1.0, 9.0, 1.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs['Scale'].default_value = 3.0; n.inputs['Detail'].default_value = 4.0
    nt.links.new(mp.outputs['Vector'], n.inputs['Vector'])
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position = 0.3; r.color_ramp.elements[0].color = (*c1, 1)
    r.color_ramp.elements[1].position = 0.75; r.color_ramp.elements[1].color = (*c2, 1)
    nt.links.new(n.outputs['Fac'], r.inputs['Fac']); nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.3; b.inputs['Coat Weight'].default_value = 0.35
    return m

def init_materials():
    MATS.clear()
    # ground
    MATS['asphalt'] = make_wet_asphalt()
    MATS['sidewalk'] = make_wet_sidewalk()
    MATS['curb'] = new_mat("MAT_Curb", (0.25, 0.26, 0.27), 0.38, coat=0.5, coat_rough=0.08)
    MATS['curb_dark'] = new_mat("MAT_CurbDark", (0.13, 0.14, 0.15), 0.42, coat=0.4)
    MATS['road_white'] = new_mat("MAT_RoadWhite", (0.78, 0.79, 0.76), 0.32, coat=0.5, coat_rough=0.08)
    MATS['road_yellow'] = new_mat("MAT_RoadYellow", (0.92, 0.62, 0.06), 0.32, coat=0.5, coat_rough=0.08)
    MATS['road_dim'] = new_mat("MAT_RoadStain", (0.03, 0.032, 0.038), 0.35, coat=0.5)
    MATS['puddle'] = new_mat("MAT_Puddle", (0.012, 0.016, 0.024), 0.015, coat=1.0, coat_rough=0.01, ior=1.333, spec=0.8)
    MATS['metal_dark'] = new_mat("MAT_MetalDark", (0.045, 0.05, 0.055), 0.32, metal=0.75, coat=0.3)
    MATS['metal_black'] = new_mat("MAT_MetalBlack", (0.012, 0.013, 0.015), 0.35, metal=0.5)
    MATS['steel'] = new_mat("MAT_Steel", (0.62, 0.66, 0.68), 0.22, metal=0.95, coat=0.2)
    MATS['steel_dull'] = new_mat("MAT_SteelDull", (0.36, 0.39, 0.41), 0.38, metal=0.85)
    MATS['white_plastic'] = new_mat("MAT_WhitePlastic", (0.86, 0.86, 0.83), 0.38, coat=0.25)
    MATS['black_plastic'] = new_mat("MAT_BlackPlastic", (0.025, 0.027, 0.03), 0.42, coat=0.15)
    MATS['rubber'] = new_mat("MAT_Rubber", (0.015, 0.016, 0.018), 0.72)
    # store palette
    MATS['wall_ext'] = new_mat("MAT_StoreWallExt", (0.035, 0.095, 0.105), 0.42, coat=0.35, coat_rough=0.1)
    MATS['wall_ext_panel'] = new_mat("MAT_StoreWallPanel", (0.05, 0.13, 0.14), 0.38, coat=0.35)
    MATS['trim'] = new_mat("MAT_Trim", (0.025, 0.048, 0.052), 0.3, metal=0.35, coat=0.3)
    MATS['fascia'] = new_mat("MAT_Fascia", (0.018, 0.065, 0.068), 0.34, coat=0.4, coat_rough=0.1)
    MATS['orange'] = new_mat("MAT_Orange", (0.96, 0.42, 0.06), 0.38, coat=0.35)
    MATS['teal'] = new_mat("MAT_Teal", (0.03, 0.43, 0.42), 0.36, coat=0.35)
    MATS['cream'] = new_mat("MAT_Cream", (0.90, 0.84, 0.72), 0.5)
    MATS['wall_int'] = new_mat("MAT_InteriorWall", (0.78, 0.73, 0.64), 0.62)
    MATS['ceiling'] = new_mat("MAT_Ceiling", (0.80, 0.78, 0.72), 0.65)
    MATS['floor_tile'] = make_floor_tile()
    MATS['roof'] = new_mat("MAT_Roof", (0.045, 0.055, 0.062), 0.5, coat=0.4)
    MATS['wood_light'] = make_wood("MAT_WoodLight", (0.45, 0.28, 0.14), (0.68, 0.47, 0.27))
    MATS['wood_dark'] = make_wood("MAT_WoodDark", (0.10, 0.06, 0.035), (0.23, 0.14, 0.07))
    MATS['counter_green'] = new_mat("MAT_CounterGreen", (0.035, 0.16, 0.15), 0.36, coat=0.3)
    MATS['counter_cream'] = new_mat("MAT_CounterCream", (0.82, 0.79, 0.71), 0.34, coat=0.3)
    MATS['shelf_cream'] = new_mat("MAT_ShelfCream", (0.74, 0.72, 0.66), 0.45, coat=0.2)
    MATS['shelf_dark'] = new_mat("MAT_ShelfDark", (0.055, 0.075, 0.078), 0.38, metal=0.35, coat=0.25)
    MATS['shelf_rail_orange'] = new_mat("MAT_ShelfRailOrange", (0.96, 0.47, 0.08), 0.4, coat=0.25)
    MATS['shelf_rail_teal'] = new_mat("MAT_ShelfRailTeal", (0.05, 0.42, 0.42), 0.4, coat=0.25)
    MATS['price_tag'] = new_mat("MAT_PriceTag", (0.92, 0.92, 0.86), 0.5)
    MATS['price_tag_red'] = new_mat("MAT_PriceTagRed", (0.92, 0.12, 0.08), 0.5)
    # glass
    gm = new_mat("MAT_Glass", (0.52, 0.74, 0.86), 0.03, alpha=0.13, coat=0.7, coat_rough=0.02, spec=0.9, ior=1.46)
    MATS['glass'] = gm
    MATS['glass_fridge'] = new_mat("MAT_GlassFridge", (0.62, 0.82, 0.9), 0.03, alpha=0.10, coat=0.5, spec=0.9)
    MATS['glass_case'] = new_mat("MAT_GlassCase", (0.8, 0.78, 0.7), 0.04, alpha=0.14, coat=0.5, spec=0.9)
    MATS['ice_glass'] = new_mat("MAT_IceGlass", (0.55, 0.8, 0.9), 0.06, alpha=0.22, coat=0.6)
    MATS['rain'] = new_mat("MAT_Rain", (0.60, 0.78, 1.0), 0.08, emit=(0.42, 0.62, 1.0), strength=1.0, alpha=0.22, spec=0.8)
    MATS['rain_bright'] = new_mat("MAT_RainBright", (0.80, 0.90, 1.0), 0.08, emit=(0.62, 0.78, 1.0), strength=1.9, alpha=0.32, spec=0.8)
    MATS['ripple'] = new_mat("MAT_Ripple", (0.72, 0.84, 1.0), 0.06, emit=(0.50, 0.68, 1.0), strength=0.35, alpha=0.22, spec=0.8)
    # emissives
    MATS['em_warm'] = emit_mat("MAT_EmitWarmSign", (1.0, 0.76, 0.42), 6.5)
    MATS['em_cream'] = emit_mat("MAT_EmitCream", (1.0, 0.86, 0.62), 5.0)
    MATS['em_sign_cream'] = emit_mat("MAT_EmitSignCream", (1.0, 0.78, 0.48), 3.3)
    MATS['em_orange'] = emit_mat("MAT_EmitOrange", (1.0, 0.33, 0.04), 7.5)
    MATS['em_cool'] = emit_mat("MAT_EmitCool", (0.72, 0.88, 1.0), 5.2)
    MATS['em_white'] = emit_mat("MAT_EmitWhite", (1.0, 0.96, 0.88), 7.0)
    MATS['em_red'] = emit_mat("MAT_EmitRed", (1.0, 0.06, 0.04), 14.0)
    MATS['em_amber'] = emit_mat("MAT_EmitAmber", (1.0, 0.48, 0.03), 12.0)
    MATS['em_green'] = emit_mat("MAT_EmitGreen", (0.08, 1.0, 0.42), 12.0)
    MATS['em_pink'] = emit_mat("MAT_EmitPink", (1.0, 0.12, 0.42), 12.0)
    MATS['em_teal'] = emit_mat("MAT_EmitTeal", (0.05, 0.95, 0.88), 9.0)
    MATS['em_blue'] = emit_mat("MAT_EmitBlue", (0.15, 0.45, 1.0), 10.0)
    MATS['lamp_off'] = new_mat("MAT_LampOff", (0.06, 0.05, 0.04), 0.25, coat=0.5)
    MATS['fridge_back'] = emit_mat("MAT_FridgeBack", (0.68, 0.86, 1.0), 2.6)
    MATS['ceiling_panel'] = emit_mat("MAT_CeilingPanel", (1.0, 0.90, 0.74), 8.0)
    MATS['warm_strip'] = emit_mat("MAT_WarmStrip", (1.0, 0.65, 0.30), 8.0)
    MATS['cool_strip'] = emit_mat("MAT_CoolStrip", (0.62, 0.86, 1.0), 9.0)
    MATS['screen_blue'] = emit_mat("MAT_ScreenBlue", (0.18, 0.62, 1.0), 4.0)
    MATS['screen_warm'] = emit_mat("MAT_ScreenWarm", (1.0, 0.55, 0.2), 4.0)
    return MATS

def M(name):
    return MATS[name]

# ------------------------------------------------------------------
#  Object helpers
# ------------------------------------------------------------------
def box(name, sx, sy, sz, loc, mat, coll, rot=(0, 0, 0), bevel=0.0, bsegs=2):
    c = coll if isinstance(coll, bpy.types.Collection) else get_coll(coll)
    ob = k.add_box(name, sx, sy, sz, mat, c, loc=loc, rot=rot, bevel=bevel, bsegs=bsegs)
    return ob

def cyl(name, r, h, loc, mat, coll, axis='Z', r_top=None, segs=32, bevel=0.0, rot_extra=0.0, smooth=True):
    c = coll if isinstance(coll, bpy.types.Collection) else get_coll(coll)
    rot = {'Z': (0, 0, rot_extra), 'X': (0, 90, rot_extra), 'Y': (90, 0, rot_extra)}[axis]
    return k.add_cyl(name, r, h, mat, c, zc=0.0, r_top=r_top, segs=segs, loc=loc, rot=rot, bevel=bevel, sharp=38.0 if smooth else 20.0)

def sphere(name, r, loc, mat, coll, scale=(1, 1, 1), segs=24, rings=14):
    c = coll if isinstance(coll, bpy.types.Collection) else get_coll(coll)
    return k.add_sphere(name, r, mat, c, zc=0.0, segs=segs, rings=rings, loc=loc, scale=scale)

def torus(name, R, r, loc, mat, coll, rot=(0, 0, 0), seg_major=32, seg_minor=10):
    c = coll if isinstance(coll, bpy.types.Collection) else get_coll(coll)
    return k.add_torus(name, R, r, mat, c, zc=0.0, seg_major=seg_major, seg_minor=seg_minor, loc=loc, rot=rot)

def plane_rect(name, x0, x1, y0, y1, z, mat, coll):
    c = coll if isinstance(coll, bpy.types.Collection) else get_coll(coll)
    bm = bmesh.new()
    vs = [bm.verts.new((x0, y0, z)), bm.verts.new((x1, y0, z)), bm.verts.new((x1, y1, z)), bm.verts.new((x0, y1, z))]
    bm.faces.new(vs)
    return k.finalize(name, bm, mat, c, smooth=False)

def plane_rect_vert(name, x, y0, y1, z0, z1, mat, coll, normal=1):
    """Vertical plane at x=const (normal +X if normal=1 else -X) or use plane_rect_y."""
    c = coll if isinstance(coll, bpy.types.Collection) else get_coll(coll)
    bm = bmesh.new()
    vs = [bm.verts.new((x, y0, z0)), bm.verts.new((x, y1, z0)), bm.verts.new((x, y1, z1)), bm.verts.new((x, y0, z1))]
    if normal < 0:
        vs.reverse()
    bm.faces.new(vs)
    return k.finalize(name, bm, mat, c, smooth=False)

def plane_rect_y(name, x0, x1, y, z0, z1, mat, coll, normal=-1):
    """Vertical plane at y=const, normal -Y if normal=-1 (faces south)."""
    c = coll if isinstance(coll, bpy.types.Collection) else get_coll(coll)
    bm = bmesh.new()
    vs = [bm.verts.new((x0, y, z0)), bm.verts.new((x1, y, z0)), bm.verts.new((x1, y, z1)), bm.verts.new((x0, y, z1))]
    if normal > 0:
        vs.reverse()
    bm.faces.new(vs)
    return k.finalize(name, bm, mat, c, smooth=False)

def prism(name, pts2d, z0, z1, mat, coll, bevel=0.0):
    """Extrude a simple polygon (CCW) along Z."""
    c = coll if isinstance(coll, bpy.types.Collection) else get_coll(coll)
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in pts2d]
    top = [bm.verts.new((x, y, z1)) for x, y in pts2d]
    n = len(pts2d)
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    ob = k.finalize(name, bm, mat, c, smooth=False)
    if bevel > 0:
        k.add_bevel(ob, bevel, 2, angle=30)
    return ob

def rounded_corner_pts(x0, x1, y0, y1, corner, r, n=10):
    """Rectangle [x0,x1]x[y0,y1] with one corner rounded. corner in 'NE','NW','SE','SW'."""
    pts = []
    cx = x1 - r if 'E' in corner else x0 + r
    cy = y1 - r if 'N' in corner else y0 + r
    # start angle for arc, traverse CCW
    if corner == 'SE':
        angles = [-90 + 90 * i / n for i in range(n + 1)]
        pts += [(x0, y0)]
        pts += [(cx + r * cos(radians(a)), cy + r * sin(radians(a))) for a in angles]
        pts += [(x1, y1), (x0, y1)]
    elif corner == 'SW':
        angles = [180 + 90 * i / n for i in range(n + 1)]
        pts += [(x1, y0), (x1, y1), (x0, y1)]
        pts += [(cx + r * cos(radians(a)), cy + r * sin(radians(a))) for a in angles]
    elif corner == 'NW':
        angles = [90 + 90 * i / n for i in range(n + 1)]
        pts += [(x0, y0), (x1, y0), (x1, y1)]
        pts += [(cx + r * cos(radians(a)), cy + r * sin(radians(a))) for a in angles]
    elif corner == 'NE':
        angles = [0 + 90 * i / n for i in range(n + 1)]
        pts += [(x0, y0), (x1, y0)]
        pts += [(cx + r * cos(radians(a)), cy + r * sin(radians(a))) for a in angles]
        pts += [(x0, y1)]
    else:
        pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    # dedupe consecutive duplicates
    out = []
    for p in pts:
        if not out or (abs(out[-1][0] - p[0]) + abs(out[-1][1] - p[1]) > 1e-6):
            out.append(p)
    if abs(out[0][0] - out[-1][0]) + abs(out[0][1] - out[-1][1]) < 1e-6:
        out.pop()
    return out

def text_obj(name, text, size, loc, rot, mat, coll, font=None, extrude=0.02, width=None, scale_y=1.0,
             align_x='CENTER', align_y='CENTER', bevel=0.0, spacing=1.0):
    """Create a mesh text object. rot=(90,0,0) faces -Y, rot=(90,0,90) faces +X."""
    c = coll if isinstance(coll, bpy.types.Collection) else get_coll(coll)
    cu = bpy.data.curves.new(name + "_curve", 'FONT')
    cu.body = text
    cu.size = size
    cu.extrude = extrude
    cu.align_x = align_x
    cu.align_y = align_y
    cu.space_character = spacing
    if font:
        f = bpy.data.fonts.get(os.path.basename(font)) or bpy.data.fonts.load(font)
        cu.font = f
    if bevel > 0:
        cu.bevel_depth = bevel
        cu.bevel_resolution = 1
    ob = bpy.data.objects.new(name + "_tmp", cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    # measure natural width
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    w = ob.dimensions.x
    if width is not None and w > 1e-5:
        s = width / w
        cu.size *= s
        cu.extrude *= s
        if bevel > 0: cu.bevel_depth *= s
    if scale_y != 1.0:
        # apply vertical squash via object scale after convert
        pass
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.convert(target='MESH')
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    # move to target collection
    for cc in list(ob.users_collection):
        cc.objects.unlink(ob)
    c.objects.link(ob)
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    if scale_y != 1.0:
        ob.scale[1] = scale_y
    ob.location = loc
    ob.rotation_euler = tuple(radians(a) for a in rot)
    return ob

# fonts
FONT_BOLD = "/System/Library/Fonts/Supplemental/DIN Alternate Bold.ttf"
FONT_ARIALUNI = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"
FONT_HEITI = "/System/Library/Fonts/STHeiti Medium.ttc"
FONT_IMPACT = "/System/Library/Fonts/Supplemental/Impact.ttf"
FONT_FUTURA = "/System/Library/Fonts/Supplemental/Futura.ttc"

# ------------------------------------------------------------------
#  MeshBatch - merge many low-poly primitives into one mesh object
# ------------------------------------------------------------------
class MeshBatch:
    def __init__(self, name):
        self.name = name
        self.verts = []
        self.faces = []
        self.fmat = []
        self.mats = []
        self._mat_idx = {}
        self._smooth = []
    def _mi(self, mat):
        if mat.name not in self._mat_idx:
            self._mat_idx[mat.name] = len(self.mats)
            self.mats.append(mat)
        return self._mat_idx[mat.name]
    def add(self, verts, faces, mat, smooth=False):
        b = len(self.verts)
        self.verts.extend(verts)
        mi = self._mi(mat)
        for f in faces:
            self.faces.append(tuple(b + i for i in f))
            self.fmat.append(mi)
            self._smooth.append(smooth)
    def box(self, center, dims, mat, rot_z=0.0, smooth=False):
        cx, cy, cz = center; sx, sy, sz = dims
        hx, hy, hz = sx / 2, sy / 2, sz / 2
        c, s = cos(radians(rot_z)), sin(radians(rot_z))
        loc = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
               (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
        vs = [(cx + x * c - y * s, cy + x * s + y * c, cz + z) for x, y, z in loc]
        fs = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        self.add(vs, fs, mat, smooth)
    def cylinder(self, center, r, h, mat, segs=12, r_top=None, axis='Z', smooth=False, cap=True):
        cx, cy, cz = center; rt = r if r_top is None else r_top
        h2 = h / 2
        vs = []
        for i in range(segs):
            a = 2 * pi * i / segs
            vs.append((r * cos(a), r * sin(a), -h2))
        for i in range(segs):
            a = 2 * pi * i / segs
            vs.append((rt * cos(a), rt * sin(a), h2))
        fs = []
        for i in range(segs):
            j = (i + 1) % segs
            fs.append((i, j, segs + j, segs + i))
        if cap:
            fs.append(tuple(reversed(range(segs))))
            fs.append(tuple(range(segs, 2 * segs)))
        if axis == 'Z':
            out = [(cx + x, cy + y, cz + z) for x, y, z in vs]
        elif axis == 'X':
            out = [(cx + z, cy + x, cz + y) for x, y, z in vs]
        elif axis == 'Y':
            out = [(cx + y, cy + z, cz + x) for x, y, z in vs]
        self.add(out, fs, mat, smooth)
    def ellipsoid(self, center, radii, mat, segs=10, rings=6, rot_z=0.0, smooth=True):
        cx, cy, cz = center; rx, ry, rz = radii
        vs = [(0, 0, rz)]
        for r in range(1, rings):
            th = pi * r / rings
            z = rz * cos(th); rr = sin(th)
            for s in range(segs):
                a = 2 * pi * s / segs
                vs.append((rx * rr * cos(a), ry * rr * sin(a), z))
        vs.append((0, 0, -rz))
        fs = []
        for s in range(segs):
            fs.append((0, 1 + s, 1 + (s + 1) % segs))
        for r in range(rings - 2):
            base = 1 + r * segs
            nxt = base + segs
            for s in range(segs):
                t = (s + 1) % segs
                fs.append((base + s, nxt + s, nxt + t, base + t))
        last = 1 + (rings - 2) * segs
        bot = len(vs) - 1
        for s in range(segs):
            fs.append((last + (s + 1) % segs, last + s, bot))
        c, sn = cos(radians(rot_z)), sin(radians(rot_z))
        out = [(cx + x * c - y * sn, cy + x * sn + y * c, cz + z) for x, y, z in vs]
        self.add(out, fs, mat, smooth)
    def quad(self, p0, p1, p2, p3, mat, smooth=False):
        self.add([p0, p1, p2, p3], [(0, 1, 2, 3)], mat, smooth)
    def finalize(self, coll, bevel=0.0, bsegs=1):
        if not self.verts:
            return None
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(self.verts, [], self.faces)
        me.validate()
        for mat in self.mats:
            me.materials.append(mat)
        for i, p in enumerate(me.polygons):
            p.material_index = self.fmat[i]
            p.use_smooth = self._smooth[i]
        me.update()
        ob = bpy.data.objects.new(self.name, me)
        c = coll if isinstance(coll, bpy.types.Collection) else get_coll(coll)
        c.objects.link(ob)
        if bevel > 0:
            k.add_bevel(ob, bevel, bsegs, angle=40)
        return ob

# ------------------------------------------------------------------
#  Light helpers
# ------------------------------------------------------------------
def add_point(name, loc, energy, color=(1, 1, 1), radius=0.25, coll="09_Lights"):
    c = get_coll(coll)
    ld = bpy.data.lights.new(name, 'POINT')
    ld.energy = energy; ld.color = color; ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld); c.objects.link(ob); ob.location = loc
    return ob

def add_area(name, loc, target, energy, size=1.0, size_y=None, color=(1, 1, 1), coll="09_Lights", spread=None):
    c = get_coll(coll)
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy; ld.color = color
    ld.shape = 'RECTANGLE' if size_y is not None else 'SQUARE'
    ld.size = size
    if size_y is not None: ld.size_y = size_y
    ob = bpy.data.objects.new(name, ld); c.objects.link(ob); ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    if spread is not None:
        try: ld.spread = radians(spread)
        except Exception: pass
    return ob

def add_spot(name, loc, target, energy, color=(1, 1, 1), angle=55.0, blend=0.6, radius=0.15, coll="09_Lights"):
    c = get_coll(coll)
    ld = bpy.data.lights.new(name, 'SPOT')
    ld.energy = energy; ld.color = color; ld.spot_size = radians(angle); ld.spot_blend = blend; ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld); c.objects.link(ob); ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob

log("nm_helpers loaded")

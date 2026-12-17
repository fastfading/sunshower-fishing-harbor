# -*- coding: utf-8 -*-
"""Shared helpers + material library for the Sunshower Fishing Harbor scene."""
import bpy, bmesh, math, random, os, sys
from math import radians, sin, cos, pi, atan2, sqrt
from mathutils import Vector, Matrix, Euler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in (ROOT, os.path.join(ROOT, "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import blender_kit as k
from nm_helpers import MeshBatch
import nm_helpers as nmh

# ------------------------------------------------------------------
#  Layout constants (metres, +X east, +Y north, +Z up)
# ------------------------------------------------------------------
SEA_Z = 0.0
QZ = 2.0                    # quay / land top
QY = 0.0                    # quay front edge (toward sea)
QX0, QX1 = -46.0, 44.0      # quay width
PIER_X0, PIER_X1 = -5.4, 5.4
PIER_Y0, PIER_Y1 = -17.5, 0.3
PIER_Z = 1.52
SUN_DIR = Vector((0.36, -0.84, 0.40)).normalized()   # direction TOWARD the sun (SSE, golden hour)
ANTI_SUN = -SUN_DIR

MATS = {}
_COLLS = {}
_LOGS = []

def log(*a):
    s = " ".join(str(x) for x in a)
    _LOGS.append(s)
    print("[SH]", s)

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

def rgb_lin(rgb):
    return k.col(*rgb)

def new_mat(name, base=(0.8, 0.8, 0.8), rough=0.45, metal=0.0, emit=None, strength=0.0,
            alpha=1.0, coat=0.0, coat_rough=0.06, trans=0.0, ior=1.45, spec=0.5):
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

def emit_mat(name, rgb, strength=4.0):
    return new_mat(name, base=rgb, rough=0.35, emit=rgb, strength=strength)

def cmat(name, rgb, rough=0.45, metal=0.0, coat=0.2, coat_rough=0.1):
    if name in MATS:
        return MATS[name]
    m = new_mat(name, base=rgb, rough=rough, metal=metal, coat=coat, coat_rough=coat_rough)
    MATS[name] = m
    return m

# ------------------------------------------------------------------
#  Procedural materials
# ------------------------------------------------------------------
def _principled(m):
    return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')

def _color_ramp(nt, pos_cols, loc=(0, 0)):
    r = nt.nodes.new("ShaderNodeValToRGB"); r.location = loc
    els = r.color_ramp.elements
    while len(els) > 2:
        els.remove(els[-1])
    for i, (pos, col) in enumerate(pos_cols):
        if i == 0:
            els[0].position = pos; els[0].color = (*col, 1.0)
        elif i == 1:
            els[1].position = pos; els[1].color = (*col, 1.0)
        else:
            e = els.new(pos); e.color = (*col, 1.0)
    return r

def make_quay_stone():
    m = bpy.data.materials.new("MAT_QuayStone")
    m.use_nodes = True
    nt = m.node_tree; b = _principled(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs['Rotation'].default_value = (0.0, 0.0, radians(5.0))
    mp.inputs['Scale'].default_value = (1.0, 1.0, 1.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset = 0.5; br.offset_frequency = 2; br.squash = 1.0
    br.inputs['Color1'].default_value = (*rgb_lin((0.52, 0.47, 0.40)), 1)
    br.inputs['Color2'].default_value = (*rgb_lin((0.41, 0.40, 0.38)), 1)
    br.inputs['Mortar'].default_value = (*rgb_lin((0.14, 0.13, 0.12)), 1)
    br.inputs['Scale'].default_value = 1.0
    br.inputs['Mortar Size'].default_value = 0.022
    br.inputs['Mortar Smooth'].default_value = 0.25
    br.inputs['Brick Width'].default_value = 0.86
    br.inputs['Row Height'].default_value = 0.58
    br.inputs['Bias'].default_value = 0.0
    nt.links.new(mp.outputs['Vector'], br.inputs['Vector'])
    # large-scale tint variation
    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.noise_dimensions = '3D'
    n1.inputs['Scale'].default_value = 0.14; n1.inputs['Detail'].default_value = 3.0
    nt.links.new(tc.outputs['Object'], n1.inputs['Vector'])
    tint = _color_ramp(nt, [(0.30, (0.62, 0.55, 0.46)), (0.72, (0.98, 0.94, 0.86))])
    nt.links.new(n1.outputs['Fac'], tint.inputs['Fac'])
    mix = nt.nodes.new("ShaderNodeMixRGB"); mix.blend_type = 'MULTIPLY'; mix.inputs['Fac'].default_value = 1.0
    nt.links.new(br.outputs['Color'], mix.inputs['Color1'])
    nt.links.new(tint.outputs['Color'], mix.inputs['Color2'])
    nt.links.new(mix.outputs['Color'], b.inputs['Base Color'])
    # wetness variation -> roughness + bump
    n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.noise_dimensions = '3D'
    n2.inputs['Scale'].default_value = 0.22; n2.inputs['Detail'].default_value = 4.0; n2.inputs['Roughness'].default_value = 0.55
    nt.links.new(tc.outputs['Object'], n2.inputs['Vector'])
    rr = _color_ramp(nt, [(0.34, (0.045, 0.045, 0.045)), (0.68, (0.34, 0.34, 0.34))])
    nt.links.new(n2.outputs['Fac'], rr.inputs['Fac'])
    nt.links.new(rr.outputs['Color'], b.inputs['Roughness'])
    n3 = nt.nodes.new("ShaderNodeTexNoise"); n3.noise_dimensions = '3D'
    n3.inputs['Scale'].default_value = 28.0; n3.inputs['Detail'].default_value = 3.0
    nt.links.new(tc.outputs['Object'], n3.inputs['Vector'])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs['Strength'].default_value = 0.28; bump.inputs['Distance'].default_value = 0.025
    nt.links.new(n3.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Coat Weight'].default_value = 0.65
    b.inputs['Coat Roughness'].default_value = 0.06
    b.inputs['Specular IOR Level'].default_value = 0.55
    m.diffuse_color = (0.42, 0.38, 0.33, 1)
    return m

def make_quay_wall():
    m = bpy.data.materials.new("MAT_QuayWall")
    m.use_nodes = True
    nt = m.node_tree; b = _principled(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs['Scale'].default_value = (1.0, 1.0, 1.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset = 0.5; br.offset_frequency = 2
    br.inputs['Color1'].default_value = (*rgb_lin((0.42, 0.37, 0.31)), 1)
    br.inputs['Color2'].default_value = (*rgb_lin((0.33, 0.32, 0.29)), 1)
    br.inputs['Mortar'].default_value = (*rgb_lin((0.09, 0.085, 0.075)), 1)
    br.inputs['Scale'].default_value = 1.0
    br.inputs['Mortar Size'].default_value = 0.03
    br.inputs['Brick Width'].default_value = 0.9
    br.inputs['Row Height'].default_value = 0.42
    nt.links.new(mp.outputs['Vector'], br.inputs['Vector'])
    # damp/algae gradient in Z (object coords relative to world; wall from -0.5..2)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
    zr = nt.nodes.new("ShaderNodeMapRange")
    zr.inputs['From Min'].default_value = -0.2; zr.inputs['From Max'].default_value = 0.95; zr.clamp = True
    nt.links.new(sep.outputs['Z'], zr.inputs['Value'])
    algae = _color_ramp(nt, [(0.0, (0.28, 0.36, 0.22)), (1.0, (1.0, 1.0, 1.0))])
    nt.links.new(zr.outputs['Result'], algae.inputs['Fac'])
    mix = nt.nodes.new("ShaderNodeMixRGB"); mix.blend_type = 'MULTIPLY'; mix.inputs['Fac'].default_value = 1.0
    nt.links.new(br.outputs['Color'], mix.inputs['Color1'])
    nt.links.new(algae.outputs['Color'], mix.inputs['Color2'])
    nt.links.new(mix.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.52
    b.inputs['Coat Weight'].default_value = 0.35
    b.inputs['Coat Roughness'].default_value = 0.12
    m.diffuse_color = (0.32, 0.29, 0.25, 1)
    return m

def make_sea_water():
    m = bpy.data.materials.new("MAT_SeaWater")
    m.use_nodes = True
    nt = m.node_tree; b = _principled(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs['Scale'].default_value = (1.0, 1.0, 1.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    # large colour swirls
    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.noise_dimensions = '3D'
    n1.inputs['Scale'].default_value = 0.055; n1.inputs['Detail'].default_value = 3.0; n1.inputs['Distortion'].default_value = 0.6
    nt.links.new(mp.outputs['Vector'], n1.inputs['Vector'])
    cr = _color_ramp(nt, [(0.28, (0.012, 0.095, 0.115)), (0.72, (0.050, 0.23, 0.23))])
    nt.links.new(n1.outputs['Fac'], cr.inputs['Fac'])
    nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    # wave bump: two noises
    n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.noise_dimensions = '3D'
    n2.inputs['Scale'].default_value = 0.42; n2.inputs['Detail'].default_value = 5.0; n2.inputs['Roughness'].default_value = 0.58; n2.inputs['Distortion'].default_value = 0.9
    nt.links.new(mp.outputs['Vector'], n2.inputs['Vector'])
    n3 = nt.nodes.new("ShaderNodeTexNoise"); n3.noise_dimensions = '3D'
    n3.inputs['Scale'].default_value = 2.6; n3.inputs['Detail'].default_value = 3.0; n3.inputs['Roughness'].default_value = 0.6
    nt.links.new(mp.outputs['Vector'], n3.inputs['Vector'])
    mixb = nt.nodes.new("ShaderNodeMixRGB"); mixb.blend_type = 'ADD'; mixb.inputs['Fac'].default_value = 0.35
    nt.links.new(n2.outputs['Fac'], mixb.inputs['Color1'])
    nt.links.new(n3.outputs['Fac'], mixb.inputs['Color2'])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs['Strength'].default_value = 0.42; bump.inputs['Distance'].default_value = 0.20
    nt.links.new(mixb.outputs['Color'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    # roughness variation
    rr = _color_ramp(nt, [(0.25, (0.035, 0.035, 0.035)), (0.75, (0.13, 0.13, 0.13))])
    nt.links.new(n2.outputs['Fac'], rr.inputs['Fac'])
    nt.links.new(rr.outputs['Color'], b.inputs['Roughness'])
    b.inputs['IOR'].default_value = 1.333
    b.inputs['Coat Weight'].default_value = 0.9
    b.inputs['Coat Roughness'].default_value = 0.03
    b.inputs['Specular IOR Level'].default_value = 0.75
    m.diffuse_color = (0.03, 0.13, 0.15, 1)
    return m

def make_wood(name, c1=(0.30, 0.19, 0.10), c2=(0.50, 0.34, 0.19), rough=0.32, coat=0.35, axis='X', scale=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = _principled(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs['Scale'].default_value = (1.0, 7.0, 1.0) if axis == 'X' else (7.0, 1.0, 1.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    n = nt.nodes.new("ShaderNodeTexNoise"); n.noise_dimensions = '3D'
    n.inputs['Scale'].default_value = 2.4 * scale; n.inputs['Detail'].default_value = 4.0; n.inputs['Roughness'].default_value = 0.6
    nt.links.new(mp.outputs['Vector'], n.inputs['Vector'])
    r = _color_ramp(nt, [(0.28, c1), (0.72, c2)])
    nt.links.new(n.outputs['Fac'], r.inputs['Fac'])
    nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    # wet patches roughness
    n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.noise_dimensions = '3D'; n2.inputs['Scale'].default_value = 0.35; n2.inputs['Detail'].default_value = 2.0
    nt.links.new(tc.outputs['Object'], n2.inputs['Vector'])
    rr = _color_ramp(nt, [(0.35, (rough * 0.45, rough * 0.45, rough * 0.45)), (0.72, (rough + 0.25, rough + 0.25, rough + 0.25))])
    nt.links.new(n2.outputs['Fac'], rr.inputs['Fac'])
    nt.links.new(rr.outputs['Color'], b.inputs['Roughness'])
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = 0.08
    m.diffuse_color = (c2[0], c2[1], c2[2], 1)
    return m

def make_grass():
    m = bpy.data.materials.new("MAT_TerrainGrass")
    m.use_nodes = True
    nt = m.node_tree; b = _principled(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.noise_dimensions = '3D'
    n1.inputs['Scale'].default_value = 0.075; n1.inputs['Detail'].default_value = 5.0; n1.inputs['Roughness'].default_value = 0.62
    nt.links.new(tc.outputs['Object'], n1.inputs['Vector'])
    cr = _color_ramp(nt, [(0.26, (0.12, 0.25, 0.085)), (0.50, (0.30, 0.38, 0.12)), (0.74, (0.52, 0.44, 0.17))])
    nt.links.new(n1.outputs['Fac'], cr.inputs['Fac'])
    nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.82
    n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.noise_dimensions = '3D'; n2.inputs['Scale'].default_value = 1.6; n2.inputs['Detail'].default_value = 3.0
    nt.links.new(tc.outputs['Object'], n2.inputs['Vector'])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs['Strength'].default_value = 0.35; bump.inputs['Distance'].default_value = 0.2
    nt.links.new(n2.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    m.diffuse_color = (0.3, 0.38, 0.12, 1)
    return m

def make_roof(name, c1, c2, rough=0.42):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = _principled(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs['Scale'].default_value = (1.0, 1.0, 1.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    n = nt.nodes.new("ShaderNodeTexNoise"); n.noise_dimensions = '3D'
    n.inputs['Scale'].default_value = 1.4; n.inputs['Detail'].default_value = 4.0; n.inputs['Roughness'].default_value = 0.65
    nt.links.new(mp.outputs['Vector'], n.inputs['Vector'])
    r = _color_ramp(nt, [(0.3, rgb_lin(c1)), (0.72, rgb_lin(c2))])
    nt.links.new(n.outputs['Fac'], r.inputs['Fac'])
    nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = 0.25
    b.inputs['Coat Roughness'].default_value = 0.1
    m.diffuse_color = (*rgb_lin(c2), 1)
    return m

def init_materials():
    MATS.clear()
    # ---- ground / water ----
    MATS['sea'] = make_sea_water()
    MATS['foam'] = new_mat("MAT_SeaFoam", (0.86, 0.92, 0.92), 0.55, coat=0.2)
    MATS['foam_soft'] = new_mat("MAT_SeaFoamSoft", (0.78, 0.88, 0.88), 0.6, alpha=0.55)
    MATS['quay'] = make_quay_stone()
    MATS['quay_wall'] = make_quay_wall()
    MATS['stone_light'] = new_mat("MAT_StoneLight", (0.62, 0.58, 0.50), 0.42, coat=0.4, coat_rough=0.1)
    MATS['stone_trim'] = new_mat("MAT_StoneTrim", (0.72, 0.67, 0.57), 0.4, coat=0.35)
    MATS['stone_dark'] = new_mat("MAT_StoneDark", (0.29, 0.28, 0.26), 0.5, coat=0.3)
    MATS['puddle'] = new_mat("MAT_Puddle", (0.045, 0.075, 0.09), 0.018, metal=0.25, coat=1.0, coat_rough=0.015, ior=1.333, spec=0.85)
    MATS['path'] = new_mat("MAT_Path", (0.66, 0.58, 0.45), 0.62)
    MATS['grass'] = make_grass()
    MATS['rock_a'] = new_mat("MAT_RockA", (0.40, 0.40, 0.41), 0.68, coat=0.2)
    MATS['rock_b'] = new_mat("MAT_RockB", (0.31, 0.33, 0.36), 0.62, coat=0.22)
    MATS['rock_c'] = new_mat("MAT_RockC", (0.50, 0.46, 0.41), 0.65, coat=0.2)
    MATS['rock_dark'] = new_mat("MAT_RockDark", (0.19, 0.21, 0.23), 0.58, coat=0.25)
    MATS['concrete'] = new_mat("MAT_Concrete", (0.56, 0.55, 0.51), 0.55, coat=0.25)
    MATS['moss'] = new_mat("MAT_Moss", (0.20, 0.30, 0.12), 0.82)
    # ---- wood ----
    MATS['wood_pier'] = make_wood("MAT_WoodPier", (0.34, 0.21, 0.11), (0.58, 0.39, 0.22), rough=0.3, coat=0.45, axis='Y')
    MATS['wood_dock_dark'] = make_wood("MAT_WoodDockDark", (0.13, 0.075, 0.04), (0.28, 0.17, 0.09), rough=0.36, coat=0.35, axis='Y')
    MATS['wood_light'] = make_wood("MAT_WoodLight", (0.48, 0.32, 0.17), (0.72, 0.52, 0.30), rough=0.35, coat=0.3, axis='X')
    MATS['wood_teal'] = make_wood("MAT_WoodTeal", (0.04, 0.22, 0.24), (0.09, 0.36, 0.37), rough=0.38, coat=0.35, axis='X')
    MATS['wood_cream'] = make_wood("MAT_WoodCream", (0.62, 0.54, 0.40), (0.82, 0.75, 0.60), rough=0.42, coat=0.25, axis='X')
    MATS['wood_red'] = make_wood("MAT_WoodRed", (0.42, 0.09, 0.06), (0.62, 0.17, 0.10), rough=0.38, coat=0.35, axis='X')
    MATS['wood_blue'] = make_wood("MAT_WoodBlue", (0.06, 0.16, 0.29), (0.11, 0.27, 0.43), rough=0.4, coat=0.3, axis='X')
    # ---- metals / misc ----
    MATS['iron'] = new_mat("MAT_Iron", (0.09, 0.10, 0.11), 0.38, metal=0.8, coat=0.25)
    MATS['iron_dark'] = new_mat("MAT_IronDark", (0.035, 0.04, 0.045), 0.42, metal=0.65)
    MATS['steel'] = new_mat("MAT_Steel", (0.62, 0.65, 0.66), 0.24, metal=0.92, coat=0.2)
    MATS['steel_dull'] = new_mat("MAT_SteelDull", (0.40, 0.42, 0.43), 0.4, metal=0.8)
    MATS['brass'] = new_mat("MAT_Brass", (0.78, 0.57, 0.22), 0.28, metal=0.9, coat=0.2)
    MATS['gold'] = new_mat("MAT_Gold", (0.95, 0.68, 0.20), 0.25, metal=0.85, coat=0.3)
    MATS['copper'] = new_mat("MAT_Copper", (0.62, 0.30, 0.16), 0.35, metal=0.85)
    MATS['verdigris'] = new_mat("MAT_Verdigris", (0.23, 0.50, 0.43), 0.5, metal=0.35, coat=0.2)
    MATS['rubber'] = new_mat("MAT_Rubber", (0.025, 0.027, 0.03), 0.75)
    MATS['rope'] = new_mat("MAT_Rope", (0.62, 0.48, 0.28), 0.78)
    MATS['rope_dark'] = new_mat("MAT_RopeDark", (0.30, 0.22, 0.13), 0.8)
    MATS['white'] = new_mat("MAT_White", (0.88, 0.86, 0.80), 0.42, coat=0.25)
    MATS['black'] = new_mat("MAT_Black", (0.025, 0.025, 0.03), 0.5, coat=0.15)
    MATS['red'] = new_mat("MAT_Red", (0.78, 0.13, 0.08), 0.4, coat=0.3)
    MATS['yellow'] = new_mat("MAT_Yellow", (0.95, 0.68, 0.10), 0.4, coat=0.3)
    MATS['navy'] = new_mat("MAT_Navy", (0.035, 0.075, 0.16), 0.42, coat=0.25)
    MATS['teal_paint'] = new_mat("MAT_TealPaint", (0.05, 0.36, 0.38), 0.4, coat=0.3)
    # ---- market ----
    MATS['awning_orange'] = new_mat("MAT_AwningOrange", (0.95, 0.42, 0.10), 0.55)
    MATS['awning_cream'] = new_mat("MAT_AwningCream", (0.94, 0.84, 0.64), 0.58)
    MATS['awning_teal'] = new_mat("MAT_AwningTeal", (0.06, 0.42, 0.44), 0.55)
    MATS['awning_red'] = new_mat("MAT_AwningRed", (0.80, 0.16, 0.11), 0.55)
    MATS['awning_yellow'] = new_mat("MAT_AwningYellow", (0.96, 0.72, 0.16), 0.55)
    MATS['awning_blue'] = new_mat("MAT_AwningBlue", (0.10, 0.30, 0.62), 0.55)
    MATS['roof_tin'] = make_roof("MAT_RoofTin", (0.32, 0.23, 0.16), (0.52, 0.33, 0.20), 0.45)
    MATS['roof_rust'] = make_roof("MAT_RoofRust", (0.36, 0.13, 0.07), (0.62, 0.27, 0.12), 0.48)
    MATS['roof_terracotta'] = make_roof("MAT_RoofTerracotta", (0.48, 0.16, 0.08), (0.78, 0.33, 0.15), 0.42)
    MATS['roof_red'] = make_roof("MAT_RoofRed", (0.50, 0.08, 0.06), (0.80, 0.20, 0.11), 0.42)
    MATS['roof_slate'] = make_roof("MAT_RoofSlate", (0.12, 0.16, 0.21), (0.23, 0.29, 0.35), 0.45)
    MATS['roof_teal'] = make_roof("MAT_RoofTeal", (0.04, 0.25, 0.27), (0.08, 0.40, 0.41), 0.42)
    MATS['roof_brown'] = make_roof("MAT_RoofBrown", (0.18, 0.10, 0.06), (0.36, 0.20, 0.11), 0.45)
    MATS['sign_navy'] = new_mat("MAT_SignNavy", (0.025, 0.065, 0.12), 0.38, coat=0.3)
    MATS['sign_teal'] = new_mat("MAT_SignTeal", (0.03, 0.26, 0.27), 0.38, coat=0.3)
    MATS['sign_cream'] = new_mat("MAT_SignCream", (0.93, 0.85, 0.68), 0.42, coat=0.2)
    MATS['sign_red'] = new_mat("MAT_SignRed", (0.72, 0.11, 0.07), 0.4, coat=0.25)
    MATS['sign_text_cream'] = new_mat("MAT_SignTextCream", (0.98, 0.92, 0.78), 0.4)
    MATS['sign_text_gold'] = new_mat("MAT_SignTextGold", (0.95, 0.68, 0.22), 0.35, metal=0.35, coat=0.25)
    MATS['sign_text_navy'] = new_mat("MAT_SignTextNavy", (0.035, 0.08, 0.15), 0.42)
    MATS['chalkboard'] = new_mat("MAT_Chalkboard", (0.035, 0.075, 0.07), 0.7)
    MATS['chalk'] = new_mat("MAT_Chalk", (0.90, 0.88, 0.80), 0.75)
    # ---- fish / market goods ----
    MATS['fish_silver'] = new_mat("MAT_FishSilver", (0.72, 0.77, 0.80), 0.2, metal=0.65, coat=0.5)
    MATS['fish_red'] = new_mat("MAT_FishRed", (0.82, 0.20, 0.14), 0.26, coat=0.5)
    MATS['fish_pink'] = new_mat("MAT_FishPink", (0.90, 0.48, 0.42), 0.28, coat=0.45)
    MATS['fish_blue'] = new_mat("MAT_FishBlue", (0.10, 0.30, 0.48), 0.22, metal=0.35, coat=0.5)
    MATS['fish_dark'] = new_mat("MAT_FishDark", (0.12, 0.18, 0.23), 0.3, metal=0.3, coat=0.4)
    MATS['crab'] = new_mat("MAT_Crab", (0.78, 0.22, 0.08), 0.38, coat=0.4)
    MATS['shrimp'] = new_mat("MAT_Shrimp", (0.95, 0.46, 0.30), 0.35, coat=0.45)
    MATS['squid'] = new_mat("MAT_Squid", (0.86, 0.76, 0.72), 0.32, coat=0.4)
    MATS['ice'] = new_mat("MAT_IceBed", (0.76, 0.88, 0.93), 0.18, coat=0.5, coat_rough=0.05, alpha=0.92)
    MATS['ice_chunk'] = new_mat("MAT_IceChunk", (0.86, 0.94, 0.97), 0.1, alpha=0.72, coat=0.6)
    MATS['crate_blue'] = new_mat("MAT_CrateBlue", (0.08, 0.32, 0.62), 0.42, coat=0.25)
    MATS['crate_orange'] = new_mat("MAT_CrateOrange", (0.92, 0.38, 0.08), 0.42, coat=0.25)
    MATS['crate_yellow'] = new_mat("MAT_CrateYellow", (0.94, 0.70, 0.12), 0.42, coat=0.25)
    MATS['crate_red'] = new_mat("MAT_CrateRed", (0.76, 0.14, 0.10), 0.42, coat=0.25)
    MATS['crate_teal'] = new_mat("MAT_CrateTeal", (0.06, 0.42, 0.40), 0.42, coat=0.25)
    MATS['crate_cream'] = new_mat("MAT_CrateCream", (0.86, 0.82, 0.70), 0.46, coat=0.2)
    MATS['barrel'] = make_wood("MAT_BarrelWood", (0.20, 0.11, 0.06), (0.40, 0.24, 0.12), rough=0.38, coat=0.35, axis='Z', scale=0.8)
    MATS['buoy_orange'] = new_mat("MAT_BuoyOrange", (0.96, 0.34, 0.06), 0.36, coat=0.4)
    MATS['buoy_yellow'] = new_mat("MAT_BuoyYellow", (0.96, 0.74, 0.12), 0.36, coat=0.4)
    MATS['buoy_teal'] = new_mat("MAT_BuoyTeal", (0.06, 0.46, 0.46), 0.36, coat=0.4)
    MATS['buoy_red'] = new_mat("MAT_BuoyRed", (0.82, 0.11, 0.08), 0.36, coat=0.4)
    MATS['net_teal'] = new_mat("MAT_NetTeal", (0.08, 0.34, 0.34), 0.72)
    MATS['net_brown'] = new_mat("MAT_NetBrown", (0.30, 0.24, 0.15), 0.78)
    MATS['net_line'] = new_mat("MAT_NetLine", (0.16, 0.26, 0.25), 0.6, metal=0.1)
    # ---- town palette ----
    house_cols = {
        'coral': ('MAT_HouseCoral', (0.90, 0.42, 0.32)),
        'mustard': ('MAT_HouseMustard', (0.92, 0.68, 0.22)),
        'cream': ('MAT_HouseCream', (0.93, 0.85, 0.69)),
        'sky': ('MAT_HouseSky', (0.52, 0.72, 0.86)),
        'mint': ('MAT_HouseMint', (0.60, 0.82, 0.72)),
        'terracotta': ('MAT_HouseTerracotta', (0.82, 0.46, 0.28)),
        'lavender': ('MAT_HouseLavender', (0.72, 0.63, 0.82)),
        'white': ('MAT_HouseWhite', (0.93, 0.91, 0.86)),
        'olive': ('MAT_HouseOlive', (0.56, 0.60, 0.36)),
        'peach': ('MAT_HousePeach', (0.96, 0.68, 0.52)),
        'blue': ('MAT_HouseBlue', (0.24, 0.44, 0.68)),
        'rose': ('MAT_HouseRose', (0.90, 0.56, 0.56)),
    }
    for key, (mn, colr) in house_cols.items():
        MATS['house_' + key] = new_mat(mn, colr, 0.62, coat=0.15)
    MATS['trim_white'] = new_mat("MAT_TrimWhite", (0.94, 0.91, 0.84), 0.52)
    MATS['shutter_green'] = new_mat("MAT_ShutterGreen", (0.10, 0.34, 0.24), 0.5, coat=0.2)
    MATS['shutter_blue'] = new_mat("MAT_ShutterBlue", (0.12, 0.32, 0.56), 0.5, coat=0.2)
    MATS['shutter_red'] = new_mat("MAT_ShutterRed", (0.66, 0.14, 0.10), 0.5, coat=0.2)
    MATS['window_glass'] = new_mat("MAT_WindowGlass", (0.07, 0.16, 0.24), 0.06, metal=0.45, coat=0.7, coat_rough=0.03)
    MATS['window_sky'] = new_mat("MAT_WindowSky", (0.35, 0.56, 0.72), 0.08, metal=0.35, coat=0.7, spec=0.8)
    MATS['window_warm'] = emit_mat("MAT_WindowWarm", (1.0, 0.70, 0.36), 1.6)
    MATS['window_rose'] = emit_mat("MAT_WindowRose", (1.0, 0.50, 0.42), 1.2)
    MATS['door_wood'] = new_mat("MAT_DoorWood", (0.26, 0.14, 0.08), 0.45, coat=0.2)
    MATS['door_red'] = new_mat("MAT_DoorRed", (0.58, 0.11, 0.08), 0.42, coat=0.25)
    MATS['door_teal'] = new_mat("MAT_DoorTeal", (0.06, 0.34, 0.35), 0.42, coat=0.25)
    MATS['door_blue'] = new_mat("MAT_DoorBlue", (0.08, 0.22, 0.44), 0.42, coat=0.25)
    MATS['tower_stone'] = new_mat("MAT_TowerStone", (0.86, 0.79, 0.64), 0.6, coat=0.15)
    MATS['tower_trim'] = new_mat("MAT_TowerTrim", (0.74, 0.62, 0.45), 0.58)
    MATS['spire_green'] = new_mat("MAT_SpireGreen", (0.20, 0.48, 0.42), 0.48, metal=0.35, coat=0.3)
    MATS['spire_teal'] = new_mat("MAT_SpireTeal", (0.10, 0.38, 0.40), 0.46, metal=0.3, coat=0.3)
    MATS['clock_face'] = new_mat("MAT_ClockFace", (0.95, 0.91, 0.80), 0.4, coat=0.2)
    MATS['clock_hand'] = new_mat("MAT_ClockHand", (0.04, 0.04, 0.05), 0.4)
    # ---- vegetation ----
    MATS['trunk'] = new_mat("MAT_Trunk", (0.27, 0.18, 0.11), 0.82)
    MATS['trunk_palm'] = new_mat("MAT_TrunkPalm", (0.45, 0.34, 0.22), 0.78)
    MATS['leaf_green'] = new_mat("MAT_LeafGreen", (0.14, 0.38, 0.12), 0.68, coat=0.15)
    MATS['leaf_light'] = new_mat("MAT_LeafLight", (0.36, 0.54, 0.15), 0.65, coat=0.15)
    MATS['leaf_olive'] = new_mat("MAT_LeafOlive", (0.34, 0.42, 0.20), 0.7)
    MATS['leaf_palm'] = new_mat("MAT_LeafPalm", (0.16, 0.44, 0.15), 0.55, coat=0.2)
    MATS['leaf_palm_light'] = new_mat("MAT_LeafPalmLight", (0.34, 0.58, 0.20), 0.55, coat=0.2)
    MATS['flower_pink'] = new_mat("MAT_FlowerPink", (0.94, 0.36, 0.52), 0.55)
    MATS['flower_yellow'] = new_mat("MAT_FlowerYellow", (0.98, 0.76, 0.16), 0.55)
    MATS['flower_red'] = new_mat("MAT_FlowerRed", (0.86, 0.16, 0.12), 0.55)
    MATS['flower_white'] = new_mat("MAT_FlowerWhite", (0.95, 0.92, 0.84), 0.55)
    MATS['flower_purple'] = new_mat("MAT_FlowerPurple", (0.56, 0.34, 0.78), 0.55)
    # ---- boats ----
    hull_cols = {
        'navy': ('MAT_HullNavy', (0.04, 0.10, 0.22)),
        'royal': ('MAT_HullRoyal', (0.05, 0.22, 0.50)),
        'red': ('MAT_HullRed', (0.76, 0.13, 0.09)),
        'coral': ('MAT_HullCoral', (0.90, 0.33, 0.22)),
        'orange': ('MAT_HullOrange', (0.94, 0.44, 0.08)),
        'yellow': ('MAT_HullYellow', (0.96, 0.74, 0.12)),
        'teal': ('MAT_HullTeal', (0.05, 0.42, 0.42)),
        'sky': ('MAT_HullSky', (0.24, 0.56, 0.78)),
        'white': ('MAT_HullWhite', (0.92, 0.90, 0.84)),
        'green': ('MAT_HullGreen', (0.10, 0.40, 0.22)),
    }
    for key, (mn, colr) in hull_cols.items():
        MATS['hull_' + key] = new_mat(mn, colr, 0.3, coat=0.55, coat_rough=0.06)
    MATS['antifouling'] = new_mat("MAT_Antifouling", (0.38, 0.07, 0.06), 0.42, coat=0.35)
    MATS['boat_deck'] = make_wood("MAT_BoatDeck", (0.42, 0.29, 0.16), (0.65, 0.48, 0.29), rough=0.42, coat=0.3, axis='X', scale=1.6)
    MATS['cabin_cream'] = new_mat("MAT_CabinCream", (0.92, 0.86, 0.72), 0.38, coat=0.4)
    MATS['cabin_white'] = new_mat("MAT_CabinWhite", (0.94, 0.93, 0.88), 0.36, coat=0.45)
    MATS['cabin_yellow'] = new_mat("MAT_CabinYellow", (0.94, 0.76, 0.30), 0.38, coat=0.4)
    MATS['cabin_teal'] = new_mat("MAT_CabinTeal", (0.09, 0.42, 0.44), 0.38, coat=0.4)
    MATS['boat_window'] = new_mat("MAT_BoatWindow", (0.03, 0.10, 0.15), 0.05, metal=0.6, coat=0.8, coat_rough=0.02)
    MATS['flag_red'] = new_mat("MAT_FlagRed", (0.82, 0.12, 0.08), 0.55)
    MATS['flag_yellow'] = new_mat("MAT_FlagYellow", (0.96, 0.72, 0.12), 0.55)
    MATS['flag_blue'] = new_mat("MAT_FlagBlue", (0.08, 0.28, 0.62), 0.55)
    MATS['flag_orange'] = new_mat("MAT_FlagOrange", (0.94, 0.40, 0.08), 0.55)
    # ---- people ----
    MATS['skin_a'] = new_mat("MAT_SkinA", (0.82, 0.60, 0.44), 0.6)
    MATS['skin_b'] = new_mat("MAT_SkinB", (0.66, 0.45, 0.32), 0.6)
    MATS['skin_c'] = new_mat("MAT_SkinC", (0.92, 0.74, 0.60), 0.58)
    MATS['hair_dark'] = new_mat("MAT_HairDark", (0.05, 0.04, 0.035), 0.62)
    MATS['hair_brown'] = new_mat("MAT_HairBrown", (0.24, 0.14, 0.08), 0.62)
    MATS['hair_grey'] = new_mat("MAT_HairGrey", (0.66, 0.65, 0.63), 0.62)
    MATS['raincoat_yellow'] = new_mat("MAT_RaincoatYellow", (0.96, 0.74, 0.10), 0.32, coat=0.5, coat_rough=0.08)
    MATS['raincoat_red'] = new_mat("MAT_RaincoatRed", (0.82, 0.15, 0.10), 0.32, coat=0.5, coat_rough=0.08)
    MATS['raincoat_teal'] = new_mat("MAT_RaincoatTeal", (0.06, 0.42, 0.46), 0.32, coat=0.5, coat_rough=0.08)
    MATS['raincoat_blue'] = new_mat("MAT_RaincoatBlue", (0.10, 0.26, 0.56), 0.32, coat=0.5, coat_rough=0.08)
    MATS['raincoat_cream'] = new_mat("MAT_RaincoatCream", (0.88, 0.82, 0.68), 0.42, coat=0.3)
    MATS['apron_white'] = new_mat("MAT_ApronWhite", (0.90, 0.88, 0.82), 0.65)
    MATS['apron_teal'] = new_mat("MAT_ApronTeal", (0.07, 0.34, 0.36), 0.6)
    MATS['pants_dark'] = new_mat("MAT_PantsDark", (0.08, 0.10, 0.14), 0.68)
    MATS['pants_blue'] = new_mat("MAT_PantsBlue", (0.14, 0.22, 0.36), 0.68)
    MATS['pants_tan'] = new_mat("MAT_PantsTan", (0.52, 0.41, 0.27), 0.68)
    MATS['boots_yellow'] = new_mat("MAT_BootsYellow", (0.94, 0.70, 0.08), 0.25, coat=0.6, coat_rough=0.08)
    MATS['boots_red'] = new_mat("MAT_BootsRed", (0.78, 0.12, 0.09), 0.25, coat=0.6, coat_rough=0.08)
    MATS['boots_green'] = new_mat("MAT_BootsGreen", (0.08, 0.28, 0.20), 0.3, coat=0.5)
    MATS['umbrella_yellow'] = new_mat("MAT_UmbrellaYellow", (0.97, 0.72, 0.10), 0.42, coat=0.3)
    MATS['umbrella_red'] = new_mat("MAT_UmbrellaRed", (0.82, 0.13, 0.10), 0.42, coat=0.3)
    MATS['umbrella_teal'] = new_mat("MAT_UmbrellaTeal", (0.06, 0.44, 0.46), 0.42, coat=0.3)
    MATS['umbrella_clear'] = new_mat("MAT_UmbrellaClear", (0.72, 0.86, 0.92), 0.08, alpha=0.38, coat=0.6, coat_rough=0.04, spec=0.8)
    MATS['umbrella_pink'] = new_mat("MAT_UmbrellaPink", (0.92, 0.46, 0.58), 0.42, coat=0.3)
    MATS['umbrella_orange'] = new_mat("MAT_UmbrellaOrange", (0.94, 0.42, 0.10), 0.42, coat=0.3)
    # ---- gulls ----
    MATS['gull_white'] = new_mat("MAT_GullWhite", (0.94, 0.93, 0.90), 0.55)
    MATS['gull_grey'] = new_mat("MAT_GullGrey", (0.58, 0.62, 0.66), 0.58)
    MATS['gull_wingtip'] = new_mat("MAT_GullWingtip", (0.08, 0.09, 0.10), 0.58)
    MATS['beak_orange'] = new_mat("MAT_BeakOrange", (0.96, 0.50, 0.08), 0.45, coat=0.2)
    # ---- lanterns / glass / emissive ----
    MATS['glass'] = new_mat("MAT_Glass", (0.60, 0.80, 0.88), 0.04, alpha=0.18, coat=0.7, coat_rough=0.02, spec=0.9, ior=1.46)
    MATS['glass_clear'] = new_mat("MAT_GlassClear", (0.78, 0.90, 0.94), 0.03, alpha=0.12, coat=0.6, spec=0.95)
    MATS['lantern_red'] = new_mat("MAT_LanternRed", (0.86, 0.14, 0.08), 0.4, emit=(1.0, 0.22, 0.10), strength=1.6)
    MATS['lantern_warm'] = emit_mat("MAT_LanternWarm", (1.0, 0.72, 0.35), 5.0)
    MATS['bulb_warm'] = emit_mat("MAT_BulbWarm", (1.0, 0.78, 0.45), 7.0)
    MATS['lighthouse_lamp'] = emit_mat("MAT_LighthouseLamp", (1.0, 0.86, 0.55), 9.0)
    MATS['lamp_iron'] = new_mat("MAT_LampIron", (0.045, 0.11, 0.09), 0.42, metal=0.55, coat=0.3)
    MATS['lamp_glass'] = new_mat("MAT_LampGlass", (0.96, 0.86, 0.64), 0.25, alpha=0.85, emit=(1.0, 0.72, 0.38), strength=1.2)
    MATS['tower_red'] = new_mat("MAT_TowerRed", (0.82, 0.16, 0.10), 0.42, coat=0.35)
    MATS['tower_white'] = new_mat("MAT_TowerWhite", (0.93, 0.91, 0.85), 0.45, coat=0.3)
    MATS['beacon_green'] = new_mat("MAT_BeaconGreen", (0.06, 0.50, 0.32), 0.4, coat=0.3)
    MATS['beacon_red'] = new_mat("MAT_BeaconRed", (0.80, 0.13, 0.09), 0.4, coat=0.3)
    # ---- rain ----
    MATS['rain'] = new_mat("MAT_Rain", (0.72, 0.82, 0.96), 0.06, emit=(0.70, 0.82, 1.0), strength=1.0, alpha=0.20, spec=0.8)
    MATS['rain_bright'] = new_mat("MAT_RainBright", (1.0, 0.90, 0.72), 0.06, emit=(1.0, 0.86, 0.62), strength=2.0, alpha=0.30, spec=0.8)
    MATS['splash'] = new_mat("MAT_SplashRing", (0.88, 0.94, 1.0), 0.08, emit=(0.86, 0.93, 1.0), strength=0.8, alpha=0.28)
    return MATS

def M(name):
    return MATS[name]

# ------------------------------------------------------------------
#  Object helpers
# ------------------------------------------------------------------
def _c(coll):
    return coll if isinstance(coll, bpy.types.Collection) else get_coll(coll)

def box(name, sx, sy, sz, loc, mat, coll, rot=(0, 0, 0), bevel=0.0, bsegs=2, pre=None):
    return k.add_box(name, sx, sy, sz, mat, _c(coll), loc=loc, rot=rot, bevel=bevel, bsegs=bsegs, pre=pre)

def cyl(name, r, h, loc, mat, coll, axis='Z', r_top=None, segs=24, bevel=0.0, rot_extra=0.0, pre=None):
    rot = {'Z': (0, 0, rot_extra), 'X': (0, 90, rot_extra), 'Y': (90, 0, rot_extra)}[axis]
    return k.add_cyl(name, r, h, mat, _c(coll), zc=0.0, r_top=r_top, segs=segs, loc=loc, rot=rot, bevel=bevel, pre=pre)

def sphere(name, r, loc, mat, coll, scale=(1, 1, 1), segs=24, rings=14, rot=(0, 0, 0), pre=None):
    return k.add_sphere(name, r, mat, _c(coll), zc=0.0, segs=segs, rings=rings, loc=loc, scale=scale, rot=rot, pre=pre)

def torus(name, R, r, loc, mat, coll, rot=(0, 0, 0), seg_major=28, seg_minor=10, pre=None):
    return k.add_torus(name, R, r, mat, _c(coll), zc=0.0, seg_major=seg_major, seg_minor=seg_minor, loc=loc, rot=rot, pre=pre)

def tube(name, points, r, mat, coll, segs=10, pre=None):
    return k.add_tube(name, points, r, mat, _c(coll), segs=segs, pre=pre)

def plane_xy(name, x0, x1, y0, y1, z, mat, coll, subdiv=0):
    c = _c(coll)
    if subdiv <= 0:
        bm = bmesh.new()
        vs = [bm.verts.new((x0, y0, z)), bm.verts.new((x1, y0, z)), bm.verts.new((x1, y1, z)), bm.verts.new((x0, y1, z))]
        bm.faces.new(vs)
        return k.finalize(name, bm, mat, c, smooth=False)
    nx, ny = subdiv, max(1, int(subdiv * abs(y1 - y0) / max(1e-3, abs(x1 - x0))))
    bm = bmesh.new()
    grid = []
    for j in range(ny + 1):
        row = []
        y = y0 + (y1 - y0) * j / ny
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    return k.finalize(name, bm, mat, c, smooth=False)

def plane_xz(name, x0, x1, z0, z1, y, mat, coll, normal=-1):
    """Vertical panel at y=const facing -Y (south) by default."""
    c = _c(coll)
    bm = bmesh.new()
    vs = [bm.verts.new((x0, y, z0)), bm.verts.new((x1, y, z0)), bm.verts.new((x1, y, z1)), bm.verts.new((x0, y, z1))]
    if normal > 0:
        vs.reverse()
    bm.faces.new(vs)
    return k.finalize(name, bm, mat, c, smooth=False)

def prism_z(name, pts2d, z0, z1, mat, coll, bevel=0.0):
    c = _c(coll)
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

def text_obj(name, text, size, loc, rot, mat, coll, font=None, extrude=0.015, width=None, scale_y=1.0,
             align_x='CENTER', align_y='CENTER', spacing=1.0, pre=None):
    c = _c(coll)
    f = font or FONT_BOLD
    if not os.path.exists(f):
        f = None
    ob = nmh.text_obj(name, text, size, loc, rot, mat, c, font=f, extrude=extrude, width=width, scale_y=scale_y,
                      align_x=align_x, align_y=align_y, spacing=spacing)
    if pre is not None:
        ob.matrix_world = pre @ ob.matrix_world
    return ob

FONT_BOLD = "/System/Library/Fonts/Supplemental/DIN Alternate Bold.ttf"
FONT_COND = "/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf"
FONT_ARIALUNI = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"
FONT_HEITI = "/System/Library/Fonts/STHeiti Medium.ttc"
FONT_IMPACT = "/System/Library/Fonts/Supplemental/Impact.ttf"
FONT_FUTURA = "/System/Library/Fonts/Supplemental/Futura.ttc"
FONT_GEORGIA = "/System/Library/Fonts/Supplemental/Georgia Bold.ttf"
if not os.path.exists(FONT_HEITI):
    FONT_HEITI = FONT_ARIALUNI

def transform_collection(coll, M):
    c = _c(coll)
    for ob in c.objects:
        ob.matrix_world = M @ ob.matrix_world

# ------------------------------------------------------------------
#  Batch extensions
# ------------------------------------------------------------------
def add_obox(b, center, dims, mat, rx=0.0, ry=0.0, rz=0.0, smooth=False):
    """Add an oriented box (rx, ry, rz in radians) to a MeshBatch."""
    cx, cy, cz = center; sx, sy, sz = dims
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    loc = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
           (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    Mx = Euler((rx, ry, rz), 'XYZ').to_matrix()
    out = []
    for x, y, z in loc:
        v = Mx @ Vector((x, y, z))
        out.append((cx + v.x, cy + v.y, cz + v.z))
    fs = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    b.add(out, fs, mat, smooth)

def batch_rock(b, center, radii, mat, seed=0, segs=8, rings=5, rot_z=0.0):
    """Add an irregular faceted rock to a MeshBatch."""
    rnd = random.Random(seed)
    cx, cy, cz = center; rx, ry, rz = radii
    verts = [(0, 0, rz)]
    for r in range(1, rings):
        th = pi * r / rings
        z = rz * cos(th) * (0.86 + 0.26 * rnd.random())
        rr = sin(th)
        for s in range(segs):
            a = 2 * pi * s / segs + rnd.uniform(-0.14, 0.14)
            k_ = 0.80 + 0.36 * rnd.random()
            verts.append((rx * rr * cos(a) * k_, ry * rr * sin(a) * k_, z))
    verts.append((0, 0, -rz))
    faces = []
    for s in range(segs):
        faces.append((0, 1 + s, 1 + (s + 1) % segs))
    for r in range(rings - 2):
        base = 1 + r * segs; nxt = base + segs
        for s in range(segs):
            t = (s + 1) % segs
            faces.append((base + s, nxt + s, nxt + t, base + t))
    last = 1 + (rings - 2) * segs; bot = len(verts) - 1
    for s in range(segs):
        faces.append((last + (s + 1) % segs, last + s, bot))
    c, sn = cos(radians(rot_z)), sin(radians(rot_z))
    out = [(cx + x * c - y * sn, cy + x * sn + y * c, cz + z) for x, y, z in verts]
    b.add(out, faces, mat, smooth=True)

def batch_torus(b, center, R, r, mat, axis='Z', rot_z=0.0, seg_major=12, seg_minor=6, arc=2 * pi, start=0.0, scale_z=1.0):
    cx, cy, cz = center
    verts = []; faces = []
    closed = abs(arc - 2 * pi) < 1e-4
    nmaj = seg_major if closed else seg_major + 1
    for i in range(nmaj):
        a = start + arc * (i / seg_major)
        ca, sa = cos(a), sin(a)
        for j in range(seg_minor):
            bb = 2 * pi * j / seg_minor
            rr = R + r * cos(bb)
            z = r * sin(bb) * scale_z
            if axis == 'Z':
                v = (rr * ca, rr * sa, z)
            elif axis == 'X':
                v = (z, rr * ca, rr * sa)
            else:
                v = (rr * ca, z, rr * sa)
            c, sn = cos(radians(rot_z)), sin(radians(rot_z))
            verts.append((cx + v[0] * c - v[1] * sn, cy + v[0] * sn + v[1] * c, cz + v[2]))
    lim = seg_major if closed else seg_major
    for i in range(lim):
        i2 = (i + 1) % nmaj if closed else i + 1
        for j in range(seg_minor):
            j2 = (j + 1) % seg_minor
            faces.append((i * seg_minor + j, i2 * seg_minor + j, i2 * seg_minor + j2, i * seg_minor + j2))
    b.add(verts, faces, mat, smooth=True)

def batch_disc(b, center, rx, ry, mat, segs=16, rot_z=0.0, z_jitter=0.0, seed=0):
    rnd = random.Random(seed)
    cx, cy, cz = center
    vs = [(cx, cy, cz + rnd.uniform(-z_jitter, z_jitter))]
    c, sn = cos(radians(rot_z)), sin(radians(rot_z))
    for i in range(segs):
        a = 2 * pi * i / segs
        s = 0.85 + 0.3 * rnd.random()
        x = rx * cos(a) * s; y = ry * sin(a) * s
        vs.append((cx + x * c - y * sn, cy + x * sn + y * c, cz + rnd.uniform(-z_jitter, z_jitter)))
    faces = [(0, 1 + i, 1 + (i + 1) % segs) for i in range(segs)]
    b.add(vs, faces, mat, smooth=False)

def batch_cone(b, base_center, r, h, mat, segs=10, r_top=0.0, axis='Z', rot_z=0.0, smooth=False):
    cx, cy, cz = base_center
    h2 = h / 2
    vs = []
    for z, rr in ((-h2, r), (h2, r_top)):
        for i in range(segs):
            a = 2 * pi * i / segs
            x, y = rr * cos(a), rr * sin(a)
            if axis == 'Z': v = (x, y, z)
            elif axis == 'X': v = (z, x, y)
            else: v = (x, z, y)
            c, sn = cos(radians(rot_z)), sin(radians(rot_z))
            vs.append((cx + v[0] * c - v[1] * sn, cy + v[0] * sn + v[1] * c, cz + v[2]))
    fs = []
    for i in range(segs):
        j = (i + 1) % segs
        fs.append((i, j, segs + j, segs + i))
    fs.append(tuple(reversed(range(segs))))
    if r_top > 1e-4:
        fs.append(tuple(range(segs, 2 * segs)))
    b.add(vs, fs, mat, smooth=smooth)

# ------------------------------------------------------------------
#  lights
# ------------------------------------------------------------------
def add_point(name, loc, energy, color=(1, 1, 1), radius=0.25, coll="90_Lights"):
    c = get_coll(coll)
    ld = bpy.data.lights.new(name, 'POINT')
    ld.energy = energy; ld.color = color; ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld); c.objects.link(ob); ob.location = loc
    return ob

def add_area(name, loc, target, energy, size=1.0, size_y=None, color=(1, 1, 1), coll="90_Lights"):
    c = get_coll(coll)
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy; ld.color = color
    ld.shape = 'RECTANGLE' if size_y is not None else 'SQUARE'
    ld.size = size
    if size_y is not None: ld.size_y = size_y
    ob = bpy.data.objects.new(name, ld); c.objects.link(ob); ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob

def add_spot(name, loc, target, energy, color=(1, 1, 1), angle=55.0, blend=0.6, radius=0.15, coll="90_Lights"):
    c = get_coll(coll)
    ld = bpy.data.lights.new(name, 'SPOT')
    ld.energy = energy; ld.color = color; ld.spot_size = radians(angle); ld.spot_blend = blend; ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld); c.objects.link(ob); ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob

log("sh_helpers loaded")

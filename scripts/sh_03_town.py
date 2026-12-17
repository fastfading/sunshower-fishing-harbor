# -*- coding: utf-8 -*-
"""Waterfront buildings, hillside town, clock tower, vegetation, far mountains."""
import bpy, bmesh, math, random
from math import sin, cos, pi, radians, exp, sqrt, atan2
from mathutils import Vector, Matrix
from sh_helpers import *
from sh_01_harbor_base import terrain_h

# ------------------------------------------------------------------
#  bespoke waterfront buildings
# ------------------------------------------------------------------
def build_net_loft(coll):
    x0, x1, y0, y1 = -44.6, -28.6, 5.3, 12.9
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    w, d = x1 - x0, y1 - y0
    wall_h, roof_h = 4.1, 2.1
    zb = QZ
    # body: blue timber boards
    box("NetLoft_Body", w, d, wall_h, (cx, cy, zb + wall_h / 2), M('wood_blue'), coll, bevel=0.08)
    # horizontal plank lines (thin cream/navy strips)
    det = MeshBatch("NetLoft_TrimBatch")
    for i in range(1, 7):
        det.box((cx, y0 - 0.02, zb + i * wall_h / 7.0), (w + 0.04, 0.07, 0.045), M('navy'))
    det.box((cx, cy, zb + 0.25), (w + 0.3, d + 0.3, 0.5), M('stone_light'))
    det.box((cx, cy, zb + wall_h - 0.14), (w + 0.3, d + 0.3, 0.24), M('sign_cream'))
    # gable_x roof (ridge along X)
    gable_prism_x("NetLoft_Gable", cx, cy, w, d, zb + wall_h, roof_h, M('wood_blue'), coll)
    roof_slabs("NetLoft", cx, cy, w, d, zb + wall_h, roof_h, 'gable_x', M('roof_brown'), coll, eave=0.55)
    # big sliding doors (two) on south face
    for dx, mat in ((-3.9, 'wood_teal'), (2.7, 'wood_red')):
        det.box((cx + dx, y0 - 0.05, zb + 1.55), (3.0, 0.12, 2.9), M('sign_cream'))
        det.box((cx + dx, y0 - 0.11, zb + 1.5), (2.65, 0.08, 2.68), M(mat))
        for k in range(4):
            det.box((cx + dx - 0.6 + k * 0.4, y0 - 0.165, zb + 1.5), (0.045, 0.04, 2.6), M('wood_cream'))
        det.box((cx + dx, y0 - 0.17, zb + 1.5), (2.65, 0.05, 0.09), M('wood_cream'))
        det.box((cx + dx + 0.4, y0 - 0.2, zb + 1.42), (0.07, 0.08, 0.36), M('iron'))
        # track
        det.box((cx + dx, y0 - 0.15, zb + 2.98), (3.3, 0.11, 0.09), M('iron_dark'))
    # small office window left
    det.box((cx - 6.2, y0 - 0.06, zb + 2.05), (1.35, 0.13, 1.5), M('sign_cream'))
    det.box((cx - 6.2, y0 - 0.13, zb + 2.05), (1.1, 0.07, 1.25), M('window_warm'))
    det.box((cx - 6.2, y0 - 0.175, zb + 2.05), (0.06, 0.04, 1.25), M('sign_navy'))
    det.box((cx - 6.2, y0 - 0.175, zb + 2.05), (1.1, 0.04, 0.06), M('sign_navy'))
    det.finalize(coll, bevel=0.02, bsegs=1)
    # sign board
    box("NetLoft_Sign", 11.8, 0.16, 0.88, (cx - 0.8, y0 - 0.16, zb + 3.55), M('sign_navy'), coll, bevel=0.03)
    text_obj("NetLoft_SignCN", "网具坊", 0.58, (cx - 4.1, y0 - 0.27, zb + 3.58), (90, 0, 0), M('sign_text_cream'), coll, font=FONT_HEITI, extrude=0.025, width=1.9)
    text_obj("NetLoft_SignEN", "HARBOR NET LOFT", 0.34, (cx + 1.7, y0 - 0.27, zb + 3.68), (90, 0, 0), M('sign_text_gold'), coll, font=FONT_BOLD, extrude=0.025, width=5.2)
    text_obj("NetLoft_SignSub", "ROPE / NETS / BUOYS / SINCE 1962", 0.16, (cx + 1.7, y0 - 0.27, zb + 3.34), (90, 0, 0), M('sign_text_cream'), coll, font=FONT_BOLD, extrude=0.02, width=4.4)
    # roof ridge sign shape: big fish weathervane
    return

def build_harbor_office(coll):
    x0, x1, y0, y1 = 25.4, 38.8, 5.0, 12.2
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    w, d = x1 - x0, y1 - y0
    wall_h = 4.3
    zb = QZ
    box("HarborOffice_Body", w, d, wall_h, (cx, cy, zb + wall_h / 2), M('house_cream'), coll, bevel=0.08)
    # hip roof with terracotta
    hip_roof("HarborOffice_Roof", cx, cy, w, d, zb + wall_h, 2.9, 0.55, M('roof_red'), coll)
    det = MeshBatch("HarborOffice_Details")
    det.box((cx, cy, zb + 0.25), (w + 0.35, d + 0.35, 0.5), M('stone_light'))
    det.box((cx, cy, zb + wall_h - 0.13), (w + 0.36, d + 0.36, 0.26), M('trim_white'))
    # corner pilasters
    for sx in (-1, 1):
        for yy in (y0 - 0.06, y1 + 0.06):
            det.box((cx + sx * (w / 2 - 0.12), yy, zb + wall_h / 2), (0.5, 0.22, wall_h), M('trim_white'))
    # central clock gable / pediment above door
    det.box((cx, y0 - 0.12, zb + wall_h + 0.25), (3.8, 0.3, 1.1), M('trim_white'))
    # clock on facade
    add_clock_face("OfficeClock", cx, y0 - 0.30, zb + 5.35, 0.62, coll, det)
    # door + windows
    det.box((cx, y0 - 0.06, zb + 1.45), (2.4, 0.14, 2.7), M('sign_teal'))
    det.box((cx, y0 - 0.13, zb + 1.38), (2.05, 0.08, 2.42), M('door_teal'))
    for sx in (-0.52, 0.52):
        det.box((cx + sx, y0 - 0.185, zb + 1.7), (0.75, 0.045, 1.15), M('window_sky'))
        det.box((cx + sx, y0 - 0.21, zb + 1.7), (0.055, 0.04, 1.15), M('trim_white'))
    det.box((cx, y0 - 0.185, zb + 1.7), (0.1, 0.06, 1.2), M('brass'))
    # windows with blue shutters on both sides
    for wx in (cx - 4.7, cx + 4.7):
        add_window(det, wx, y0 - 0.02, zb + 2.05, 1.15, 1.6, M('window_warm' if wx < cx else 'window_glass'), M('shutter_blue'), M('trim_white'), flowers=True, flower_batch=None, rnd=random.Random(3))
    # sign
    det.box((cx, y0 - 0.17, zb + 3.55), (8.8, 0.12, 0.6), M('sign_navy'))
    # life ring & lamp beside door
    det.cylinder((cx + 2.35, y0 - 0.15, zb + 2.85), 0.28, 0.08, M('iron'), segs=12, axis='Y')
    batch_cone(det, (cx + 2.35, y0 - 0.52, zb + 2.6), 0.26, 0.28, M('lamp_iron'), segs=10, r_top=0.08, axis='Y')
    det.ellipsoid((cx + 2.35, y0 - 0.56, zb + 2.52), (0.11, 0.11, 0.13), M('bulb_warm'), segs=8, rings=5)
    det.finalize(coll, bevel=0.02, bsegs=1)
    text_obj("HarborOffice_CN", "港务处", 0.42, (cx - 2.6, y0 - 0.25, zb + 3.57), (90, 0, 0), M('sign_text_cream'), coll, font=FONT_HEITI, extrude=0.022, width=1.55)
    text_obj("HarborOffice_EN", "SUNSHOWER HARBOR OFFICE", 0.25, (cx + 1.55, y0 - 0.25, zb + 3.62), (90, 0, 0), M('sign_text_gold'), coll, font=FONT_BOLD, extrude=0.02, width=5.0)
    text_obj("HarborOffice_Sub", "TIDE / WEATHER / BERTHING", 0.13, (cx + 1.55, y0 - 0.25, zb + 3.38), (90, 0, 0), M('sign_text_cream'), coll, font=FONT_BOLD, extrude=0.016, width=4.1)
    # flagpole on roof
    cyl("HarborOffice_FlagPole", 0.065, 5.2, (cx - w * 0.28, cy, zb + wall_h + 4.2), M('white'), coll, segs=10)
    sphere("HarborOffice_FlagPoleTop", 0.12, (cx - w * 0.28, cy, zb + wall_h + 6.85), M('gold'), coll, segs=12, rings=8)
    # flag (waving look via two angled panels)
    fb = MeshBatch("HarborOffice_Flag")
    fx = cx - w * 0.28
    fb.add([(fx, cy, zb + wall_h + 6.7), (fx + 2.1, cy + 0.12, zb + wall_h + 6.42), (fx + 2.1, cy + 0.12, zb + wall_h + 5.42), (fx, cy, zb + wall_h + 5.75)], [(0, 1, 2, 3)], M('flag_red'), smooth=True)
    fb.add([(fx + 0.72, cy + 0.04, zb + wall_h + 6.52), (fx + 0.72, cy + 0.04, zb + wall_h + 5.64), (fx + 1.45, cy + 0.09, zb + wall_h + 5.52), (fx + 1.45, cy + 0.09, zb + wall_h + 6.44)], [(0, 1, 2, 3)], M('flag_yellow'))
    fb.finalize(coll)
    # bench outside
    return

def add_clock_face(name, x, y, z, r, coll, batch=None):
    # rim, face, hour ticks, hands — facing -Y
    if batch is not None:
        batch.cylinder((x, y, z), r * 1.12, 0.12, M('tower_trim'), segs=24, axis='Y')
        batch.cylinder((x, y - 0.08, z), r, 0.08, M('clock_face'), segs=24, axis='Y')
        for i in range(12):
            a = 2 * pi * i / 12
            batch.box((x + sin(a) * r * 0.82, y - 0.135, z + cos(a) * r * 0.82), (0.07 if i % 3 == 0 else 0.045, 0.03, 0.16 if i % 3 == 0 else 0.09), M('clock_hand'))
        # hands at 10:10
        ah, am = 0.55, -1.02
        add_obox(batch, (x + sin(ah) * r * 0.28, y - 0.16, z + cos(ah) * r * 0.28), (0.065, 0.04, r * 0.64), M('clock_hand'), ry=ah)
        add_obox(batch, (x + sin(am) * r * 0.40, y - 0.17, z + cos(am) * r * 0.40), (0.05, 0.04, r * 0.88), M('clock_hand'), ry=am)
        batch.cylinder((x, y - 0.2, z), 0.075, 0.08, M('gold'), segs=10, axis='Y')
    else:
        cyl(name + "_Rim", r * 1.1, 0.12, (x, y, z), M('tower_trim'), coll, axis='Y', segs=28)
        cyl(name + "_Face", r, 0.08, (x, y - 0.08, z), M('clock_face'), coll, axis='Y', segs=28)
        for i in range(12):
            a = 2 * pi * i / 12
            box(name + "_Tick%d" % i, 0.06, 0.03, 0.15, (x + sin(a) * r * 0.82, y - 0.135, z + cos(a) * r * 0.82), M('clock_hand'), coll, rot=(0, 0, -a))
        box(name + "_HandH", 0.06, 0.04, r * 0.58, (x + 0.16, y - 0.16, z + 0.22), M('clock_hand'), coll, rot=(0, radians(-36), 0))
        box(name + "_HandM", 0.05, 0.04, r * 0.8, (x - 0.24, y - 0.17, z + 0.2), M('clock_hand'), coll, rot=(0, radians(58), 0))
        cyl(name + "_Pin", 0.075, 0.08, (x, y - 0.2, z), M('gold'), coll, axis='Y', segs=10)

# ------------------------------------------------------------------
#  roof helpers
# ------------------------------------------------------------------
def gable_prism_y(name, cx, cy, w, d, z0, roof_h, mat, coll, thick=None):
    """Attic triangular prism with gable triangle facing south/north (ridge along Y)."""
    bm = bmesh.new()
    y0, y1 = cy - d / 2, cy + d / 2
    a = bm.verts.new((cx - w / 2, y0, z0)); b = bm.verts.new((cx + w / 2, y0, z0)); c = bm.verts.new((cx, y0, z0 + roof_h))
    a2 = bm.verts.new((cx - w / 2, y1, z0)); b2 = bm.verts.new((cx + w / 2, y1, z0)); c2 = bm.verts.new((cx, y1, z0 + roof_h))
    bm.faces.new((a, b, c)); bm.faces.new((b2, a2, c2))
    bm.faces.new((a, a2, c2, c)); bm.faces.new((b, c, c2, b2))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return k.finalize(name, bm, mat, coll, smooth=False)

def gable_prism_x(name, cx, cy, w, d, z0, roof_h, mat, coll):
    bm = bmesh.new()
    x0, x1 = cx - w / 2, cx + w / 2
    def tri(x):
        return [bm.verts.new((x, cy - d / 2, z0)), bm.verts.new((x, cy + d / 2, z0)), bm.verts.new((x, cy, z0 + roof_h))]
    a, b, c = tri(x0); a2, b2, c2 = tri(x1)
    bm.faces.new((a, b, c)); bm.faces.new((b2, a2, c2))
    bm.faces.new((a, c, c2, a2)); bm.faces.new((b, b2, c2, c))
    # sloped sides only; end triangles already added above
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return k.finalize(name, bm, mat, coll, smooth=False)

def roof_slabs(name, cx, cy, w, d, zt, roof_h, roof_type, roof_mat, coll, eave=0.45, thick=0.16):
    if roof_type == 'gable_y':
        half = w / 2.0
        ang = atan2(roof_h, half)
        run = half + eave
        slope_len = run / cos(ang)
        for side in (1, -1):
            cxx = cx + side * run / 2.0
            czz = zt - (run / 2.0) * (roof_h / half) + 0.06
            box(name + "_RoofSlope_%s" % ("E" if side > 0 else "W"), slope_len + 0.08, d + eave * 1.6, thick, (cxx, cy, czz), roof_mat, coll, rot=(0, side * ang, 0), bevel=0.045)
        box(name + "_Ridge", 0.30, d + eave * 1.75, 0.15, (cx, cy, zt + 0.13), M('roof_rust'), coll, bevel=0.04)
        # cream bargeboards along the two front gable edges
        for side in (1, -1):
            bx = cx + side * (run / 2.0)
            bz = zt - (run / 2.0) * (roof_h / half) - 0.06
            box(name + "_Barge_%d" % side, slope_len * 0.98, 0.12, 0.16, (bx, cy - d / 2 - eave * 0.8, bz), M('trim_white'), coll, rot=(0, side * ang, 0), bevel=0.02)
    elif roof_type == 'gable_x':
        half = d / 2.0
        ang = atan2(roof_h, half)
        run = half + eave
        slope_len = run / cos(ang)
        for side in (1, -1):
            cyy = cy + side * run / 2.0
            czz = zt - (run / 2.0) * (roof_h / half) + 0.06
            box(name + "_RoofSlope_%s" % ("N" if side > 0 else "S"), w + eave * 1.6, slope_len + 0.08, thick, (cx, cyy, czz), roof_mat, coll, rot=(side * ang, 0, 0), bevel=0.045)
        box(name + "_Ridge", w + eave * 1.75, 0.30, 0.15, (cx, cy, zt + 0.13), M('roof_rust'), coll, bevel=0.04)
        # eave fascia front
        y_e = cy - run
        z_e = zt - run * (roof_h / half) - 0.02
        box(name + "_EaveFascia", w + eave * 1.65, 0.10, 0.17, (cx, y_e + 0.02, z_e), M('trim_white'), coll, bevel=0.02)

def hip_roof(name, cx, cy, w, d, z0, h, eave, mat, coll):
    # hipped roof with a short ridge along X
    W = w + 2 * eave; D = d + 2 * eave
    ridge_half = max(0.35, (W - D) / 2.0 + 0.35)
    x0, x1 = cx - W / 2, cx + W / 2; y0, y1 = cy - D / 2, cy + D / 2
    zt = z0 + h
    bm = bmesh.new()
    A = bm.verts.new((x0, y0, z0)); B = bm.verts.new((x1, y0, z0)); C = bm.verts.new((x1, y1, z0)); Dv = bm.verts.new((x0, y1, z0))
    R1 = bm.verts.new((cx - ridge_half, cy, zt)); R2 = bm.verts.new((cx + ridge_half, cy, zt))
    bm.faces.new((A, B, R2, R1)); bm.faces.new((C, Dv, R1, R2)); bm.faces.new((B, C, R2)); bm.faces.new((Dv, A, R1))
    # bottom to make solid
    bm.faces.new((A, Dv, C, B))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    ob = k.finalize(name, bm, mat, coll, smooth=False)
    k.add_bevel(ob, 0.06, 2, angle=25)
    # ridge cap + eave trim
    box(name + "_RidgeCap", ridge_half * 2 + 0.4, 0.28, 0.14, (cx, cy, zt + 0.06), M('roof_rust'), coll, bevel=0.035)
    for sx in (x0, x1):
        box(name + "_EaveTrim_%.1f" % sx, 0.16, D + 0.06, 0.16, (sx, cy, z0 - 0.04), M('trim_white'), coll, bevel=0.02)
    return ob

def add_window(det, x, y, zc, w, h, glass_mat, shutter_mat, trim_mat, flowers=False, flower_batch=None, rnd=None, rnd_flower=True, shutters=True):
    """Window assembly on a south-facing wall (wall face at ~y, protruding toward -Y)."""
    yf = y - 0.02
    # surround + sill
    det.box((x, yf - 0.03, zc), (w + 0.24, 0.14, h + 0.24), trim_mat)
    det.box((x, yf - 0.115, zc), (w, 0.06, h), glass_mat)
    # mullions
    det.box((x, yf - 0.155, zc), (0.065, 0.04, h), trim_mat)
    det.box((x, yf - 0.155, zc + h * 0.16), (w, 0.04, 0.065), trim_mat)
    det.box((x, yf - 0.06, zc - h / 2 - 0.16), (w + 0.42, 0.28, 0.10), trim_mat)
    if shutters:
        for side in (-1, 1):
            sx = x + side * (w / 2 + 0.23)
            det.box((sx, yf - 0.05, zc), (0.34, 0.09, h + 0.10), shutter_mat)
            det.box((sx, yf - 0.10, zc), (0.22, 0.03, h - 0.18), trim_mat if False else shutter_mat)
            # slat hints
            for k in (-0.24, 0.0, 0.24):
                det.box((sx, yf - 0.11, zc + k * h), (0.25, 0.03, 0.035), trim_mat)
    if flowers and flower_batch is not None:
        r = rnd or random.Random(1)
        det.box((x, yf - 0.25, zc - h / 2 - 0.31), (w + 0.22, 0.32, 0.26), M(r.choice(['wood_teal', 'wood_cream', 'wood_red'])))
        for k in range(7):
            fx = x + (k - 3) * (w + 0.05) / 7.0 + r.uniform(-0.04, 0.04)
            batch_ell(flower_batch, (fx, yf - 0.28 + r.uniform(-0.04, 0.06), zc - h / 2 - 0.13), (0.12, 0.12, 0.12), M(r.choice(['leaf_green', 'leaf_light'])))
            batch_ell(flower_batch, (fx + r.uniform(-0.05, 0.05), yf - 0.34, zc - h / 2 - 0.05 + r.uniform(0, 0.07)), (0.085, 0.08, 0.08), M(r.choice(['flower_pink', 'flower_yellow', 'flower_red', 'flower_white', 'flower_purple'])))

def batch_ell(b, center, radii, mat, segs=6, rings=4, rot_z=0.0):
    b.ellipsoid(center, radii, mat, segs=segs, rings=rings, rot_z=rot_z, smooth=True)

# ------------------------------------------------------------------
#  houses
# ------------------------------------------------------------------
SHUTTERS = {'shutter_green': 'shutter_green', 'shutter_blue': 'shutter_blue', 'shutter_red': 'shutter_red'}

def build_house(spec, det, flw, coll):
    (name, x, y, w, d, wall_h, body, roof_mat, roof_type, roof_h, storeys, shutter, door, shop, opts) = spec
    opts = opts or {}
    rnd = random.Random(sum(ord(ch) for ch in name) * 7 + 3)
    zb = terrain_h(x, y) - 0.15
    body_mat = M(body); roof_m = M(roof_mat)
    # foundation + terrace
    det.box((x, y, zb - 0.9), (w + 0.35, d + 0.35, 2.2), M('stone_light'))
    det.box((x, y - d / 2 - 0.35, zb - 0.10), (w + 0.6, 0.8, 0.28), M('stone_trim'))
    # body
    box(name + "_Body", w, d, wall_h, (x, y, zb + wall_h / 2), body_mat, coll, bevel=0.07)
    zt = zb + wall_h
    # roof
    if roof_type == 'gable_y':
        gable_prism_y(name + "_Gable", x, y, w, d, zt, roof_h, body_mat, coll)
        roof_slabs(name, x, y, w, d, zt, roof_h, 'gable_y', roof_m, coll)
    else:
        gable_prism_x(name + "_Gable", x, y, w, d, zt, roof_h, body_mat, coll)
        roof_slabs(name, x, y, w, d, zt, roof_h, 'gable_x', roof_m, coll)
    # bands
    det.box((x, y, zb + 0.16), (w + 0.18, d + 0.18, 0.32), M('stone_trim'))
    det.box((x, y, zt - 0.12), (w + 0.22, d + 0.22, 0.22), M('trim_white'))
    yf = y - d / 2
    fh = wall_h / storeys
    is_shop = shop is not None
    # ---- ground floor ----
    cols = 2 if w < 7.7 else 3
    xs = [x + (-w * 0.28 if cols == 2 else 0.0), x + w * 0.28] if cols == 2 else [x - w * 0.31, x, x + w * 0.31]
    if is_shop:
        cn, en, sign_m, awn_m = shop
        # big shop window left, door right
        sw = w * 0.48; sh = 1.85; sx = x - w * 0.16
        zcw = zb + 1.50
        det.box((sx, yf - 0.03, zcw), (sw + 0.26, 0.14, sh + 0.26), M('trim_white'))
        det.box((sx, yf - 0.115, zcw), (sw, 0.06, sh), M('window_warm'))
        for k in (-1, 0, 1):
            det.box((sx + k * sw / 3.0, yf - 0.155, zcw), (0.07, 0.04, sh), M('trim_white'))
        det.box((sx, yf - 0.155, zcw + 0.25), (sw, 0.045, 0.075), M('trim_white'))
        det.box((sx, yf - 0.06, zcw - sh / 2 - 0.16), (sw + 0.4, 0.26, 0.11), M('trim_white'))
        # goods silhouette in shop window
        for k in range(5):
            gx = sx - sw / 2 + 0.25 + k * (sw - 0.45) / 4
            det.box((gx, yf - 0.15, zcw - sh / 2 + 0.28), (0.18, 0.03, rnd.uniform(0.28, 0.45)), M(rnd.choice(['flower_red', 'flower_yellow', 'awning_teal', 'awning_orange'])))
        # door right
        dx = x + w * 0.31
        add_door(det, dx, yf, zb, M(door), M('trim_white'))
        # sign board
        sign_z = zb + fh - 0.32
        det.box((x, yf - 0.10, sign_z), (w * 0.78, 0.14, 0.68), M(sign_m))
        text_obj(name + "_ShopCN", cn, 0.30, (x, yf - 0.19, sign_z + 0.12), (90, 0, 0), M('sign_text_cream'), coll, font=FONT_HEITI, extrude=0.018, width=w * 0.54 * (len(cn) / max(1, len(cn))) if len(cn) < 6 else w * 0.64, spacing=1.03)
        text_obj(name + "_ShopEN", en, 0.135, (x, yf - 0.19, sign_z - 0.16), (90, 0, 0), M('sign_text_gold'), coll, font=FONT_BOLD, extrude=0.014, width=w * 0.58, spacing=1.08)
        # striped awning below sign
        ax0, ax1 = x - w * 0.39, x + w * 0.39
        ay_wall, az_wall = yf - 0.08, zb + fh - 0.72
        ay_out, az_out = ay_wall - 1.08, az_wall - 0.42
        ns = 10
        for i in range(ns):
            xa = ax0 + (ax1 - ax0) * i / ns; xb = ax0 + (ax1 - ax0) * (i + 1) / ns
            mat = M(awn_m) if i % 2 == 0 else M('awning_cream')
            det.add([(xa, ay_wall, az_wall), (xb, ay_wall, az_wall), (xb, ay_out, az_out), (xa, ay_out, az_out)], [(0, 1, 2, 3)], mat, smooth=False)
            det.add([(xa, ay_out, az_out), (xb, ay_out, az_out), (xb, ay_out, az_out - 0.22), (xa, ay_out, az_out - 0.22)], [(0, 1, 2, 3)], mat, smooth=False)
    else:
        # normal ground floor: door at one column, windows at others
        door_col = 0 if cols == 2 else 1
        if cols == 2 and rnd.random() < 0.5:
            door_col = 1
        for ci, cxx in enumerate(xs):
            if ci == door_col:
                add_door(det, cxx, yf, zb, M(door), M('trim_white'))
                # little canopy over door
                det.box((cxx, yf - 0.28, zb + 2.52), (1.45, 0.62, 0.10), M('awning_teal' if rnd.random() < 0.5 else 'awning_red'))
            else:
                add_window(det, cxx, yf, zb + 1.62, 0.98, 1.38, M(rnd.choice(['window_glass', 'window_glass', 'window_sky', 'window_warm'])), M(shutter), M('trim_white'), flowers=(opts.get('flowers') and rnd.random() < 0.6), flower_batch=flw, rnd=rnd)
    # ---- upper storeys ----
    for s in range(1, storeys):
        for ci, cxx in enumerate(xs):
            wh = min(1.5, fh * 0.56)
            zc = zb + s * fh + fh * 0.52
            gm = M(rnd.choice(['window_glass', 'window_glass', 'window_sky', 'window_sky', 'window_warm', 'window_rose']))
            add_window(det, cxx, yf, zc, 0.98, wh, gm, M(shutter), M('trim_white'), flowers=(opts.get('flowers') and (ci + s) % 2 == 0), flower_batch=flw, rnd=rnd)
        # balcony across centre
        if opts.get('balcony') and s == 1:
            bw = w * 0.62; bz = zb + s * fh + 0.05
            det.box((x, yf - 0.44, bz), (bw, 0.92, 0.14), M('stone_trim'))
            # balusters
            nb = max(4, int(bw / 0.26))
            for bi in range(nb + 1):
                bx = x - bw / 2 + bw * bi / nb
                det.box((bx, yf - 0.88, bz + 0.52), (0.045, 0.045, 0.93), M('iron_dark'))
            det.box((x, yf - 0.88, bz + 1.0), (bw + 0.08, 0.07, 0.07), M('iron_dark'))
            for side in (-1, 1):
                det.box((x + side * bw / 2, yf - 0.44, bz + 1.0), (0.07, 0.92, 0.07), M('iron_dark'))
                for k in range(4):
                    det.box((x + side * bw / 2, yf - 0.10 - k * 0.22, bz + 0.52), (0.045, 0.045, 0.93), M('iron_dark'))
            # balcony flower pots
            for k in (-0.3, 0.0, 0.3):
                bxx = x + k * bw
                det.box((bxx, yf - 0.8, bz + 0.78), (0.36, 0.24, 0.22), M('wood_red' if k == 0 else 'wood_teal'))
                for q in range(3):
                    batch_ell(flw, (bxx + (q - 1) * 0.1, yf - 0.8, bz + 0.97 + rnd.uniform(0, 0.06)), (0.10, 0.10, 0.10), M(rnd.choice(['flower_pink', 'flower_yellow', 'flower_red', 'leaf_green', 'flower_white'])))
    # ---- attic details ----
    if roof_type == 'gable_y':
        # round attic window on the gable
        acx, acz = x, zt + roof_h * 0.36
        det.cylinder((acx, yf - 0.05, acz), 0.36, 0.10, M('trim_white'), segs=16, axis='Y')
        det.cylinder((acx, yf - 0.11, acz), 0.26, 0.06, M(rnd.choice(['window_sky', 'window_glass', 'window_warm'])), segs=16, axis='Y')
        det.box((acx, yf - 0.15, acz), (0.05, 0.04, 0.48), M('trim_white'))
        det.box((acx, yf - 0.15, acz), (0.48, 0.04, 0.05), M('trim_white'))
    elif opts.get('dormer'):
        # dormer on south slope
        half = d / 2.0; ang = atan2(roof_h, half); run = half + 0.45
        dy = y - d * 0.25
        z_surf = zt - (roof_h / half) * (y - dy)
        dx = x + (-1 if rnd.random() < 0.5 else 1) * w * 0.18
        det.box((dx, dy, z_surf + 0.55), (1.45, 1.5, 1.25), body_mat)
        det.box((dx, dy - 0.77, z_surf + 0.62), (1.08, 0.08, 0.82), M('trim_white'))
        det.box((dx, dy - 0.82, z_surf + 0.62), (0.82, 0.06, 0.62), M(rnd.choice(['window_glass', 'window_sky', 'window_warm'])))
        det.box((dx, dy - 0.86, z_surf + 0.62), (0.05, 0.04, 0.62), M('trim_white'))
        box(name + "_DormerRoof", 1.85, 1.75, 0.13, (dx, dy - 0.02, z_surf + 1.30), roof_m, coll, rot=(radians(20), 0, 0), bevel=0.03)
    # chimney
    chx = x + rnd.choice([-1, 1]) * w * 0.26
    chy = y + d * 0.12
    top_z = zt + roof_h * 0.78 + 0.65
    det.box((chx, chy, (zt + top_z) / 2 + 0.1), (0.62, 0.62, top_z - zt + 0.4), M('house_terracotta' if body not in ('house_coral', 'house_terracotta') else 'house_cream'))
    det.box((chx, chy, top_z + 0.06), (0.80, 0.80, 0.14), M('stone_trim'))
    for sx in (-0.16, 0.16):
        det.cylinder((chx + sx, chy, top_z + 0.24), 0.095, 0.24, M('roof_rust'), segs=10)
    return

def add_door(det, x, yf, zb, door_mat, trim_mat, w=1.04, h=2.12):
    det.box((x, yf - 0.04, zb + h / 2 + 0.14), (w + 0.28, 0.16, h + 0.20), trim_mat)
    det.box((x, yf - 0.125, zb + h / 2 + 0.12), (w, 0.07, h), door_mat)
    # panels
    for pz in (0.44, 0.98, 1.52):
        det.box((x, yf - 0.165, zb + pz + 0.1), (w * 0.62, 0.035, h * 0.26), trim_mat if False else door_mat)
    det.box((x, yf - 0.175, zb + 1.64), (w * 0.55, 0.03, 0.46), M('window_glass'))
    det.box((x + w * 0.36, yf - 0.19, zb + 1.06), (0.07, 0.06, 0.20), M('brass'))
    # step
    det.box((x, yf - 0.42, zb + 0.02), (w + 0.5, 0.62, 0.16), M('stone_trim'))

# ------------------------------------------------------------------
#  clock tower
# ------------------------------------------------------------------
def build_clock_tower(coll):
    tx, ty = 13.5, 39.6
    zb = terrain_h(tx, ty) - 0.2
    bw = 6.2
    body_h = 9.8
    yf = ty - bw / 2
    # terrace + plinth + main shaft
    box("Tower_Terrace", bw + 4.5, bw + 4.5, 1.2, (tx, ty, zb + 0.25), M('stone_trim'), coll, bevel=0.08)
    box("Tower_Plinth", bw + 1.2, bw + 1.2, 1.4, (tx, ty, zb + 0.95), M('tower_trim'), coll, bevel=0.08)
    box("Tower_Body", bw, bw, body_h, (tx, ty, zb + 1.4 + body_h / 2), M('tower_stone'), coll, bevel=0.10)
    det = MeshBatch("Tower_Details")
    for sx in (-1, 1):
        for sy in (-1, 1):
            det.box((tx + sx * (bw / 2 - 0.05), ty + sy * (bw / 2 - 0.05), zb + 1.4 + body_h / 2), (0.6, 0.6, body_h + 0.1), M('tower_trim'))
    for hz in (zb + 4.35, zb + 7.45, zb + 10.95):
        det.box((tx, ty, hz), (bw + 0.42, bw + 0.42, 0.28), M('tower_trim'))
    det.box((tx, ty, zb + 11.42), (bw + 1.35, bw + 1.35, 0.48), M('tower_trim'))
    # tall door on south face
    det.box((tx, yf - 0.05, zb + 2.78), (2.3, 0.16, 2.7), M('tower_trim'))
    det.box((tx, yf - 0.13, zb + 2.65), (1.75, 0.10, 2.45), M('door_teal'))
    det.cylinder((tx, yf - 0.14, zb + 3.88), 0.88, 0.10, M('door_teal'), segs=20, axis='Y')
    det.box((tx, yf - 0.22, zb + 3.05), (0.08, 0.04, 3.7), M('brass'))
    det.box((tx, yf - 0.22, zb + 3.35), (1.4, 0.05, 0.12), M('tower_trim'))
    # narrow shaft windows below the clock on the south face
    for wz in (zb + 5.1,):
        for fx in (tx - 1.8, tx + 1.8):
            det.box((fx, yf - 0.05, wz), (0.55, 0.13, 1.15), M('tower_trim'))
            det.box((fx, yf - 0.12, wz), (0.30, 0.08, 0.88), M('window_glass'))
    # belfry openings on four faces
    bz = zb + 9.15
    for face in ('S', 'N', 'E', 'W'):
        if face in ('S', 'N'):
            yy = ty + (-1 if face == 'S' else 1) * (bw / 2 + 0.04)
            sgn = -1 if face == 'S' else 1
            det.box((tx, yy, bz), (2.35, 0.14, 2.15), M('tower_trim'))
            det.box((tx, yy + sgn * 0.08, bz), (1.75, 0.10, 1.85), M('window_warm'))
            det.box((tx, yy + sgn * 0.14, bz), (0.11, 0.06, 1.85), M('tower_stone'))
            for hh in (-0.55, 0.0, 0.55):
                det.box((tx, yy + sgn * 0.14, bz + hh), (1.75, 0.05, 0.055), M('tower_stone'))
        else:
            xx = tx + (-1 if face == 'W' else 1) * (bw / 2 + 0.04)
            sgn = -1 if face == 'W' else 1
            det.box((xx, ty, bz), (0.14, 2.35, 2.15), M('tower_trim'))
            det.box((xx + sgn * 0.08, ty, bz), (0.10, 1.75, 1.85), M('window_glass'))
    # gallery slab + railing around belfry
    det.box((tx, ty, zb + 11.85), (bw + 2.5, bw + 2.5, 0.22), M('tower_trim'))
    for sx in (-1, 1):
        for k in range(7):
            off = -(bw / 2 + 1.15) + (bw + 2.3) * k / 6
            det.box((tx + sx * (bw / 2 + 1.15), ty + off, zb + 12.3), (0.08, 0.08, 0.72), M('iron_dark'))
            det.box((tx + off, ty + sx * (bw / 2 + 1.15), zb + 12.3), (0.08, 0.08, 0.72), M('iron_dark'))
    for sx in (-1, 1):
        det.box((tx + sx * (bw / 2 + 1.15), ty, zb + 12.67), (0.09, bw + 2.4, 0.09), M('iron_dark'))
        det.box((tx, ty + sx * (bw / 2 + 1.15), zb + 12.67), (bw + 2.4, 0.09, 0.09), M('iron_dark'))
    # small upper lantern/drum
    det.cylinder((tx, ty, zb + 12.7), 1.35, 1.2, M('tower_stone'), segs=8)
    det.cylinder((tx, ty, zb + 13.35), 1.55, 0.22, M('tower_trim'), segs=8)
    det.finalize(coll, bevel=0.025, bsegs=1)
    # main south clock face
    add_clock_face("TowerClock_S", tx, yf - 0.16, zb + 5.95, 1.02, coll)
    # side clock discs (decorative) on E/W faces
    for side in (-1, 1):
        xw = tx + side * (bw / 2 + 0.03)
        cyl("TowerClockSideRim_%d" % side, 0.98, 0.12, (xw, ty, zb + 5.95), M('tower_trim'), coll, axis='X', segs=24)
        cyl("TowerClockSideFace_%d" % side, 0.82, 0.07, (xw + side * 0.07, ty, zb + 5.95), M('clock_face'), coll, axis='X', segs=24)
        box("TowerClockSideHand_%d" % side, 0.04, 0.07, 0.62, (xw + side * 0.12, ty + 0.14, zb + 6.12), M('clock_hand'), coll, rot=(radians(25), 0, 0))
    # verdigris octagonal spire
    spire_base = zb + 13.3
    cyl("Tower_Spire", 3.35, 5.0, (tx, ty, spire_base + 2.5), M('spire_green'), coll, r_top=0.06, segs=8, rot_extra=22.5)
    rib = MeshBatch("Tower_SpireRibs")
    for k in range(8):
        a = 2 * pi * k / 8 + radians(22.5)
        p0 = (tx + 3.24 * cos(a), ty + 3.24 * sin(a), spire_base + 0.06)
        p1 = (tx + 0.12 * cos(a), ty + 0.12 * sin(a), spire_base + 4.95)
        rib.add([(p0[0] - 0.06, p0[1], p0[2]), (p0[0] + 0.06, p0[1], p0[2]), (p1[0] + 0.04, p1[1], p1[2]), (p1[0] - 0.04, p1[1], p1[2])], [(0, 1, 2, 3)], M('spire_teal'))
    rib.finalize(coll)
    # finial, gold ball, weather vane
    top = spire_base + 5.0
    cyl("Tower_Finial", 0.07, 2.9, (tx, ty, top + 1.15), M('gold'), coll, segs=10)
    sphere("Tower_GoldBall", 0.34, (tx, ty, top + 0.75), M('gold'), coll, segs=18, rings=10)
    vb = MeshBatch("Tower_Vane")
    vb.box((tx + 0.75, ty, top + 2.05), (1.8, 0.06, 0.10), M('gold'))
    vb.add([(tx + 1.65, ty, top + 2.05), (tx + 1.25, ty, top + 2.42), (tx + 1.25, ty, top + 1.68)], [(0, 1, 2)], M('gold'))
    vb.add([(tx - 0.25, ty, top + 2.05), (tx - 0.95, ty, top + 2.45), (tx - 0.65, ty, top + 2.05), (tx - 0.95, ty, top + 1.65)], [(0, 1, 2, 3)], M('gold'))
    vb.finalize(coll)
    # steps from the hill path up to tower
    sb = MeshBatch("Tower_Steps")
    for i in range(8):
        sy = ty - bw / 2 - 2.4 - i * 0.62; sz = terrain_h(tx, sy)
        sb.box((tx, sy, sz + 0.02), (4.2, 0.66, 0.24), M('stone_trim'))
    sb.finalize(coll, bevel=0.03, bsegs=1)
    return

# ------------------------------------------------------------------
#  vegetation
# ------------------------------------------------------------------
def build_palm(name, x, y, zb, coll, height=6.2, lean=(0.9, 0.4), seed=0):
    rnd = random.Random(seed)
    trunk_pts = []
    for i in range(7):
        t = i / 6.0
        trunk_pts.append((x + lean[0] * t * t, y + lean[1] * t * t, zb + height * t))
    trunk = k.add_tube(name + "_Trunk", trunk_pts, 0.21, M('trunk_palm'), coll, segs=10)
    # trunk rings / texture bumps
    rings = MeshBatch(name + "_TrunkRings")
    for i in range(2, 14):
        t = i / 14.0
        px = x + lean[0] * t * t; py = y + lean[1] * t * t; pz = zb + height * t
        r = 0.24 - 0.07 * t
        # approximate ring as flattened ellipsoid
        rings.ellipsoid((px, py, pz), (r + 0.03, r + 0.03, 0.055), M('trunk'), segs=10, rings=4)
    rings.finalize(coll)
    # crown
    tx = x + lean[0]; ty = y + lean[1]; tz = zb + height
    crown = MeshBatch(name + "_Crown")
    n_fronds = 11
    for fi in range(n_fronds):
        a = 2 * pi * fi / n_fronds + rnd.uniform(-0.12, 0.12)
        L = rnd.uniform(2.7, 3.6)
        lift = rnd.uniform(0.55, 0.95)
        droop = rnd.uniform(1.25, 1.85)
        w0 = rnd.uniform(0.33, 0.42)
        mat = M('leaf_palm' if fi % 3 else 'leaf_palm_light')
        nseg = 6
        prev = None
        for j in range(nseg + 1):
            t = j / nseg
            dist = L * t
            cx_ = tx + cos(a) * dist
            cy_ = ty + sin(a) * dist
            cz_ = tz + 0.22 + lift * sin(t * pi * 0.72) - droop * t * t
            # width profile, V-fold
            w = w0 * (0.22 + 1.15 * sin(pi * min(1.0, t * 0.93 + 0.05))) * (1 - 0.52 * t)
            if j == nseg:
                w = 0.025
            px_, py_ = -sin(a), cos(a)
            left = (cx_ + px_ * w, cy_ + py_ * w, cz_ - w * 0.42)
            midp = (cx_, cy_, cz_ + 0.03)
            right = (cx_ - px_ * w, cy_ - py_ * w, cz_ - w * 0.42)
            cur = (left, midp, right)
            if prev is not None:
                crown.add([prev[0], prev[1], cur[1], cur[0]], [(0, 1, 2, 3)], mat, smooth=True)
                crown.add([prev[1], prev[2], cur[2], cur[1]], [(0, 1, 2, 3)], mat, smooth=True)
            prev = cur
    # coconuts
    for ci in range(4):
        aa = rnd.uniform(0, 2 * pi)
        crown.ellipsoid((tx + 0.2 * cos(aa), ty + 0.2 * sin(aa), tz - 0.15), (0.16, 0.16, 0.19), M('wood_dock_dark'), segs=8, rings=5)
    crown.finalize(coll)

def batch_cypress(b, x, y, zb, h, r, seed=0, mat='leaf_green'):
    rnd = random.Random(seed)
    b.cylinder((x, y, zb + h * 0.15), r * 0.16, h * 0.3, M('trunk'), segs=8)
    for i in range(5):
        t = i / 4.0
        cz = zb + h * (0.22 + 0.68 * t)
        rr = r * (1.0 - 0.72 * t) * (0.9 + 0.18 * rnd.random())
        b.ellipsoid((x + rnd.uniform(-0.08, 0.08), y + rnd.uniform(-0.08, 0.08), cz), (rr, rr, h * 0.17), M(mat if i % 2 else 'leaf_green'), segs=9, rings=5)

def batch_pine(b, x, y, zb, h, r, seed=0):
    rnd = random.Random(seed)
    b.cylinder((x, y, zb + h * 0.36), r * 0.1, h * 0.75, M('trunk'), segs=8)
    for k in range(6):
        a = rnd.uniform(0, 2 * pi); rr = rnd.uniform(0.0, r * 0.6)
        b.ellipsoid((x + cos(a) * rr, y + sin(a) * rr, zb + h * 0.82 + rnd.uniform(-0.3, 0.45)), (r * rnd.uniform(0.55, 0.82), r * rnd.uniform(0.55, 0.82), h * rnd.uniform(0.14, 0.2)), M(rnd.choice(['leaf_green', 'leaf_olive', 'leaf_light'])), segs=9, rings=5)
    b.ellipsoid((x, y, zb + h * 0.93), (r * 0.55, r * 0.55, h * 0.14), M('leaf_green'), segs=9, rings=5)

def build_vegetation():
    coll = get_coll("09_Vegetation")
    rnd = random.Random(77)
    # ---- palms on the quay / yard ----
    palms = [(-27.75, 3.15, QZ, 6.6, (0.8, 0.3), 1), (2.5, 13.7, QZ, 6.1, (0.5, -0.3), 2), (17.6, 13.9, QZ, 6.8, (-0.6, 0.3), 3),
             (22.6, 6.5, QZ, 5.7, (0.5, 0.5), 4), (41.3, 6.2, QZ, 6.4, (-0.6, 0.3), 5), (41.6, 13.6, QZ, 5.8, (0.4, 0.2), 6),
             (10.0, 16.6, terrain_h(10.0, 16.6), 5.8, (0.4, 0.2), 7)]
    for i, (x, y, zb, h, lean, sd) in enumerate(palms):
        build_palm("Palm_%d" % i, x, y, zb, coll, height=h, lean=lean, seed=sd)
    # wooden palm guards / planters on quay
    pb = MeshBatch("Palm_Planters")
    for x, y, r in [(-27.75, 3.15, 0.75), (2.5, 13.7, 0.7), (17.6, 13.9, 0.75), (22.6, 6.5, 0.68), (41.3, 6.2, 0.72), (41.6, 13.6, 0.65)]:
        pb.cylinder((x, y, QZ + 0.16), r, 0.34, M('stone_light'), segs=12)
        pb.cylinder((x, y, QZ + 0.32), r - 0.08, 0.08, M('moss'), segs=12)
    pb.finalize(coll, bevel=0.03, bsegs=1)
    # ---- trees on hillside ----
    tb = MeshBatch("Town_Trees")
    # cypresses near tower and between houses
    cyps = [(8.6, 40.5, 6.0, 0, 0.8), (18.5, 41.0, 6.4, 0.1, 0.85), (9.2, 35.8, 4.2, 0.2, 0.62), (18.6, 36.4, 4.6, 0.3, 0.62),
            (-15.0, 39.8, 5.4, 0.4, 0.75), (-28.0, 39.0, 5.0, 0.5, 0.72), (20.5, 51.5, 5.6, 0.6, 0.78), (-13.8, 52.0, 5.2, 0.7, 0.72),
            (7.0, 53.0, 5.0, 0.8, 0.70), (30.8, 51.0, 5.4, 0.9, 0.75), (-38.5, 52.5, 5.8, 1.0, 0.8), (46.0, 51.5, 5.2, 1.1, 0.75),
            (52.5, 27.0, 5.5, 1.2, 0.75), (-58.6, 28.0, 5.3, 1.3, 0.72), (-59.5, 43.5, 5.8, 1.4, 0.8), (55.5, 42.0, 5.6, 1.5, 0.78), (-58.5, 57.0, 5.2, 1.6, 0.72)]
    for i, (x, y, h, sd, r) in enumerate(cyps):
        batch_cypress(tb, x, y, terrain_h(x, y) - 0.1, h, r, seed=100 + i)
    # pines / olive trees scattered
    pines = [(-46.0, 34.5, 4.2, 1.9), (-4.5, 26.0, 3.8, 1.7), (14.5, 26.8, 3.9, 1.7), (33.5, 26.2, 4.0, 1.8), (39.0, 26.5, 3.8, 1.6),
             (-28.0, 53.0, 4.0, 1.8), (20.0, 64.0, 4.6, 2.1), (-44.0, 64.0, 4.4, 2.0), (38.0, 64.5, 4.5, 2.0), (52.0, 62.0, 4.4, 2.0),
             (-55.0, 62.5, 4.2, 1.9), (5.5, 65.0, 4.2, 2.0), (-6.5, 68.0, 4.6, 2.1), (54.0, 22.5, 3.8, 1.7), (-58.0, 21.0, 3.8, 1.6),
             (-60.5, 35.0, 4.2, 1.9), (-48.0, 51.5, 3.8, 1.7), (-59.0, 50.5, 4.0, 1.8), (-56.0, 24.0, 3.4, 1.5)]
    for i, (x, y, h, r) in enumerate(pines):
        batch_pine(tb, x, y, terrain_h(x, y) - 0.15, h, r, seed=300 + i)
    # shrubs / hedges around houses and along slopes
    for i in range(44):
        x = rnd.uniform(-55, 55); y = rnd.uniform(17.5, 68)
        # avoid tower footprint
        if abs(x - 13.5) < 4.5 and abs(y - 39.6) < 5.5:
            continue
        zb = terrain_h(x, y)
        rr = rnd.uniform(0.6, 1.35)
        tb.ellipsoid((x, y, zb + rr * 0.52), (rr, rr * rnd.uniform(0.8, 1.1), rr * rnd.uniform(0.55, 0.78)), M(rnd.choice(['leaf_green', 'leaf_olive', 'leaf_light'])), segs=8, rings=5)
        if rnd.random() < 0.4:
            col = M(rnd.choice(['flower_pink', 'flower_yellow', 'flower_red', 'flower_purple', 'flower_white']))
            for q in range(4):
                tb.ellipsoid((x + rnd.uniform(-rr * 0.6, rr * 0.6), y + rnd.uniform(-rr * 0.6, rr * 0.6), zb + rr * 1.0 + rnd.uniform(0, 0.15)), (0.13, 0.13, 0.11), col, segs=6, rings=4)
    tb.finalize(coll)

def build_hill_path():
    coll = get_coll("03_Pier")  # fine to co-locate walkable surfaces with pier? use 01_Terrain instead
    coll = get_coll("01_Terrain")
    b = MeshBatch("Hill_Stairs")
    # stone stair street between row 1 and row 2 up to the tower, x ≈ 13.5
    x = 13.5
    y = 15.6
    step = 0
    while y < 35.4:
        z = terrain_h(x, y)
        w = 4.4 - 0.03 * step
        b.box((x, y, z + 0.06), (w, 0.86, 0.20), M('stone_trim' if step % 3 else 'stone_light'), rot_z=0)
        # side low walls every 3rd step
        if step % 4 == 0:
            for sx in (-w / 2 - 0.02, w / 2 + 0.02):
                b.box((x + sx, y, z + 0.23), (0.28, 0.9, 0.42), M('stone_light'))
        y += 0.62; step += 1
    b.finalize(coll, bevel=0.025, bsegs=1)
    # a curving footpath toward the west row (visual pale patches)
    b2 = MeshBatch("Hill_PathWest")
    for i in range(18):
        t = i / 17.0
        px = -6.0 - 10.0 * sin(t * 2.2); py = 17.0 + 27.0 * t
        z = terrain_h(px, py)
        b2.box((px, py, z + 0.05), (1.5, 1.9, 0.12), M('path'), rot_z=12 * sin(t * 3.0))
    b2.finalize(coll, bevel=0.03, bsegs=1)

def build_far_mountains():
    """Smooth heightfield mountain ridge far behind the town (replaces artificial domes)."""
    coll = get_coll("01_Terrain")
    m = new_mat("MAT_FarRidge", (0.34, 0.47, 0.49), 0.92)
    MATS['far_ridge'] = m
    def ss(a, b_, x):
        t = max(0.0, min(1.0, (x - a) / (b_ - a)))
        return t * t * (3 - 2 * t)
    def rh(x, y):
        t = ss(102, 136, y) * (1 - 0.50 * ss(165, 202, y))
        base = 15.2 * (0.94 + 0.05 * cos(x * 0.022 + 0.4))
        pk = (15.0 * exp(-((x + 112.0) / 44.0) ** 2) + 10.0 * exp(-((x + 190.0) / 40.0) ** 2)
              + 25.0 * exp(-((x - 8.0) / 55.0) ** 2) + 18.5 * exp(-((x - 106.0) / 46.0) ** 2)
              + 13.0 * exp(-((x - 188.0) / 42.0) ** 2) + 8.0 * exp(-((x + 48.0) / 26.0) ** 2))
        return base + t * (pk + 1.8 * sin(x * 0.05 + 1.1) * t + 1.1 * sin(x * 0.11 + y * 0.03))
    bm = bmesh.new()
    nx, ny = 104, 16
    x0, x1, y0, y1 = -260.0, 260.0, 102.0, 204.0
    grid = []
    for j in range(ny + 1):
        y = y0 + (y1 - y0) * j / ny
        row = []
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx
            row.append(bm.verts.new((x, y, rh(x, y))))
        grid.append(row)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    k.finalize("Far_Ridge", bm, m, coll, smooth=True)

# ------------------------------------------------------------------
#  all houses & town
# ------------------------------------------------------------------
HOUSES = [
    # name, x, y, w, d, wall_h, body, roof_mat, roof_type, roof_h, storeys, shutter, door, shop, opts
    ('h01', -40.0, 20.2, 8.0, 6.2, 5.8, 'house_sky', 'roof_terracotta', 'gable_y', 2.4, 2, 'shutter_blue', 'door_red', ("海风民宿", "SEA BREEZE INN", 'sign_teal', 'awning_cream'), {'flowers': 1}),
    ('h02', -30.2, 21.2, 7.0, 6.0, 6.8, 'house_coral', 'roof_red', 'gable_x', 2.2, 2, 'shutter_green', 'door_wood', ("海盐杂货", "SEA SALT & CO.", 'sign_red', 'awning_orange'), {'dormer': 1}),
    ('h03', -19.6, 21.9, 8.4, 6.3, 6.5, 'house_cream', 'roof_brown', 'gable_x', 2.3, 2, 'shutter_blue', 'door_teal', None, {'balcony': 1, 'flowers': 1, 'dormer': 1}),
    ('h04', -8.4, 22.3, 8.2, 6.4, 7.2, 'house_mustard', 'roof_terracotta', 'gable_y', 2.5, 2, 'shutter_red', 'door_red', None, {'flowers': 1, 'balcony': 1}),
    ('h05', 4.0, 21.8, 7.6, 6.2, 6.2, 'house_mint', 'roof_red', 'gable_x', 2.2, 2, 'shutter_green', 'door_blue', ("渔港面包", "HARBOR BAKERY", 'sign_teal', 'awning_yellow'), None),
    ('h06', 20.2, 22.1, 8.0, 6.3, 6.8, 'house_peach', 'roof_terracotta', 'gable_y', 2.4, 2, 'shutter_blue', 'door_teal', None, {'balcony': 1, 'flowers': 1}),
    ('h07', 30.0, 20.9, 7.6, 6.0, 6.0, 'house_white', 'roof_brown', 'gable_x', 2.1, 2, 'shutter_green', 'door_wood', None, {'dormer': 1}),
    ('h08', 40.6, 20.2, 7.6, 6.2, 6.6, 'house_terracotta', 'roof_red', 'gable_y', 2.3, 2, 'shutter_blue', 'door_red', None, {'balcony': 1}),
    ('h09', -42.0, 31.8, 7.6, 6.4, 6.2, 'house_lavender', 'roof_slate', 'gable_x', 2.2, 2, 'shutter_blue', 'door_teal', None, {'flowers': 1}),
    ('h10', -32.0, 33.2, 7.8, 6.4, 8.0, 'house_cream', 'roof_terracotta', 'gable_y', 2.6, 3, 'shutter_red', 'door_wood', ("旧书店", "OLD ANCHOR BOOKS", 'sign_red', 'awning_cream'), {'balcony': 1}),
    ('h11', -21.5, 33.7, 8.0, 6.5, 6.8, 'house_coral', 'roof_brown', 'gable_x', 2.3, 2, 'shutter_green', 'door_red', None, {'balcony': 1, 'dormer': 1}),
    ('h12', -10.5, 33.6, 7.8, 6.4, 8.2, 'house_sky', 'roof_red', 'gable_y', 2.7, 3, 'shutter_blue', 'door_blue', None, {'balcony': 1, 'flowers': 1}),
    ('h13', 0.6, 33.9, 7.2, 6.2, 6.5, 'house_white', 'roof_terracotta', 'gable_x', 2.2, 2, 'shutter_green', 'door_teal', ("冰淇淋", "GELATO", 'sign_teal', 'awning_orange'), {'dormer': 1}),
    ('h14', 24.6, 33.6, 7.8, 6.4, 7.6, 'house_mustard', 'roof_red', 'gable_x', 2.4, 3, 'shutter_blue', 'door_red', ("观雨咖啡", "RAINWATCH CAFE", 'sign_navy', 'awning_teal'), {'balcony': 1, 'dormer': 1}),
    ('h15', 35.0, 32.4, 8.0, 6.4, 7.0, 'house_mint', 'roof_terracotta', 'gable_y', 2.4, 2, 'shutter_red', 'door_blue', None, {'flowers': 1}),
    ('h16', 45.0, 31.2, 7.0, 6.0, 6.2, 'house_rose', 'roof_teal', 'gable_x', 2.1, 2, 'shutter_green', 'door_wood', None, None),
    ('h17', -44.0, 44.2, 8.0, 6.8, 6.6, 'house_peach', 'roof_terracotta', 'gable_x', 2.3, 2, 'shutter_green', 'door_red', None, {'balcony': 1}),
    ('h18', -33.0, 45.4, 7.8, 6.8, 7.6, 'house_white', 'roof_red', 'gable_y', 2.5, 3, 'shutter_blue', 'door_wood', None, {'flowers': 1}),
    ('h19', -22.0, 46.2, 8.2, 6.8, 6.8, 'house_olive', 'roof_brown', 'gable_x', 2.3, 2, 'shutter_red', 'door_teal', None, {'flowers': 1, 'dormer': 1}),
    ('h20', -10.5, 46.6, 8.0, 6.8, 7.8, 'house_cream', 'roof_terracotta', 'gable_y', 2.5, 3, 'shutter_green', 'door_red', None, {'balcony': 1}),
    ('h21', 1.0, 46.9, 7.6, 6.6, 6.6, 'house_rose', 'roof_slate', 'gable_x', 2.2, 2, 'shutter_blue', 'door_blue', None, None),
    ('h22', 25.0, 45.9, 8.4, 7.0, 7.8, 'house_sky', 'roof_brown', 'gable_y', 2.6, 3, 'shutter_red', 'door_wood', None, {'balcony': 1}),
    ('h23', 36.5, 44.6, 8.0, 6.8, 7.0, 'house_coral', 'roof_terracotta', 'gable_x', 2.3, 2, 'shutter_green', 'door_teal', None, {'flowers': 1, 'dormer': 1}),
    ('h24', 47.0, 43.9, 7.2, 6.4, 6.6, 'house_lavender', 'roof_red', 'gable_y', 2.2, 2, 'shutter_blue', 'door_red', None, None),
    ('h25', -33.0, 57.6, 8.0, 6.8, 6.8, 'house_mint', 'roof_terracotta', 'gable_x', 2.3, 2, 'shutter_blue', 'door_red', None, None),
    ('h26', -20.0, 58.6, 7.8, 6.8, 7.2, 'house_sky', 'roof_red', 'gable_y', 2.4, 2, 'shutter_green', 'door_wood', None, {'balcony': 1}),
    ('h27', -6.0, 59.2, 8.0, 6.8, 6.8, 'house_mustard', 'roof_brown', 'gable_x', 2.2, 2, 'shutter_red', 'door_teal', None, None),
    ('h28', 27.5, 58.3, 8.4, 7.0, 7.2, 'house_white', 'roof_terracotta', 'gable_y', 2.5, 2, 'shutter_blue', 'door_red', None, None),
    ('h29', 41.0, 56.9, 8.0, 6.8, 7.0, 'house_peach', 'roof_red', 'gable_x', 2.3, 2, 'shutter_green', 'door_wood', None, {'flowers': 1}),
    ('h30', -53.0, 27.5, 7.2, 6.0, 6.4, 'house_cream', 'roof_terracotta', 'gable_x', 2.2, 2, 'shutter_blue', 'door_red', None, {'dormer': 1, 'flowers': 1}),
    ('h31', -53.8, 42.8, 7.4, 6.2, 6.8, 'house_coral', 'roof_brown', 'gable_y', 2.3, 2, 'shutter_green', 'door_teal', None, {'balcony': 1}),
    ('h32', -51.5, 57.2, 7.0, 6.0, 6.4, 'house_sky', 'roof_red', 'gable_x', 2.2, 2, 'shutter_red', 'door_wood', None, {'flowers': 1}),
]

def build_town():
    coll = get_coll("06_Town_Buildings")
    landmark = get_coll("07_Town_Landmarks")
    build_net_loft(coll)
    build_harbor_office(coll)
    det = MeshBatch("Town_WindowsDoors")
    flw = MeshBatch("Town_Flowers")
    for spec in HOUSES:
        build_house(spec, det, flw, coll)
    det.finalize(coll, bevel=0.02, bsegs=1)
    flw.finalize(coll)
    build_clock_tower(landmark)
    log("town: %d houses + office + net loft + clock tower" % len(HOUSES))

def build_town_environment():
    build_vegetation()
    build_hill_path()
    build_far_mountains()
    log("vegetation + paths + far mountains")

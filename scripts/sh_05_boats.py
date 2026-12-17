# -*- coding: utf-8 -*-
"""Fishing boats: hero trawler, red wooden trawler, colorful skiffs, distant sailboat, buoys."""
import bpy, bmesh, math, random
from math import sin, cos, pi, radians, sqrt
from mathutils import Vector, Matrix
from sh_helpers import *

# ------------------------------------------------------------------
#  hull utilities (local boat coordinates: +X bow, -Y starboard, +Z up)
# ------------------------------------------------------------------
def beam_at(u, W):
    if u >= 0:
        return (W / 2.0) * max(0.035, (1.0 - min(1.0, u) ** 2.25) ** 0.68)
    return (W / 2.0) * max(0.50, (1.0 - 0.56 * (abs(u) ** 2.4)) ** 0.8)

def deck_height(L):
    return 0.74 + 0.024 * L

def sheer_at(u, deck_z):
    return deck_z + 0.30 * max(0.0, u) ** 2.3 + 0.10 * max(0.0, -u) ** 2.2

def keel_at(u):
    return -0.42 - 0.12 * (1.0 - u * u) + 0.28 * max(0.0, u) ** 3.0 + 0.03 * max(0.0, -u) ** 2

U_ST = [-1.0, -0.92, -0.78, -0.58, -0.34, -0.08, 0.18, 0.42, 0.62, 0.78, 0.90, 0.97, 1.0]

def build_hull(name, coll, L, W, hull_key, trim_key, deck_z):
    rings = []
    for u in U_ST:
        x = u * L / 2.0
        b = beam_at(u, W); s = sheer_at(u, deck_z); kz = keel_at(u)
        pts2d = [(-b, s), (-b * 0.985, s - 0.24), (-b * 0.86, s * 0.52 + 0.04), (-b * 0.55, kz + 0.12), (-b * 0.18, kz),
                 (b * 0.18, kz), (b * 0.55, kz + 0.12), (b * 0.86, s * 0.52 + 0.04), (b * 0.985, s - 0.24), (b, s)]
        rings.append([(x, y, z) for y, z in pts2d])
    bm = k.loft_bm(rings, cap_bottom=True, cap_top=True)
    hull = k.finalize(name + "_Hull", bm, M('hull_' + hull_key), coll, smooth=True, sharp=50.0)
    # ---- gunwale rub rail loop ----
    rail_pts = []
    st = [-1.0, -0.9, -0.72, -0.5, -0.25, 0.0, 0.25, 0.5, 0.72, 0.88, 0.97, 1.0]
    for u in st:
        x = u * L / 2.0; b = beam_at(u, W) + 0.035; z = sheer_at(u, deck_z) + 0.015
        rail_pts.append((x, -b, z))
    for u in reversed(st[:-1]):
        x = u * L / 2.0; b = beam_at(u, W) + 0.035; z = sheer_at(u, deck_z) + 0.015
        rail_pts.append((x, b, z))
    k.add_tube(name + "_Gunwale", rail_pts, 0.078, M('wood_light') if trim_key in ('cream', 'white') else M('wood_cream'), coll, segs=8)
    # ---- deck ----
    du = [-0.94, -0.8, -0.6, -0.38, -0.12, 0.14, 0.38, 0.58, 0.76, 0.88]
    bm = bmesh.new()
    cols = 5
    rows = []
    for u in du:
        x = u * L / 2.0; b = beam_at(u, W) * 0.86
        row = [bm.verts.new((x, -b + 2 * b * c / (cols - 1), deck_z + 0.015 + 0.035 * (1 - abs(2 * c / (cols - 1) - 1)))) for c in range(cols)]
        rows.append(row)
    for a, b in zip(rows[:-1], rows[1:]):
        for c in range(cols - 1):
            bm.faces.new((a[c], a[c + 1], b[c + 1], b[c]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    k.finalize(name + "_Deck", bm, M('boat_deck'), coll, smooth=False)
    # ---- painted hull stripes (thin ribbons) ----
    def ribbon(z_top_fn, z_bot_fn, mat, off=0.02, u0=-0.985, u1=0.975):
        us = [-0.985, -0.94, -0.86, -0.74, -0.58, -0.38, -0.16, 0.08, 0.3, 0.5, 0.68, 0.82, 0.92, 0.972]
        us = [u for u in us if u0 <= u <= u1]
        bm = bmesh.new()
        for side in (-1, 1):
            prev = None
            for u in us:
                x = u * L / 2.0; b = beam_at(u, W) + off
                s = sheer_at(u, deck_z)
                vt = bm.verts.new((x, side * b, z_top_fn(s, u)))
                vb = bm.verts.new((x, side * b, z_bot_fn(s, u)))
                if prev is not None:
                    pvt, pvb = prev
                    if side > 0:
                        bm.faces.new((pvb, pvt, vt, vb))
                    else:
                        bm.faces.new((pvt, pvb, vb, vt))
                prev = (vt, vb)
        bm.normal_update()
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        return k.finalize(name + "_Stripe_" + mat.name, bm, mat, coll, smooth=True, sharp=60.0)
    ribbon(lambda s, u: s - 0.12, lambda s, u: s - 0.27, M('hull_' + trim_key if trim_key not in ('cream',) else 'cabin_cream'))
    if hull_key in ('royal', 'navy', 'teal', 'red', 'coral', 'green'):
        ribbon(lambda s, u: s - 0.32, lambda s, u: s - 0.39, M('tower_red' if hull_key in ('royal', 'navy', 'red', 'coral') else 'hull_yellow'))
    return hull

def add_fender_tire(b, x, side, W, L, deck_z, z=0.55, R=0.24):
    u = x / (L / 2.0); b_at = beam_at(u, W)
    batch_torus(b, (x, side * (b_at + 0.15), z), R, 0.095, M('rubber'), axis='Y', seg_major=12, seg_minor=6, scale_z=1.0)
    # rope up to rail
    b.cylinder((x, side * (b_at + 0.14), (z + sheer_at(u, deck_z)) / 2 + 0.1), 0.025, sheer_at(u, deck_z) - z, M('rope_dark'), segs=5)

def add_life_ring(b, center, axis='Y', R=0.33, r=0.075):
    cx, cy, cz = center
    for k in range(4):
        batch_torus(b, center, R, r, M('flag_red' if k % 2 == 0 else 'white'), axis=axis, seg_major=4, seg_minor=6, arc=pi / 2 - 0.03, start=k * pi / 2)
    # center hole disc? skip

def add_flag_string(b, p0, p1, sag=0.35, n=8, seed=0):
    rnd = random.Random(seed)
    P0 = Vector(p0); P1 = Vector(p1)
    cols = ['flag_red', 'flag_yellow', 'flag_blue', 'flag_orange', 'awning_teal', 'white']
    for i in range(n):
        t = (i + 0.25) / n
        p = P0.lerp(P1, t); p.z -= sag * sin(pi * t)
        q = P0.lerp(P1, min(1.0, t + 0.55 / n)); q.z -= sag * sin(pi * min(1.0, t + 0.55 / n))
        # small triangular pennant hanging down
        mat = M(cols[(i + seed) % len(cols)])
        b.add([tuple(p), tuple(q), ((p.x + q.x) / 2, (p.y + q.y) / 2, (p.z + q.z) / 2 - 0.34)], [(0, 1, 2)], mat, smooth=False)

def add_side_text(boat_name, coll, txt_cn, txt_en, L, W, deck_z, x_frac=0.24, cn_size=0.56, en_size=0.26, color='white'):
    u = x_frac * 2.0  # x_frac relative to boat length
    x = x_frac * L
    uu = x / (L / 2.0)
    b = beam_at(uu, W)
    zc = sheer_at(uu, deck_z) - 0.52
    yside = b + 0.055
    mat = M('sign_text_cream' if color == 'cream' else 'white')
    # starboard (local -Y): faces -Y
    text_obj(boat_name + "_NameS", txt_cn, cn_size, (x, -yside, zc + 0.12), (90, 0, 0), mat, coll, font=FONT_HEITI, extrude=0.018, width=cn_size * 2.35 * (len(txt_cn) / 2.0))
    text_obj(boat_name + "_RegS", txt_en, en_size, (x, -yside, zc - 0.34), (90, 0, 0), M('sign_text_gold' if color == 'cream' else 'cabin_yellow'), coll, font=FONT_BOLD, extrude=0.016, width=cn_size * 2.6)
    # port (local +Y): faces +Y
    text_obj(boat_name + "_NameP", txt_cn, cn_size, (x, yside, zc + 0.12), (90, 0, 180), mat, coll, font=FONT_HEITI, extrude=0.018, width=cn_size * 2.35 * (len(txt_cn) / 2.0))
    text_obj(boat_name + "_RegP", txt_en, en_size, (x, yside, zc - 0.34), (90, 0, 180), M('sign_text_gold' if color == 'cream' else 'cabin_yellow'), coll, font=FONT_BOLD, extrude=0.016, width=cn_size * 2.6)

def apply_boat_transform(coll, pos, rot_deg, pitch=0.0, roll=0.0):
    M_ = Matrix.Translation(Vector(pos)) @ Matrix.Rotation(radians(rot_deg), 4, 'Z') @ Matrix.Rotation(radians(roll), 4, 'X') @ Matrix.Rotation(radians(pitch), 4, 'Y')
    transform_collection(coll, M_)

# ------------------------------------------------------------------
#  trawler
# ------------------------------------------------------------------
def build_trawler(name, cname, L, W, hull_key, trim_key, cabin_key, roof_trim_key, cap_color, pos, rot_deg, cn="海燕号", en="HAIYAN · HY-108", seed=0, big=True, pitch=0.0, roll=0.0):
    coll = get_coll(cname)
    rnd = random.Random(seed)
    dz = deck_height(L)
    build_hull(name, coll, L, W, hull_key, trim_key, dz)
    # local detail batch
    b = MeshBatch(name + "_Details")
    # ---- wheelhouse ----
    cx = 0.07 * L; cl = 0.25 * L; cw = 0.60 * W; ch = 2.20 if big else 1.95
    x0, x1 = cx - cl / 2, cx + cl / 2; y0, y1 = -cw / 2, cw / 2
    z0 = dz + 0.05
    b.box((cx, 0, z0 + ch / 2), (cl, cw, ch), M(cabin_key))
    # wainscot band hull color + trim lines
    b.box((cx, 0, z0 + 0.32), (cl + 0.05, cw + 0.05, 0.62), M('hull_' + hull_key))
    b.box((cx, 0, z0 + 0.67), (cl + 0.07, cw + 0.07, 0.07), M('cabin_cream'))
    b.box((cx, 0, z0 + ch - 0.08), (cl + 0.06, cw + 0.06, 0.10), M('hull_' + roof_trim_key if roof_trim_key in ('teal', 'red', 'navy', 'royal') else roof_trim_key))
    # roof slab with overhang
    rz = z0 + ch + 0.06
    b.box((cx, 0, rz), (cl + 0.55, cw + 0.46, 0.13), M('cabin_white'))
    b.box((cx, 0, rz + 0.075), (cl + 0.62, cw + 0.52, 0.055), M('hull_' + roof_trim_key) if ('hull_' + roof_trim_key) in MATS else M(roof_trim_key))
    # side windows (3 each side) + frames
    for side in (-1, 1):
        ys = side * (cw / 2 + 0.025)
        for ki in range(3):
            wx = x0 + cl * (0.20 + 0.29 * ki)
            wz = z0 + ch * 0.68
            b.box((wx, side * (cw / 2 + 0.015), wz), (cl * 0.225 + 0.13, 0.06, ch * 0.29 + 0.13), M('cabin_white'))
            b.box((wx, side * (cw / 2 + 0.055), wz), (cl * 0.225, 0.06, ch * 0.29), M('boat_window'))
        # vertical trim posts
        for ki in range(4):
            px = x0 + cl * (0.03 + 0.313 * ki)
            b.box((px, side * (cw / 2 + 0.02), z0 + ch * 0.65), (0.08, 0.05, ch * 0.58), M('cabin_white'))
    # front (bow-facing +X) windows
    for side in (-1, 1):
        wy = side * cw * 0.255
        wz = z0 + ch * 0.68
        b.box((x1 + 0.015, wy, wz), (0.06, cw * 0.36 + 0.13, ch * 0.31 + 0.13), M('cabin_white'))
        b.box((x1 + 0.05, wy, wz), (0.06, cw * 0.36, ch * 0.31), M('boat_window'))
    # center front window
    b.box((x1 + 0.02, 0, z0 + ch * 0.68), (0.06, cw * 0.16 + 0.10, ch * 0.25 + 0.1), M('cabin_white'))
    b.box((x1 + 0.055, 0, z0 + ch * 0.68), (0.06, cw * 0.16, ch * 0.25), M('boat_window'))
    # rear wall door & window
    xr = x0 - 0.03
    b.box((xr, -cw * 0.18, z0 + 0.95), (0.08, 0.76, 1.82), M('cabin_cream'))
    b.box((xr - 0.05, -cw * 0.18, z0 + 0.95), (0.06, 0.60, 1.66), M('door_teal' if hull_key != 'teal' else 'door_red'))
    b.box((xr - 0.085, -cw * 0.18, z0 + 1.34), (0.03, 0.34, 0.38), M('boat_window'))
    b.box((xr + 0.02, cw * 0.22, z0 + 1.30), (0.08, 0.72, 0.62), M('cabin_white'))
    b.box((xr - 0.03, cw * 0.22, z0 + 1.30), (0.06, 0.56, 0.46), M('boat_window'))
    # ---- roof gear ----
    # mast
    mx = cx + cl * 0.16
    mz0 = rz + 0.1
    mast_h = 3.4 if big else 2.5
    b.cylinder((mx, 0, mz0 + mast_h / 2), 0.085, mast_h, M('wood_cream'), segs=10)
    b.cylinder((mx, 0, mz0 + 0.42), 0.13, 0.55, M('steel_dull'), segs=10)
    # cross yard
    b.box((mx, 0, mz0 + mast_h * 0.72), (0.08, 1.9, 0.08), M('wood_cream'))
    # mast light + pennant
    b.ellipsoid((mx, 0, mz0 + mast_h + 0.05), (0.11, 0.11, 0.14), M('bulb_warm'), segs=8, rings=5)
    # radar arch / radome
    b.box((cx + cl * 0.02, 0, rz + 0.25), (0.9, cw * 0.62, 0.10), M('steel_dull'))
    for side in (-1, 1):
        b.cylinder((cx + cl * 0.02, side * cw * 0.27, rz + 0.42), 0.055, 0.55, M('steel_dull'), segs=8)
    b.cylinder((cx + cl * 0.02, 0, rz + 0.84), 0.34, 0.24, M('cabin_white'), segs=18)
    b.box((cx + cl * 0.02, 0, rz + 1.08), (0.12, 1.05, 0.09), M('cabin_white'))
    # searchlight
    b.cylinder((x1 - 0.3, -cw * 0.28, rz + 0.26), 0.18, 0.26, M('lamp_iron'), segs=12, axis='X')
    b.cylinder((x1 - 0.16, -cw * 0.28, rz + 0.26), 0.14, 0.04, M('lamp_glass'), segs=12, axis='X')
    # horn
    batch_cone(b, (cx - cl * 0.25, 0.3, rz + 0.3), 0.12, 0.45, M('brass'), segs=10, r_top=0.04, axis='X')
    # life raft canister on roof (white cylinder)
    b.cylinder((cx - cl * 0.28, -cw * 0.2, rz + 0.28), 0.30, 0.95, M('cabin_white'), segs=16, axis='X')
    b.cylinder((cx - cl * 0.28 + 0.5, -cw * 0.2, rz + 0.28), 0.20, 0.07, M('cabin_cream'), segs=14, axis='X')
    # roof railing
    for side in (-1, 1):
        yy = side * (cw / 2 + 0.12)
        b.box((cx - 0.1, yy, rz + 0.40), (cl * 0.78, 0.045, 0.045), M('steel_dull'))
        for ki in range(4):
            b.cylinder((cx - cl * 0.39 + cl * 0.26 * ki, yy, rz + 0.22), 0.028, 0.36, M('steel_dull'), segs=6)
    # antenna whips
    for ki, ax in enumerate((x0 + 0.4, x0 + 0.65)):
        b.cylinder((ax, cw / 2 + 0.05, rz + 0.9 + 0.3 * ki), 0.018, 1.9 + 0.4 * ki, M('steel_dull'), segs=5)
    # exhaust stack
    ex = x0 - 0.52; ey = 0.32 * cw
    b.cylinder((ex, ey, dz + 0.85), 0.15, 1.7, M('iron_dark' if big else 'steel_dull'), segs=12)
    b.cylinder((ex, ey, dz + 1.75), 0.18, 0.14, M('iron_dark'), segs=12)
    b.cylinder((ex, ey, dz + 1.9), 0.20, 0.16, M('iron'), segs=12)
    # ---- fenders ----
    for fx in (-L * 0.3, -L * 0.1, L * 0.14):
        for side in (-1, 1):
            add_fender_tire(b, fx, side, W, L, dz, z=0.58, R=0.25 if big else 0.2)
    # ---- aft deck gear: net heap, crates, boom ----
    net_x = -L * 0.27
    for _ in range(6):
        b.ellipsoid((net_x + rnd.uniform(-0.8, 0.8), rnd.uniform(-0.7, 0.7), dz + 0.34 + rnd.uniform(0, 0.2)), (rnd.uniform(0.65, 1.1), rnd.uniform(0.5, 0.8), rnd.uniform(0.28, 0.42)), M(rnd.choice(['net_teal', 'net_brown', 'net_teal', 'rope_dark'])), segs=9, rings=5)
    for _ in range(9):
        b.ellipsoid((net_x + rnd.uniform(-1.1, 1.1), rnd.uniform(-0.9, 0.9), dz + 0.66 + rnd.uniform(-0.05, 0.12)), (0.11, 0.11, 0.13), M(rnd.choice(['buoy_orange', 'buoy_yellow', 'buoy_red', 'white'])), segs=7, rings=4)
    # crates on aft deck / foredeck
    for (cxr, cyr, mat, rot) in [(-L * 0.41, -W * 0.2, 'crate_blue', 5), (-L * 0.395, W * 0.12, 'crate_orange', -8), (-L * 0.40, -W * 0.18, 'crate_yellow', 12)]:
        zc = dz + 0.05 + (0.36 if mat == 'crate_yellow' else 0.0)
        c, sn = cos(radians(rot)), sin(radians(rot))
        def L_(lx, ly, lz): return (cxr + lx * c - ly * sn, cyr + lx * sn + ly * c, zc + lz)
        b.box(L_(0, 0, 0.17), (0.68, 0.48, 0.34), M(mat), rot_z=rot)
        for lz in (0.13, 0.27):
            for sd in (-1, 1):
                b.box(L_(0, sd * 0.235, lz), (0.68, 0.04, 0.07), M(mat), rot_z=rot)
                b.box(L_(sd * 0.33, 0, lz), (0.04, 0.48, 0.07), M(mat), rot_z=rot)
    # fish boxes on foredeck
    b.box((L * 0.33, 0.22, dz + 0.22), (1.45, 0.9, 0.30), M('cabin_cream'))
    b.box((L * 0.33, 0.22, dz + 0.38), (1.5, 0.95, 0.06), M('wood_light'))
    b.box((L * 0.33, -0.5, dz + 0.14), (0.62, 0.46, 0.28), M('crate_blue'))
    # anchor windlass at bow
    b.cylinder((L * 0.43, 0.0, dz + 0.25), 0.22, 0.34, M('iron_dark'), segs=12, axis='Y')
    b.box((L * 0.475, 0, dz + 0.08), (0.10, 0.36, 0.14), M('iron_dark'))
    # bow bollard
    b.cylinder((L * 0.445, 0.0, dz + 0.34), 0.075, 0.4, M('steel_dull'), segs=8)
    # ---- life ring on wheelhouse side ----
    add_life_ring(b, (cx - cl * 0.26, -cw / 2 - 0.13, z0 + 1.35), axis='Y', R=0.31, r=0.075)
    # forward hand rail along sheer
    for side in (-1, 1):
        pts = []
        for u in (0.42, 0.58, 0.74, 0.88, 0.96):
            x = u * L / 2; bb = beam_at(u, W) * 0.9; zz = sheer_at(u, dz) + 0.02
            b.cylinder((x, side * bb, zz + 0.36), 0.032, 0.74, M('steel_dull'), segs=6)
            pts.append((x, side * bb, zz + 0.72))
        k.add_tube(name + "_BowRail_%d" % side, pts, 0.038, M('steel_dull'), coll, segs=6)
    # bunting / signal flags from mast to stern
    add_flag_string(b, (mx, 0, mz0 + mast_h * 0.86), (-L * 0.47, 0, dz + 1.45), sag=0.9, n=11, seed=seed + 3)
    add_flag_string(b, (mx, 0, mz0 + mast_h * 0.9), (L * 0.44, 0, dz + 1.25), sag=0.55, n=9, seed=seed + 5)
    b.finalize(coll, bevel=0.0)
    # ---- boom / crane (tube) ----
    boom_pts = [(x0 - 0.35, 0.34, dz + 0.35), (x0 - 1.6, 0.25, dz + 2.75), (-L * 0.36, 0.1, dz + 2.15), (-L * 0.44, 0.0, dz + 1.6)]
    k.add_tube(name + "_Boom", boom_pts, 0.07, M('hull_yellow' if big else 'wood_light'), coll, segs=8)
    # cable from boom tip to deck/net
    k.add_tube(name + "_Cable", [(-L * 0.36, 0.1, dz + 2.15), (-L * 0.3, 0.0, dz + 1.0), (net_x, 0.0, dz + 0.62)], 0.022, M('iron_dark'), coll, segs=5)
    # crane base post
    box(name + "_BoomPost", 0.28, 0.28, 2.0, (x0 - 0.35, 0.34, dz + 1.0), M('steel_dull'), coll, bevel=0.03)
    # stern flag pole + flag
    fp = (-L / 2 + 0.22, 0.0, sheer_at(-1, dz))
    cyl(name + "_FlagPole", 0.045, 1.9, (fp[0], fp[1], fp[2] + 0.95), M('steel_dull'), coll, segs=8)
    fb = MeshBatch(name + "_SternFlag")
    fz = fp[2] + 1.75
    fb.add([(fp[0], 0, fz), (fp[0] - 1.0, 0.08, fz - 0.14), (fp[0] - 0.1, 0, fz - 0.52)], [(0, 1, 2)], M('flag_red'))
    fb.finalize(coll)
    # name texts
    add_side_text(name, coll, cn, en, L, W, dz, x_frac=0.235 if big else 0.22, cn_size=0.62 if big else 0.46, en_size=0.27 if big else 0.21)
    # apply transform
    apply_boat_transform(coll, pos, rot_deg, pitch=pitch, roll=roll)
    log("trawler", name, "tris?")
    return coll

# ------------------------------------------------------------------
#  skiff (open boat with outboard)
# ------------------------------------------------------------------
def build_skiff(name, cname, L, W, hull_key, trim_key, engine_key, pos, rot_deg, reg="HY-217", seed=0, canopy=False, canopy_keys=('awning_red', 'awning_cream'), deco=None, pitch=0.0, roll=0.0):
    coll = get_coll(cname)
    rnd = random.Random(seed)
    dz = deck_height(L)
    build_hull(name, coll, L, W, hull_key, trim_key, dz)
    b = MeshBatch(name + "_Details")
    # thwarts (benches)
    du = [-0.52, -0.10, 0.30]
    for u in du:
        x = u * L / 2; bb = beam_at(u, W) * 0.84
        b.box((x, 0, dz + 0.36), (0.36, bb * 2.0, 0.07), M('wood_light'))
        b.box((x, 0, dz + 0.16), (0.10, bb * 1.7, 0.34), M('wood_cream'))
    # floor ribs
    for u in (-0.7, -0.35, 0.0, 0.35, 0.65):
        x = u * L / 2; bb = beam_at(u, W) * 0.72
        b.box((x, 0, dz + 0.08), (0.10, bb * 1.8, 0.06), M('wood_cream'))
    # bow decking / small foredeck + breasthook
    b.box((L * 0.355, 0, dz + 0.20), (L * 0.1, W * 0.28, 0.08), M('wood_light'))
    # small centre console (for canopy skiff or all)
    if canopy or deco == 'console':
        cx0 = L * 0.06
        b.box((cx0, 0, dz + 0.62), (0.72, W * 0.42, 0.66), M('cabin_white'))
        b.box((cx0, 0, dz + 0.97), (0.76, W * 0.44, 0.07), M('hull_' + hull_key))
        b.box((cx0 + 0.28, 0, dz + 1.26), (0.05, W * 0.36, 0.52), M('boat_window'))
        b.box((cx0 + 0.25, 0, dz + 1.26), (0.05, W * 0.40, 0.56), M('cabin_cream'))
        b.box((cx0 + 0.31, 0, dz + 1.26), (0.05, W * 0.34, 0.48), M('boat_window'))
        # steering wheel
        batch_torus(b, (cx0 - 0.38, 0, dz + 1.06), 0.16, 0.03, M('steel_dull'), axis='X', seg_major=10, seg_minor=5)
        b.cylinder((cx0 - 0.36, 0, dz + 0.86), 0.035, 0.36, M('steel_dull'), segs=6)
    # outboard engine at transom
    ex = -L / 2 - 0.20
    ez = sheer_at(-1.0, dz) + 0.16
    cowl_mat = M('hull_' + engine_key) if ('hull_' + engine_key) in MATS else M(engine_key)
    b.box((ex, 0, ez + 0.22), (0.58, 0.40, 0.52), cowl_mat)
    b.box((ex, 0, ez + 0.50), (0.62, 0.44, 0.09), M('cabin_white'))
    b.box((ex - 0.02, 0, ez + 0.20), (0.60, 0.42, 0.08), M('cabin_white'))
    b.box((ex - 0.26, 0, ez + 0.05), (0.32, 0.16, 0.42), M('iron_dark'))
    b.box((ex - 0.30, 0, -0.25), (0.14, 0.10, 0.75), M('iron_dark'))
    b.box((ex - 0.30, 0, -0.62), (0.40, 0.14, 0.08), M('iron_dark'))
    b.cylinder((ex - 0.38, 0, -0.52), 0.11, 0.22, M('steel_dull'), segs=10, axis='X')
    for k in range(3):
        aa = radians(120 * k)
        b.ellipsoid((ex - 0.5, 0.14 * cos(aa), -0.52 + 0.14 * sin(aa)), (0.03, 0.10, 0.07), M('steel_dull'), segs=6, rings=4)
    # tiller arm
    b.box((ex + 0.34, 0.0, ez + 0.26), (0.7, 0.06, 0.06), M('wood_light'), rot_z=12)
    # fenders
    for fx in (-L * 0.2, L * 0.16):
        add_fender_tire(b, fx, 1, W, L, dz, z=0.52, R=0.17)
        add_fender_tire(b, fx, -1, W, L, dz, z=0.52, R=0.17)
    # gear: crates, net heap, buoys, rope coil
    if deco != 'clean':
        b.box((-L * 0.3, 0.18, dz + 0.25), (0.58, 0.42, 0.30), M(rnd.choice(['crate_blue', 'crate_orange', 'crate_teal', 'crate_yellow'])), rot_z=rnd.uniform(-10, 10))
        for k in range(3):
            b.ellipsoid((L * 0.27 + rnd.uniform(-0.25, 0.25), rnd.uniform(-0.3, 0.3), dz + 0.2 + rnd.uniform(0, 0.1)), (rnd.uniform(0.3, 0.5), rnd.uniform(0.25, 0.4), rnd.uniform(0.16, 0.24)), M(rnd.choice(['net_teal', 'net_brown'])), segs=8, rings=4)
        batch_torus(b, (-L * 0.36, -0.28, dz + 0.14), 0.28, 0.075, M('rope'), seg_major=12, seg_minor=5)
        batch_torus(b, (-L * 0.36, -0.28, dz + 0.22), 0.24, 0.07, M('rope'), seg_major=12, seg_minor=5)
    # a couple of buoys on deck
    for k in range(3):
        b.ellipsoid((rnd.uniform(-L * 0.2, L * 0.2), rnd.choice([-1, 1]) * W * 0.26, dz + 0.26), (0.16, 0.16, 0.19), M(rnd.choice(['buoy_orange', 'buoy_yellow', 'buoy_teal', 'buoy_red'])), segs=8, rings=5)
    # oars along port side
    for k in range(2):
        b.cylinder((L * 0.03, W * 0.30 + 0.03 + k * 0.07, dz + 0.36), 0.035, L * 0.55, M('wood_cream'), segs=7, axis='X')
        b.ellipsoid((L * 0.03 + L * 0.28, W * 0.30 + 0.03 + k * 0.07, dz + 0.36), (0.34, 0.09, 0.025), M('wood_light'), segs=8, rings=4)
    # canopy (Bimini top) with striped canvas
    if canopy:
        top_z = dz + 1.88
        xs0, xs1 = -L * 0.22, L * 0.20
        yw = W * 0.36
        for px in (xs0, xs1):
            for sy in (-1, 1):
                b.cylinder((px, sy * yw, (dz + top_z) / 2 + 0.12), 0.028, top_z - dz - 0.2, M('steel_dull'), segs=6)
        # canopy sloped slightly, striped along X
        nstr = 6
        for i in range(nstr):
            xa = xs0 + (xs1 - xs0) * i / nstr; xb = xs0 + (xs1 - xs0) * (i + 1) / nstr
            mat = M(canopy_keys[i % 2])
            b.add([(xa, -yw - 0.06, top_z + 0.02), (xb, -yw - 0.06, top_z + 0.02), (xb, yw + 0.06, top_z - 0.08), (xa, yw + 0.06, top_z - 0.08)], [(0, 1, 2, 3)], mat, smooth=False)
            # valance at aft edge
        b.box((xs0, 0, top_z - 0.085), (0.035, yw * 2 + 0.12, 0.13), M(canopy_keys[0]))
    # bow painter rope coil / cleat
    b.cylinder((L * 0.44, 0, dz + 0.3), 0.055, 0.28, M('steel_dull'), segs=8)
    # small bow pole + pennant
    px = L * 0.40
    b.cylinder((px, -W * 0.1, sheer_at(0.8, dz) + 0.35), 0.028, 1.1, M('wood_cream'), segs=6)
    add_flag_string(b, (px, -W * 0.1, sheer_at(0.8, dz) + 0.9), (px - 0.9, -W * 0.1, sheer_at(0.5, dz) + 0.85), sag=0.15, n=3, seed=seed)
    b.finalize(coll)
    # hull registration text
    uu = 0.42; xx = uu * L / 2; bb = beam_at(uu, W); zc = sheer_at(uu, dz) - 0.42
    for side, rotz in ((-1, 0), (1, 180)):
        text_obj(name + "_Reg_%d" % side, reg, 0.25, (xx, side * (bb + 0.055), zc), (90, 0, rotz), M('cabin_cream'), coll, font=FONT_BOLD, extrude=0.014, width=0.95, spacing=1.08)
    apply_boat_transform(coll, pos, rot_deg, pitch=pitch, roll=roll)
    log("skiff", name)
    return coll

# ------------------------------------------------------------------
#  distant sailboat
# ------------------------------------------------------------------
def build_sailboat(name, cname, pos, rot_deg, seed=0):
    coll = get_coll(cname)
    L, W = 7.6, 2.5
    dz = deck_height(L)
    build_hull(name, coll, L, W, 'white', 'cream', dz)
    b = MeshBatch(name + "_Details")
    # cabin trunk
    b.box((-0.6, 0, dz + 0.45), (2.4, 1.35, 0.72), M('cabin_white'))
    b.box((-0.45, 0, dz + 0.6), (1.1, 1.38, 0.30), M('boat_window'))
    # cockpit coaming
    b.box((-2.7, 0, dz + 0.28), (1.8, 1.5, 0.34), M('wood_cream'))
    # mast
    mx = 0.70
    mh = 7.8
    b.cylinder((mx, 0, dz + mh / 2), 0.085, mh, M('wood_cream'), segs=10)
    # boom
    b.cylinder((-1.95, 0, dz + 1.55), 0.065, 5.2, M('wood_cream'), segs=8, axis='X')
    # furled jib on forestay (thin white roll)
    # rigging tubes as individual tubes
    k.add_tube(name + "_Forestay", [(L * 0.47, 0, dz + 0.35), (mx, 0, dz + mh - 0.15)], 0.022, M('iron_dark'), coll, segs=5)
    k.add_tube(name + "_Backstay", [(-L * 0.47, 0, dz + 0.35), (mx, 0, dz + mh - 0.15)], 0.022, M('iron_dark'), coll, segs=5)
    for side in (-1, 1):
        k.add_tube(name + "_Shroud_%d" % side, [(mx - 0.05, side * W * 0.42, dz + 0.2), (mx, 0, dz + mh * 0.82)], 0.02, M('iron_dark'), coll, segs=5)
    # main sail (cream with coral stripe) attached to mast and boom, slightly bellied
    z0 = dz + 1.68; ztop = dz + mh - 0.25
    sail_pts = [(mx - 0.08, 0.02, z0), (mx - 0.08, 0.02, ztop), (-2.65, 0.35, z0 + 0.15), (-2.15, 0.55, z0 + 0.95), (-1.55, 0.62, z0 + 1.8), (-0.9, 0.55, z0 + 2.7), (-0.35, 0.35, ztop - 1.15)]
    # fan-like quads from tack (first point) along luff then curve to clew
    luff_n = 5
    for i in range(luff_n):
        t0, t1 = i / luff_n, (i + 1) / luff_n
        p0 = (mx - 0.10, 0.55 + 0.15 * sin(pi * t0), z0 + (ztop - z0) * t0)
        p1 = (mx - 0.10, 0.55 + 0.15 * sin(pi * t1), z0 + (ztop - z0) * t1)
        q0 = (-2.65 + 0.15 * t0, 0.28, z0 + 0.15 + 0.1 * t0)
        q1 = (-2.65 + 0.15 * t1, 0.28, z0 + 0.15 + 0.1 * t1)
        b.add([p0, p1, q1, q0], [(0, 1, 2, 3)], M('cabin_cream' if i < 3 else 'cabin_white'), smooth=True)
    # jib (white) from bow to mast top along forestay
    jib = [(L * 0.45, 0, dz + 0.45), (mx - 0.25, 0.18, dz + mh - 1.0), (-0.35, 0.26, dz + 1.75), (0.35, 0.16, dz + 1.45)]
    b.add(jib, [(0, 1, 2, 3)], M('cabin_cream'), smooth=True)
    # stripes on sails
    for zz, mm in ((z0 + 1.35, 'awning_red'), (z0 + 1.55, 'awning_red')):
        b.box((-1.2, 0.42, zz), (2.3, 0.02, 0.13), M(mm), rot_z=0)
    # flag at mast top
    b.add([(mx, 0, dz + mh), (mx - 0.9, 0.06, dz + mh - 0.12), (mx, 0, dz + mh - 0.38)], [(0, 1, 2)], M('flag_red'))
    # life ring + fenders
    add_life_ring(b, (-0.6, -0.72, dz + 0.55), axis='Y', R=0.25, r=0.06)
    b.finalize(coll)
    apply_boat_transform(coll, pos, rot_deg)
    log("sailboat", name)

# ------------------------------------------------------------------
#  floating buoys
# ------------------------------------------------------------------
def build_buoys():
    coll = get_coll("29_Sea_Buoys")
    b = MeshBatch("Sea_Buoys")
    buoy_specs = [
        # x, y, kind, color, height, tilt
        (6.0, -34.2, 'can', 'beacon_green', 1.5, 0), (27.8, -34.0, 'nun', 'beacon_red', 1.35, 0),
        (-8.2, -29.8, 'ball', 'buoy_yellow', 0.0, 0), (21.0, -30.8, 'ball', 'buoy_orange', 0.0, 0),
        (30.5, -11.5, 'ball', 'buoy_red', 0.0, 0), (-23.5, -25.5, 'ball', 'buoy_yellow', 0.0, 0),
        (1.8, -36.5, 'ball', 'buoy_teal', 0.0, 0), (15.0, -29.2, 'ball', 'buoy_orange', 0.0, 0),
    ]
    for i, (x, y, kind, col, h, tilt) in enumerate(buoy_specs):
        m = M(col if col in MATS else col)
        if kind == 'can':
            b.cylinder((x, y, 0.42), 0.55, 1.0, M('beacon_green'), segs=14, r_top=0.34)
            b.cylinder((x, y, 1.0), 0.38, 0.14, M('white'), segs=14)
            b.cylinder((x, y, 1.32), 0.045, 0.65, M('iron_dark'), segs=6)
            b.ellipsoid((x, y, 1.68), (0.10, 0.10, 0.13), M('bulb_warm'), segs=8, rings=5)
            batch_torus(b, (x, y, 0.22), 0.52, 0.05, M('iron_dark'), seg_major=14, seg_minor=5)
        elif kind == 'nun':
            b.cylinder((x, y, 0.34), 0.42, 0.9, M('beacon_red'), segs=14, r_top=0.26)
            b.ellipsoid((x, y, 0.92), (0.38, 0.38, 0.32), M('beacon_red'), segs=14, rings=6)
            b.cylinder((x, y, 1.05), 0.34, 0.14, M('white'), segs=14)
            b.cylinder((x, y, 1.55), 0.045, 0.75, M('iron_dark'), segs=6)
            b.ellipsoid((x, y, 1.95), (0.10, 0.10, 0.13), M('bulb_warm'), segs=8, rings=5)
            batch_torus(b, (x, y, 0.2), 0.44, 0.05, M('iron_dark'), seg_major=14, seg_minor=5)
        else:
            r = random.Random(50 + i).uniform(0.28, 0.42)
            b.ellipsoid((x, y, r * 0.52), (r, r, r * 0.78), m, segs=12, rings=6)
            b.cylinder((x, y, r * 0.52), 0.05, 0.16, M('white'), segs=8) if False else None
            batch_torus(b, (x, y, r * 0.52), r * 0.99, 0.05, M('white'), seg_major=14, seg_minor=5)
            b.ellipsoid((x, y, r * 1.05), (0.07, 0.07, 0.09), M('white'), segs=6, rings=4)
    # A string of small floats / net marker flags across the basin
    for bi in range(8):
        t = bi / 7.0
        x = 15.0 + 15.0 * t; y = -37.5 - 1.2 * sin(t * pi)
        r = 0.2
        b.ellipsoid((x, y, r * 0.5), (r, r, r * 0.8), M(['buoy_orange', 'buoy_yellow', 'white'][bi % 3]), segs=8, rings=4)
    b.finalize(coll, bevel=0.0)
    log("buoys built")

# ------------------------------------------------------------------
#  all boats + mooring lines
# ------------------------------------------------------------------
def build_boats_module():
    # hero trawler on the east side of the pier
    build_trawler("Trawler_Haiyan", "20_Boat_Trawler", 15.8, 4.7, 'royal', 'cream', 'cabin_cream', 'roof_teal', None, (12.1, -12.3, 0.0), 96.0,
                  cn="海燕号", en="HAIYAN - HY-108", seed=11, big=True, pitch=0.0, roll=0.6)
    # red wooden trawler on the west side
    build_trawler("Trawler_Haixia", "21_Boat_Red", 9.9, 3.5, 'coral', 'cream', 'cabin_white', 'navy', None, (-12.7, -11.6, 0.0), 82.0,
                  cn="海霞号", en="HAIXIA - HY-052", seed=23, big=False, pitch=0.0, roll=-0.8)
    # skiffs
    build_skiff("Skiff_Teal", "22_Boat_Teal", 6.4, 2.35, 'teal', 'yellow', 'navy', (17.0, -23.6, 0.0), 104.0, reg="HY-217", seed=31, canopy=True, canopy_keys=('awning_teal', 'awning_cream'))
    build_skiff("Skiff_Orange", "23_Boat_Orange", 6.0, 2.2, 'orange', 'cream', 'navy', (-19.6, -20.9, 0.0), 66.0, reg="HY-306", seed=37)
    build_skiff("Skiff_Yellow", "24_Boat_Yellow", 5.8, 2.1, 'yellow', 'red', 'steel_dull', (-2.3, -24.9, 0.0), 96.0, reg="HY-188", seed=41, canopy=True, canopy_keys=('awning_red', 'awning_cream'))
    build_skiff("Skiff_Blue", "25_Boat_Blue", 5.4, 1.95, 'sky', 'white', 'navy', (27.2, -19.4, 0.0), 72.0, reg="HY-241", seed=47, deco='console')
    build_skiff("Skiff_Coral", "25b_Boat_Coral", 6.0, 2.15, 'coral', 'cream', 'navy', (12.6, -32.0, 0.0), 112.0, reg="HY-079", seed=49, canopy=True, canopy_keys=('awning_orange', 'awning_cream'))
    # far sailboat
    build_sailboat("Sailboat_Dawn", "26_Boat_Far", (-19.5, -44.8, 0.0), 28.0, seed=53)
    build_buoys()
    # mooring ropes (world coordinates) from pier posts to boats
    rope_coll = get_coll("03_Pier")
    ropes = [
        ([(5.25, -6.2, 1.98), (6.6, -6.6, 1.38), (8.0, -6.9, 1.25), (9.6, -7.2, 1.5)], 0.055, 'rope'),
        ([(5.25, -14.4, 1.98), (6.5, -14.5, 1.45), (8.0, -14.6, 1.3), (9.45, -14.8, 1.5)], 0.055, 'rope'),
        ([(-5.15, -9.0, 1.98), (-6.0, -9.4, 1.5), (-7.0, -9.7, 1.35), (-8.15, -10.0, 1.55)], 0.05, 'rope'),
        ([(-5.15, -14.4, 1.98), (-6.1, -13.8, 1.5), (-7.2, -13.4, 1.3), (-8.4, -13.0, 1.5)], 0.05, 'rope'),
        ([(-6.5, -18.4, 1.95), (-8.0, -17.2, 1.45), (-9.8, -16.4, 1.25), (-11.2, -15.8, 1.45)], 0.045, 'rope'),
        ([(-12.0, -1.0, 0.05), (-12.4, 0.6, 1.8), (-12.5, 1.4, 2.05)], 0.045, 'rope_dark'),
    ]
    for i, (pts, r, mn) in enumerate(ropes):
        k.add_tube("MooringRope_%d" % i, pts, r, M(mn), rope_coll, segs=7)
    log("boats + buoys + mooring ropes built")

# -*- coding: utf-8 -*-
"""Quay props (lamps, anchor, signpost, benches, bunting, nets) + people + gulls + cat."""
import bpy, math, random
from math import sin, cos, pi, radians, sqrt, atan2
from mathutils import Vector, Matrix, Euler
from sh_helpers import *
from sh_01_harbor_base import PIER_END, PIER_THEAD
from sh_02_market import batch_crate, batch_fish, add_text
from sh_05_boats import U_ST, beam_at, sheer_at, deck_height, build_trawler

# ------------------------------------------------------------------
#  generic helpers
# ------------------------------------------------------------------
def batch_bone(b, p0, p1, r, mat, segs=8, rings=5, r2=None):
    """Ellipsoid-based capsule between two world points."""
    p0 = Vector(p0); p1 = Vector(p1)
    axis = p1 - p0; L = axis.length
    if L < 1e-6:
        return
    z = axis.normalized()
    up = Vector((0, 0, 1)) if abs(z.z) < 0.92 else Vector((0, 1, 0))
    x = z.cross(up).normalized(); y = z.cross(x).normalized()
    mid = (p0 + p1) * 0.5
    half = L / 2.0 + r * 0.45
    r_end = r if r2 is None else r2
    verts = [(mid.x + z.x * half, mid.y + z.y * half, mid.z + z.z * half)]
    nr = rings
    for ri in range(1, nr):
        th = pi * ri / nr
        zc = cos(th) * half; rr = sin(th)
        rad = r + (r_end - r) * (0.5 - 0.5 * cos(th))
        for si in range(segs):
            a = 2 * pi * si / segs
            v = mid + z * zc + (x * cos(a) + y * sin(a)) * rad * rr
            verts.append((v.x, v.y, v.z))
    verts.append((mid.x - z.x * half, mid.y - z.y * half, mid.z - z.z * half))
    faces = []
    for s in range(segs):
        faces.append((0, 1 + s, 1 + (s + 1) % segs))
    for ri in range(nr - 2):
        base = 1 + ri * segs; nxt = base + segs
        for s in range(segs):
            t = (s + 1) % segs
            faces.append((base + s, nxt + s, nxt + t, base + t))
    last = 1 + (nr - 2) * segs; bot = len(verts) - 1
    for s in range(segs):
        faces.append((last + (s + 1) % segs, last + s, bot))
    b.add(verts, faces, mat, smooth=True)

def xf_points(pts, M):
    return [tuple(M @ Vector(p)) for p in pts]

# ------------------------------------------------------------------
#  lamp posts
# ------------------------------------------------------------------
def build_lamp_post_geo(b, x, y, z, h=4.7, scale=1.0, double=False):
    """Vintage cast-iron harbor lamp; z is ground level."""
    iron = M('lamp_iron'); glass = M('lamp_glass'); brass = M('brass')
    # base
    b.cylinder((x, y, z + 0.06), 0.34 * scale, 0.12 * scale, M('stone_light'), segs=12)
    b.cylinder((x, y, z + 0.42 * scale), 0.20 * scale, 0.62 * scale, iron, segs=12, r_top=0.14 * scale)
    b.cylinder((x, y, z + 0.76 * scale), 0.24 * scale, 0.07 * scale, iron, segs=12)
    # fluted tapered shaft
    b.cylinder((x, y, z + (0.8 * scale + (h - 0.8 * scale) / 2)), 0.12 * scale, h - 0.8 * scale, iron, segs=10, r_top=0.075 * scale)
    b.cylinder((x, y, z + h - 0.05), 0.13 * scale, 0.12 * scale, iron, segs=10)
    # ladder rest crossbar
    b.cylinder((x, y, z + h * 0.78), 0.032 * scale, 0.82 * scale, iron, segs=6, axis='X')
    for sx in (-0.37, 0.37):
        b.ellipsoid((x + sx * scale, y, z + h * 0.78), (0.055 * scale, 0.055 * scale, 0.055 * scale), brass, segs=6, rings=4)
    # lantern assembly helper
    def lantern(cx, cy, cz, sc=1.0):
        b.cylinder((cx, cy, cz - 0.05 * sc), 0.22 * sc, 0.10 * sc, iron, segs=8, r_top=0.16 * sc)
        b.cylinder((cx, cy, cz + 0.05 * sc), 0.11 * sc, 0.10 * sc, brass, segs=8)
        # glass body slightly tapered
        b.cylinder((cx, cy, cz + 0.36 * sc), 0.19 * sc, 0.52 * sc, glass, segs=6, r_top=0.25 * sc)
        # frame ribs
        for k in range(6):
            a = 2 * pi * k / 6 + pi / 6
            batch_bone(b, (cx + 0.20 * sc * cos(a), cy + 0.20 * sc * sin(a), cz + 0.10 * sc), (cx + 0.255 * sc * cos(a), cy + 0.255 * sc * sin(a), cz + 0.62 * sc), 0.018 * sc, iron, segs=5, rings=3)
        b.cylinder((cx, cy, cz + 0.65 * sc), 0.30 * sc, 0.07 * sc, iron, segs=6)
        b.cylinder((cx, cy, cz + 0.80 * sc), 0.29 * sc, 0.24 * sc, iron, segs=6, r_top=0.06 * sc)
        b.ellipsoid((cx, cy, cz + 0.96 * sc), (0.055 * sc, 0.055 * sc, 0.07 * sc), brass, segs=6, rings=4)
    if double:
        # two arms with hanging lanterns
        for side in (-1, 1):
            start = (x, y, z + h - 0.15); end = (x + side * 0.85 * scale, y, z + h - 0.02)
            batch_bone(b, start, end, 0.045 * scale, iron, segs=6, rings=4)
            # scroll curl
            batch_torus(b, (x + side * 0.34 * scale, y, z + h - 0.22), 0.16 * scale, 0.03 * scale, iron, axis='Y', seg_major=10, seg_minor=5, arc=pi * 1.2, start=0.3 if side > 0 else pi - 0.3)
            lx = x + side * 0.85 * scale
            batch_bone(b, (lx, y, z + h - 0.05), (lx, y, z + h - 0.42), 0.018 * scale, iron, segs=5, rings=3)
            lantern(lx, y, z + h - 0.96, 0.95 * scale)
        # center finial
        b.cylinder((x, y, z + h + 0.18 * scale), 0.05 * scale, 0.5 * scale, iron, segs=6, r_top=0.02 * scale)
    else:
        b.cylinder((x, y, z + h + 0.10), 0.10 * scale, 0.28 * scale, iron, segs=8, r_top=0.07 * scale)
        lantern(x, y, z + h + 0.46 * scale, 1.0 * scale)

def build_lamps():
    coll = get_coll("12_Quay_Props")
    b = MeshBatch("Harbor_LampPosts")
    specs = [(-43.2, 1.3, QZ, 4.9, True), (-33.6, 1.35, QZ, 4.7, True), (11.8, 1.15, QZ, 4.7, False),
             (22.1, 1.45, QZ, 4.9, True), (40.2, 1.6, QZ, 4.7, True),
             (4.85, -3.0, PIER_Z, 4.1, False), (-4.85, -9.6, PIER_Z, 4.1, False), (4.85, -15.8, PIER_Z, 4.1, False),
             (-6.15, -18.75, PIER_Z, 4.0, False), (6.15, -18.75, PIER_Z, 4.0, False)]
    for x, y, z, h, dbl in specs:
        build_lamp_post_geo(b, x, y, z, h=h, double=dbl)
    b.finalize(coll, bevel=0.0)
    # a few warm fill lights at lanterns (kept gentle for daytime)
    for i, (x, y, z, h, dbl) in enumerate(specs[:6]):
        ox = 0.85 if dbl else 0.0
        add_point("LampWarm_%d" % i, (x + ox, y, z + h + 0.25 if not dbl else z + h - 0.15), 22.0, (1.0, 0.70, 0.40), radius=0.22, coll="90_Lights")

# ------------------------------------------------------------------
#  anchor, signpost, benches, bunting, net racks, yard props
# ------------------------------------------------------------------
def build_anchor():
    coll = get_coll("12_Quay_Props")
    ax, ay = 9.4, 4.6
    Mx = Matrix.Translation((ax, ay, QZ + 0.35)) @ Matrix.Rotation(radians(-12), 4, 'Y') @ Matrix.Rotation(radians(24), 4, 'Z')
    iron = M('iron_dark')
    # stone stand
    box("Anchor_StoneBase", 2.4, 1.1, 0.38, (ax, ay, QZ + 0.19), M('stone_light'), coll, rot=(0, 0, radians(24)), bevel=0.06)
    # shank
    box("Anchor_Shank", 0.22, 0.22, 2.85, (0, 0, 1.55), iron, coll, pre=Mx, bevel=0.035)
    # top ring
    torus("Anchor_Ring", 0.30, 0.075, (0, 0, 3.18), iron, coll, rot=(radians(90), 0, 0), seg_major=20, seg_minor=8, pre=Mx)
    # stock
    cyl("Anchor_Stock", 0.075, 1.7, (0, 0, 2.72), iron, coll, axis='X', segs=10, pre=Mx)
    for sx in (-0.85, 0.85):
        sphere("Anchor_StockBall_%.0f" % (sx * 10), 0.14, (sx, 0, 2.72), iron, coll, segs=12, rings=8, pre=Mx)
    # curved arms
    k.add_tube("Anchor_Arms", [(-1.28, 0, 1.05), (-1.0, 0, 0.42), (-0.45, 0, 0.12), (0, 0, 0.34), (0.45, 0, 0.12), (1.0, 0, 0.42), (1.28, 0, 1.05)], 0.115, iron, coll, segs=10, pre=Mx)
    # flukes
    for sx in (-1, 1):
        box("Anchor_Fluke_%d" % sx, 0.48, 0.20, 0.62, (sx * 1.30, 0, 1.12), iron, coll, rot=(0, 0, 0), pre=Mx @ Matrix.Translation((0, 0, 0)) @ Matrix.Rotation(radians(sx * 28), 4, 'Y'), bevel=0.03)
    # rope coil at base
    rb = MeshBatch("Anchor_Rope")
    for ri in range(4):
        batch_torus(rb, (ax + 0.6, ay - 0.42, QZ + 0.10 + ri * 0.105), 0.36 - ri * 0.03, 0.07, M('rope'), seg_major=14, seg_minor=6)
    rb.finalize(coll)

def build_signpost():
    coll = get_coll("12_Quay_Props")
    x, y = 20.8, 2.7
    b = MeshBatch("Yard_Signpost")
    b.cylinder((x, y, QZ + 0.12), 0.26, 0.24, M('stone_light'), segs=10)
    b.cylinder((x, y, QZ + 1.85), 0.085, 3.5, M('wood_teal'), segs=10)
    b.ellipsoid((x, y, QZ + 3.65), (0.14, 0.14, 0.17), M('brass'), segs=10, rings=5)
    specs = [(2.98, 'sign_teal', "鱼市  FISH MARKET  →", 2.4), (2.56, 'sign_red', "←  灯塔  LIGHTHOUSE", 2.5), (2.14, 'sign_navy', "栈桥  PIER  ↑", 2.0)]
    for i, (zz, mat, txt, width) in enumerate(specs):
        b.box((x, y - 0.08, QZ + zz), (width + 0.35, 0.09, 0.36), M(mat))
        # arrow point on right end
        b.add([(x + (width + 0.35) / 2, y - 0.08, QZ + zz - 0.18), (x + (width + 0.35) / 2 + 0.24, y - 0.08, QZ + zz), (x + (width + 0.35) / 2, y - 0.08, QZ + zz + 0.18)], [(0, 1, 2)], M(mat))
    b.finalize(coll)
    for i, (zz, mat, txt, width) in enumerate(specs):
        text_obj("Yard_SignTxt_%d" % i, txt, 0.2, (x, y - 0.145, QZ + zz + 0.01), (90, 0, 0), M('sign_text_cream'), coll, font=FONT_HEITI, extrude=0.014, width=width, spacing=1.02)

def build_benches():
    coll = get_coll("12_Quay_Props")
    b = MeshBatch("Quay_Benches")
    benches = [(17.0, 2.05, 0.0, 0.0), (-31.6, 2.0, 0.0, 8.0), (30.2, 2.9, 0.0, -6.0), (36.0, 10.6, 0.0, 185.0)]
    for i, (x, y, z, rot) in enumerate(benches):
        if i == 2:
            # keep the yard clear around signpost
            x, y = 24.1, 2.3
        c, sn = cos(radians(rot)), sin(radians(rot))
        def P(lx, ly, lz): return (x + lx * c - ly * sn, y + lx * sn + ly * c, z + lz)
        # seat slats
        for k in range(4):
            b.box(P(0, -0.24 + k * 0.15, 0.48), (2.3, 0.11, 0.055), M('wood_light'), rot_z=rot)
        # back slats
        for k in range(3):
            b.box(P(0, 0.33, 0.66 + k * 0.16), (2.3, 0.055, 0.12), M('wood_light'), rot_z=rot)
        # iron ends
        for sx in (-0.95, 0.95):
            b.box(P(sx, 0.0, 0.24), (0.09, 0.52, 0.48), M('iron_dark'), rot_z=rot)
            b.box(P(sx, 0.30, 0.68), (0.08, 0.09, 0.92), M('iron_dark'), rot_z=rot)
            b.box(P(sx, -0.02, 0.95), (0.08, 0.62, 0.07), M('iron_dark'), rot_z=rot)
    b.finalize(coll, bevel=0.015, bsegs=1)

def bunting_line(flags_b, coll, name, p0, p1, sag=1.2, n=22, seed=0, width_m=0.34, depth=0.5):
    rnd = random.Random(seed)
    p0 = Vector(p0); p1 = Vector(p1)
    cols = ['awning_orange', 'awning_cream', 'awning_teal', 'flag_red', 'awning_yellow', 'flag_blue', 'awning_cream', 'awning_red']
    # rope
    pts = []
    for i in range(17):
        t = i / 16.0
        p = p0.lerp(p1, t); p.z -= sag * sin(pi * t)
        pts.append(tuple(p))
    k.add_tube(name + "_Rope", pts, 0.022, M('rope'), coll, segs=5)
    for i in range(n):
        t = (i + 0.5) / n
        p = p0.lerp(p1, t); p.z -= sag * sin(pi * t)
        p_prev = p0.lerp(p1, t - 0.32 / n); p_prev.z -= sag * sin(pi * (t - 0.32 / n))
        p_next = p0.lerp(p1, t + 0.32 / n); p_next.z -= sag * sin(pi * (t + 0.32 / n))
        a = p_prev.lerp(p_next, 0.08); b_ = p_prev.lerp(p_next, 0.92)
        tip = (p.x, p.y, p.z - depth * rnd.uniform(0.86, 1.08))
        flags_b.add([tuple(a), tuple(b_), tip], [(0, 1, 2)], M(cols[(i + seed) % len(cols)]), smooth=False)

def build_yard_decor():
    coll = get_coll("12_Quay_Props")
    fb = MeshBatch("Yard_BuntingFlags")
    # across the yard between palm / lamp / harbor office roof
    bunting_line(fb, coll, "YardBunting_A", (2.5, 13.7, QZ + 5.6), (26.0, 8.6, QZ + 6.4), sag=1.3, n=26, seed=1, depth=0.46)
    bunting_line(fb, coll, "YardBunting_B", (20.8, 2.7, QZ + 4.05), (41.3, 6.2, QZ + 5.3), sag=0.9, n=18, seed=3, depth=0.42)
    bunting_line(fb, coll, "YardBunting_C", (-27.75, 3.15, QZ + 6.0), (-8.0, 13.2, QZ + 6.6), sag=0.8, n=15, seed=5, depth=0.4)
    fb.finalize(coll)

    # ---- drying net racks in the yard ----
    nr = MeshBatch("Yard_NetRacks")
    for ri, (rx, ry, rz_, w) in enumerate([(10.6, 13.2, QZ, 2.6), (20.6, 13.4, QZ, 2.4)]):
        # A-frame posts + top bar
        for sx in (-w / 2, w / 2):
            nr.cylinder((rx + sx, ry, rz_ + 1.35), 0.07, 2.7, M('wood_cream'), segs=8)
            nr.box((rx + sx, ry, rz_ + 0.08), (0.4, 0.9, 0.16), M('wood_dock_dark'))
            nr.cylinder((rx + sx, ry + 0.38, rz_ + 0.55), 0.04, 1.35, M('wood_cream'), segs=6, axis='Y')
        nr.cylinder((rx, ry, rz_ + 2.66), 0.055, w + 0.5, M('wood_cream'), segs=8, axis='X')
        # draped net: grid of thin rods forming curve in YZ
        nx, nz = 15, 11
        for ix in range(nx):
            t = ix / (nx - 1)
            xx = rx - w / 2 + 0.12 + (w - 0.24) * t
            # vertical-ish curve with sagging in Y and Z
            top = Vector((xx, ry + 0.03, rz_ + 2.56))
            pts = []
            for k in range(7):
                u = k / 6.0
                sag = sin(pi * u) * 0.35
                pts.append((xx, top.y - 0.55 * u + sag * 0.2, top.z - 1.75 * u - sag * 0.25))
            for a, c in zip(pts[:-1], pts[1:]):
                batch_bone(nr, a, c, 0.018, M('net_teal' if ri == 0 else 'net_brown'), segs=4, rings=3)
        for iz in range(nz):
            u = 0.08 + 0.84 * iz / (nz - 1)
            pts = []
            for k in range(11):
                t = k / 10.0
                xx = rx - w / 2 + 0.12 + (w - 0.24) * t
                sag = sin(pi * u) * 0.35
                # horizontal curve across width
                zz = rz_ + 2.56 - 1.75 * u - 0.25 * sag * sin(pi * t)
                pts.append((xx, ry + 0.03 - 0.55 * u + 0.07 * sag, zz))
            # simpler: straight-ish segments per vertical step
            for a, c in zip(pts[:-1], pts[1:]):
                batch_bone(nr, a, c, 0.014, M('net_teal' if ri == 0 else 'net_brown'), segs=4, rings=3)
        # float balls along bottom edge
        for k in range(6):
            t = (k + 0.5) / 6.0
            xx = rx - w / 2 + 0.15 + (w - 0.3) * t
            nr.ellipsoid((xx, ry - 0.52, rz_ + 0.86), (0.11, 0.11, 0.13), M(['buoy_orange', 'buoy_yellow', 'white'][k % 3]), segs=8, rings=4)
    nr.finalize(coll, bevel=0.0)

    # ---- yard crates, barrels, ropes, buoys, lobster pots, fish baskets ----
    gb = MeshBatch("Yard_Props")
    rnd = random.Random(606)
    crate_mats = [M('crate_blue'), M('crate_orange'), M('crate_yellow'), M('crate_teal'), M('crate_red'), M('crate_cream')]
    fish_mats = [M('fish_silver'), M('fish_red'), M('fish_blue'), M('fish_pink')]
    # stacks near yard back and around the market's right end
    stacks = [(3.6, 12.7), (4.4, 12.3), (5.3, 12.8), (13.2, 3.2), (14.1, 3.45), (18.6, 12.6), (23.4, 12.2), (40.5, 3.6), (41.2, 4.3)]
    for ci, (cx, cy) in enumerate(stacks):
        mat = crate_mats[ci % len(crate_mats)]
        rot = rnd.uniform(-22, 22)
        fish = fish_mats[ci % len(fish_mats)] if ci % 2 == 0 else None
        batch_crate(gb, cx, cy, QZ + 0.02, mat, rot_z=rot, fish_mat=fish, fish_n=7, fish_len=0.28, seed=ci * 19)
        if ci in (0, 2, 4, 6, 8):
            batch_crate(gb, cx + 0.04, cy - 0.03, QZ + 0.37, crate_mats[(ci + 3) % len(crate_mats)], rot_z=rot + 9, fish_mat=fish_mats[(ci + 1) % len(fish_mats)], fish_n=6, fish_len=0.26, seed=ci * 23 + 1)
        if ci in (2, 8):
            batch_crate(gb, cx - 0.02, cy + 0.02, QZ + 0.72, crate_mats[(ci + 1) % len(crate_mats)], rot_z=rot - 5, fish_mat=None)
    # hanging fish baskets / small crates on harbor office step
    # barrels near office & yard
    for bx, by in [(24.4, 12.1), (25.2, 12.2), (39.4, 12.2), (15.6, 12.8)]:
        gb.cylinder((bx, by, QZ + 0.45), 0.33, 0.9, M('barrel'), segs=14, r_top=0.30, smooth=True)
        gb.ellipsoid((bx, by, QZ + 0.48), (0.36, 0.36, 0.4), M('barrel'), segs=14, rings=7)
        for hz in (0.15, 0.46, 0.76):
            batch_torus(gb, (bx, by, QZ + 0.9 * hz), 0.355, 0.028, M('iron_dark'), seg_major=14, seg_minor=5)
    # rope coils
    for (cx, cy, sc) in [(6.9, 12.1, 1.0), (11.4, 3.9, 0.8), (19.2, 3.2, 0.9), (2.6, 2.6, 0.75)]:
        for k in range(4):
            batch_torus(gb, (cx, cy, QZ + 0.08 + k * 0.095), (0.42 - k * 0.04) * sc, 0.075 * sc, M('rope'), seg_major=14, seg_minor=6)
    # stacked buoy clusters
    for (cx, cy, mats) in [(7.8, 13.0, ['buoy_orange', 'buoy_yellow', 'buoy_teal', 'buoy_red']), (24.8, 5.8, ['buoy_teal', 'buoy_orange', 'buoy_yellow']), (40.4, 11.8, ['buoy_red', 'buoy_orange', 'buoy_yellow', 'buoy_teal'])]:
        for k, mm in enumerate(mats):
            gb.ellipsoid((cx + (k % 2) * 0.42, cy + (k // 2) * 0.34, QZ + 0.34 + (0.3 if k == 2 else 0)), (0.28, 0.28, 0.34), M(mm), segs=12, rings=7)
            gb.cylinder((cx + (k % 2) * 0.42, cy + (k // 2) * 0.34, QZ + 0.66 + (0.3 if k == 2 else 0)), 0.06, 0.14, M('white'), segs=8)
    # flower planters in front of harbor office & market sides
    for (px, py, w) in [(28.5, 4.4, 2.2), (35.6, 4.4, 2.2), (0.9, 13.8, 1.5)]:
        gb.box((px, py, QZ + 0.25), (w, 0.45, 0.5), M('wood_cream'))
        for k in range(int(w / 0.24)):
            fx = px - w / 2 + 0.16 + k * 0.23
            gb.ellipsoid((fx, py, QZ + 0.58 + rnd.uniform(0, 0.05)), (0.13, 0.13, 0.13), M(rnd.choice(['leaf_green', 'leaf_light'])), segs=6, rings=4)
            gb.ellipsoid((fx + rnd.uniform(-0.04, 0.04), py - 0.03, QZ + 0.69 + rnd.uniform(0, 0.05)), (0.085, 0.085, 0.08), M(rnd.choice(['flower_pink', 'flower_yellow', 'flower_red', 'flower_teal' if 'flower_teal' in MATS else 'flower_white'])), segs=6, rings=4)
    # wheelbarrow / fish cart near crates (simple handcart)
    cx, cy = 12.0, 3.0
    gb.box((cx, cy, QZ + 0.65), (1.3, 0.82, 0.12), M('wood_light'))
    gb.box((cx - 0.6, cy, QZ + 0.86), (0.08, 0.9, 0.4), M('wood_cream'))
    for sx in (-0.55, 0.55):
        gb.cylinder((cx + sx, cy, QZ + 0.72), 0.06, 0.95, M('wood_cream'), segs=6, axis='Y')
    for sy in (-0.48, 0.48):
        batch_torus(gb, (cx, cy + sy, QZ + 0.36), 0.34, 0.07, M('iron_dark'), axis='Y', seg_major=14, seg_minor=5)
    batch_crate(gb, cx, cy, QZ + 0.72, M('crate_blue'), sx=0.7, sy=0.52, sz=0.32, fish_mat=M('fish_silver'), fish_n=7, fish_len=0.27, seed=88)
    # stacked lobster pots near market right
    for i, (lx, ly, lz) in enumerate([(2.9, 13.0, QZ), (3.7, 13.05, QZ), (3.3, 13.0, QZ + 0.45)]):
        mat = M(['net_brown', 'net_teal', 'net_brown'][i % 3])
        sx, sy, sz = 0.82, 0.62, 0.42
        for sxx in (-1, 1):
            for syy in (-1, 1):
                gb.box((lx + sxx * sx / 2, ly + syy * sy / 2, lz + sz / 2), (0.06, 0.06, sz), M('wood_light'))
        for zz in (lz + 0.04, lz + sz * 0.5, lz + sz - 0.03):
            for syy in (-1, 1): gb.box((lx, ly + syy * sy / 2, zz), (sx, 0.055, 0.055), M('wood_light'))
            for sxx in (-1, 1): gb.box((lx + sxx * sx / 2, ly, zz), (0.055, sy, 0.055), M('wood_light'))
        for k in range(5):
            gb.box((lx - sx / 2 + 0.1 + k * 0.16, ly, lz + sz / 2), (0.02, sy, 0.02), mat)
    # a bicycle leaning near harbor office? skip
    gb.finalize(coll, bevel=0.015, bsegs=1)

    # ---- quay crates/sacks along pier and market front are already in market; add pier props ----
    pb = MeshBatch("Pier_Props")
    # crate stack on T-head
    batch_crate(pb, 4.9, -18.4, PIER_Z + 0.02, M('crate_orange'), rot_z=14, fish_mat=M('fish_red'), fish_n=7, seed=21)
    batch_crate(pb, 4.85, -18.36, PIER_Z + 0.37, M('crate_blue'), rot_z=5, fish_mat=None)
    batch_crate(pb, 2.2, -18.55, PIER_Z + 0.02, M('crate_teal'), rot_z=-10, fish_mat=M('fish_silver'), fish_n=7, seed=22)
    batch_crate(pb, -4.2, -18.2, PIER_Z + 0.02, M('crate_yellow'), rot_z=18, fish_mat=None)
    # buckets & coils
    for (bx, by) in [(3.4, -15.6), (-3.9, -4.0)]:
        pb.cylinder((bx, by, PIER_Z + 0.26), 0.24, 0.46, M('crate_blue' if bx > 0 else 'crate_cream'), segs=14, r_top=0.28)
        batch_torus(pb, (bx, by, PIER_Z + 0.54), 0.27, 0.035, M('steel_dull'), seg_major=14, seg_minor=5)
    for (cx, cy) in [(-4.5, -2.2), (4.3, -9.4)]:
        for k in range(3):
            batch_torus(pb, (cx, cy, PIER_Z + 0.09 + k * 0.11), 0.34 - k * 0.03, 0.07, M('rope'), seg_major=14, seg_minor=6)
    # a striped deck chair? skip
    pb.finalize(coll, bevel=0.015, bsegs=1)

# ------------------------------------------------------------------
#  people
# ------------------------------------------------------------------
def add_umbrella(b, center, r, mat, yaw=0.0, tilt=(0.10, 0.04), ribs='steel_dull', segs=10):
    """center = hub/apex top center. Canopy curves down from apex."""
    cx, cy, cz = center
    R = Euler((tilt[0], tilt[1], 0.0), 'XYZ').to_matrix()
    def P(p):
        v = R @ Vector(p)
        return (cx + v.x, cy + v.y, cz + v.z)
    apex = P((0, 0, 0.0))
    # two rings for a nice curved canopy
    ring1 = [P((cos(2 * pi * i / segs + yaw) * r * 0.55, sin(2 * pi * i / segs + yaw) * r * 0.55, -0.10)) for i in range(segs)]
    ring2 = [P((cos(2 * pi * i / segs + yaw) * r, sin(2 * pi * i / segs + yaw) * r, -0.30)) for i in range(segs)]
    for i in range(segs):
        j = (i + 1) % segs
        b.add([apex, ring1[i], ring1[j]], [(0, 1, 2)], mat, smooth=True)
        b.add([ring1[i], ring2[i], ring2[j], ring1[j]], [(0, 1, 2, 3)], mat, smooth=True)
    # ribs & shaft
    for i in range(segs):
        batch_bone(b, apex, ring2[i], 0.012, M(ribs), segs=4, rings=3)
    batch_bone(b, P((0, 0, -0.30)), P((0, 0, 0.06)), 0.022, M(ribs), segs=5, rings=3)
    b.ellipsoid(apex, (0.045, 0.045, 0.07), M(ribs), segs=6, rings=4)

def build_person(b, x, y, z, yaw=0.0, height=1.72, coat='raincoat_yellow', pants='pants_dark', boots='boots_yellow', skin='skin_a', hair='hair_dark',
                 style='raincoat', umbrella=None, umbrella_mat='umbrella_yellow', arm_pose='down', hold='none', child=False, seed=0, hat=None, poncho=False):
    rnd = random.Random(seed)
    sc = height / 1.72
    Mx = Matrix.Translation((x, y, z)) @ Matrix.Rotation(radians(yaw), 4, 'Z')
    def P(lx, ly, lz):
        return tuple(Mx @ Vector((lx * sc, ly * sc, lz * sc)))
    def bone(p0, p1, r, mat, r2=None, segs=8):
        batch_bone(b, P(*p0), P(*p1), r * sc, M(mat), segs=segs, rings=5, r2=None if r2 is None else r2 * sc)
    def ell(lx, ly, lz, rx, ry, rz, mat, segs=10, rings=6):
        b.ellipsoid(P(lx, ly, lz), (rx * sc, ry * sc, rz * sc), M(mat), segs=segs, rings=rings)
    def cylr(lx, ly, lz, r, h, mat, r_top=None, segs=12, axis='Z'):
        b.cylinder(P(lx, ly, lz), r * sc, h * sc, M(mat), segs=segs, r_top=None if r_top is None else r_top * sc, axis=axis, smooth=True)
    # ---- legs & boots ----
    stride = 0.11 if style == 'walk' else 0.075
    left_foot = (-0.12, -stride, 0.12)
    right_foot = (0.12, stride * (1.0 if style == 'walk' else 0.45), 0.12)
    # boots (foot + shaft)
    for sx, (fx, fy, fz), tilt in ((-1, left_foot, -0.20 if style == 'walk' else 0.0), (1, right_foot, 0.20 if style == 'walk' else 0.0)):
        ell(fx, fy - 0.06, 0.085, 0.105, 0.19, 0.085, boots, segs=10, rings=5)
        bone((fx, fy, 0.12), (fx, fy + tilt * 0.15, 0.46), 0.095, boots, segs=10)
        # pant leg from boot top to hip
        bone((fx, fy + tilt * 0.15, 0.44), (sx * 0.12, 0.02, 0.86), 0.10, pants, segs=10)
    # hips
    ell(0, 0.02, 0.88, 0.23, 0.17, 0.16, pants, segs=12, rings=6)
    # ---- torso / coat ----
    if style == 'raincoat':
        # flared rain slicker
        b.cylinder(P(0, 0.02, 1.06), 0.30 * sc, 0.46 * sc, M(coat), segs=14, r_top=0.25 * sc, smooth=True)
        b.ellipsoid(P(0, 0.02, 1.08), (0.30 * sc, 0.22 * sc, 0.20 * sc), M(coat), segs=14, rings=7)
        ell(0, 0.015, 1.25, 0.255, 0.185, 0.24, coat, segs=12, rings=7)
        # front placket & buttons
        bone((0, -0.19, 0.94), (0, -0.195, 1.36), 0.025, 'cabin_white', segs=5)
        for bz in (1.02, 1.14, 1.26):
            ell(0, -0.215, bz, 0.028, 0.02, 0.028, 'iron_dark', segs=6, rings=4)
    elif style == 'apron':
        ell(0, 0.02, 1.16, 0.25, 0.18, 0.30, coat, segs=12, rings=7)
        cylr(0, 0.01, 0.98, 0.25, 0.30, coat, r_top=0.24)
        # apron panel front
        ell(0, -0.18, 1.02, 0.21, 0.045, 0.30, 'apron_white' if style == 'apron' else 'apron_teal', segs=10, rings=5)
        # apron straps
        for sx in (-1, 1):
            bone((sx * 0.15, -0.17, 1.28), (sx * 0.11, 0.05, 1.43), 0.022, 'apron_white', segs=5)
    else:
        ell(0, 0.02, 1.18, 0.25, 0.18, 0.30, coat, segs=12, rings=7)
        cylr(0, 0.01, 0.98, 0.245, 0.26, coat, r_top=0.24)
    # ---- arms ----
    shL = (-0.27, 0.03, 1.32); shR = (0.27, 0.03, 1.32)
    # left arm (viewer's right when facing -Y: local +X is character's left) default down, slightly out
    def arm(sh, elbow, hand, side_sign):
        bone(sh, elbow, 0.088, coat, r2=0.078, segs=9)
        bone(elbow, hand, 0.076, coat, r2=0.062, segs=9)
        # hand / glove
        ell(hand[0], hand[1], hand[2], 0.065, 0.065, 0.075, skin if style != 'raincoat' else 'boots_yellow' if boots.endswith('yellow') else boots, segs=8, rings=5)
    if arm_pose == 'hold_umbrella':
        # left arm down
        arm(shL, (-0.33, 0.0, 1.05), (-0.32, -0.08, 0.82), -1)
        # right arm bent forward holding shaft at ~local x 0.26, y -0.26, z 1.30
        arm(shR, (0.33, -0.06, 1.10), (0.25, -0.26, 1.31), 1)
        hand_umb = (0.25, -0.26, 1.31)
    elif arm_pose == 'point':
        arm(shL, (-0.33, 0.0, 1.05), (-0.32, -0.08, 0.82), -1)
        arm(shR, (0.38, -0.28, 1.34), (0.42, -0.58, 1.43), 1)
        hand_umb = None
    elif arm_pose == 'carry':
        arm(shL, (-0.33, 0.0, 1.05), (-0.32, -0.06, 0.82), -1)
        arm(shR, (0.34, 0.0, 1.04), (0.33, -0.10, 0.80), 1)
        hand_umb = None
    else:
        arm(shL, (-0.33, 0.01, 1.06), (-0.33, -0.07, 0.83), -1)
        arm(shR, (0.33, 0.01, 1.06), (0.33, -0.07, 0.83), 1)
        hand_umb = None
    # carry bucket
    if hold == 'bucket':
        bx, by, bz = 0.36, -0.14, 0.42
        cylr(bx, by, bz, 0.16, 0.32, 'crate_blue', r_top=0.20, segs=14)
        batch_torus(b, P(bx, by, bz + 0.16), 0.21 * sc, 0.028 * sc, M('steel_dull'), axis='Z', seg_major=14, seg_minor=5)
        batch_torus(b, P(bx, by, bz + 0.34), 0.21 * sc, 0.024 * sc, M('steel_dull'), axis='Y', seg_major=10, seg_minor=5, arc=pi, start=0.0)
        bone((0.33, -0.10, 0.80), (bx, by, bz + 0.34), 0.02, 'steel_dull', segs=5)
    elif hold == 'rope':
        # coiled rope over shoulder / in hand
        for k in range(3):
            batch_torus(b, P(-0.34, -0.08 + k * 0.05, 0.72), 0.20 * sc, 0.055 * sc, M('rope'), axis='Y', seg_major=12, seg_minor=5)
    elif hold == 'bag':
        ell(0.36, -0.14, 0.62, 0.16, 0.11, 0.21, 'wood_cream', segs=10, rings=6)
        bone((0.32, -0.08, 0.82), (0.36, -0.12, 0.82), 0.018, 'rope_dark', segs=5)
    elif hold == 'camera':
        ell(0.05, -0.27, 1.37, 0.10, 0.07, 0.075, 'iron_dark', segs=8, rings=5)
        cylr(0.05, -0.35, 1.37, 0.05, 0.09, 'steel', segs=10, axis='Y')
        bone((0.0, -0.05, 1.44), (0.05, -0.25, 1.39), 0.018, 'iron_dark', segs=5)
    # ---- neck & head ----
    cylr(0, 0.01, 1.45, 0.075, 0.12, skin, segs=10)
    ell(0, 0.0, 1.585, 0.145, 0.145, 0.165, skin, segs=14, rings=9)
    # nose & eyes
    ell(0, -0.145, 1.565, 0.030, 0.035, 0.030, skin, segs=7, rings=4)
    for sx in (-1, 1):
        ell(sx * 0.055, -0.130, 1.615, 0.019, 0.016, 0.019, 'hair_dark', segs=6, rings=4)
        # rosy cheeks
    # hair
    if hair and hair != 'none':
        # cap-like hair shape: ellipsoid slightly bigger, center shifted back/up
        ell(0, 0.035, 1.655, 0.155, 0.158, 0.135, hair, segs=14, rings=8)
        ell(0, 0.085, 1.60, 0.145, 0.105, 0.13, hair, segs=12, rings=7)
        if style == 'apron' or hat == 'cap':
            # baseball cap / fishmonger cap
            cm = 'sign_teal' if seed % 2 else 'sign_red'
            ell(0, 0.015, 1.715, 0.165, 0.165, 0.085, cm, segs=14, rings=7)
            ell(0, -0.15, 1.685, 0.15, 0.13, 0.028, cm, segs=12, rings=5)
    if hat == 'bucket':
        cylr(0, 0.01, 1.70, 0.17, 0.11, 'navy', r_top=0.18, segs=14)
        cylr(0, 0.01, 1.635, 0.24, 0.035, 'navy', segs=14)
    elif hat == 'straw':
        cylr(0, 0.01, 1.70, 0.16, 0.1, 'cabin_yellow', r_top=0.15, segs=14)
        cylr(0, 0.01, 1.645, 0.29, 0.035, 'cabin_yellow', segs=16)
        cylr(0, 0.01, 1.675, 0.166, 0.035, 'awning_red', segs=14)
    # hood for raincoat when no umbrella
    if style == 'raincoat' and umbrella is None:
        ell(0, 0.075, 1.66, 0.18, 0.18, 0.19, coat, segs=14, rings=8)
        ell(0, 0.035, 1.685, 0.15, 0.16, 0.13, skin if False else coat, segs=12, rings=7)
        # face opening
        ell(0, -0.075, 1.585, 0.125, 0.10, 0.145, skin, segs=12, rings=8)
        ell(0, -0.145, 1.565, 0.030, 0.035, 0.030, skin, segs=7, rings=4)
        for sx in (-1, 1):
            ell(sx * 0.055, -0.155, 1.615, 0.019, 0.016, 0.019, 'hair_dark', segs=6, rings=4)
    # ---- umbrella ----
    if umbrella is not None:
        # shaft from hand up to hub
        hand = hand_umb or (0.25, -0.26, 1.31)
        hub_local = (hand[0] - 0.02, hand[1] + 0.06, 2.08)
        bone(hand, (hand[0] - 0.02, hand[1] + 0.06, 2.10), 0.022, 'steel_dull', segs=6)
        apex = P(hub_local[0], hub_local[1], hub_local[2])
        add_umbrella(b, apex, 0.86 * sc if not child else 0.70 * sc, M(umbrella_mat), yaw=yaw * pi / 180.0 + 0.3, tilt=(0.16, 0.07), ribs='steel_dull', segs=10)
        # crook handle below hand
        batch_bone(b, P(hand[0] + 0.0, hand[1], hand[2] - 0.02), P(hand[0] + 0.02, hand[1] + 0.02, hand[2] - 0.23), 0.026, M('wood_light'), segs=6, rings=3)

def build_people():
    coll = get_coll("10_People")
    b = MeshBatch("Harbor_People")
    # ---- fishmongers behind the stalls (market floor z=QZ) ----
    build_person(b, -23.2, 6.15, QZ, yaw=0, height=1.72, coat='raincoat_cream', pants='pants_dark', boots='boots_green', skin='skin_a', hair='hair_dark', style='apron', arm_pose='down', hold='none', seed=1, hat='cap')
    build_person(b, -17.1, 6.2, QZ, yaw=-4, height=1.78, coat='raincoat_teal', pants='pants_dark', boots='boots_green', skin='skin_b', hair='hair_dark', style='apron', arm_pose='down', hold='none', seed=2, hat='cap')
    build_person(b, -10.9, 6.15, QZ, yaw=3, height=1.68, coat='raincoat_cream', pants='pants_blue', boots='boots_yellow', skin='skin_c', hair='hair_brown', style='apron', arm_pose='down', hold='none', seed=3, hat='cap')
    b2 = MeshBatch("Harbor_People_Arms")
    build_person(b2, -4.7, 6.18, QZ, yaw=-2, height=1.75, coat='raincoat_white' if 'raincoat_white' in MATS else 'raincoat_cream', pants='pants_dark', boots='boots_green', skin='skin_b', hair='hair_grey', style='apron', arm_pose='point', hold='none', seed=4, hat=None)
    b2.finalize(coll)
    # ---- visitors on quay ----
    # mother with yellow umbrella + red boots
    build_person(b, 7.1, 2.3, QZ, yaw=-18, height=1.68, coat='raincoat_yellow', pants='pants_dark', boots='boots_red', skin='skin_c', hair='hair_brown', style='raincoat', umbrella='umbrella_yellow', umbrella_mat='umbrella_yellow', arm_pose='hold_umbrella', hold='bag', seed=5)
    # child with red umbrella + teal raincoat
    build_person(b, 8.15, 1.8, QZ, yaw=-8, height=1.18, coat='raincoat_teal', pants='pants_blue', boots='boots_yellow', skin='skin_c', hair='hair_dark', style='raincoat', umbrella='umbrella_red', umbrella_mat='umbrella_red', arm_pose='hold_umbrella', hold='none', child=True, seed=6)
    # old man with clear umbrella near bench
    build_person(b, 15.4, 2.35, QZ, yaw=175, height=1.66, coat='raincoat_blue', pants='pants_tan', boots='boots_green', skin='skin_a', hair='hair_grey', style='raincoat', umbrella='umbrella_clear', umbrella_mat='umbrella_clear', arm_pose='hold_umbrella', hold='none', seed=7, hat='straw')
    # photographer near bench / yard
    build_person(b, 19.3, 2.0, QZ, yaw=155, height=1.74, coat='raincoat_coral' if 'raincoat_coral' in MATS else 'raincoat_red', pants='pants_blue', boots='boots_green', skin='skin_b', hair='hair_dark', style='raincoat', umbrella='umbrella_teal', umbrella_mat='umbrella_teal', arm_pose='hold_umbrella', hold='camera', seed=8, hat='bucket')
    # ---- on the pier ----
    # fisherman in yellow slicker with hood, carrying bucket
    build_person(b, 3.1, -18.0, PIER_Z, yaw=165, height=1.78, coat='raincoat_yellow', pants='pants_dark', boots='boots_yellow', skin='skin_b', hair='hair_dark', style='raincoat', umbrella=None, arm_pose='carry', hold='bucket', seed=9, hat=None)
    # woman with orange umbrella walking on pier
    build_person(b, -2.2, -7.2, PIER_Z, yaw=10, height=1.66, coat='raincoat_blue', pants='pants_tan', boots='boots_green', skin='skin_a', hair='hair_dark', style='walk', umbrella='umbrella_orange', umbrella_mat='umbrella_orange', arm_pose='hold_umbrella', hold='none', seed=10)
    # boy with teal umbrella & rope on T-head
    build_person(b, -3.2, -18.1, PIER_Z, yaw=-25, height=1.32, coat='raincoat_red', pants='pants_blue', boots='boots_yellow', skin='skin_a', hair='hair_dark', style='raincoat', umbrella='umbrella_teal', umbrella_mat='umbrella_teal', arm_pose='hold_umbrella', hold='rope', child=True, seed=11)
    b.finalize(coll, bevel=0.0)
    log("people built")

# ------------------------------------------------------------------
#  seagulls + cat
# ------------------------------------------------------------------
def build_gull_perched(b, x, y, z, yaw=0.0, sc=1.0, seed=0):
    Mx = Matrix.Translation((x, y, z)) @ Matrix.Rotation(radians(yaw), 4, 'Z')
    def P(lx, ly, lz): return tuple(Mx @ Vector((lx * sc, ly * sc, lz * sc)))
    # body (local +X forward, -Y facing? define forward -Y)
    b.ellipsoid(P(0, 0, 0.27), (0.13 * sc, 0.25 * sc, 0.14 * sc), M('gull_white'), segs=10, rings=6, rot_z=yaw)
    # chest
    b.ellipsoid(P(0, -0.14, 0.31), (0.125 * sc, 0.16 * sc, 0.15 * sc), M('gull_white'), segs=10, rings=6)
    # head
    b.ellipsoid(P(0, -0.24, 0.48), (0.10 * sc, 0.105 * sc, 0.10 * sc), M('gull_white'), segs=10, rings=6)
    # beak
    batch_bone(b, P(0, -0.33, 0.47), P(0, -0.45, 0.455), 0.035 * sc, M('beak_orange'), segs=6, rings=3)
    # eyes
    for sx in (-1, 1):
        b.ellipsoid(P(sx * 0.065, -0.31, 0.51), (0.018 * sc, 0.018 * sc, 0.018 * sc), M('black'), segs=6, rings=4)
    # folded wings (grey) along sides
    for sx in (-1, 1):
        batch_bone(b, P(sx * 0.10, -0.05, 0.34), P(sx * 0.135, 0.28, 0.24), 0.085 * sc, M('gull_grey'), segs=8, rings=5)
        batch_bone(b, P(sx * 0.12, 0.24, 0.25), P(sx * 0.085, 0.42, 0.18), 0.05 * sc, M('gull_wingtip'), segs=6, rings=4)
    # tail
    batch_bone(b, P(0, 0.2, 0.23), P(0, 0.43, 0.17), 0.075 * sc, M('gull_white'), segs=7, rings=4)
    # legs
    for sx in (-1, 1):
        batch_bone(b, P(sx * 0.055, 0.03, 0.16), P(sx * 0.055, 0.0, 0.02), 0.022 * sc, M('beak_orange'), segs=5, rings=3)
        b.ellipsoid(P(sx * 0.055, -0.03, 0.012), (0.045 * sc, 0.07 * sc, 0.014 * sc), M('beak_orange'), segs=6, rings=4)

def build_gull_flying(b, cx, cy, cz, yaw_deg=0.0, sc=1.0, phase=0.0, bank=0.0, seed=0):
    """Gull in flight, wings spread in a shallow V; local +X = flight direction."""
    Rz = Matrix.Rotation(radians(yaw_deg), 4, 'Z')
    Rr = Matrix.Rotation(radians(bank), 4, 'X')
    Mx = Matrix.Translation((cx, cy, cz)) @ Rz @ Rr
    def P(lx, ly, lz): return tuple(Mx @ Vector((lx * sc, ly * sc, lz * sc)))
    # body
    b.ellipsoid(P(0, 0, 0), (0.34 * sc, 0.11 * sc, 0.10 * sc), M('gull_white'), segs=10, rings=6, rot_z=yaw_deg)
    # head & beak (forward +X)
    b.ellipsoid(P(0.36, 0, 0.05), (0.10 * sc, 0.085 * sc, 0.085 * sc), M('gull_white'), segs=9, rings=6)
    batch_bone(b, P(0.44, 0, 0.045), P(0.58, 0, 0.02), 0.03 * sc, M('beak_orange'), segs=6, rings=3)
    for sy in (-1, 1):
        b.ellipsoid(P(0.40, sy * 0.065, 0.085), (0.016 * sc, 0.016 * sc, 0.016 * sc), M('black'), segs=5, rings=3)
    # tail
    b.ellipsoid(P(-0.36, 0, 0.00), (0.17 * sc, 0.10 * sc, 0.03 * sc), M('gull_white'), segs=8, rings=4)
    # wings (two segments each side, shallow V with a bend)
    lift = 0.28 + 0.10 * sin(phase)
    for sy in (-1, 1):
        p_root_f = P(0.10, sy * 0.07, 0.03)
        p_root_b = P(-0.12, sy * 0.07, 0.03)
        p_elb_f = P(0.08, sy * 0.55, lift * 0.62)
        p_elb_b = P(-0.14, sy * 0.56, lift * 0.62)
        p_tip = P(-0.16, sy * 1.05, lift + 0.08)
        p_tip_f = P(-0.05, sy * 0.98, lift + 0.07)
        # inner wing quad (grey) + outer wing (grey with black tip)
        b.add([p_root_f, p_elb_f, p_elb_b, p_root_b], [(0, 1, 2, 3)], M('gull_grey'), smooth=True)
        b.add([p_elb_f, p_tip_f, p_tip, p_elb_b], [(0, 1, 2, 3)], M('gull_grey'), smooth=True)
        # black tip accent
        p_mid_f = P(0.015, sy * 0.80, lift * 0.9 + 0.02)
        p_mid_b = P(-0.15, sy * 0.82, lift * 0.9 + 0.02)
        b.add([p_mid_f, p_tip_f, p_tip, p_mid_b], [(0, 1, 2, 3)], M('gull_wingtip'), smooth=True)

def build_gulls():
    # ---- perched gulls ----
    coll = get_coll("11_Seagulls_Static")
    b = MeshBatch("Gulls_Perched")
    spots = [
        # x, y, z, yaw, scale, seed
        (5.3, -5.2, PIER_Z + 1.07, 150, 1.0, 1),     # pier railing
        (-6.55, PIER_END + 0.32, PIER_Z + 1.04, 20, 0.95, 2),  # T-head railing
        (6.6, -18.9, PIER_Z + 0.36, -40, 1.0, 3),   # on crate on T-head
        (-34.0, 0.76, QZ + 0.92, 200, 1.1, 4),      # quay bollard
        (-25.2, 13.4, 2.35, 10, 0.95, 5),           # harbor office roof? actually on office
        (31.0, 6.0, 9.62, 175, 1.15, 6),            # harbor office roof ridge
        (41.2, 11.5, QZ + 0.42, 100, 0.95, 7),      # yard crates near right
        (-36.8, -38.9, 16.84, 170, 1.05, 8),        # lighthouse gallery rail
        (11.8, 9.2, 8.9, 190, 1.0, 9),              # market roof ridge
        (12.6, 13.55, QZ + 2.74, 15, 0.9, 10),      # net rack top bar
    ]
    # fix harbor office spot height: roof ridge approx z = QZ + 4.3 + 2.9 = 9.2; perched on roof
    for x, y, z, yaw, sc, sd in spots:
        if sd == 6:
            z = 9.45
        build_gull_perched(b, x, y, z, yaw=yaw, sc=sc, seed=sd)
    b.finalize(coll, bevel=0.0)
    # ---- flying flock A (close to center) ----
    for cname, gulls in [
        ("27_Gulls_FlyA", [(2.0, -10.0, 15.8, -32, 1.25, 0.0, -14), (7.8, -12.8, 17.4, -24, 1.0, 1.4, 8), (-3.2, -12.2, 17.0, -38, 1.1, 2.7, 5), (5.0, -7.0, 19.0, -28, 0.9, 4.0, -4), (12.5, -8.5, 16.2, -20, 0.85, 5.2, 12)]),
        ("28_Gulls_FlyB", [(23.0, -21.0, 19.5, 152, 1.3, 0.5, 12), (28.2, -18.5, 21.8, 160, 1.05, 2.0, -8), (19.0, -24.5, 22.6, 145, 1.0, 3.3, 5), (25.0, -15.4, 24.2, 155, 0.8, 4.6, 14)]),
    ]:
        c = get_coll(cname)
        gb = MeshBatch("Gulls_" + cname[3:])
        for i, (gx, gy, gz, yaw, sc, ph, bank) in enumerate(gulls):
            build_gull_flying(gb, gx, gy, gz, yaw_deg=yaw, sc=sc, phase=ph, bank=bank, seed=i)
        gb.finalize(c, bevel=0.0)
    log("gulls built")

def build_cat():
    coll = get_coll("12_Quay_Props")
    b = MeshBatch("Harbor_Cat")
    # cat sitting on a crate in the yard near the fish market end
    cx, cy, cz = 1.45, 2.15, QZ + 0.36
    b.ellipsoid((cx, cy, cz + 0.19), (0.17, 0.22, 0.19), M('awning_orange'), segs=12, rings=7)
    b.ellipsoid((cx, cy - 0.10, cz + 0.24), (0.15, 0.16, 0.17), M('cabin_cream'), segs=10, rings=6)
    # head
    b.ellipsoid((cx, cy - 0.18, cz + 0.42), (0.15, 0.145, 0.14), M('awning_orange'), segs=12, rings=7)
    b.ellipsoid((cx, cy - 0.27, cz + 0.38), (0.09, 0.07, 0.07), M('cabin_cream'), segs=8, rings=5)
    # ears
    for sx in (-1, 1):
        batch_cone(b, (cx + sx * 0.085, cy - 0.185, cz + 0.58), 0.062, 0.15, M('awning_orange'), segs=4, r_top=0.008)
        b.ellipsoid((cx + sx * 0.045, cy - 0.285, cz + 0.45), (0.022, 0.018, 0.03), M('leaf_green'), segs=6, rings=4)
    # nose
    b.ellipsoid((cx, cy - 0.33, cz + 0.40), (0.022, 0.02, 0.018), M('awning_red'), segs=6, rings=4)
    # front paws
    for sx in (-1, 1):
        batch_bone(b, (cx + sx * 0.09, cy - 0.14, cz + 0.05), (cx + sx * 0.09, cy - 0.26, cz + 0.035), 0.045, M('awning_orange'), segs=7, rings=4)
    # tail curling around
    k.add_tube("Harbor_Cat_Tail", [(cx + 0.10, cy + 0.16, cz + 0.05), (cx + 0.26, cy + 0.14, cz + 0.06), (cx + 0.32, cy - 0.02, cz + 0.06), (cx + 0.22, cy - 0.14, cz + 0.08)], 0.045, M('awning_orange'), coll, segs=7)
    b.finalize(coll, bevel=0.0)

def build_props_people_module():
    build_lamps()
    build_anchor()
    build_signpost()
    build_benches()
    build_yard_decor()
    build_people()
    build_gulls()
    build_cat()
    log("props + people + gulls done")

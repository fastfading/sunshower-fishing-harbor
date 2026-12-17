# -*- coding: utf-8 -*-
"""Sea, terrain, stone quay, wooden pier, breakwaters, puddles."""
import bpy, bmesh, math, random
from math import sin, cos, pi, radians, exp, sqrt
from mathutils import Vector, Matrix
from sh_helpers import *

PIER_END = -19.4
PIER_THEAD = -17.0

def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)

def terrain_h(x, y):
    if y <= 15.0:
        return QZ
    t = smoothstep(15.0, 55.0, y)
    h = 12.6 * t
    h += 2.1 * exp(-(((x - 13.0) / 28.0) ** 2 + ((y - 50.0) / 16.0) ** 2))
    h += 1.5 * exp(-(((x + 26.0) / 24.0) ** 2 + ((y - 42.0) / 13.0) ** 2))
    h += 0.9 * exp(-(((x - 47.0) / 18.0) ** 2 + ((y - 36.0) / 14.0) ** 2))
    s = t * (1 - t) * 4.0
    h += s * (0.45 * sin(x * 0.24 + 0.4) * cos(y * 0.23) + 0.3 * sin(x * 0.5 + y * 0.37))
    return QZ + max(0.0, h)

# ------------------------------------------------------------------
def build_sea():
    coll = get_coll("30_Sea")
    plane_xy("Sea", -190, 190, -190, 16.0, SEA_Z, M('sea'), coll, subdiv=0)
    log("sea plane")

# ------------------------------------------------------------------
def build_terrain():
    coll = get_coll("01_Terrain")
    x0, x1, y0, y1 = -95.0, 95.0, 14.4, 102.0
    nx, ny = 76, 46
    bm = bmesh.new()
    grid = []
    for j in range(ny + 1):
        y = y0 + (y1 - y0) * j / ny
        row = []
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx
            row.append(bm.verts.new((x, y, terrain_h(x, y))))
        grid.append(row)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    k.finalize("Hill_Terrain", bm, M('grass'), coll, smooth=True)
    # low shore terrace strip behind quay to blend seam
    box("Shore_Backing", 190, 2.0, 0.6, (0, 15.0, QZ - 0.31), M('grass'), coll)
    # a few mossy boulders at the edges of town
    b = MeshBatch("Hill_Boulders")
    rnd = random.Random(12)
    for i in range(22):
        x = rnd.uniform(-80, 80); y = rnd.uniform(20, 75)
        h = terrain_h(x, y); s = rnd.uniform(0.8, 2.1)
        batch_rock(b, (x, y, h + s * 0.25), (s, s * 0.8, s * 0.65), M(rnd.choice(['rock_a', 'rock_b', 'rock_c'])), seed=rnd.randint(0, 9999), rot_z=rnd.uniform(0, 180))
    b.finalize(coll)
    log("terrain built")

# ------------------------------------------------------------------
def build_quay():
    coll = get_coll("01_Terrain")
    # main stone top
    plane_xy("Quay_Paving", QX0, QX1, QY, 15.0, QZ, M('quay'), coll)
    # solid body / retaining wall
    box("Quay_Body", QX1 - QX0 - 0.1, 15.0, 2.6, ((QX0 + QX1) / 2, 7.5, QZ - 1.32), M('quay_wall'), coll)
    # dark algae skirting at waterline
    box("Quay_AlgaeBand", QX1 - QX0, 0.12, 0.62, ((QX0 + QX1) / 2, -0.05, 0.23), M('moss'), coll)
    # ---- coping stones along edge ----
    b = MeshBatch("Quay_Coping")
    rnd = random.Random(3)
    x = QX0
    while x < QX1:
        w = min(rnd.uniform(1.25, 1.75), QX1 - x)
        # leave gap where pier ramp meets quay
        if not (-2.5 < x + w / 2 < 2.5):
            b.box((x + w / 2, 0.12, QZ + 0.075), (w - 0.035, 0.52, 0.20), M('stone_light'), rot_z=rnd.uniform(-0.4, 0.4))
        x += w
    # coping bands at both ends (sides)
    b.box((QX0 - 0.05, 7.4, QZ + 0.06), (0.5, 15.0, 0.18), M('stone_light'))
    b.box((QX1 + 0.05, 7.4, QZ + 0.06), (0.5, 15.0, 0.18), M('stone_light'))
    b.finalize(coll, bevel=0.025, bsegs=1)
    # ---- pilasters + drainage stains on the wall face ----
    b2 = MeshBatch("Quay_Pilasters")
    for x in range(-43, 44, 8):
        if -6 < x < 6:
            continue
        b2.box((x, -0.12, QZ - 1.02), (0.75, 0.34, 2.0), M('stone_dark'))
        b2.box((x, -0.17, QZ - 0.03), (0.95, 0.42, 0.22), M('stone_light'))
    b2.box((0, -0.10, QZ - 1.42), (QX1 - QX0, 0.20, 0.22), M('stone_dark'))
    b2.finalize(coll, bevel=0.03, bsegs=1)
    # ---- bollards along the quay edge ----
    boll = MeshBatch("Quay_Bollards")
    for x in (-40.5, -34.0, -27.0, -20.5, -13.5, -8.2, 8.3, 15.0, 22.0, 29.5, 36.0, 41.2):
        z = QZ + 0.16
        boll.cylinder((x, 0.76, z + 0.07), 0.30, 0.14, M('iron'), segs=14)
        boll.cylinder((x, 0.76, z + 0.36), 0.17, 0.46, M('iron'), segs=14, r_top=0.15)
        boll.ellipsoid((x, 0.76, z + 0.64), (0.27, 0.27, 0.16), M('iron'), segs=12, rings=6)
        boll.cylinder((x, 0.76, z + 0.76), 0.10, 0.08, M('iron'), segs=10)
        # rope loops on some bollards
        if x in (-20.5, 8.3, 22.0, 36.0):
            batch_torus(boll, (x, 0.76, z + 0.23), 0.23, 0.06, M('rope'), seg_major=10, seg_minor=5)
            batch_torus(boll, (x, 0.76, z + 0.33), 0.21, 0.055, M('rope'), seg_major=10, seg_minor=5)
    boll.finalize(coll, bevel=0.02, bsegs=1)
    # ---- stone stairs to the water on the west side ----
    for i in range(4):
        box("QuayStep_%d" % i, 4.2, 0.55, 0.22, (-13.0, -0.32 - i * 0.5, QZ - 0.24 - i * 0.48), M('stone_light'), coll, bevel=0.03)
    # small side walls of the steps
    for sx in (-15.15, -10.85):
        box("QuayStepWall_%.1f" % sx, 0.28, 2.35, 1.62, (sx, -0.75, 0.94), M('stone_dark'), coll, bevel=0.03)
    # drain grates
    gr = MeshBatch("Quay_Grates")
    for gx, gy in [(-30, 1.2), (-16.5, 1.2), (10.5, 1.2), (27, 1.2), (39.5, 1.2)]:
        gr.box((gx, gy, QZ + 0.012), (0.62, 0.36, 0.025), M('iron_dark'))
        for q in range(5):
            gr.box((gx - 0.22 + q * 0.11, gy, QZ + 0.028), (0.035, 0.32, 0.02), M('steel_dull'))
    gr.finalize(coll)
    # ---- puddles ----
    build_puddles()
    log("quay + wall + bollards + puddles")

def build_puddles():
    coll = get_coll("01_Terrain")
    pb = MeshBatch("Quay_Puddles")
    rnd = random.Random(44)
    spots = [(-33, 4.3, 1.8, 0.85), (-24.5, 2.8, 1.2, 0.55), (-16.5, 5.6, 1.5, 0.72), (-8.0, 2.6, 0.95, 0.45),
             (3.4, 2.7, 1.3, 0.62), (9.0, 2.1, 0.9, 0.42), (15.0, 5.9, 1.7, 0.8), (23.0, 2.9, 1.2, 0.52),
             (31.0, 6.2, 1.8, 0.88), (37.5, 2.5, 1.0, 0.5), (-38.5, 9.0, 1.3, 0.62), (-18.0, 10.2, 1.35, 0.6),
             (10.5, 12.0, 1.5, 0.68), (26.0, 11.3, 1.15, 0.52), (-41.5, 2.2, 0.85, 0.42), (19.0, 8.4, 0.8, 0.4),
             (34.0, 12.5, 1.25, 0.5), (-5.5, 6.8, 0.8, 0.42)]
    for sx, sy, rx, ry in spots:
        batch_disc(pb, (sx, sy, QZ + 0.012), rx, ry, M('puddle'), segs=18, rot_z=rnd.uniform(0, 180), z_jitter=0.0, seed=rnd.randint(0, 9999))
    # little satellites
    for sx, sy, rx, ry in [(1.1, 2.2, 0.42, 0.23), (-10.3, 3.4, 0.5, 0.26), (18.2, 3.4, 0.45, 0.22), (35.2, 7.8, 0.5, 0.26), (-27.0, 5.5, 0.55, 0.25)]:
        batch_disc(pb, (sx, sy, QZ + 0.013), rx, ry, M('puddle'), segs=14, rot_z=rnd.uniform(0, 180), seed=rnd.randint(0, 9999))
    pb.finalize(coll)

# ------------------------------------------------------------------
def build_pier():
    coll = get_coll("03_Pier")
    rnd = random.Random(8)
    # ---- planks (stem + T-head) ----
    b = MeshBatch("Pier_Planks")
    y = PIER_THEAD
    while y > PIER_END + 0.15:
        hw = 6.7 if y > PIER_THEAD else 5.4
        # divide wide T-head planks into segments for a built look
        if hw > 6.0:
            xs = [(-6.7, -2.25), (-2.22, 2.22), (2.25, 6.7)]
        else:
            xs = [(-5.4, -1.8), (-1.77, 1.8), (1.83, 5.4)]
        for x0, x1 in xs:
            b.box(((x0 + x1) / 2, y - 0.16, PIER_Z - 0.055 + rnd.uniform(-0.008, 0.008)), (x1 - x0, 0.305, 0.11), M('wood_pier'), rot_z=rnd.uniform(-0.25, 0.25))
        y -= 0.345
    b.finalize(coll, bevel=0.012, bsegs=1)
    # ---- ramp from quay to pier ----
    rb = MeshBatch("Pier_Ramp")
    # ramp from y=0.55 (z=QZ) to y=-0.25 (z=PIER_Z), width 4.6
    y0, y1 = 0.62, -0.26
    z0, z1 = QZ, PIER_Z
    for i in range(9):
        t0, t1 = i / 9.0, (i + 1) / 9.0
        yy = y0 + (y1 - y0) * (t0 + t1) / 2
        zz = z0 + (z1 - z0) * (t0 + t1) / 2
        ang = math.degrees(math.atan2(z1 - z0, y1 - y0))
        rb.box((0, yy, zz - 0.055), (4.6, 0.24, 0.11), M('wood_pier'), rot_z=0.0)
    # side trims of ramp
    rb.box((-2.34, (y0 + y1) / 2, (z0 + z1) / 2 - 0.10), (0.16, 1.25, 0.22), M('wood_dock_dark'))
    rb.box((2.34, (y0 + y1) / 2, (z0 + z1) / 2 - 0.10), (0.16, 1.25, 0.22), M('wood_dock_dark'))
    rb.finalize(coll, bevel=0.015, bsegs=1)
    # actually slant individual ramp planks slightly: overlay thin slanted plate
    ramp_ang = math.atan2(z0 - z1, y0 - y1)
    box("Pier_RampSurface", 4.45, 1.02, 0.07, (0, (y0 + y1) / 2, (z0 + z1) / 2 + 0.015), M('wood_pier'), coll, rot=(ramp_ang, 0, 0), bevel=0.015)
    # ---- stringers under deck ----
    sb = MeshBatch("Pier_Stringers")
    for sx in (-4.9, -2.4, 0.0, 2.4, 4.9):
        sb.box((sx, (PIER_THEAD + PIER_END) / 2, PIER_Z - 0.22), (0.26, abs(PIER_END - PIER_THEAD) + 0.2, 0.32), M('wood_dock_dark'))
    for sx in (-6.2, -3.2, 0.0, 3.2, 6.2):
        sb.box((sx, PIER_THEAD - 1.1, PIER_Z - 0.22), (0.26, 2.2, 0.32), M('wood_dock_dark'))
    sb.finalize(coll)
    # ---- piles ----
    pb = MeshBatch("Pier_Piles")
    def add_pile(x, y, top=PIER_Z - 0.12, r=0.24, mat=None):
        h = top + 0.7
        cz = top - h / 2
        pb.cylinder((x, y, cz), r, h, mat or M('wood_dock_dark'), segs=12, smooth=True)
    ys = [-0.7, -3.4, -6.2, -9.0, -11.8, -14.4, -16.8]
    for yy in ys:
        for sx in (-5.15, 5.15):
            add_pile(sx, yy, PIER_Z + 0.28, 0.25)
            batch_torus(pb, (sx, yy, 1.25), 0.27, 0.05, M('rope_dark'), seg_major=10, seg_minor=5)
            batch_torus(pb, (sx, yy, PIER_Z + 0.06), 0.28, 0.06, M('rope'), seg_major=10, seg_minor=5)
        add_pile(-2.3, yy, PIER_Z - 0.14, 0.20)
        add_pile(0.0, yy, PIER_Z - 0.14, 0.20)
        add_pile(2.3, yy, PIER_Z - 0.14, 0.20)
    # T-head extra piles
    for yy in (PIER_THEAD - 0.15, PIER_THEAD - 1.1, PIER_END + 0.25):
        for sx in (-6.45, -3.2, 3.2, 6.45):
            add_pile(sx, yy, PIER_Z + (0.3 if abs(sx) > 6 else -0.12), 0.25 if abs(sx) > 6 else 0.2)
    pb.finalize(coll, bevel=0.015, bsegs=1)
    # ---- railings (mixed sides with openings) ----
    rail = MeshBatch("Pier_Railings")
    def rail_run(x, y0, y1, post_every=2.2):
        # posts
        n = max(1, int(round(abs(y1 - y0) / post_every)))
        ys_ = [y0 + (y1 - y0) * i / n for i in range(n + 1)]
        for yy in ys_:
            rail.box((x, yy, PIER_Z + 0.52), (0.12, 0.12, 1.04), M('wood_dock_dark'))
        mid = (y0 + y1) / 2
        rail.box((x, mid, PIER_Z + 0.97), (0.13, abs(y1 - y0), 0.10), M('wood_teal'))
        rail.box((x, mid, PIER_Z + 0.58), (0.08, abs(y1 - y0), 0.08), M('wood_teal'))
    # west side continuous; east side gap for trawler boarding at y -6.8..-12.8
    rail_run(-5.3, -1.0, PIER_END + 0.35)
    rail_run(5.3, -1.0, -6.7)
    rail_run(5.3, -13.0, PIER_END + 0.35)
    # T-head end rail
    n = 6
    for i in range(n + 1):
        xx = -6.55 + 13.1 * i / n
        rail.box((xx, PIER_END + 0.32, PIER_Z + 0.52), (0.12, 0.12, 1.04), M('wood_dock_dark'))
    rail.box((0, PIER_END + 0.32, PIER_Z + 0.97), (13.2, 0.13, 0.10), M('wood_teal'))
    rail.box((0, PIER_END + 0.32, PIER_Z + 0.58), (13.2, 0.08, 0.08), M('wood_teal'))
    # T-head sides
    for sx in (-6.63, 6.63):
        rail.box((sx, (PIER_THEAD + PIER_END) / 2, PIER_Z + 0.97), (0.13, 2.55, 0.10), M('wood_teal'))
        rail.box((sx, (PIER_THEAD + PIER_END) / 2, PIER_Z + 0.58), (0.08, 2.55, 0.08), M('wood_teal'))
        for yy in (PIER_THEAD - 0.2, PIER_END + 1.15):
            rail.box((sx, yy, PIER_Z + 0.52), (0.12, 0.12, 1.04), M('wood_dock_dark'))
    rail.finalize(coll, bevel=0.015, bsegs=1)
    # ---- ladder on T-head west side ----
    lad = MeshBatch("Pier_Ladder")
    lx = -6.75
    for sx in (lx, lx - 0.5):
        lad.box((sx, PIER_THEAD - 0.6, 0.9), (0.07, 0.07, 3.4), M('steel_dull'))
    for i in range(9):
        lad.box((lx - 0.25, PIER_THEAD - 0.6, -0.5 + i * 0.36), (0.52, 0.055, 0.055), M('steel_dull'))
    lad.finalize(coll)
    # ---- puddles on deck ----
    pb2 = MeshBatch("Pier_Puddles")
    for cx, cy, rx, ry in [(1.6, -7.4, 0.95, 0.38), (-2.6, -13.2, 0.75, 0.34), (2.4, -18.1, 0.85, 0.4), (-1.2, -2.8, 0.6, 0.28)]:
        batch_disc(pb2, (cx, cy, PIER_Z + 0.009), rx, ry, M('puddle'), segs=14, rot_z=rnd.uniform(0, 180), seed=rnd.randint(0, 9999))
    pb2.finalize(coll)
    log("pier built")

# ------------------------------------------------------------------
def _catmull(points, n_per=10):
    pts = [Vector(p) for p in points]
    P = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for j in range(n_per):
            t = j / n_per; t2 = t * t; t3 = t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(pts[-1])
    return out

def build_breakwaters():
    coll = get_coll("02_Breakwaters")
    rnd = random.Random(2026)
    arms = [
        ("West", [(-45.7, 1.0, 2.55), (-46.6, -6.0, 2.55), (-46.6, -14.5, 2.55), (-45.2, -22.0, 2.6), (-42.3, -28.6, 2.65), (-38.9, -33.4, 2.7), (-37.6, -35.1, 2.72)]),
        ("East", [(44.9, 1.0, 2.55), (45.7, -6.5, 2.55), (44.8, -14.2, 2.55), (42.2, -20.6, 2.6), (38.6, -25.6, 2.65), (36.3, -28.8, 2.68)]),
    ]
    for arm_name, pts in arms:
        dense = _catmull(pts, 8)
        # ---- concrete walkway segments ----
        wb = MeshBatch("Breakwater_%s_Walkway" % arm_name)
        core = MeshBatch("Breakwater_%s_Core" % arm_name)
        for a, b in zip(dense[:-1], dense[1:]):
            d = b - a
            L = sqrt(d.x * d.x + d.y * d.y)
            if L < 1e-4:
                continue
            ang = math.degrees(math.atan2(d.y, d.x))
            mid = (a + b) / 2
            # solid masonry core descending into the sea
            core.box((mid.x, mid.y, mid.z - 1.58), (L + 0.25, 2.88, 3.15), M('stone_dark'), rot_z=ang)
            # pale concrete coping on top
            wb.box((mid.x, mid.y, mid.z - 0.13), (L + 0.24, 3.14, 0.28), M('stone_light'), rot_z=ang)
        wb.finalize(coll, bevel=0.035, bsegs=1)
        core.finalize(coll, bevel=0.0)
        # ---- rocks along both flanks (kept low so the walkway stays visible) ----
        rb = MeshBatch("Breakwater_%s_Rocks" % arm_name)
        total = 0.0
        seglen = []
        for a, b in zip(dense[:-1], dense[1:]):
            L = (b - a).length; seglen.append(L); total += L
        def point_at(dist):
            acc = 0.0
            for si, L in enumerate(seglen):
                if dist <= acc + L:
                    t = (dist - acc) / L
                    a, b = dense[si], dense[si + 1]
                    p = a.lerp(b, t)
                    tang = (b - a); tang.z = 0
                    if tang.length < 1e-5: return None, None
                    tang.normalize()
                    return p, tang
                acc += L
            return None, None
        n_rocks = 230 if arm_name == "West" else 190
        for i in range(n_rocks):
            dist = rnd.uniform(0.0, total)
            p, tang = point_at(dist)
            if p is None: continue
            nrm = Vector((-tang.y, tang.x, 0))
            side = rnd.choice([-1, 1])
            off = side * (1.82 + 2.45 * (rnd.random() ** 0.85))
            s_ = rnd.uniform(0.36, 0.78) * (1.0 + 0.14 * abs(off))
            zc = 0.18 + (1.92 - 0.34 * abs(off)) + rnd.uniform(-0.18, 0.18)
            zc = min(zc, 2.30 - s_ * 0.85)
            c = p + nrm * off + tang * rnd.uniform(-0.45, 0.45)
            mat = M(rnd.choice(['rock_a', 'rock_b', 'rock_c', 'rock_a', 'rock_b', 'rock_dark']))
            batch_rock(rb, (c.x, c.y, zc), (s_, s_ * rnd.uniform(0.75, 1.05), s_ * rnd.uniform(0.6, 0.85)), mat, seed=rnd.randint(0, 99999), rot_z=rnd.uniform(0, 180))
        # toe rocks at the waterline
        for i in range(34):
            p, tang = point_at(rnd.random() * total)
            if p is None: continue
            nrm = Vector((-tang.y, tang.x, 0)); side = rnd.choice([-1, 1]); off = side * rnd.uniform(3.9, 5.1)
            s_ = rnd.uniform(0.62, 1.12)
            c = p + nrm * off
            batch_rock(rb, (c.x, c.y, rnd.uniform(-0.05, 0.42)), (s_, s_ * rnd.uniform(0.8, 1.1), s_ * 0.72), M(rnd.choice(['rock_b', 'rock_a', 'rock_c', 'rock_dark'])), seed=rnd.randint(0, 99999), rot_z=rnd.uniform(0, 180))
        rb.finalize(coll)
        # ---- parapet blocks on the seaward edge + small mooring posts ----
        par = MeshBatch("Breakwater_%s_Parapet" % arm_name)
        for a, b in zip(dense[:-1], dense[1:]):
            d = b - a; L = sqrt(d.x * d.x + d.y * d.y); ang = math.degrees(math.atan2(d.y, d.x))
            tang = Vector((d.x, d.y, 0)).normalized(); nrm = Vector((-tang.y, tang.x, 0))
            # outer side is the side away from harbor center (x toward 0)
            mid = (a + b) / 2
            side = 1 if mid.x * nrm.x > 0 else -1  # choose side pointing away from x=0 if arm mostly vertical
            # simpler: westward arm outer = -X, eastward arm outer = +X
            outer = -1 if arm_name == "West" else 1
            off = nrm * (1.48 * (1 if nrm.x * outer > 0 else -1))
            # use x offset for mostly vertical arm
            cx = mid.x + outer * 1.42
            par.box((cx, mid.y, mid.z + 0.27), (0.42, L + 0.2, 0.62), M('stone_light'), rot_z=ang)
        # little posts on walkway every ~4m
        for i in range(0, len(dense), 3):
            a = dense[i]; b = dense[min(i + 1, len(dense) - 1)]
            tang = (b - a); tang.z = 0
            if tang.length < 1e-3: continue
            tang.normalize(); nrm = Vector((-tang.y, tang.x, 0))
            outer = -1 if arm_name == "West" else 1
            sgn = 1 if nrm.x * outer > 0 else -1
            p = a + nrm * (1.2 * sgn)
            par.cylinder((p.x, p.y, a.z + 0.34), 0.13, 0.66, M('iron'), segs=10)
            par.ellipsoid((p.x, p.y, a.z + 0.72), (0.18, 0.18, 0.14), M('iron'), segs=10, rings=5)
        par.finalize(coll, bevel=0.03, bsegs=1)
    log("breakwaters built")

# ------------------------------------------------------------------
def build_seawalls_and_foam():
    coll = get_coll("31_SeaFoam")
    b = MeshBatch("Sea_Foam")
    rnd = random.Random(71)
    # foam along the quay wall
    for i in range(52):
        x = rnd.uniform(QX0 + 1.5, QX1 - 1.5)
        if -3.2 < x < 3.2:
            continue
        rx = rnd.uniform(0.7, 1.9); ry = rnd.uniform(0.12, 0.3)
        batch_disc(b, (x, rnd.uniform(-0.42, -0.20), SEA_Z + 0.012), rx, ry, M(rnd.choice(['foam', 'foam_soft'])), segs=10, rot_z=rnd.uniform(-8, 8), seed=rnd.randint(0, 9999))
    # foam around breakwater toes
    for arm_pts in [[(-45.7, 0.8), (-46.6, -6), (-46.6, -14.5), (-45, -22), (-42, -28.5), (-38.5, -33.5)], [(44.9, 0.8), (45.7, -6.5), (44.8, -14.2), (42.2, -20.6), (38.6, -25.6), (36.3, -28.8)]]:
        dense = _catmull([(p[0], p[1], 0.0) for p in arm_pts], 6)
        for p in dense:
            if rnd.random() < 0.75:
                side = rnd.choice([-1, 1])
                tx = dense[min(len(dense) - 1, dense.index(p) + 1)].x - p.x; ty = dense[min(len(dense) - 1, dense.index(p) + 1)].y - p.y
                l = max(1e-4, sqrt(tx * tx + ty * ty)); nx, ny = -ty / l, tx / l
                off = side * rnd.uniform(3.8, 5.2)
                batch_disc(b, (p.x + nx * off, p.y + ny * off, SEA_Z + 0.012), rnd.uniform(0.6, 1.5), rnd.uniform(0.16, 0.36), M(rnd.choice(['foam', 'foam_soft'])), segs=9, rot_z=rnd.uniform(0, 180), seed=rnd.randint(0, 9999))
    # gentle wave crests / far whitecaps
    for i in range(70):
        x = rnd.uniform(-80, 80); y = rnd.uniform(-95, -20)
        if -26 < x < 24 and y > -34:
            continue
        L = rnd.uniform(1.2, 3.6)
        b.add([(x - L, y - 0.12, 0.02), (x + L, y - 0.1, 0.02), (x + L * 0.7, y + 0.12, 0.02), (x - L * 0.8, y + 0.1, 0.02)], [(0, 1, 2, 3)], M('foam_soft'), smooth=False)
    b.finalize(coll)

def build_harbor_base():
    build_sea()
    build_terrain()
    build_quay()
    build_pier()
    build_breakwaters()
    build_seawalls_and_foam()
    log("harbor base complete")

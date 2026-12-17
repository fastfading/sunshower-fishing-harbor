# -*- coding: utf-8 -*-
"""Lighthouse on the west breakwater + green beacon on the east breakwater."""
import bpy, math, random
from math import sin, cos, pi, radians
from mathutils import Vector, Matrix
from sh_helpers import *

def build_lighthouse():
    coll = get_coll("08_Lighthouse")
    lx, ly = -37.4, -36.4
    base_z = 2.55
    # ---- solid masonry pier + octagonal concrete platform ----
    cyl("Lighthouse_Footing", 4.55, 3.1, (lx, ly, base_z - 1.35), M('stone_dark'), coll, segs=12, r_top=4.35)
    cyl("Lighthouse_Platform", 4.25, 0.9, (lx, ly, base_z), M('concrete'), coll, segs=10, r_top=4.0)
    cyl("Lighthouse_PlatformRim", 4.12, 0.16, (lx, ly, base_z + 0.5), M('stone_light'), coll, segs=10)
    z0 = base_z + 0.58
    # ---- stacked tapered tower segments (white / red bands) ----
    segs = [(z0, 3.25, 2.45, 2.22, 'tower_white'),
            (z0 + 3.25, 2.45, 2.22, 2.05, 'tower_red'),
            (z0 + 5.70, 2.75, 2.05, 1.83, 'tower_white'),
            (z0 + 8.45, 1.75, 1.83, 1.66, 'tower_red'),
            (z0 + 10.20, 2.0, 1.66, 1.53, 'tower_white')]
    for i, (zb, h, rb, rt, mat) in enumerate(segs):
        cyl("Lighthouse_Tower_%d" % i, rb, h, (lx, ly, zb + h / 2), M(mat), coll, r_top=rt, segs=36)
    top_z = z0 + 12.2   # ≈ 15.33
    # trim rings
    for zz, rr in [(z0 + 3.25, 2.235), (z0 + 5.70, 2.06), (z0 + 8.45, 1.84), (z0 + 10.20, 1.67)]:
        cyl("Lighthouse_Band_%.2f" % zz, rr + 0.045, 0.15, (lx, ly, zz), M('tower_white' if rr > 2.1 else 'steel_dull'), coll, segs=36)
    # plinth ring at base
    cyl("Lighthouse_BaseRing", 2.62, 0.5, (lx, ly, z0 + 0.22), M('stone_trim'), coll, segs=36)
    # ---- door facing SE (toward the harbor) ----
    ang = radians(-74)   # direction from tower center to door
    dx, dy = cos(ang), sin(ang)
    rz = math.degrees(ang) + 90
    # door position on tower surface at z0 + 0.95
    door_r = 2.42
    px, py = lx + dx * door_r, ly + dy * door_r
    box("Lighthouse_DoorFrame", 1.38, 0.22, 2.36, (px, py, z0 + 1.18), M('tower_red'), coll, rot=(0, 0, radians(rz)), bevel=0.04)
    box("Lighthouse_Door", 1.05, 0.14, 2.05, (px + dx * 0.10, py + dy * 0.10, z0 + 1.08), M('door_teal'), coll, rot=(0, 0, radians(rz)), bevel=0.03)
    box("Lighthouse_DoorWin", 0.52, 0.05, 0.55, (px + dx * 0.19, py + dy * 0.19, z0 + 1.62), M('window_warm'), coll, rot=(0, 0, radians(rz)))
    sphere("Lighthouse_DoorKnob", 0.055, (px + dx * 0.22 + 0.28 * (-dy), py + dy * 0.22 + 0.28 * dx, z0 + 1.0), M('brass'), coll)
    # small canopy over door
    box("Lighthouse_DoorCanopy", 1.7, 0.72, 0.11, (px + dx * 0.28, py + dy * 0.28, z0 + 2.48), M('tower_red'), coll, rot=(radians(-18), 0, radians(rz)), bevel=0.03)
    # step
    box("Lighthouse_DoorStep", 1.5, 0.62, 0.18, (px + dx * 0.34, py + dy * 0.34, z0 + 0.08), M('stone_light'), coll, rot=(0, 0, radians(rz)), bevel=0.03)
    # ---- small arched windows on the shaft ----
    wins = [(z0 + 4.4, -20, 0.46, 0.85), (z0 + 7.0, -100, 0.46, 0.9), (z0 + 7.1, 20, 0.48, 0.9), (z0 + 9.55, -60, 0.44, 0.82),
            (z0 + 9.6, 85, 0.44, 0.82), (z0 + 11.0, 160, 0.42, 0.78), (z0 + 11.0, -150, 0.42, 0.78)]
    wb = MeshBatch("Lighthouse_WindowsFrames")
    gb = MeshBatch("Lighthouse_WindowsGlass")
    for wz, deg, ww, wh in wins:
        # interpolate radius at this height
        t = max(0.0, min(1.0, (wz - z0) / 12.2))
        rr = 2.45 - (2.45 - 1.53) * t + 0.02
        a = radians(deg)
        cxp, cyp = lx + cos(a) * rr, ly + sin(a) * rr
        rzz = deg + 90
        # frame & glass boxes (thin, tangent to surface)
        add_obox_center(wb, (cxp, cyp, wz), (ww + 0.22, 0.10, wh + 0.24), M('tower_white'), rz=radians(rzz))
        add_obox_center(gb, (lx + cos(a) * (rr + 0.06), ly + sin(a) * (rr + 0.06), wz), (ww, 0.08, wh), M('window_warm' if deg in (20, -60, 160) else 'window_glass'), rz=radians(rzz))
    wb.finalize(coll, bevel=0.015, bsegs=1)
    gb.finalize(coll)
    # ---- gallery deck with corbels & railing ----
    cyl("Lighthouse_GalleryCorbelRing", 1.95, 0.42, (lx, ly, top_z + 0.05), M('stone_trim'), coll, r_top=2.55, segs=36)
    cyl("Lighthouse_GalleryDeck", 2.75, 0.28, (lx, ly, top_z + 0.36), M('iron_dark'), coll, segs=36)
    torus("Lighthouse_GalleryEdge", 2.72, 0.075, (lx, ly, top_z + 0.52), M('tower_red'), coll, seg_major=36, seg_minor=8)
    rail = MeshBatch("Lighthouse_Railing")
    for k in range(20):
        a = 2 * pi * k / 20
        rail.cylinder((lx + 2.58 * cos(a), ly + 2.58 * sin(a), top_z + 1.0), 0.045, 0.96, M('iron_dark'), segs=6)
    batch_torus(rail, (lx, ly, top_z + 1.48), 2.58, 0.055, M('iron_dark'), seg_major=28, seg_minor=6)
    batch_torus(rail, (lx, ly, top_z + 1.0), 2.58, 0.035, M('iron_dark'), seg_major=28, seg_minor=6)
    rail.finalize(coll)
    # ---- lantern room ----
    lz = top_z + 0.5
    cyl("Lighthouse_LanternBase", 1.48, 0.85, (lx, ly, lz + 0.42), M('tower_white'), coll, segs=28)
    cyl("Lighthouse_LanternBaseTrim", 1.60, 0.16, (lx, ly, lz + 0.86), M('tower_red'), coll, segs=28)
    cyl("Lighthouse_LanternGlass", 1.22, 1.55, (lx, ly, lz + 0.94 + 0.775), M('glass_clear'), coll, segs=24)
    # inner glow drum + lamp
    cyl("Lighthouse_LanternGlow", 0.62, 0.95, (lx, ly, lz + 1.72), M('lighthouse_lamp'), coll, segs=20)
    sphere("Lighthouse_LampCore", 0.46, (lx, ly, lz + 1.72), M('bulb_warm'), coll, segs=18, rings=10)
    # mullions (entasis vertical bars)
    mb = MeshBatch("Lighthouse_LanternBars")
    for k in range(10):
        a = 2 * pi * k / 10
        mb.cylinder((lx + 1.29 * cos(a), ly + 1.29 * sin(a), lz + 1.72), 0.05, 1.6, M('iron_dark'), segs=6)
    batch_torus(mb, (lx, ly, lz + 0.96), 1.27, 0.06, M('iron_dark'), seg_major=24, seg_minor=6)
    batch_torus(mb, (lx, ly, lz + 2.50), 1.27, 0.065, M('iron_dark'), seg_major=24, seg_minor=6)
    mb.finalize(coll)
    # ---- roof dome + finial + weather vane ----
    cyl("Lighthouse_RoofEave", 1.95, 0.16, (lx, ly, lz + 2.56), M('tower_red'), coll, segs=24)
    cyl("Lighthouse_Roof", 1.78, 1.35, (lx, ly, lz + 2.64 + 0.675), M('tower_red'), coll, r_top=0.14, segs=24)
    # little vent ball & finial
    sphere("Lighthouse_RoofBall", 0.24, (lx, ly, lz + 4.22), M('gold'), coll, segs=16, rings=10)
    cyl("Lighthouse_Finial", 0.05, 1.2, (lx, ly, lz + 4.85), M('iron_dark'), coll, segs=8)
    vb = MeshBatch("Lighthouse_Vane")
    vb.box((lx + 0.42, ly, lz + 5.28), (1.0, 0.045, 0.07), M('iron_dark'))
    vb.add([(lx + 0.95, ly, lz + 5.28), (lx + 0.68, ly, lz + 5.5), (lx + 0.68, ly, lz + 5.06)], [(0, 1, 2)], M('iron_dark'))
    vb.add([(lx - 0.12, ly, lz + 5.28), (lx - 0.52, ly, lz + 5.52), (lx - 0.36, ly, lz + 5.28), (lx - 0.52, ly, lz + 5.04)], [(0, 1, 2, 3)], M('iron_dark'))
    vb.finalize(coll)
    # ---- oil house / keeper's shed against the rear of the tower ----
    sx, sy = lx - 3.2, ly + 2.4
    box("Lighthouse_HutBase", 3.4, 2.8, 0.55, (sx, sy, base_z + 0.08), M('concrete'), coll, bevel=0.06)
    box("Lighthouse_HutBody", 2.9, 2.4, 2.2, (sx, sy, base_z + 0.35 + 1.22), M('tower_white'), coll, bevel=0.06)
    roof_box = box("Lighthouse_HutRoofF", 3.5, 1.75, 0.13, (sx, sy - 0.66, base_z + 2.9), M('roof_red'), coll, rot=(radians(31), 0, 0), bevel=0.04)
    box("Lighthouse_HutRoofB", 3.5, 1.75, 0.13, (sx, sy + 0.66, base_z + 2.9), M('roof_red'), coll, rot=(radians(-31), 0, 0), bevel=0.04)
    # triangular gables via prism? simple fill box
    box("Lighthouse_HutDoor", 0.86, 0.10, 1.78, (sx + 0.35, sy - 1.25, base_z + 1.4), M('door_teal'), coll, bevel=0.025)
    box("Lighthouse_HutWindow", 0.62, 0.08, 0.55, (sx - 0.72, sy - 1.25, base_z + 1.62), M('window_warm'), coll)
    box("Lighthouse_HutWindowFrame", 0.82, 0.05, 0.73, (sx - 0.72, sy - 1.23, base_z + 1.62), M('trim_white'), coll)
    # ---- small details around the platform ----
    db = MeshBatch("Lighthouse_PlatformProps")
    # flag pole + pennant
    db.cylinder((lx + 2.8, ly - 1.6, base_z + 2.2), 0.055, 4.2, M('white'), segs=8)
    # bench + life ring
    db.box((lx + 2.4, ly + 1.4, base_z + 0.95), (1.7, 0.46, 0.09), M('wood_pier'))
    db.box((lx + 2.4, ly + 1.6, base_z + 1.35), (1.7, 0.09, 0.62), M('wood_pier'))
    for dx_ in (-0.65, 0.65):
        db.box((lx + 2.4 + dx_, ly + 1.4, base_z + 0.75), (0.10, 0.42, 0.42), M('iron_dark'))
    # fire bucket / oil drums
    db.cylinder((lx - 2.8, ly - 1.1, base_z + 0.95), 0.32, 0.78, M('tower_red'), segs=14)
    db.cylinder((lx - 3.25, ly - 0.55, base_z + 0.95), 0.32, 0.78, M('teal_paint'), segs=14)
    db.finalize(coll, bevel=0.02, bsegs=1)
    # pennant flag
    fb = MeshBatch("Lighthouse_Pennant")
    fx, fy, fz = lx + 2.8, ly - 1.6, base_z + 4.15
    fb.add([(fx, fy, fz), (fx + 1.45, fy + 0.1, fz - 0.22), (fx, fy, fz - 0.52)], [(0, 1, 2)], M('flag_yellow'))
    fb.finalize(coll)
    # warm lantern lights (subtle in daytime)
    add_point("LighthouseLanternLight", (lx, ly, lz + 1.8), 120.0, (1.0, 0.82, 0.55), radius=0.5, coll="90_Lights")
    log("lighthouse built at", (lx, ly))

def add_obox_center(b, center, dims, mat, rz=0.0, rx=0.0, ry=0.0):
    add_obox(b, center, dims, mat, rx=rx, ry=ry, rz=rz)

def build_east_beacon():
    coll = get_coll("08_Lighthouse")
    bx, by, bz = 36.3, -28.85, 2.68
    # concrete footing
    cyl("EastBeacon_Footing", 1.35, 0.75, (bx, by, bz + 0.18), M('concrete'), coll, segs=12)
    # tapered green tower
    cyl("EastBeacon_Tower", 0.95, 3.8, (bx, by, bz + 0.55 + 1.9), M('beacon_green'), coll, r_top=0.62, segs=20)
    cyl("EastBeacon_WhiteBand", 0.86, 0.62, (bx, by, bz + 0.55 + 2.6), M('tower_white'), coll, r_top=0.81, segs=20)
    cyl("EastBeacon_Gallery", 1.05, 0.16, (bx, by, bz + 4.42), M('beacon_green'), coll, segs=20)
    # small railing
    rb = MeshBatch("EastBeacon_Railing")
    for k in range(10):
        a = 2 * pi * k / 10
        rb.cylinder((bx + 0.96 * cos(a), by + 0.96 * sin(a), bz + 4.86), 0.03, 0.76, M('iron_dark'), segs=5)
    batch_torus(rb, (bx, by, bz + 5.2), 0.96, 0.035, M('iron_dark'), seg_major=16, seg_minor=5)
    # ladder rungs up the seaward side
    for i in range(11):
        rb.box((bx - 0.98 + i * 0.025, by - 0.05, bz + 0.9 + i * 0.34), (0.32, 0.05, 0.04), M('steel_dull'))
    rb.finalize(coll)
    # lamp housing
    cyl("EastBeacon_LampBase", 0.52, 0.22, (bx, by, bz + 4.62), M('steel_dull'), coll, segs=16)
    cyl("EastBeacon_LampGlass", 0.42, 0.58, (bx, by, bz + 4.98), M('lighthouse_lamp'), coll, segs=16)
    cyl("EastBeacon_Cap", 0.58, 0.24, (bx, by, bz + 5.36), M('beacon_green'), coll, r_top=0.18, segs=16)
    cyl("EastBeacon_Spike", 0.035, 0.8, (bx, by, bz + 5.85), M('iron_dark'), coll, segs=6)
    # solar panel
    box("EastBeacon_SolarPanel", 1.35, 0.88, 0.07, (bx + 0.15, by, bz + 2.6), M('navy'), coll, rot=(radians(35), 0, radians(15)), bevel=0.02)
    box("EastBeacon_SolarFrame", 1.43, 0.96, 0.045, (bx + 0.15, by, bz + 2.56), M('steel'), coll, rot=(radians(35), 0, radians(15)))
    box("EastBeacon_SolarMast", 0.08, 0.08, 1.6, (bx + 0.15, by, bz + 1.35), M('steel_dull'), coll)
    log("east beacon built")

def build_lighthouse_module():
    build_lighthouse()
    build_east_beacon()

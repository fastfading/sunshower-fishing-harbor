# -*- coding: utf-8 -*-
"""Harbor fish market: open timber hall, striped awnings, fish stalls, crates, signage."""
import bpy, math, random
from math import sin, cos, pi, radians
from mathutils import Vector
from sh_helpers import *

MX0, MX1 = -26.6, 0.8
MY0, MY1 = 4.15, 12.5
MZ = QZ
POST_YS = (4.42, 12.25)
POST_XS = [-25.8, -21.6, -17.4, -13.2, -9.0, -4.8, -0.6]

def add_text(name, text, size, loc, mat, coll, font=None, width=None, rot=(90, 0, 0), extrude=0.02, spacing=1.0):
    return text_obj(name, text, size, loc, rot, mat, coll, font=font or FONT_HEITI, extrude=extrude, width=width, spacing=spacing)

def fish_center(x, y, z):
    return (x, y, z)

def batch_fish(b, x, y, z, L, yaw, mat, seed=0, zscale=1.0):
    rnd = random.Random(seed)
    w = L * rnd.uniform(0.15, 0.19); h = L * rnd.uniform(0.085, 0.11) * zscale
    b.ellipsoid((x, y, z), (L * 0.5, w, h), mat, segs=8, rings=5, rot_z=yaw)
    # tail
    ca, sa = cos(radians(yaw)), sin(radians(yaw))
    tx = x - ca * L * 0.47; ty = y - sa * L * 0.47
    b.ellipsoid((tx, ty, z + h * 0.1), (L * 0.18, w * 0.95, h * 0.65), mat, segs=6, rings=4, rot_z=yaw)
    # eye dots skipped at this scale

def batch_crab(b, x, y, z, s, mat, seed=0):
    rnd = random.Random(seed)
    b.ellipsoid((x, y, z), (s * 0.55, s * 0.42, s * 0.20), mat, segs=8, rings=5, rot_z=rnd.uniform(-20, 20))
    for side in (-1, 1):
        for k in (-0.28, -0.08, 0.12, 0.3):
            b.ellipsoid((x + side * s * 0.62, y + k * s, z - s * 0.03), (s * 0.36, s * 0.09, s * 0.055), mat, segs=6, rings=4, rot_z=side * 35 + k * 60)
        # claws
        b.ellipsoid((x + side * s * 0.72, y + s * 0.42, z + s * 0.02), (s * 0.25, s * 0.16, s * 0.10), M('crab'), segs=7, rings=4, rot_z=side * 35)

def batch_crate(b, x, y, z, mat, sx=0.72, sy=0.52, sz=0.34, rot_z=0.0, fish_mat=None, fish_n=8, fish_len=0.28, seed=0):
    """Open slatted plastic crate sitting with its bottom at z."""
    c, sn = cos(radians(rot_z)), sin(radians(rot_z))
    def loc(lx, ly, lz):
        return (x + lx * c - ly * sn, y + lx * sn + ly * c, z + lz)
    b.box(loc(0, 0, 0.025), (sx, sy, 0.05), mat, rot_z=rot_z)
    # side rails: two slats per side with a gap
    h1, h2 = 0.12, 0.27
    for lz, sh in ((h1, 0.10), (h2, 0.10)):
        for side in (-1, 1):
            b.box(loc(0, side * (sy / 2 - 0.02), lz), (sx, 0.045, sh), mat, rot_z=rot_z)
            b.box(loc(side * (sx / 2 - 0.02), 0, lz), (0.045, sy, sh), mat, rot_z=rot_z)
    # corner posts
    for side_x in (-1, 1):
        for side_y in (-1, 1):
            b.box(loc(side_x * (sx / 2 - 0.025), side_y * (sy / 2 - 0.025), sz / 2), (0.065, 0.065, sz), mat, rot_z=rot_z)
    if fish_mat is not None:
        rnd = random.Random(seed)
        for i in range(fish_n):
            fx = rnd.uniform(-sx * 0.34, sx * 0.34); fy = rnd.uniform(-sy * 0.3, sy * 0.3)
            wx, wy, _ = loc(fx, fy, sz - 0.06)
            batch_fish(b, wx, wy, z + sz - 0.01, fish_len, rot_z + rnd.uniform(-40, 40), fish_mat, seed=seed + i)

def build_market():
    coll = get_coll("04_Market")
    goods = get_coll("05_Market_Goods")
    rnd = random.Random(1987)

    # ================= timber frame =================
    frame = MeshBatch("Market_Frame")
    for px in POST_XS:
        for py in POST_YS:
            # stone plinth + timber post
            frame.cylinder((px, py, MZ + 0.22), 0.32, 0.44, M('stone_light'), segs=12)
            frame.cylinder((px, py, MZ + 2.42), 0.16, 4.4, M('wood_teal'), segs=12, smooth=True)
            frame.box((px, py, MZ + 0.47), (0.42, 0.42, 0.08), M('wood_cream'))
    # top plates front/back, tie beams across
    for py in POST_YS:
        frame.box(((MX0 + MX1) / 2, py, MZ + 4.68), (MX1 - MX0 + 0.6, 0.24, 0.32), M('wood_teal'))
        frame.box(((MX0 + MX1) / 2, py, MZ + 4.34), (MX1 - MX0 + 0.2, 0.16, 0.18), M('wood_cream'))
    for px in POST_XS:
        frame.box((px, (POST_YS[0] + POST_YS[1]) / 2, MZ + 4.84), (0.20, POST_YS[1] - POST_YS[0] + 0.4, 0.28), M('wood_teal'))
        # diagonal knee braces at front
        yy = POST_YS[0]
        frame.box((px + 0.55, yy, MZ + 4.12), (1.45, 0.12, 0.13), M('wood_cream'), rot_z=0)
        # simple braces as slanted boxes rotated about Y handled manually:
    # rafters (sloped along X? ridge along X, slope along Y) -> 15 rafters along X supported from ridge to eaves
    ridge_z = MZ + 6.38; eave_z = MZ + 4.78
    half_span = (MY1 - MY0) / 2 + 0.55
    mid_y = (MY0 + MY1) / 2
    slope_len = math.sqrt(half_span * half_span + (ridge_z - eave_z) ** 2)
    ang = math.degrees(math.atan2(ridge_z - eave_z, half_span))
    for i in range(13):
        px = MX0 - 0.35 + (MX1 - MX0 + 0.7) * i / 12
        for side in (-1, 1):
            c_y = mid_y + side * half_span / 2
            c_z = (ridge_z + eave_z) / 2 - 0.04
            # rotate around X: sign flips for each slope
            add_obox(frame, (px, c_y, c_z), (0.13, slope_len, 0.17), M('wood_cream'), rx=side * radians(ang))
    # ridge beam
    frame.box(((MX0 + MX1) / 2, mid_y, ridge_z - 0.11), (MX1 - MX0 + 0.7, 0.20, 0.24), M('wood_teal'))
    # back wall (teal planks)
    n_pl = 34
    for i in range(n_pl):
        px = MX0 + 0.25 + (MX1 - MX0 - 0.5) * (i + 0.5) / n_pl
        frame.box((px, MY1 + 0.03, MZ + 1.72), ((MX1 - MX0 - 0.5) / n_pl - 0.025, 0.13, 3.25), M('wood_teal'))
    frame.finalize(coll, bevel=0.02, bsegs=1)
    # lower back wall cream band + shelves
    box("Market_BackSkirt", (MX1 - MX0 - 0.5), 0.16, 0.85, ((MX0 + MX1) / 2, MY1 - 0.04, MZ + 0.42), M('wood_cream'), coll, bevel=0.02)

    # ================= roof =================
    roof = MeshBatch("Market_Roof")
    for side in (-1, 1):
        c_y = mid_y + side * half_span / 2
        c_z = (ridge_z + eave_z) / 2 + 0.09
        add_obox(roof, ((MX0 + MX1) / 2, c_y, c_z), (MX1 - MX0 + 1.3, slope_len + 0.35, 0.13), M('roof_terracotta'), rx=side * radians(ang))
        # eave board
        ey = mid_y + side * half_span
        roof.box(((MX0 + MX1) / 2, ey, eave_z - 0.06), (MX1 - MX0 + 1.4, 0.12, 0.20), M('wood_cream'))
    # ridge cap
    roof.box(((MX0 + MX1) / 2, mid_y, ridge_z + 0.20), (MX1 - MX0 + 1.45, 0.34, 0.16), M('roof_rust'))
    # roof battens for tile rhythm
    for side in (-1, 1):
        for i in range(1, 7):
            t = i / 7.0
            yy = mid_y + side * half_span * t
            zz = ridge_z + 0.16 - (ridge_z - eave_z + 0.05) * t + 0.10
            add_obox(roof, ((MX0 + MX1) / 2, yy, zz), (MX1 - MX0 + 1.35, 0.07, 0.055), M('roof_rust'), rx=side * radians(ang))
    roof.finalize(coll, bevel=0.015, bsegs=1)

    # ================= main fascia sign =================
    fascia_y = MY0 - 0.16
    box("Market_Fascia", MX1 - MX0 + 1.1, 0.16, 1.12, ((MX0 + MX1) / 2, fascia_y, MZ + 5.42), M('sign_navy'), coll, bevel=0.03)
    # gold border strips
    fb = MeshBatch("Market_FasciaTrim")
    for zz in (MZ + 4.89, MZ + 5.95):
        fb.box(((MX0 + MX1) / 2, fascia_y - 0.085, zz), (MX1 - MX0 + 1.12, 0.035, 0.055), M('sign_text_gold'))
    for xx in (MX0 - 0.52, MX1 + 0.52):
        fb.box((xx, fascia_y - 0.085, MZ + 5.42), (0.06, 0.035, 1.12), M('sign_text_gold'))
    fb.finalize(coll)
    # emblem: sun + waves disc
    emb = get_coll("04_Market")
    cyl("Market_EmblemDisc", 0.43, 0.06, (MX0 + 1.25, fascia_y - 0.11, MZ + 5.42), M('sign_teal'), emb, axis='Y', segs=32)
    torus("Market_EmblemRing", 0.43, 0.045, (MX0 + 1.25, fascia_y - 0.165, MZ + 5.42), M('sign_text_gold'), emb, rot=(radians(90), 0, 0), seg_major=32, seg_minor=8)
    sphere("Market_EmblemSun", 0.19, (MX0 + 1.25, fascia_y - 0.17, MZ + 5.50), M('awning_orange'), emb, scale=(1, 0.22, 1), segs=20, rings=10)
    # wave strips inside emblem
    wb = MeshBatch("Market_EmblemWaves")
    for k in range(3):
        wb.box((MX0 + 1.25, fascia_y - 0.17, MZ + 5.28 + k * 0.085), (0.48 - k * 0.09, 0.025, 0.035), M('sign_cream'))
    wb.finalize(emb)
    # texts
    add_text("Sign_CN_Main", "渔港鱼市", 1.0, (MX0 + 8.6, fascia_y - 0.10, MZ + 5.43), M('sign_text_cream'), coll, font=FONT_HEITI, width=5.4, extrude=0.035, spacing=1.08)
    add_text("Sign_EN_Main", "SUNSHOWER HARBOR FISH MARKET", 0.46, (MX1 - 5.3, fascia_y - 0.10, MZ + 5.62), M('sign_text_gold'), coll, font=FONT_BOLD, width=10.2, extrude=0.03, spacing=1.04)
    add_text("Sign_EN_Sub", "DAILY FRESH CATCH  /  05:00 – 19:00  /  PIER 7", 0.22, (MX1 - 5.3, fascia_y - 0.10, MZ + 5.18), M('sign_text_cream'), coll, font=FONT_BOLD, width=8.0, extrude=0.02, spacing=1.08)

    # rooftop letters (visible from afar)
    rf = MeshBatch("Market_RoofSignFrame")
    for xx in (-16.2, -9.2):
        rf.box((xx, mid_y + 0.08, ridge_z + 0.80), (0.12, 0.12, 1.34), M('wood_teal'))
        rf.box((xx - 0.8, mid_y + 0.08, ridge_z + 0.80), (1.7, 0.08, 0.10), M('wood_teal'))
        rf.box((xx + 0.8, mid_y + 0.08, ridge_z + 0.80), (1.7, 0.08, 0.10), M('wood_teal'))
    rf.finalize(coll)
    add_text("RoofSign_CN", "太阳雨渔港", 1.35, ((MX0 + MX1) / 2, mid_y - 0.02, ridge_z + 1.36), M('sign_text_cream'), coll, font=FONT_HEITI, width=8.0, extrude=0.05, spacing=1.04)
    add_text("RoofSign_Sub", "SUNSHOWER HARBOR", 0.40, ((MX0 + MX1) / 2, mid_y - 0.02, ridge_z + 0.76), M('sign_text_gold'), coll, font=FONT_BOLD, width=5.8, extrude=0.03, spacing=1.16)
    # small gutter & downpipes
    gut = MeshBatch("Market_Gutters")
    gut.box(((MX0 + MX1) / 2, mid_y - half_span - 0.14, eave_z - 0.20), (MX1 - MX0 + 1.4, 0.16, 0.12), M('iron_dark'))
    for px in (-25.6, -13.1, -0.72):
        gut.cylinder((px, mid_y - half_span + 0.22, (eave_z + MZ) / 2 - 0.10), 0.065, eave_z - MZ - 0.1, M('iron_dark'), segs=10)
    gut.finalize(coll)

    # ================= striped awning =================
    aw = MeshBatch("Market_Awning")
    ay0, az0 = MY0 - 0.12, MZ + 4.64
    ay1, az1 = 1.85, MZ + 3.68
    ax0, ax1 = MX0 - 0.4, MX1 + 0.45
    n_stripe = 30
    sw = (ax1 - ax0) / n_stripe
    for i in range(n_stripe):
        x_a = ax0 + i * sw; x_b = x_a + sw
        mat = M('awning_orange') if i % 2 == 0 else M('awning_cream')
        # sloped stripe quad (two triangles for bend? use 4 verts)
        p0 = (x_a, ay0, az0); p1 = (x_b, ay0, az0); p2 = (x_b, ay1, az1); p3 = (x_a, ay1, az1)
        aw.add([p0, p3, p2, p1], [(0, 1, 2, 3)], mat, smooth=True)
        # scalloped valance hanging from front edge
        pv0 = (x_a, ay1, az1 + 0.04); pv1 = (x_b, ay1, az1 + 0.04)
        pv2 = (x_b, ay1 + 0.03, az1 - 0.20); pv3 = ((x_a + x_b) / 2, ay1 + 0.04, az1 - 0.36); pv4 = (x_a, ay1 + 0.03, az1 - 0.20)
        aw.add([pv0, pv1, pv2, pv3, pv4], [(0, 1, 2, 3, 4)], mat, smooth=True)
    aw.finalize(coll)
    # awning support poles + ropes
    ap = MeshBatch("Market_AwningPoles")
    for px in (-25.3, -17.2, -8.9, -0.45):
        ap.cylinder((px, 1.95, MZ + 1.82), 0.065, 3.64, M('wood_cream'), segs=10)
        ap.cylinder((px, 1.95, MZ + 0.06), 0.16, 0.12, M('iron'), segs=10)
        ap.box((px, 1.95, MZ + 3.58), (0.9, 0.08, 0.08), M('wood_cream'))
    ap.finalize(coll, bevel=0.012, bsegs=1)
    # hanging ropes from awning edge to posts
    # (skip complex tubes; add simple thin boxes later if needed)

    # ================= stalls =================
    stalls = [
        # cx, headboard text CN, EN, awning/sign accent, fish type
        (-23.25, "深海银鱼", "SILVER FISH", 'sign_teal', 'silver'),
        (-17.05, "鲜红鲷鱼", "RED SNAPPER", 'sign_red', 'red'),
        (-10.85, "海虾鱿鱼", "PRAWN & SQUID", 'sign_teal', 'shrimp'),
        (-4.65, "螃蟹贝类", "CRAB & SHELLFISH", 'sign_red', 'crab'),
    ]
    scoll = get_coll("04_Market")
    for si, (cx, cn, en, accent, kind) in enumerate(stalls):
        w = 5.5
        # counter body
        box("Stall_%d_Body" % si, w, 1.2, 0.86, (cx, 5.35, MZ + 0.45), M('wood_teal'), scoll, bevel=0.03)
        box("Stall_%d_Top" % si, w + 0.16, 1.36, 0.09, (cx, 5.35, MZ + 0.925), M('wood_light'), scoll, bevel=0.025)
        box("Stall_%d_FrontTrim" % si, w + 0.04, 0.08, 0.14, (cx, 4.72, MZ + 0.86), M('wood_cream'), scoll, bevel=0.02)
        # cream tiles on front panel
        tb = MeshBatch("Stall_%d_Tiles" % si)
        for ti in range(9):
            tx = cx - w / 2 + 0.35 + ti * (w - 0.7) / 8
            tb.box((tx, 4.725, MZ + 0.47), (0.44, 0.03, 0.46), M('wood_cream') if ti % 2 == 0 else M('wood_light'))
        tb.finalize(scoll)
        # sign board hanging above stall
        box("Stall_%d_Sign" % si, w - 0.5, 0.09, 0.56, (cx, 4.26, MZ + 3.88), M(accent), scoll, bevel=0.02)
        box("Stall_%d_SignTrimL" % si, 0.08, 0.11, 0.62, (cx - (w - 0.5) / 2, 4.255, MZ + 3.88), M('sign_cream'), scoll)
        box("Stall_%d_SignTrimR" % si, 0.08, 0.11, 0.62, (cx + (w - 0.5) / 2, 4.255, MZ + 3.88), M('sign_cream'), scoll)
        add_text("Stall_%d_SignCN" % si, cn, 0.36, (cx - 0.35, 4.2, MZ + 3.93), M('sign_text_cream'), scoll, font=FONT_HEITI, width=2.25, extrude=0.02, spacing=1.02)
        add_text("Stall_%d_SignEN" % si, en, 0.15, (cx - 0.35, 4.2, MZ + 3.71), M('sign_text_cream'), scoll, font=FONT_BOLD, width=1.9, extrude=0.015, spacing=1.06)
        # small price board on counter front
        box("Stall_%d_Price" % si, 0.62, 0.04, 0.28, (cx + 1.95, 4.66, MZ + 0.67), M('sign_cream'), scoll, bevel=0.01)
        add_text("Stall_%d_PriceTxt" % si, ["¥38", "¥58", "¥45", "¥68"][si], 0.2, (cx + 1.95, 4.63, MZ + 0.675), M('sign_red'), scoll, font=FONT_BOLD, width=0.42, extrude=0.012)

    # ================= goods: ice beds, fish, signs, scales =================
    gb = MeshBatch("Market_Goods_Batch")
    # ice bed slabs + fish per stall
    stall_x = [s[0] for s in stalls]
    for si, cx in enumerate(stall_x):
        # crushed ice bed: flattened irregular ellipsoids
        for k in range(7):
            gb.ellipsoid((cx - 2.2 + k * 0.73, 5.38 + rnd.uniform(-0.08, 0.08), MZ + 1.02), (0.46, 0.52, 0.105), M('ice'), segs=10, rings=5)
        # ice rim chunks
        for k in range(14):
            gb.box((cx - 2.45 + k * 0.38, 5.36 + rnd.uniform(-0.55, 0.55), MZ + 1.04), (rnd.uniform(0.1, 0.2), rnd.uniform(0.1, 0.2), rnd.uniform(0.05, 0.1)), M('ice_chunk'), rot_z=rnd.uniform(0, 90))
        zt = MZ + 1.13
        if si == 0:  # silver fish: 3 neat rows
            for row, yy in enumerate((5.06, 5.34, 5.62)):
                for j in range(8):
                    fx = cx - 2.05 + j * 0.58 + rnd.uniform(-0.06, 0.06)
                    batch_fish(gb, fx, yy + rnd.uniform(-0.04, 0.04), zt + rnd.uniform(0, 0.025), rnd.uniform(0.42, 0.52), 82 + rnd.uniform(-12, 12), M('fish_silver' if (j + row) % 3 else 'fish_blue'), seed=si * 100 + row * 10 + j)
            # lemons / garnish
            for j in range(5):
                gb.cylinder((cx - 2.25 + j * 0.42, 5.88, zt + 0.01), 0.075, 0.03, M('yellow'), segs=10)
        elif si == 1:  # red snapper rows, larger fish
            for row, yy in enumerate((5.08, 5.38, 5.68)):
                for j in range(6):
                    fx = cx - 1.95 + j * 0.76 + rnd.uniform(-0.05, 0.05)
                    batch_fish(gb, fx, yy + rnd.uniform(-0.04, 0.04), zt + rnd.uniform(0, 0.03), rnd.uniform(0.55, 0.68), 78 + rnd.uniform(-10, 10), M('fish_red' if (j + row) % 4 else 'fish_pink'), seed=si * 100 + row * 10 + j)
            # big centerpiece fish on a round board
            gb.cylinder((cx + 0.2, 5.9, MZ + 1.15), 0.46, 0.06, M('wood_light'), segs=18)
            batch_fish(gb, cx + 0.2, 5.9, MZ + 1.23, 0.9, 15, M('fish_pink'), seed=777, zscale=1.15)
        elif si == 2:  # prawns & squid
            for k in range(46):
                px = cx - 2.15 + rnd.random() * 4.3; py = 5.05 + rnd.random() * 0.72
                gb.ellipsoid((px, py, zt + rnd.uniform(0.0, 0.07)), (rnd.uniform(0.11, 0.17), rnd.uniform(0.045, 0.065), 0.045), M('shrimp' if k % 4 else 'crab'), segs=6, rings=4, rot_z=rnd.uniform(0, 180))
                gb.ellipsoid((px + 0.13, py + 0.03, zt + 0.03), (0.04, 0.09, 0.03), M('shrimp'), segs=5, rings=3, rot_z=rnd.uniform(20, 160))
            # squids right side
            for j in range(6):
                sx = cx + 0.75 + j * 0.3; sy = 5.55 + (j % 2) * 0.24
                gb.ellipsoid((sx, sy, zt + 0.05), (0.085, 0.26, 0.06), M('squid'), segs=7, rings=4, rot_z=20 + j * 12)
                for t in range(3):
                    gb.ellipsoid((sx + 0.06 - t * 0.06, sy - 0.3, zt + 0.04), (0.025, 0.14, 0.025), M('squid'), segs=5, rings=3, rot_z=25)
            for j in range(4):
                gb.cylinder((cx - 2.25, 5.82 - j * 0.15, zt + 0.01), 0.07, 0.03, M('yellow'), segs=10)
        else:  # crabs & shellfish
            for row, yy in enumerate((5.08, 5.44, 5.78)):
                for j in range(4):
                    batch_crab(gb, cx - 1.95 + j * 1.02 + rnd.uniform(-0.08, 0.08), yy + rnd.uniform(-0.04, 0.04), zt + 0.09, rnd.uniform(0.27, 0.34), M('crab' if (j + row) % 3 else 'fish_red'), seed=si * 31 + row * 7 + j)
            # shellfish pile (mussels/clams) on right
            for k in range(20):
                gb.ellipsoid((cx + 1.2 + rnd.uniform(-0.55, 0.55), 5.25 + rnd.uniform(-0.25, 0.25), zt + rnd.uniform(0.0, 0.12)), (0.10, 0.07, 0.055), M('fish_dark' if k % 2 else 'fish_blue'), segs=6, rings=4, rot_z=rnd.uniform(0, 180))
            for j in range(4):
                gb.cylinder((cx - 2.28, 5.86 - j * 0.16, zt + 0.01), 0.07, 0.03, M('yellow'), segs=10)

        # hanging price tags on sticks
        for k, (tx, txt) in enumerate([(cx - 1.9, "¥38" if si == 0 else "¥58" if si == 1 else "¥45" if si == 2 else "¥68"), (cx + 0.5, "新鲜" if si != 2 else "活鲜")]):
            pass
        # weighing scale on right end of counter
        gb.box((cx + 2.35, 5.45, MZ + 1.06), (0.36, 0.32, 0.09), M('steel'), rot_z=0)
        gb.cylinder((cx + 2.35, 5.45, MZ + 1.13), 0.17, 0.04, M('steel_dull'), segs=14)
        gb.cylinder((cx + 2.35, 5.28, MZ + 1.25), 0.14, 0.05, M('white'), segs=14, axis='Y')
        gb.cylinder((cx + 2.35, 5.30, MZ + 1.25), 0.11, 0.02, M('sign_cream'), segs=14, axis='Y')
        gb.cylinder((cx + 2.35, 5.45, MZ + 1.19), 0.03, 0.22, M('steel_dull'), segs=8)
        # small stack of paper/boards
        gb.box((cx - 2.42, 5.72, MZ + 0.99), (0.28, 0.36, 0.045), M('sign_cream'), rot_z=8)

    # crates & barrels in front / under counters and stacked by the far right
    crate_mats = [M('crate_blue'), M('crate_orange'), M('crate_yellow'), M('crate_teal'), M('crate_red'), M('crate_cream')]
    fish_mats = [M('fish_silver'), M('fish_red'), M('fish_blue'), M('fish_pink')]
    crate_spots = [(-25.7, 3.4), (-25.0, 2.95), (-24.25, 3.5), (-19.0, 3.15), (-12.4, 2.95), (-6.1, 3.3), (-1.4, 3.2), (-0.9, 2.7),
                   (0.9, 3.9), (1.15, 3.15), (0.55, 2.4), (-21.8, 1.9), (-14.9, 1.95), (-3.1, 1.85)]
    for ci, (cx, cy) in enumerate(crate_spots):
        mat = crate_mats[ci % len(crate_mats)]
        rot = rnd.uniform(-25, 25)
        fish = fish_mats[ci % len(fish_mats)] if ci % 3 != 1 else None
        batch_crate(gb, cx, cy, MZ + 0.02, mat, rot_z=rot, fish_mat=fish, fish_n=6, fish_len=0.27, seed=ci * 13)
        if ci in (0, 3, 7, 11):  # stack another on top
            batch_crate(gb, cx + rnd.uniform(-0.04, 0.04), cy + rnd.uniform(-0.04, 0.04), MZ + 0.36, crate_mats[(ci + 2) % len(crate_mats)], rot_z=rot + rnd.uniform(-8, 8), fish_mat=fish_mats[(ci + 1) % len(fish_mats)], fish_n=5, fish_len=0.25, seed=ci * 17 + 3)
    # crates under the counters (visible below, open front)
    for si, cx in enumerate(stall_x):
        for k in (-1.3, 0.2, 1.5):
            batch_crate(gb, cx + k, 5.1, MZ + 0.02, crate_mats[(si * 3 + int(k * 3) + 2) % len(crate_mats)], sy=0.46, rot_z=rnd.uniform(-8, 8), fish_mat=None)
    # some fish boxes in back prep area
    for i in range(8):
        gb.box((MX0 + 2.5 + i * 2.8, MY1 - 0.8, MZ + 0.25 + (0.25 if i % 4 == 1 else 0)), (0.95, 0.6, 0.5), M(rnd.choice(['crate_cream', 'crate_blue', 'crate_teal'])), rot_z=rnd.uniform(-8, 8))
    gb.finalize(goods, bevel=0.015, bsegs=1)

    # price sticks: small cream cards on thin metal sticks, a few per stall
    for si, cx in enumerate(stall_x):
        for k, dx in enumerate((-1.75, 0.15, 1.75)):
            px = cx + dx; py = 5.15
            cyl("PriceStick_%d_%d" % (si, k), 0.012, 0.44, (px, py, MZ + 1.36), M('steel_dull'), goods, segs=6)
            box("PriceCard_%d_%d" % (si, k), 0.36, 0.03, 0.24, (px, py - 0.02, MZ + 1.56), M('sign_cream'), goods, rot=(radians(-8), 0, 0), bevel=0.01)
            txt = [["¥38/kg", "银鱼", "新到"], ["¥58/kg", "红鲷", "鲜捕"], ["¥45/kg", "海虾", "活鲜"], ["¥68/kg", "花蟹", "肥美"]][si][k]
            text_obj("PriceTxt_%d_%d" % (si, k), txt, 0.11, (px, py - 0.045, MZ + 1.56), (90, 0, 0), M('sign_red' if k == 0 else 'sign_text_navy'), goods, font=FONT_HEITI if k > 0 else FONT_BOLD, extrude=0.008, width=0.27)

    # ================= lanterns, bulbs & bunting =================
    lit = get_coll("04_Market")
    lb = MeshBatch("Market_LightsBatch")
    for i in range(8):
        lx = -24.7 + i * 3.4
        # hanging wire
        lb.cylinder((lx, 3.7, MZ + 4.32), 0.012, 0.6, M('black'), segs=5)
        # shade
        batch_cone(lb, (lx, 3.7, MZ + 4.05), 0.22, 0.2, M('lamp_iron'), segs=12, r_top=0.06)
        # bulb
        lb.ellipsoid((lx, 3.7, MZ + 3.92), (0.09, 0.09, 0.11), M('bulb_warm'), segs=8, rings=5)
    # red lanterns along front beam
    for i in range(6):
        lx = -23.5 + i * 4.25
        ly = MY0 - 0.25
        lb.cylinder((lx, ly, MZ + 4.58), 0.014, 0.48, M('black'), segs=5)
        lb.ellipsoid((lx, ly, MZ + 4.22), (0.24, 0.24, 0.28), M('lantern_red'), segs=12, rings=7)
        lb.cylinder((lx, ly, MZ + 4.50), 0.10, 0.06, M('gold'), segs=10)
        lb.cylinder((lx, ly, MZ + 3.93), 0.10, 0.06, M('gold'), segs=10)
        # tassel
        lb.cylinder((lx, ly, MZ + 3.80), 0.025, 0.2, M('flag_red'), segs=6)
    lb.finalize(lit)

    # strings of triangular bunting under the awning edge
    bn = MeshBatch("Market_Bunting")
    cols = ['flag_red', 'flag_yellow', 'flag_blue', 'awning_orange', 'awning_teal', 'flag_yellow', 'flag_red']
    ax_a, ax_b = -25.3, -0.45
    bn.cylinder(((ax_a + ax_b) / 2, 1.82, MZ + 3.56), 0.014, ax_b - ax_a, M('rope'), segs=5, axis='X')
    for i in range(46):
        bx = ax_a + 0.3 + i * (ax_b - ax_a - 0.6) / 45
        by = 1.82
        bz = MZ + 3.53
        tri = [(bx - 0.15, by, bz), (bx + 0.15, by, bz), (bx, by + 0.02, bz - 0.38)]
        bn.add(tri, [(0, 1, 2)], M(cols[i % len(cols)]), smooth=False)
    bn.finalize(lit)

    # ================= interior: shelf, ice machine, back counter =================
    ib = MeshBatch("Market_Interior")
    # back prep shelf along wall
    for sz in (MZ + 0.9, MZ + 1.55, MZ + 2.2):
        ib.box(((MX0 + MX1) / 2, MY1 - 0.55, sz), (MX1 - MX0 - 3.0, 0.55, 0.08), M('wood_cream'))
    for px in (-24.0, -18.0, -12.0, -6.0, -2.0):
        ib.box((px, MY1 - 0.55, MZ + 1.55), (0.09, 0.55, 1.35), M('wood_teal'))
    # seafood boxes and tubs on shelf
    for i in range(14):
        sx = MX0 + 2.4 + i * 1.72
        sy = MY1 - 0.56
        sz = MZ + 1.01 if i % 2 == 0 else MZ + 1.66
        ib.box((sx, sy, sz + 0.14), (0.72, 0.42, 0.28), M(['crate_blue', 'crate_cream', 'crate_teal', 'crate_orange'][i % 4]), rot_z=rnd.uniform(-4, 4))
    # big ice maker / cold room box on right back
    ib.box((-2.4, 10.9, MZ + 1.3), (2.4, 1.8, 2.6), M('steel_dull'))
    ib.box((-2.4, 9.98, MZ + 1.8), (2.0, 0.07, 1.0), M('steel'))
    ib.box((-2.4, 9.93, MZ + 2.22), (1.5, 0.05, 0.15), M('sign_teal'))
    ib.finalize(goods, bevel=0.015, bsegs=1)
    # prep table
    box("Market_PrepTable", 4.4, 0.9, 0.08, (-14.6, 10.8, MZ + 0.92), M('steel'), coll, bevel=0.02)
    for px in (-16.5, -12.7):
        for py in (10.45, 11.15):
            box("Market_PrepLeg_%.1f_%.1f" % (px, py), 0.07, 0.07, 0.9, (px, py, MZ + 0.46), M('steel_dull'), coll)
    # plastic tubs on prep table
    for i in range(3):
        cyl("Market_Tub_%d" % i, 0.36, 0.34, (-16.1 + i * 1.25, 10.8, MZ + 1.14), M(['crate_blue', 'crate_teal', 'crate_cream'][i]), goods, segs=16)
    # hanging nets from interior roof area
    netb = MeshBatch("Market_HangingNets")
    for cxx, cyy, R, rz in [(-22.5, 7.6, 0.75, 10), (-9.2, 7.8, 0.65, -15), (-15.6, 6.9, 0.55, 30)]:
        batch_torus(netb, (cxx, cyy, MZ + 3.35), R, 0.07, M('net_teal'), axis='X', rot_z=rz, seg_major=14, seg_minor=5, scale_z=1.5)
    netb.finalize(goods)

    # warm interior lights (kept low; sun dominates)
    for i, lx in enumerate((-22.5, -16.2, -10.0, -3.8)):
        add_point("MarketLight_%d" % i, (lx, 5.4, MZ + 3.25), 55.0, (1.0, 0.72, 0.42), radius=0.5, coll="90_Lights")
    add_point("MarketLight_Back", (-11.0, 9.5, MZ + 3.4), 50.0, (1.0, 0.78, 0.52), radius=0.5, coll="90_Lights")

    # ================= A-frame chalkboard + props =================
    build_market_props(coll, goods)
    log("fish market built")

def build_market_props(coll, goods):
    rnd = random.Random(55)
    # A-frame chalkboard on the quay in front of the market
    ax, ay = 4.6, 3.25
    Mx = Matrix.Translation((ax, ay, MZ)) @ Matrix.Rotation(radians(-10), 4, 'Z')
    tilt = radians(-13.0)
    box("AFrame_Front", 1.12, 0.065, 1.74, (0, -0.195, 0.86), M('wood_light'), coll, rot=(tilt, 0, 0), pre=Mx, bevel=0.025)
    box("AFrame_Back", 1.12, 0.065, 1.74, (0, 0.195, 0.86), M('wood_light'), coll, rot=(-tilt, 0, 0), pre=Mx, bevel=0.025)
    box("AFrame_Board", 0.90, 0.03, 1.38, (0, -0.238, 0.92), M('chalkboard'), coll, rot=(tilt, 0, 0), pre=Mx)
    box("AFrame_TopHinge", 1.18, 0.13, 0.07, (0, 0.0, 1.72), M('wood_light'), coll, pre=Mx, bevel=0.02)
    box("AFrame_Brace", 0.95, 0.05, 0.06, (0, 0.0, 0.46), M('wood_light'), coll, pre=Mx)
    def af_text(nm, txt, zz, size, mat, font, width):
        Mt = Mx @ Matrix.Translation((0, -0.262 - (zz - 0.9) * 0.0, zz)) @ Matrix.Rotation(tilt, 4, 'X')
        # small offset outward along panel normal
        nrm = Mx.to_3x3() @ (Matrix.Rotation(tilt, 3, 'X') @ Vector((0, -1, 0)))
        Mt.translation = Mt.translation + nrm * 0.012
        return text_obj(nm, txt, size, (0, 0, 0), (90, 0, 0), mat, coll, font=font, extrude=0.008, width=width, pre=Mt)
    af_text("AFrame_Txt1", "今日鲜捕", 1.33, 0.24, M('chalk'), FONT_HEITI, 0.74)
    af_text("AFrame_Txt2", "FRESH CATCH", 1.09, 0.13, M('sign_text_gold'), FONT_BOLD, 0.70)
    af_text("AFrame_Txt3", "海风 · 阳光 · 骤雨", 0.89, 0.105, M('chalk'), FONT_HEITI, 0.68)
    af_text("AFrame_Txt4", "SUNSHOWER HARBOR", 0.69, 0.085, M('chalk'), FONT_BOLD, 0.64)
    af_text("AFrame_Txt5", "鱼市 → 30m", 0.51, 0.1, M('chalk'), FONT_HEITI, 0.46)

    # wooden fish crates + barrels cluster near market right side
    # barrels
    for bx, by in [(-0.8, 12.2), (0.2, 12.0), (1.2, 12.1), (15.2, 3.7), (-27.8, 11.8)]:
        make_barrel(bx, by, QZ, goods)
    # lobster pots stacked
    for i, (bx, by, bz) in enumerate([(1.6, 2.25, QZ), (2.35, 2.3, QZ), (1.95, 2.3, QZ + 0.48)]):
        make_lobster_pot(bx, by, bz, goods, i)
    # life rings on a pole near right end of market
    make_life_ring_post(1.85, 4.0, QZ, coll)

def make_barrel(x, y, z, coll, scale=1.0):
    b = MeshBatch("Barrel_%d_%d" % (int(x * 10), int(y * 10)))
    r = 0.36 * scale; h = 0.95 * scale
    b.cylinder((x, y, z + h / 2), r * 0.86, h, M('barrel'), segs=16, r_top=r * 0.86, smooth=True)
    b.ellipsoid((x, y, z + h / 2), (r * 1.05, r * 1.05, h * 0.42), M('barrel'), segs=16, rings=8)
    for hz in (0.16, 0.45, 0.78):
        batch_torus(b, (x, y, z + h * hz), r * (0.88 + 0.16 * sin(hz * pi)), 0.028 * scale, M('iron_dark'), seg_major=16, seg_minor=5)
    b.cylinder((x, y, z + h + 0.01), r * 0.78, 0.04, M('wood_dock_dark'), segs=16)
    b.finalize(coll, bevel=0.0)

def make_lobster_pot(x, y, z, coll, i):
    b = MeshBatch("LobsterPot_%d" % i)
    rnd = random.Random(900 + i)
    mat = M(['net_brown', 'net_teal', 'net_brown'][i % 3])
    sx, sy, sz = 0.82, 0.62, 0.42
    for sxx in (-1, 1):
        for syy in (-1, 1):
            b.box((x + sxx * sx / 2, y + syy * sy / 2, z + sz / 2), (0.06, 0.06, sz), M('wood_light'))
    for zz in (z + 0.04, z + sz * 0.5, z + sz - 0.03):
        for syy in (-1, 1):
            b.box((x, y + syy * sy / 2, zz), (sx, 0.055, 0.055), M('wood_light'))
        for sxx in (-1, 1):
            b.box((x + sxx * sx / 2, y, zz), (0.055, sy, 0.055), M('wood_light'))
    # net mesh bars
    for k in range(5):
        b.box((x - sx / 2 + 0.1 + k * 0.16, y, z + sz / 2), (0.02, sy, 0.02), mat)
    b.finalize(coll, bevel=0.01, bsegs=1)

def make_life_ring_post(x, y, z, coll):
    b = MeshBatch("Market_LifeRingPost")
    b.cylinder((x, y, z + 1.1), 0.07, 2.2, M('wood_cream'), segs=10)
    b.cylinder((x, y, z + 0.08), 0.17, 0.16, M('stone_light'), segs=12)
    b.box((x, y - 0.06, z + 1.95), (0.7, 0.06, 0.09), M('wood_cream'))
    b.finalize(coll, bevel=0.012, bsegs=1)
    # ring made from alternating red/white curved segments
    rb = MeshBatch("Market_LifeRing")
    for k in range(4):
        cxm = x; czm = z + 1.42
        batch_torus(rb, (cxm, y - 0.16, czm), 0.36, 0.085, M('red' if k % 2 == 0 else 'white'), axis='Y', seg_major=5, seg_minor=7, arc=pi / 2, start=pi / 4 + k * pi / 2)
    rb.finalize(coll)

def clear_market_dummy():
    pass

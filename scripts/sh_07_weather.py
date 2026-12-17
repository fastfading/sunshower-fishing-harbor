# -*- coding: utf-8 -*-
"""Weather geometry for Cycles: rainbow, sunlit rain streaks, ripples. (Not exported to Web.)"""
import bpy, bmesh, math, random
from math import sin, cos, pi, radians, sqrt, atan2, degrees
from mathutils import Vector, Euler
from sh_helpers import *

HERO_CAM_POS = Vector((24.0, -75.0, 16.0))

def make_rainbow_emission(name, rgb, strength, opacity=0.80):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs['Color'].default_value = (*rgb_lin(rgb), 1.0)
    em.inputs['Strength'].default_value = strength
    lp = nt.nodes.new("ShaderNodeLightPath")
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = opacity
    nt.links.new(lp.outputs['Is Camera Ray'], mul.inputs[0])
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mul.outputs[0], mix.inputs['Fac'])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    m.diffuse_color = (*rgb_lin(rgb), 0.6)
    return m

def rainbow_direction(beta_rad, alpha_rad):
    # anti-solar point
    a = ANTI_SUN.normalized()
    z = Vector((0, 0, 1))
    up = (z - a * a.dot(z)).normalized()
    right = up.cross(a).normalized()
    return (a * cos(alpha_rad) + (up * cos(beta_rad) + right * sin(beta_rad)) * sin(alpha_rad)).normalized()

def build_rainbow():
    coll = get_coll("16_Weather")
    C = HERO_CAM_POS
    R = 310.0
    # degrees from anti-solar point (violet inside -> red outside), intensity weights
    bands = [
        ("violet", 40.35, 40.70, (0.50, 0.24, 0.94), 0.42),
        ("blue",   40.70, 41.02, (0.21, 0.40, 1.00), 0.62),
        ("cyan",   41.02, 41.30, (0.15, 0.80, 0.90), 0.72),
        ("green",  41.30, 41.62, (0.30, 0.92, 0.36), 0.80),
        ("yellow", 41.62, 41.94, (0.99, 0.90, 0.25), 0.82),
        ("orange", 41.94, 42.28, (0.99, 0.55, 0.16), 0.74),
        ("red",    42.28, 42.68, (0.96, 0.20, 0.15), 0.58),
    ]
    n_beta = 130
    beta0, beta1 = radians(-88), radians(88)
    for bi, (cname, a0, a1, rgb, weight) in enumerate(bands):
        mat = make_rainbow_emission("MAT_Rainbow_%s" % cname, rgb, 0.95, opacity=0.74)
        bm = bmesh.new()
        rows = []
        for j in range(n_beta + 1):
            beta = beta0 + (beta1 - beta0) * j / n_beta
            d_in = rainbow_direction(beta, radians(a0))
            d_out = rainbow_direction(beta, radians(a1))
            if d_in.z < -0.03 and d_out.z < -0.03:
                rows.append(None); continue
            def clamp_dir(d):
                if d.z < -0.035:
                    d = d.copy(); d.z = -0.035; d.normalize()
                return d
            d_in = clamp_dir(d_in); d_out = clamp_dir(d_out)
            v1 = bm.verts.new(C + d_in * R)
            v2 = bm.verts.new(C + d_out * R)
            rows.append((v1, v2))
        prev = None
        for row in rows:
            if row is None:
                prev = None; continue
            if prev is not None:
                bm.faces.new((prev[0], prev[1], row[1], row[0]))
            prev = row
        bm.normal_update()
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        if len(bm.faces) > 0:
            k.finalize("Rainbow_%s" % cname, bm, mat, coll, smooth=True, sharp=None)
        else:
            bm.free()
    log("rainbow built")

def build_rain():
    coll = get_coll("16_Weather")
    rnd = random.Random(2027)
    # Rain direction: falling down, pushed toward +X / -Y (wind from NW)
    d = Vector((0.11, -0.17, -1.0)).normalized()
    quat = d.to_track_quat('Z', 'Y')
    eul = quat.to_euler()
    rx, ry, rz = eul.x, eul.y, eul.z

    def add_streaks(batch, count, bounds, len_rng, wid_rng, mat, seed_off=0):
        for i in range(count):
            x = rnd.uniform(bounds[0], bounds[1]); y = rnd.uniform(bounds[2], bounds[3]); z = rnd.uniform(bounds[4], bounds[5])
            L = rnd.uniform(*len_rng); w = rnd.uniform(*wid_rng)
            add_obox(batch, (x, y, z), (w, w, L), mat, rx=rx, ry=ry, rz=rz, smooth=False)
    # ambient rain across harbor and town
    b1 = MeshBatch("Rain_Ambient")
    add_streaks(b1, 950, (-42, 46, -64, 26, 2.5, 27), (0.50, 1.25), (0.012, 0.022), M('rain'))
    b1.finalize(coll)
    # warm sunlit streaks (caught by low sun)
    b2 = MeshBatch("Rain_Sunlit")
    add_streaks(b2, 280, (-30, 44, -58, 20, 2.5, 25), (0.65, 1.45), (0.014, 0.026), M('rain_bright'))
    b2.finalize(coll)
    # foreground rain near hero camera and quay
    b3 = MeshBatch("Rain_Foreground")
    add_streaks(b3, 150, (4, 44, -83, -47, 1.0, 22), (0.30, 0.75), (0.007, 0.014), M('rain_bright'))
    add_streaks(b3, 180, (-34, 40, -22, 14, 2.0, 10.0), (0.30, 0.7), (0.009, 0.016), M('rain'))
    b3.finalize(coll)
    log("rain streaks built")

def build_ripples():
    coll = get_coll("16_Weather")
    rnd = random.Random(411)
    b = MeshBatch("Rain_Ripples")
    # on quay
    for i in range(80):
        x = rnd.uniform(QX0 + 1, QX1 - 1); y = rnd.uniform(0.4, 14.4)
        # skip inside buildings? acceptable, hidden by them anyway; keep open front mostly
        if -26.5 < x < 0.8 and y > 3.8:
            y = rnd.uniform(0.5, 3.4)
        if 25.4 < x < 38.8 and y > 4.8:
            y = rnd.uniform(0.5, 4.2)
        R = rnd.uniform(0.07, 0.22)
        batch_torus(b, (x, y, QZ + 0.03), R, 0.006 + R * 0.012, M('splash'), axis='Z', seg_major=12, seg_minor=4, scale_z=0.35)
        if rnd.random() < 0.35:
            batch_torus(b, (x, y, QZ + 0.03), R * 1.6, 0.005, M('splash'), axis='Z', seg_major=12, seg_minor=4, scale_z=0.3)
    # on pier
    for i in range(28):
        x = rnd.uniform(-5.0, 5.0); y = rnd.uniform(-19.0, -0.6)
        R = rnd.uniform(0.06, 0.2)
        batch_torus(b, (x, y, PIER_Z + 0.03), R, 0.006 + R * 0.012, M('splash'), axis='Z', seg_major=10, seg_minor=4, scale_z=0.35)
    # on water
    for i in range(30):
        x = rnd.uniform(-25, 34); y = rnd.uniform(-38, -1.0)
        if -5.5 < x < 5.5 and y > -19.5:
            continue
        R = rnd.uniform(0.12, 0.38)
        batch_torus(b, (x, y, SEA_Z + 0.03), R, 0.006 + R * 0.010, M('splash'), axis='Z', seg_major=12, seg_minor=4, scale_z=0.2)
    b.finalize(coll)
    # little splash crowns
    sp = MeshBatch("Rain_SplashCrowns")
    for i in range(60):
        x = rnd.uniform(QX0 + 1, QX1 - 1); y = rnd.uniform(0.4, 3.8) if rnd.random() < 0.6 else rnd.uniform(0.4, 14.0)
        if (-26.5 < x < 0.8 or 25.4 < x < 38.8) and y > 4.0:
            y = rnd.uniform(0.5, 3.6)
        zz = QZ + 0.018
        for k in range(3):
            a = rnd.uniform(0, 2 * pi); rr = rnd.uniform(0.03, 0.08)
            batch_bone_small(sp, (x + 0.02 * cos(a), y + 0.02 * sin(a), zz), (x + rr * cos(a), y + rr * sin(a), zz + rnd.uniform(0.05, 0.12)), 0.012, M('splash'))
    sp.finalize(coll)
    log("ripples + splash crowns built")

def batch_bone_small(b, p0, p1, r, mat):
    p0 = Vector(p0); p1 = Vector(p1)
    axis = p1 - p0; L = axis.length
    if L < 1e-6: return
    z = axis.normalized()
    up = Vector((0, 0, 1)) if abs(z.z) < 0.9 else Vector((1, 0, 0))
    x = z.cross(up).normalized(); y = z.cross(x).normalized()
    mid = (p0 + p1) / 2; half = L / 2 + r * 0.5
    segs, rings = 5, 3
    verts = [(mid.x + z.x * half, mid.y + z.y * half, mid.z + z.z * half)]
    for ri in range(1, rings):
        th = pi * ri / rings
        for si in range(segs):
            a = 2 * pi * si / segs
            v = mid + z * (cos(th) * half) + (x * cos(a) + y * sin(a)) * (r * sin(th))
            verts.append((v.x, v.y, v.z))
    verts.append((mid.x - z.x * half, mid.y - z.y * half, mid.z - z.z * half))
    faces = []
    for s in range(segs): faces.append((0, 1 + s, 1 + (s + 1) % segs))
    base = 1; bot = len(verts) - 1
    for s in range(segs): faces.append((base + (s + 1) % segs, base + s, bot))
    b.add(verts, faces, mat, smooth=True)

def build_weather_module():
    build_rainbow()
    build_rain()
    build_ripples()

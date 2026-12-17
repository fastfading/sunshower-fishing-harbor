# ============================================================
#  blender_kit.py - shared helpers for procedural modeling in Blender 5.x
#  (exec'd inside Blender via the MCP "execute_blender_code" tool)
# ============================================================
import bpy
import bmesh
import math
import os
from math import radians, degrees, sin, cos, pi, tan
from mathutils import Vector, Matrix, Euler

# ------------------------------------------------------------
#  color helpers (inputs are sRGB 0..1, outputs linear)
# ------------------------------------------------------------
def _s2l(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def col(r, g, b):
    return (_s2l(r), _s2l(g), _s2l(b))


# ------------------------------------------------------------
#  scene / collection helpers
# ------------------------------------------------------------
def reset_scene():
    """Empty the current scene WITHOUT read_factory_settings (which would unload the MCP addon)."""
    sc = bpy.context.scene
    # leave edit mode if needed
    try:
        if bpy.context.object and bpy.context.object.mode != 'OBJECT':
            bpy.ops.object.mode_set(mode='OBJECT')
    except Exception:
        pass
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    for blk_coll in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.lights,
                     bpy.data.cameras, bpy.data.node_groups, bpy.data.worlds):
        for blk in list(blk_coll):
            try:
                blk_coll.remove(blk)
            except Exception:
                pass
    sc = bpy.context.scene
    sc.world = bpy.data.worlds.new("World")
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = 1.0
    # clear animation / strips just in case
    return sc


def new_collection(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


def make_mat(name, base=(0.8, 0.8, 0.8), metallic=0.0, roughness=0.4,
             emission=None, emission_strength=0.0, coat=0.0, coat_rough=0.04,
             ior=1.45, transmission=0.0, alpha=1.0, anisotropic=0.0,
             specular=0.5, thin_film=0.0):
    """Principled BSDF material (Blender 4.x/5.x input names)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*base, 1.0)
    b.inputs['Metallic'].default_value = metallic
    b.inputs['Roughness'].default_value = roughness
    b.inputs['IOR'].default_value = ior
    b.inputs['Specular IOR Level'].default_value = specular
    if coat > 0:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = coat_rough
    if transmission > 0:
        b.inputs['Transmission Weight'].default_value = transmission
    if anisotropic > 0:
        b.inputs['Anisotropic'].default_value = anisotropic
    if thin_film > 0:
        b.inputs['Thin Film Thickness'].default_value = thin_film
    if emission is not None:
        b.inputs['Emission Color'].default_value = (*emission, 1.0)
        b.inputs['Emission Strength'].default_value = emission_strength
    if alpha < 1.0:
        b.inputs['Alpha'].default_value = alpha
    # solid-viewport display color
    show = emission if (emission is not None and emission_strength > 0) else base
    m.diffuse_color = (*show, 1.0)
    m.metallic = metallic
    m.roughness = roughness
    return m


# ------------------------------------------------------------
#  matrix helpers
# ------------------------------------------------------------
def TM(loc=(0, 0, 0), rot=(0, 0, 0)):
    R = Euler([radians(a) for a in rot], 'XYZ').to_matrix().to_4x4()
    return Matrix.Translation(Vector(loc)) @ R


def RZ(deg):
    return Matrix.Rotation(radians(deg), 4, 'Z')


# ------------------------------------------------------------
#  mesh finalize / modifiers
# ------------------------------------------------------------
def finalize(name, bm, mat=None, coll=None, M=None, sharp=38.0, smooth=True):
    if M is not None:
        bmesh.ops.transform(bm, matrix=M, verts=list(bm.verts))
    bm.normal_update()
    if smooth:
        if sharp is not None:
            th = radians(sharp)
            for f in bm.faces:
                f.smooth = True
            for e in bm.edges:
                if len(e.link_faces) == 2:
                    try:
                        e.smooth = e.calc_face_angle(0.0) <= th
                    except ValueError:
                        pass
        else:
            for f in bm.faces:
                f.smooth = True
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(ob)
    if mat is not None:
        if isinstance(mat, (list, tuple)):
            for mm in mat:
                me.materials.append(mm)
        else:
            me.materials.append(mat)
    return ob


def add_bevel(ob, width, segments=2, angle=32.0, harden=True, weighted=True):
    if not width or width <= 0:
        return ob
    m = ob.modifiers.new("Bevel", "BEVEL")
    m.width = width
    m.segments = segments
    m.limit_method = 'ANGLE'
    m.angle_limit = radians(angle)
    try:
        m.harden_normals = harden
    except Exception:
        pass
    try:
        m.miter_outer = 'MITER_ARC'
    except Exception:
        pass
    m.use_clamp_overlap = True
    if weighted:
        try:
            wn = ob.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
            wn.keep_sharp = True
            wn.weight = 50
            try:
                wn.mode = 'FACE_AREA_WITH_ANGLE'
            except Exception:
                pass
        except Exception:
            pass
    return ob


def radial(ob, n, step=None, start=0.0, coll=None):
    """Create n-1 linked copies rotated around world Z (geometry must be baked at radius)."""
    step = 360.0 / n if step is None else step
    out = [ob]
    for k in range(1, n):
        c = ob.copy()
        (coll or ob.users_collection[0]).objects.link(c)
        c.rotation_euler = (0.0, 0.0, radians(start + k * step))
        out.append(c)
    if start:
        ob.rotation_euler = (0.0, 0.0, radians(start))
    return out


# ------------------------------------------------------------
#  raw bmesh builders (all centered at local origin)
# ------------------------------------------------------------
def ring(r, n, z=0.0, phase=0.0, rx=None, ry=None):
    rx = r if rx is None else rx
    ry = r if ry is None else ry
    ph = radians(phase)
    return [(rx * cos(2 * pi * i / n + ph), ry * sin(2 * pi * i / n + ph), z) for i in range(n)]


def dup_ring_pts(pts2d, z, scale=1.0):
    return [(x * scale, y * scale, z) for x, y in pts2d]


def ngon_pts(n, r, phase=0.0):
    ph = radians(phase)
    return [(r * cos(2 * pi * i / n + ph), r * sin(2 * pi * i / n + ph)) for i in range(n)]


def loft_bm(rings, cap_bottom=True, cap_top=True):
    """rings: list of rings, each a list of (x,y,z) with the same vertex count."""
    bm = bmesh.new()
    vr = [[bm.verts.new(co) for co in rg] for rg in rings]
    n = len(rings[0])
    for a, b in zip(vr[:-1], vr[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if cap_bottom:
        bm.faces.new(list(reversed(vr[0])))
    if cap_top:
        bm.faces.new(vr[-1])
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def torus_bm(R, r, seg_major=56, seg_minor=16):
    bm = bmesh.new()
    rows = []
    for i in range(seg_major):
        a = 2 * pi * i / seg_major
        ca, sa = cos(a), sin(a)
        row = []
        for j in range(seg_minor):
            b = 2 * pi * j / seg_minor
            rr = R + r * cos(b)
            row.append(bm.verts.new((rr * ca, rr * sa, r * sin(b))))
        rows.append(row)
    for i in range(seg_major):
        a = rows[i]
        b = rows[(i + 1) % seg_major]
        for j in range(seg_minor):
            k = (j + 1) % seg_minor
            bm.faces.new((a[j], b[j], b[k], a[k]))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def pipe_bm(ro, ri, h, segs=56):
    bm = bmesh.new()

    def rg(rad, z):
        return [bm.verts.new((rad * cos(2 * pi * i / segs), rad * sin(2 * pi * i / segs), z)) for i in range(segs)]
    loops = [rg(ro, -h / 2), rg(ro, h / 2), rg(ri, h / 2), rg(ri, -h / 2)]
    for a, b in zip(loops, loops[1:] + loops[:1]):
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def sphere_bm(r, segs=48, rings=24):
    bm = bmesh.new()
    top = bm.verts.new((0, 0, r))
    bot = bm.verts.new((0, 0, -r))
    rows = []
    for i in range(1, rings):
        th = pi * i / rings
        z = r * cos(th)
        rr = r * sin(th)
        rows.append([bm.verts.new((rr * cos(2 * pi * j / segs), rr * sin(2 * pi * j / segs), z)) for j in range(segs)])
    for j in range(segs):
        k = (j + 1) % segs
        bm.faces.new((top, rows[0][j], rows[0][k]))
    for a, b in zip(rows[:-1], rows[1:]):
        for j in range(segs):
            k = (j + 1) % segs
            bm.faces.new((a[j], b[j], b[k], a[k]))
    for j in range(segs):
        k = (j + 1) % segs
        bm.faces.new((bot, rows[-1][k], rows[-1][j]))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def box_bm(sx, sy, sz):
    bm = bmesh.new()
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    vs = [bm.verts.new((x, y, z)) for x in (-hx, hx) for y in (-hy, hy) for z in (-hz, hz)]
    # index = (x<<2)|(y<<1)|z
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    for f in faces:
        bm.faces.new([vs[i] for i in f])
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def tube_bm(points, r, segs=12):
    """A tube swept along a polyline (Catmull-Rom smoothed)."""
    pts = [Vector(p) for p in points]
    # densify with Catmull-Rom
    dense = []
    P = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in [j / 8.0 for j in range(8)]:
            t2, t3 = t * t, t * t * t
            dense.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    dense.append(pts[-1])
    bm = bmesh.new()
    rows = []
    prev_n = None
    for i, p in enumerate(dense):
        if i == 0:
            tang = (dense[1] - dense[0]).normalized()
        elif i == len(dense) - 1:
            tang = (dense[-1] - dense[-2]).normalized()
        else:
            tang = (dense[i + 1] - dense[i - 1]).normalized()
        if prev_n is None:
            up = Vector((0, 0, 1)) if abs(tang.z) < 0.9 else Vector((1, 0, 0))
            n1 = tang.cross(up).normalized()
        else:
            n1 = (prev_n - tang * prev_n.dot(tang)).normalized()
        prev_n = n1
        n2 = tang.cross(n1).normalized()
        row = []
        for k in range(segs):
            a = 2 * pi * k / segs
            row.append(bm.verts.new(p + (n1 * cos(a) + n2 * sin(a)) * r))
        rows.append(row)
    for a, b in zip(rows[:-1], rows[1:]):
        for k in range(segs):
            k2 = (k + 1) % segs
            bm.faces.new((a[k], a[k2], b[k2], b[k]))
    bm.faces.new(list(reversed(rows[0])))
    bm.faces.new(rows[-1])
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


# ------------------------------------------------------------
#  high-level primitive wrappers (geometry baked in mesh, object at origin)
# ------------------------------------------------------------
def _M(pre, loc, rot):
    return (pre if pre is not None else Matrix.Identity(4)) @ TM(loc, rot)


def add_cyl(name, r, h, mat, coll, zc=0.0, r_top=None, segs=56, phase=0.0,
            loc=(0, 0, 0), rot=(0, 0, 0), pre=None, bevel=0.0, bsegs=2, sharp=38.0, bevel_angle=32.0):
    rt = r if r_top is None else r_top
    rings = [ring(r, segs, zc - h / 2, phase), ring(rt, segs, zc + h / 2, phase)]
    ob = finalize(name, loft_bm(rings), mat, coll, M=_M(pre, loc, rot), sharp=sharp)
    add_bevel(ob, bevel, bsegs, angle=bevel_angle)
    return ob


def add_octcyl(name, r, h, mat, coll, zc=0.0, phase=22.5, **kw):
    return add_cyl(name, r, h, mat, coll, zc=zc, segs=8, phase=phase, sharp=25.0, **kw)


def add_pipe(name, ro, ri, h, mat, coll, zc=0.0, segs=56, loc=(0, 0, 0), rot=(0, 0, 0),
             pre=None, bevel=0.0, bsegs=2, sharp=38.0):
    ob = finalize(name, pipe_bm(ro, ri, h, segs), mat, coll, M=_M(pre, (loc[0], loc[1], loc[2] + zc), rot), sharp=sharp)
    add_bevel(ob, bevel, bsegs)
    return ob


def add_torus(name, R, r, mat, coll, zc=0.0, seg_major=56, seg_minor=16, loc=(0, 0, 0),
              rot=(0, 0, 0), pre=None, sharp=None):
    return finalize(name, torus_bm(R, r, seg_major, seg_minor), mat, coll,
                    M=_M(pre, (loc[0], loc[1], loc[2] + zc), rot), sharp=sharp)


def add_sphere(name, r, mat, coll, zc=0.0, segs=48, rings=24, loc=(0, 0, 0), rot=(0, 0, 0),
               pre=None, sharp=None, scale=None):
    bm = sphere_bm(r, segs, rings)
    if scale is not None:
        bmesh.ops.scale(bm, vec=Vector(scale), verts=list(bm.verts))
    return finalize(name, bm, mat, coll, M=_M(pre, (loc[0], loc[1], loc[2] + zc), rot), sharp=sharp)


def add_box(name, sx, sy, sz, mat, coll, loc=(0, 0, 0), rot=(0, 0, 0), pre=None,
            bevel=0.0, bsegs=2, sharp=38.0, bevel_angle=32.0):
    ob = finalize(name, box_bm(sx, sy, sz), mat, coll, M=_M(pre, loc, rot), sharp=sharp)
    add_bevel(ob, bevel, bsegs, angle=bevel_angle)
    return ob


def add_loft(name, sections, mat, coll, loc=(0, 0, 0), rot=(0, 0, 0), pre=None,
             bevel=0.0, bsegs=2, sharp=38.0, cap_bottom=True, cap_top=True, bevel_angle=32.0):
    """sections: list of rings (each list of (x,y,z))."""
    ob = finalize(name, loft_bm(sections, cap_bottom, cap_top), mat, coll, M=_M(pre, loc, rot), sharp=sharp)
    add_bevel(ob, bevel, bsegs, angle=bevel_angle)
    return ob


def add_tube(name, points, r, mat, coll, segs=12, loc=(0, 0, 0), rot=(0, 0, 0), pre=None, sharp=None):
    return finalize(name, tube_bm(points, r, segs), mat, coll, M=_M(pre, loc, rot), sharp=sharp)


def add_plane(name, size, z, mat, coll, loc=(0, 0, 0)):
    s = size / 2
    bm = bmesh.new()
    vs = [bm.verts.new((-s, -s, 0)), bm.verts.new((s, -s, 0)), bm.verts.new((s, s, 0)), bm.verts.new((-s, s, 0))]
    bm.faces.new(vs)
    return finalize(name, bm, mat, coll, M=Matrix.Translation((loc[0], loc[1], z)), smooth=False)


def revolve_bm(profile, segs=96):
    """Revolve a closed 2D profile [(r, z), ...] around the Z axis (all r > 0)."""
    bm = bmesh.new()
    rows = []
    for i in range(segs):
        a = 2 * pi * i / segs
        ca, sa = cos(a), sin(a)
        rows.append([bm.verts.new((r * ca, r * sa, z)) for r, z in profile])
    m = len(profile)
    for i in range(segs):
        a = rows[i]
        b = rows[(i + 1) % segs]
        for j in range(m):
            k = (j + 1) % m
            bm.faces.new((a[j], a[k], b[k], b[j]))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def add_revolve(name, profile, mat, coll, loc=(0, 0, 0), rot=(0, 0, 0), pre=None, segs=96,
                sharp=38.0, bevel=0.0, bsegs=2, bevel_angle=30.0):
    ob = finalize(name, revolve_bm(profile, segs), mat, coll, M=_M(pre, loc, rot), sharp=sharp)
    add_bevel(ob, bevel, bsegs, angle=bevel_angle)
    return ob


def add_washer(name, ro, ri, th, mat, coll, zc=0.0, c=None, segs=128, loc=(0, 0, 0), pre=None,
               bevel=0.0, bsegs=2, sharp=30.0):
    """A thin flat ring plate (washer / halo ring) with chamfered outer rim, centred at zc."""
    c = th * 0.28 if c is None else c
    prof = [(ri, -th / 2), (ro - c, -th / 2), (ro, -th / 2 + c), (ro, th / 2 - c), (ro - c, th / 2), (ri, th / 2)]
    return add_revolve(name, prof, mat, coll, loc=(loc[0], loc[1], loc[2] + zc), pre=pre, segs=segs,
                       sharp=sharp, bevel=bevel, bsegs=bsegs, bevel_angle=30.0)


def hoop_profile(Rc, w, th, c=0.04, n_corner=4):
    """Rounded-rectangle cross-section (r, z) centred at r = Rc: radial width w, thickness th."""
    hw, hh = w / 2.0, th / 2.0
    c = min(c, hw * 0.98, hh * 0.98)
    pts = []
    corners = [(hw - c, hh - c, 0.0), (-hw + c, hh - c, 90.0), (-hw + c, -hh + c, 180.0), (hw - c, -hh + c, 270.0)]
    for cx, cz, a0 in corners:
        for k in range(n_corner + 1):
            a = radians(a0 + 90.0 * k / n_corner)
            pts.append((Rc + cx + c * cos(a), cz + c * sin(a)))
    return pts


def add_hoop(name, Rc, w, th, mat, coll, zc=0.0, c=0.04, segs=144, n_corner=4, loc=(0, 0, 0), pre=None):
    """An open metal hoop (ring) with a smoothly rounded cross-section, centred at radius Rc."""
    prof = hoop_profile(Rc, w, th, c, n_corner)
    return add_revolve(name, prof, mat, coll, loc=(loc[0], loc[1], loc[2] + zc), pre=pre, segs=segs, sharp=None)


# ------------------------------------------------------------
#  studio: world, ground, lights, camera, compositor, render
# ------------------------------------------------------------
def setup_world(scene, bg=(0.006, 0.010, 0.025), strength=0.8):
    w = scene.world or bpy.data.worlds.new("World")
    w.use_nodes = True
    nt = w.node_tree
    bg_node = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    bg_node.inputs['Color'].default_value = (*bg, 1.0)
    bg_node.inputs['Strength'].default_value = strength
    scene.world = w
    return w


def add_area(name, loc, target, energy, size=6.0, size_y=None, color=(1, 1, 1), coll=None, shape='RECTANGLE'):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy
    ld.color = color
    ld.shape = shape
    ld.size = size
    if size_y is not None:
        ld.size_y = size_y
    ob = bpy.data.objects.new(name, ld)
    (coll or bpy.context.scene.collection).objects.link(ob)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob


def add_point(name, loc, energy, color=(1, 1, 1), radius=0.3, coll=None):
    ld = bpy.data.lights.new(name, 'POINT')
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    (coll or bpy.context.scene.collection).objects.link(ob)
    ob.location = loc
    return ob


def add_camera(name, eye, target, lens=50.0, sensor_fit='VERTICAL', sensor_h=24.0, coll=None):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_fit = sensor_fit
    cd.sensor_height = sensor_h
    cd.sensor_width = 36.0
    cd.clip_start = 0.05
    cd.clip_end = 600.0
    ob = bpy.data.objects.new(name, cd)
    (coll or bpy.context.scene.collection).objects.link(ob)
    ob.location = eye
    d = Vector(target) - Vector(eye)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob


def setup_compositor(scene, threshold=0.9, strength=0.6, size=0.55, saturation=1.0, tint=(1, 1, 1)):
    """Bright-pass Fog Glow bloom via Blender 5 compositor node group."""
    try:
        ng = bpy.data.node_groups.new("CompBloom", "CompositorNodeTree")
        ng.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
        rl = ng.nodes.new("CompositorNodeRLayers")
        gl = ng.nodes.new("CompositorNodeGlare")
        out = ng.nodes.new("NodeGroupOutput")
        for val in ('Fog Glow', 'FOG_GLOW', 'Bloom', 'BLOOM'):
            try:
                gl.inputs['Type'].default_value = val
                break
            except Exception:
                continue
        for iname, v in [('Threshold', threshold), ('Strength', strength), ('Size', size),
                         ('Saturation', saturation), ('Tint', (*tint, 1.0)), ('Quality', 'HIGH')]:
            if iname in gl.inputs:
                try:
                    gl.inputs[iname].default_value = v
                except Exception:
                    pass
        ng.links.new(rl.outputs['Image'], gl.inputs['Image'])
        ng.links.new(gl.outputs['Image'], out.inputs[0])
        scene.compositing_node_group = ng
        scene.use_nodes = True
        return ng
    except Exception as e:
        print("COMPOSITOR SETUP WARN:", e)
        return None


def setup_render(scene, w=1200, h=1400, samples=96, exposure=0.0, look='AgX - Medium High Contrast', use_gpu=True):
    scene.render.engine = 'CYCLES'
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'METAL' if use_gpu else 'NONE'
        prefs.refresh_devices()
        for d in prefs.devices:
            d.use = (d.type == 'METAL') if use_gpu else (d.type == 'CPU')
        scene.cycles.device = 'GPU' if use_gpu else 'CPU'
    except Exception as e:
        print("GPU SETUP WARN:", e)
        scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    scene.cycles.max_bounces = 8
    scene.cycles.glossy_bounces = 6
    scene.cycles.transmission_bounces = 8
    scene.cycles.transparent_max_bounces = 8
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.film_transparent = False
    scene.render.use_persistent_data = False
    try:
        scene.view_settings.view_transform = 'AgX'
        scene.view_settings.look = look
    except Exception as e:
        print("VIEW SETUP WARN:", e)
    scene.view_settings.exposure = exposure
    scene.view_settings.gamma = 1.0
    return scene


def render_camera(scene, cam, filepath, w=None, h=None):
    scene.camera = cam
    if w:
        scene.render.resolution_x = w
    if h:
        scene.render.resolution_y = h
    scene.render.filepath = filepath
    bpy.ops.render.render(write_still=True)
    return filepath


# ------------------------------------------------------------
#  shared vehicle / studio helpers (added for RA2 vehicle batch)
# ------------------------------------------------------------
def radial_axis(ob, n, axis='X', coll=None):
    """Linked copies rotated evenly around X / Y / Z (geometry baked at radius)."""
    out = [ob]
    idx = {'X': 0, 'Y': 1, 'Z': 2}[axis]
    for k in range(1, n):
        c = ob.copy()
        (coll or ob.users_collection[0]).objects.link(c)
        rot = [0.0, 0.0, 0.0]
        rot[idx] = radians(360.0 * k / n)
        c.rotation_euler = rot
        out.append(c)
    return out


def rect_ring_x(x, half_w, z0, z1, ch=0.08):
    """Chamfered rectangle ring at station x in the YZ plane (8 points)."""
    w = half_w
    return [(x, -w + ch, z0), (x, w - ch, z0), (x, w, z0 + ch), (x, w, z1 - ch),
            (x, w - ch, z1), (x, -w + ch, z1), (x, -w, z1 - ch), (x, -w, z0 + ch)]


def rect_ring_z(z, x0, x1, y0, y1, ch=0.1):
    """Chamfered rectangle ring at height z in the XY plane (8 points, CCW from +Z)."""
    return [(x0 + ch, y0, z), (x1 - ch, y0, z), (x1, y0 + ch, z), (x1, y1 - ch, z),
            (x1 - ch, y1, z), (x0 + ch, y1, z), (x0, y1 - ch, z), (x0, y0 + ch, z)]


def extrude_bm(pts, width_y):
    """Extrude a closed convex 2D profile [(x, z), ...] along Y, centred on y = 0."""
    rings = [[(x, -width_y / 2, z) for x, z in pts], [(x, width_y / 2, z) for x, z in pts]]
    return loft_bm(rings)


def add_extrude_xz(name, pts, width_y, mat, coll, loc=(0, 0, 0), rot=(0, 0, 0), pre=None,
                   bevel=0.0, bsegs=2, sharp=38.0, bevel_angle=32.0):
    ob = finalize(name, extrude_bm(pts, width_y), mat, coll, M=_M(pre, loc, rot), sharp=sharp)
    add_bevel(ob, bevel, bsegs, angle=bevel_angle)
    return ob


def make_radial_floor_mat(name, near_col, far_col, radius=18.0, roughness=0.40, metallic=0.05, coat=0.15):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Roughness'].default_value = roughness
    b.inputs['Metallic'].default_value = metallic
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = 0.12
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vm = nt.nodes.new("ShaderNodeVectorMath")
    vm.operation = 'LENGTH'
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs['From Min'].default_value = 0.0
    mr.inputs['From Max'].default_value = radius
    mr.clamp = True
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = 'EASE'
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*near_col, 1.0)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (*far_col, 1.0)
    nt.links.new(tc.outputs['Object'], vm.inputs[0])
    nt.links.new(vm.outputs['Value'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    return m


def setup_world_studio(scene, cam_top=(0.0030, 0.0040, 0.0070), cam_horizon=(0.062, 0.067, 0.084),
                       env_low=(0.035, 0.035, 0.040), env_horizon=(0.48, 0.49, 0.52), env_top=(0.08, 0.095, 0.13),
                       env_strength=0.80):
    """Camera sees a dark-to-grey backdrop; other rays see a bright studio env (chrome / metal reads well)."""
    w = scene.world
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    mr_c = nt.nodes.new("ShaderNodeMapRange")
    mr_c.inputs['From Min'].default_value = -0.02
    mr_c.inputs['From Max'].default_value = 0.30
    mr_c.clamp = True
    ramp_c = nt.nodes.new("ShaderNodeValToRGB")
    ramp_c.color_ramp.interpolation = 'EASE'
    ramp_c.color_ramp.elements[0].position = 0.0
    ramp_c.color_ramp.elements[0].color = (*cam_horizon, 1.0)
    ramp_c.color_ramp.elements[1].position = 1.0
    ramp_c.color_ramp.elements[1].color = (*cam_top, 1.0)
    nt.links.new(sep.outputs['Z'], mr_c.inputs['Value'])
    nt.links.new(mr_c.outputs['Result'], ramp_c.inputs['Fac'])
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs['Strength'].default_value = 1.0
    nt.links.new(ramp_c.outputs['Color'], bg_cam.inputs['Color'])
    mr_e = nt.nodes.new("ShaderNodeMapRange")
    mr_e.inputs['From Min'].default_value = -0.6
    mr_e.inputs['From Max'].default_value = 0.6
    mr_e.clamp = True
    ramp_e = nt.nodes.new("ShaderNodeValToRGB")
    ramp_e.color_ramp.interpolation = 'EASE'
    cr = ramp_e.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (*env_low, 1.0)
    cr.elements[1].position = 1.0
    cr.elements[1].color = (*env_top, 1.0)
    mid = cr.elements.new(0.5)
    mid.color = (*env_horizon, 1.0)
    nt.links.new(sep.outputs['Z'], mr_e.inputs['Value'])
    nt.links.new(mr_e.outputs['Result'], ramp_e.inputs['Fac'])
    bg_env = nt.nodes.new("ShaderNodeBackground")
    bg_env.inputs['Strength'].default_value = env_strength
    nt.links.new(ramp_e.outputs['Color'], bg_env.inputs['Color'])
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs[0])
    nt.links.new(bg_env.outputs[0], mix.inputs[1])
    nt.links.new(bg_cam.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    return w


def setup_world_gradient(scene, top=(0.0002, 0.0004, 0.0010), horizon=(0.0009, 0.0022, 0.0056),
                         ambient=(0.008, 0.014, 0.035), ambient_strength=0.35):
    """Dark studio backdrop for camera rays + soft tinted ambient for lighting."""
    w = scene.world
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs['From Min'].default_value = -0.02
    mr.inputs['From Max'].default_value = 0.30
    mr.clamp = True
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = 'EASE'
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*horizon, 1.0)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (*top, 1.0)
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs['Strength'].default_value = 1.0
    bg_amb = nt.nodes.new("ShaderNodeBackground")
    bg_amb.inputs['Color'].default_value = (*ambient, 1.0)
    bg_amb.inputs['Strength'].default_value = ambient_strength
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bg_cam.inputs['Color'])
    nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs[0])
    nt.links.new(bg_amb.outputs[0], mix.inputs[1])
    nt.links.new(bg_cam.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    return w

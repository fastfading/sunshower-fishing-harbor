# -*- coding: utf-8 -*-
"""World sky, sun, lights, compositor, cameras, render settings + final renders."""
import bpy, os, time, math
from math import radians, degrees
from mathutils import Vector
from sh_helpers import *

BLEND_PATH = ROOT + "/sunshower_fishing_harbor.blend"
RENDERS_DIR = ROOT + "/renders"
HERO_CAM_POS = Vector((24.0, -75.0, 16.0))

def setup_world(scene):
    w = scene.world or bpy.data.worlds.new("World")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld"); out.location = (1200, 0)
    bg = nt.nodes.new("ShaderNodeBackground"); bg.location = (980, 0)
    bg.inputs['Strength'].default_value = 0.80
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-1200, 0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-980, 220)
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])

    # ---------------- clear-sky gradient ----------------
    zmap = nt.nodes.new("ShaderNodeMapRange"); zmap.location = (-780, 300)
    zmap.inputs['From Min'].default_value = -0.04; zmap.inputs['From Max'].default_value = 0.72; zmap.clamp = True
    nt.links.new(sep.outputs['Z'], zmap.inputs['Value'])
    sky = nt.nodes.new("ShaderNodeValToRGB"); sky.location = (-560, 300)
    els = sky.color_ramp.elements
    els[0].position = 0.0; els[0].color = (*rgb_lin((0.78, 0.83, 0.88)), 1)
    els[1].position = 1.0; els[1].color = (*rgb_lin((0.05, 0.20, 0.58)), 1)
    for pos, c in [(0.038, (1.0, 0.88, 0.74)), (0.11, (0.68, 0.83, 0.95)), (0.28, (0.26, 0.57, 0.92)), (0.58, (0.10, 0.34, 0.78))]:
        e = els.new(pos); e.color = (*rgb_lin(c), 1)
    nt.links.new(zmap.outputs['Result'], sky.inputs['Fac'])

    # ---------------- puffy cloud layer ----------------
    cmap = nt.nodes.new("ShaderNodeMapping"); cmap.location = (-980, -200)
    cmap.inputs['Location'].default_value = (1.3, 0.5, 0.2)
    cmap.inputs['Scale'].default_value = (1.0, 1.0, 1.45)
    nt.links.new(tc.outputs['Generated'], cmap.inputs['Vector'])
    noise = nt.nodes.new("ShaderNodeTexNoise"); noise.location = (-760, -200)
    noise.noise_dimensions = '3D'
    noise.inputs['Scale'].default_value = 3.4
    noise.inputs['Detail'].default_value = 4.5
    noise.inputs['Roughness'].default_value = 0.52
    noise.inputs['Distortion'].default_value = 0.30
    nt.links.new(cmap.outputs['Vector'], noise.inputs['Vector'])
    cmask = nt.nodes.new("ShaderNodeValToRGB"); cmask.location = (-540, -180)
    ce = cmask.color_ramp.elements
    ce[0].position = 0.425; ce[0].color = (0, 0, 0, 1)
    ce[1].position = 0.555; ce[1].color = (1, 1, 1, 1)
    nt.links.new(noise.outputs['Fac'], cmask.inputs['Fac'])
    noise2 = nt.nodes.new("ShaderNodeTexNoise"); noise2.location = (-760, -480)
    noise2.noise_dimensions = '3D'
    noise2.inputs['Scale'].default_value = 2.1
    noise2.inputs['Detail'].default_value = 4.0
    noise2.inputs['Roughness'].default_value = 0.55
    noise2.inputs['Distortion'].default_value = 0.35
    nt.links.new(cmap.outputs['Vector'], noise2.inputs['Vector'])
    cmask2 = nt.nodes.new("ShaderNodeValToRGB"); cmask2.location = (-540, -460)
    c2 = cmask2.color_ramp.elements
    c2[0].position = 0.38; c2[0].color = (0, 0, 0, 1)
    c2[1].position = 0.61; c2[1].color = (1, 1, 1, 1)
    nt.links.new(noise2.outputs['Fac'], cmask2.inputs['Fac'])
    cmix = nt.nodes.new("ShaderNodeMixRGB"); cmix.blend_type = 'LIGHTEN'; cmix.location = (-310, -300)
    cmix.inputs['Fac'].default_value = 0.55
    nt.links.new(cmask.outputs['Color'], cmix.inputs['Color1'])
    nt.links.new(cmask2.outputs['Color'], cmix.inputs['Color2'])
    hfade = nt.nodes.new("ShaderNodeMapRange"); hfade.location = (-80, -560)
    hfade.inputs['From Min'].default_value = 0.018; hfade.inputs['From Max'].default_value = 0.085; hfade.clamp = True
    nt.links.new(sep.outputs['Z'], hfade.inputs['Value'])
    cloud_fac = nt.nodes.new("ShaderNodeMath"); cloud_fac.operation = 'MULTIPLY'; cloud_fac.location = (160, -360)
    nt.links.new(cmix.outputs['Color'], cloud_fac.inputs[0])
    nt.links.new(hfade.outputs['Result'], cloud_fac.inputs[1])
    cloud_fac2 = nt.nodes.new("ShaderNodeMath"); cloud_fac2.operation = 'MULTIPLY'; cloud_fac2.location = (340, -360)
    cloud_fac2.inputs[1].default_value = 0.95
    nt.links.new(cloud_fac.outputs[0], cloud_fac2.inputs[0])

    # ---------------- storm factor: north / north-east sky is dark ----------------
    mx = nt.nodes.new("ShaderNodeMath"); mx.operation = 'MULTIPLY'; mx.location = (-760, -780); mx.inputs[1].default_value = 0.20
    nt.links.new(sep.outputs['X'], mx.inputs[0])
    my = nt.nodes.new("ShaderNodeMath"); my.operation = 'ADD'; my.location = (-580, -760)
    nt.links.new(sep.outputs['Y'], my.inputs[0]); nt.links.new(mx.outputs[0], my.inputs[1])
    madd = nt.nodes.new("ShaderNodeMath"); madd.operation = 'ADD'; madd.location = (-410, -760); madd.inputs[1].default_value = 0.18
    nt.links.new(my.outputs[0], madd.inputs[0])
    smap = nt.nodes.new("ShaderNodeMapRange"); smap.location = (-230, -760)
    smap.inputs['From Min'].default_value = 0.00; smap.inputs['From Max'].default_value = 0.50; smap.clamp = True
    nt.links.new(madd.outputs[0], smap.inputs['Value'])

    sunlit = nt.nodes.new("ShaderNodeRGB"); sunlit.location = (40, -140)
    sunlit.outputs[0].default_value = (*rgb_lin((1.0, 0.86, 0.70)), 1)
    storm = nt.nodes.new("ShaderNodeRGB"); storm.location = (40, -300)
    storm.outputs[0].default_value = (*rgb_lin((0.14, 0.19, 0.31)), 1)
    ccol = nt.nodes.new("ShaderNodeMixRGB"); ccol.blend_type = 'MIX'; ccol.location = (270, -200)
    nt.links.new(smap.outputs['Result'], ccol.inputs['Fac'])
    nt.links.new(sunlit.outputs[0], ccol.inputs['Color1'])
    nt.links.new(storm.outputs[0], ccol.inputs['Color2'])
    bvar = nt.nodes.new("ShaderNodeMapRange"); bvar.location = (40, -520)
    bvar.inputs['From Min'].default_value = 0.46; bvar.inputs['From Max'].default_value = 0.70; bvar.clamp = True
    nt.links.new(noise.outputs['Fac'], bvar.inputs['Value'])
    bvar2 = nt.nodes.new("ShaderNodeMapRange"); bvar2.location = (220, -520)
    bvar2.inputs['To Min'].default_value = 0.36; bvar2.inputs['To Max'].default_value = 1.32; bvar2.clamp = True
    nt.links.new(bvar.outputs['Result'], bvar2.inputs['Value'])
    cshade = nt.nodes.new("ShaderNodeMixRGB"); cshade.blend_type = 'MULTIPLY'; cshade.location = (510, -260); cshade.inputs['Fac'].default_value = 1.0
    nt.links.new(ccol.outputs['Color'], cshade.inputs['Color1'])
    nt.links.new(bvar2.outputs['Result'], cshade.inputs['Color2'])
    mixsky = nt.nodes.new("ShaderNodeMixRGB"); mixsky.blend_type = 'MIX'; mixsky.location = (620, 80)
    nt.links.new(cloud_fac2.outputs[0], mixsky.inputs['Fac'])
    nt.links.new(sky.outputs['Color'], mixsky.inputs['Color1'])
    nt.links.new(cshade.outputs['Color'], mixsky.inputs['Color2'])

    # ---------------- warm western glow near the horizon ----------------
    wglow = nt.nodes.new("ShaderNodeRGB"); wglow.location = (330, 420)
    wglow.outputs[0].default_value = (*rgb_lin((1.0, 0.82, 0.64)), 1)
    gx = nt.nodes.new("ShaderNodeMath"); gx.operation = 'MULTIPLY'; gx.location = (80, 540); gx.inputs[1].default_value = -0.85
    nt.links.new(sep.outputs['X'], gx.inputs[0])
    ga = nt.nodes.new("ShaderNodeMath"); ga.operation = 'ADD'; ga.location = (250, 580); ga.inputs[1].default_value = 0.30
    nt.links.new(gx.outputs[0], ga.inputs[0])
    gcl = nt.nodes.new("ShaderNodeClamp"); gcl.location = (400, 580)
    nt.links.new(ga.outputs[0], gcl.inputs['Value'])
    gz0 = nt.nodes.new("ShaderNodeMapRange"); gz0.location = (250, 780)
    gz0.inputs['From Min'].default_value = 0.0; gz0.inputs['From Max'].default_value = 0.22; gz0.clamp = True
    nt.links.new(sep.outputs['Z'], gz0.inputs['Value'])
    gz = nt.nodes.new("ShaderNodeMath"); gz.operation = 'SUBTRACT'; gz.location = (420, 780); gz.inputs[0].default_value = 1.0
    nt.links.new(gz0.outputs['Result'], gz.inputs[1])
    gfac = nt.nodes.new("ShaderNodeMath"); gfac.operation = 'MULTIPLY'; gfac.location = (580, 700)
    nt.links.new(gcl.outputs['Result'], gfac.inputs[0]); nt.links.new(gz.outputs[0], gfac.inputs[1])
    gfac2 = nt.nodes.new("ShaderNodeMath"); gfac2.operation = 'MULTIPLY'; gfac2.location = (730, 700); gfac2.inputs[1].default_value = 0.30
    nt.links.new(gfac.outputs[0], gfac2.inputs[0])
    mixglow = nt.nodes.new("ShaderNodeMixRGB"); mixglow.blend_type = 'MIX'; mixglow.location = (820, 320)
    nt.links.new(gfac2.outputs[0], mixglow.inputs['Fac'])
    nt.links.new(mixsky.outputs['Color'], mixglow.inputs['Color1'])
    nt.links.new(wglow.outputs[0], mixglow.inputs['Color2'])

    nt.links.new(mixglow.outputs['Color'], bg.inputs['Color'])
    nt.links.new(bg.outputs[0], out.inputs['Surface'])
    return w

def setup_lights():
    # ---- golden-hour sun from SSE, behind/right of the hero camera ----
    coll = get_coll("90_Lights")
    ld = bpy.data.lights.new("Sun_GoldenHour", 'SUN')
    ld.energy = 5.8
    ld.color = (1.0, 0.68, 0.40)
    ld.angle = radians(1.8)
    sun = bpy.data.objects.new("Sun_GoldenHour", ld); coll.objects.link(sun)
    travel = -SUN_DIR
    sun.rotation_euler = travel.to_track_quat('-Z', 'Y').to_euler()
    sun.location = (20, -30, 30)
    # ---- cool sky fill from the storm side ----
    add_area("SkyFill_Storm", (-22, 28, 26), (0, 2, 2), 150, size=30, size_y=18, color=(0.48, 0.66, 1.0), coll="90_Lights")
    # warm low bounce from sunlit water / quay
    add_area("SunBounce_Warm", (24, -26, 5), (8, -8, 2), 120, size=18, size_y=8, color=(1.0, 0.68, 0.42), coll="90_Lights")
    # gentle warm area inside market hall (supplements point lights)
    add_area("MarketFill", (-12.5, 3.2, 5.2), (-12.5, 6.0, 2.8), 110, size=12, size_y=2.5, color=(1.0, 0.80, 0.58), coll="90_Lights")

def setup_compositor(scene):
    try:
        ng = bpy.data.node_groups.new("Harbor_Compositor", "CompositorNodeTree")
        ng.interface.new_socket("Image", in_out='OUTPUT', socket_type="NodeSocketColor")
        rl = ng.nodes.new("CompositorNodeRLayers"); rl.location = (-360, 0)
        gl = ng.nodes.new("CompositorNodeGlare"); gl.location = (0, 0)
        out = ng.nodes.new("NodeGroupOutput"); out.location = (340, 0)
        for val in ('Fog Glow', 'FOG_GLOW', 'Bloom', 'BLOOM'):
            try:
                gl.inputs['Type'].default_value = val; break
            except Exception:
                continue
        for iname, v in [('Threshold', 1.25), ('Strength', 0.22), ('Size', 0.45), ('Saturation', 1.0), ('Quality', 'HIGH')]:
            if iname in gl.inputs:
                try: gl.inputs[iname].default_value = v
                except Exception: pass
        ng.links.new(rl.outputs['Image'], gl.inputs['Image'])
        ng.links.new(gl.outputs['Image'], out.inputs[0])
        scene.compositing_node_group = ng
        try: scene.use_nodes = True
        except Exception: pass
        print("[SH] compositor glare inputs:", [i.name for i in gl.inputs])
        return ng
    except Exception as e:
        print("[SH] COMPOSITOR WARN:", e)
        return None

def setup_render(scene):
    scene.render.engine = 'CYCLES'
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'METAL'
        prefs.refresh_devices()
        for dv in prefs.devices:
            dv.use = (dv.type == 'METAL')
        scene.cycles.device = 'GPU'
    except Exception as e:
        print("[SH] GPU setup warning:", e)
        scene.cycles.device = 'CPU'
    scene.cycles.samples = 128
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.018
    scene.cycles.use_denoising = True
    try: scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 16
    scene.cycles.volume_bounces = 0
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.cycles.sample_clamp_indirect = 8.0
    scene.cycles.sample_clamp_direct = 0.0
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '8'
    scene.render.film_transparent = False
    scene.render.use_persistent_data = False
    try:
        scene.view_settings.view_transform = 'AgX'
        scene.view_settings.look = 'AgX - Punchy'
    except Exception as e:
        print("[SH] view settings warning:", e)
    scene.view_settings.exposure = 0.05
    scene.view_settings.gamma = 1.0

def add_cam(name, loc, target, lens=35.0, coll="17_Cameras"):
    c = get_coll(coll)
    cd = bpy.data.cameras.new(name + "_Data")
    cd.lens = lens
    cd.sensor_width = 36.0
    cd.sensor_fit = 'AUTO'
    cd.clip_start = 0.05
    cd.clip_end = 800.0
    ob = bpy.data.objects.new(name, cd)
    c.objects.link(ob)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob

CAM_DEFS = {
    'hero':       ("CAM_Hero",            (24.0, -75.0, 16.0), (-9.0, 3.0, 9.6), 24.0),
    'market':     ("CAM_Market",          (6.2, -7.8, 5.0),    (-11.2, 5.8, 4.35), 29.0),
    'pier':       ("CAM_Pier",            (-1.0, -16.6, 3.25), (3.4, 6.5, 5.6),  25.0),
    'lighthouse': ("CAM_Lighthouse",      (-13.5, 2.2, 4.35),  (-37.4, -34.5, 9.4), 31.0),
    'boats':      ("CAM_Boats",           (24.6, -28.2, 3.25), (9.2, -11.8, 3.25), 34.0),
    'overview':   ("CAM_Overview",        (38.0, -72.0, 46.0), (-8.0, 4.0, 17.0), 26.0),
}

def setup_cameras(scene):
    cams = {}
    for key, (name, loc, target, lens) in CAM_DEFS.items():
        cams[key] = add_cam(name, loc, target, lens)
    scene.camera = cams['hero']
    return cams

def render_shot(cam, path, w=1600, h=1000, samples=96, exposure=None):
    scene = bpy.context.scene
    scene.camera = cam
    scene.render.resolution_x = w; scene.render.resolution_y = h
    scene.cycles.samples = samples
    if exposure is not None:
        scene.view_settings.exposure = exposure
    os.makedirs(os.path.dirname(path), exist_ok=True)
    scene.render.filepath = path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print("[SH] rendered", os.path.basename(path), "in", round(time.time() - t0, 2), "s")

def build_render_scene(save=True):
    scene = bpy.context.scene
    setup_world(scene)
    setup_lights()
    setup_compositor(scene)
    setup_render(scene)
    cams = setup_cameras(scene)
    scene.camera = cams['hero']
    if save:
        os.makedirs(ROOT, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
        print("[SH] saved", BLEND_PATH)
    return cams

def render_final_all(which=None):
    scene = bpy.context.scene
    jobs = [
        ("hero", "hero.png", 1920, 1200, 120, 0.05),
        ("market", "market.png", 1600, 1000, 100, 0.05),
        ("pier", "pier.png", 1600, 1000, 100, 0.05),
        ("lighthouse", "lighthouse.png", 1600, 1000, 100, 0.05),
        ("boats", "boats.png", 1600, 1000, 100, 0.05),
        ("overview", "overview.png", 1600, 1000, 96, 0.05),
    ]
    for key, fn, w, h, smp, expo in jobs:
        if which and key not in which:
            continue
        cam = bpy.data.objects.get(CAM_DEFS[key][0])
        if cam is None:
            print("[SH] missing camera", key); continue
        render_shot(cam, RENDERS_DIR + "/" + fn, w=w, h=h, samples=smp, exposure=expo)
    scene.camera = bpy.data.objects.get("CAM_Hero") or scene.camera
    scene.view_settings.exposure = 0.05
    scene.render.resolution_x = 1920; scene.render.resolution_y = 1200; scene.cycles.samples = 128
    try:
        bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    except Exception as e:
        print("[SH] post-render save warning:", e)

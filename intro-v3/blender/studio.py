"""Neutral look-dev studio for design sheets (same lights for every character)."""
import math
import bpy
from mathutils import Vector
import lib3 as L

R = math.radians


def aim(o, target):
    d = Vector(target) - o.location
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def light(kind, name, loc, target, energy, color=(1, 1, 1), size=1.0, angle=None):
    d = bpy.data.lights.new(name, kind)
    d.energy = energy
    d.color = color
    if kind == 'AREA':
        d.size = size
        d.shape = 'DISK'
    elif kind == 'SUN':
        d.angle = angle or R(3)
    else:
        d.shadow_soft_size = size
    o = bpy.data.objects.new(name, d)
    L.link(o)
    o.location = loc
    aim(o, target)
    return o


def world(top=(0.55, 0.62, 0.72), bottom=(0.22, 0.2, 0.18), strength=0.6):
    w = bpy.data.worlds.new('World')
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputWorld')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.45
    ramp.color_ramp.elements[0].color = (*bottom, 1)
    ramp.color_ramp.elements[1].position = 0.7
    ramp.color_ramp.elements[1].color = (*top, 1)
    mp = nt.nodes.new('ShaderNodeMapRange')
    mp.inputs['From Min'].default_value = -1
    mp.inputs['From Max'].default_value = 1
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = strength
    nt.links.new(tc.outputs['Generated'], sep.inputs['Vector'])
    nt.links.new(sep.outputs['Z'], mp.inputs['Value'])
    nt.links.new(mp.outputs['Result'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])
    return w


def studio(floor_col=(0.32, 0.3, 0.28)):
    import mats3 as M
    world()
    bpy.ops.mesh.primitive_plane_add(size=40)
    fl = bpy.context.active_object
    fl.name = 'Floor'
    fl.data.materials.append(M.simple('StudioFloor', floor_col, 0.8))
    light('SUN', 'Key', (-4, -6, 7), (0, 0, 1), 4.2, (1.0, 0.9, 0.78), angle=R(4))
    light('AREA', 'Fill', (5, -5, 2.5), (0, 0, 1.2), 380, (0.75, 0.85, 1.0), size=5)
    light('AREA', 'Rim', (2, 5, 4), (0, 0, 1.5), 650, (1.0, 0.92, 0.82), size=3)


def camera(loc, target, lens=50, portrait=True, ortho=None):
    cd = bpy.data.cameras.new('Cam')
    cd.lens = lens
    cd.sensor_fit = 'VERTICAL' if portrait else 'HORIZONTAL'
    cd.sensor_height = 24
    cd.sensor_width = 36
    if ortho:
        cd.type = 'ORTHO'
        cd.ortho_scale = ortho
    c = bpy.data.objects.new('Cam', cd)
    L.link(c)
    c.location = loc
    aim(c, target)
    bpy.context.scene.camera = c
    return c


def eevee(w, h, samples=32):
    s = bpy.context.scene
    s.render.engine = 'BLENDER_EEVEE'
    s.render.resolution_x = w
    s.render.resolution_y = h
    s.render.resolution_percentage = 100
    e = s.eevee
    e.taa_render_samples = samples
    e.use_raytracing = True
    e.use_shadows = True
    e.shadow_ray_count = 2
    e.shadow_step_count = 8
    e.use_fast_gi = True
    try:
        s.view_settings.view_transform = 'AgX'
        s.view_settings.look = 'AgX - Medium High Contrast'
    except Exception as ex:
        print('view transform', ex)
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGB'


def shoot(path):
    s = bpy.context.scene
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)

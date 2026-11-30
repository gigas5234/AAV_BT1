"""ROYAL WORKSHOP — the courtyard: cobbles, castle wall + gate, towers, banners,
trees, far mountains, sky, and the workshop props that give the place a reason."""
import math
import os
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler
import lib3 as L
from lib3 import R, E
import mats3 as M
from knight3 import prim, ell, shell, _tube

HERE = os.path.dirname(os.path.abspath(__file__))


# ── ground ─────────────────────────────────────────────────────────────────────
def cobbles(x0, x1, y0, y1, holes=(), seed=11, size=(0.2, 0.145), name='Cobbles'):
    rng = np.random.default_rng(seed)
    bm = bmesh.new()
    rnd = []
    y = y0
    row = 0
    while y < y1:
        d = rng.uniform(size[1] * 0.85, size[1] * 1.15)
        x = x0 - rng.uniform(0, size[0])
        while x < x1:
            w = rng.uniform(size[0] * 0.7, size[0] * 1.3)
            cx, cy = x + w / 2, y + d / 2
            if not any(a <= cx <= b and c <= cy <= e for a, b, c, e in holes):
                hz = rng.uniform(0.045, 0.07)
                mat = (Matrix.Translation((cx, cy, hz / 2 - 0.012 + rng.uniform(-0.006, 0.006)))
                       @ Matrix.Rotation(rng.uniform(-0.07, 0.07), 4, 'Z')
                       @ Matrix.Rotation(rng.uniform(-0.04, 0.04), 4, 'X')
                       @ Matrix.Diagonal((w - 0.028, d - 0.026, hz, 1)))
                r = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
                rnd.extend([rng.uniform()] * len(r['verts']))
            x += w
        y += d
        row += 1
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = L.obj(name, me, M.stone_blocks('Cobble', (0.13, 0.105, 0.08), (0.26, 0.21, 0.155), moss=0.8, edge=1.18))
    L.set_point_attr(me, 'rand', np.array(rnd))
    b = o.modifiers.new('bev', 'BEVEL')
    b.width = 0.02
    b.segments = 2
    L.apply_mods(o)
    L.smooth_shade(o.data)
    L.curvature_attr(o, smooth=1)
    o.modifiers.new('wn', 'WEIGHTED_NORMAL')
    return o


def ground():
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 4, -0.005))
    g = bpy.context.active_object
    g.name = 'Dirt'
    g.scale = (40, 60, 1)
    g.data.materials.append(M.dirt())
    return g


# ── castle ─────────────────────────────────────────────────────────────────────
def wall(y=6.2, x0=-9.0, x1=9.0, h=3.3, th=0.8, gate_x=-2.3, gate_w=1.5, gate_h=2.35, moss=0.0):
    wm = M.wall_brick('WallStone', moss=moss)
    cm = M.stone_blocks('WallCap', (0.34, 0.26, 0.17), (0.45, 0.35, 0.24), haze=True)
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, y + th / 2, h / 2))
    w = bpy.context.active_object
    w.name = 'Wall'
    w.scale = (x1 - x0, th, h)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    w.data.materials.append(wm)
    # arch cutter
    bm = bmesh.new()
    pts = [(gate_x - gate_w / 2, 0), (gate_x - gate_w / 2, gate_h - gate_w / 2)]
    for i in range(1, 16):
        a = math.pi - math.pi * i / 16
        pts.append((gate_x + gate_w / 2 * math.cos(a), gate_h - gate_w / 2 + gate_w / 2 * math.sin(a)))
    pts += [(gate_x + gate_w / 2, gate_h - gate_w / 2), (gate_x + gate_w / 2, -0.2), (gate_x - gate_w / 2, -0.2)]
    vf = [bm.verts.new((x, y - 1, z)) for x, z in pts]
    vb = [bm.verts.new((x, y + th + 1, z)) for x, z in pts]
    n = len(pts)
    bm.faces.new(vf[::-1])
    bm.faces.new(vb)
    for i in range(n):
        bm.faces.new((vf[i], vf[(i + 1) % n], vb[(i + 1) % n], vb[i]))
    me = bpy.data.meshes.new('ArchCut')
    bm.to_mesh(me)
    bm.free()
    cut = L.obj('ArchCut', me)
    md = w.modifiers.new('arch', 'BOOLEAN')
    md.object = cut
    md.solver = 'EXACT'
    L.apply_mods(w)
    bpy.data.objects.remove(cut)
    L.curvature_attr(w)
    # arch voussoirs (a ring of cut stones) + dark passage + doors
    rng = np.random.default_rng(5)
    bm = bmesh.new()
    rnd = []
    nv = 13
    for i in range(nv):
        a0 = math.pi * i / nv
        a1 = math.pi * (i + 1) / nv
        am = (a0 + a1) / 2
        r0, r1 = gate_w / 2, gate_w / 2 + 0.22
        cx = gate_x + (r0 + r1) / 2 * math.cos(am)
        cz = gate_h - gate_w / 2 + (r0 + r1) / 2 * math.sin(am)
        mat = (Matrix.Translation((cx, y - 0.03, cz)) @ Matrix.Rotation(-am + math.pi / 2, 4, 'Y')
               @ Matrix.Diagonal((r1 - r0, 0.12, (a1 - a0) * (r0 + r1) / 2 - 0.012, 1)))
        r = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
        rnd.extend([rng.uniform()] * len(r['verts']))
    for side in (-1, 1):
        for k in range(4):
            zc = 0.22 + k * 0.42
            mat = Matrix.Translation((gate_x + side * (gate_w / 2 + 0.12), y - 0.03, zc)) @ Matrix.Diagonal(
                (0.24, 0.12, 0.4, 1))
            r = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
            rnd.extend([rng.uniform()] * len(r['verts']))
    me = bpy.data.meshes.new('Voussoirs')
    bm.to_mesh(me)
    bm.free()
    vo = L.obj('Voussoirs', me, cm)
    L.set_point_attr(me, 'rand', np.array(rnd))
    b = vo.modifiers.new('bev', 'BEVEL')
    b.width = 0.02
    b.segments = 2
    L.apply_mods(vo)
    L.curvature_attr(vo)
    # doors: vertical planks, iron bands (slightly ajar on the right)
    dw = M.wood('DoorWood', (0.16, 0.085, 0.04), haze=True)
    iron = M.iron()
    for side in (-1, 1):
        dp = L.empty(f'DoorP{side}', (gate_x + side * gate_w / 2, y + 0.35, 0), rot=(0, 0, R(-16) if side > 0 else 0))
        for k in range(4):
            px = -side * (0.09 + 0.185 * k)
            ht = gate_h - 0.02 - max(0.0, (abs(px) - gate_w / 2 + gate_w / 2) * 0)
            prim('cube', f'Plank{side}{k}', dw, dp, loc=(px, 0, ht / 2), scale=(0.088, 0.04, ht / 2), size=2,
                 bevel=0.006)
        for zb in (0.4, 1.5):
            prim('cube', f'DoorBand{side}{zb}', iron, dp, loc=(-side * gate_w / 4, -0.045, zb),
                 scale=(gate_w / 4 - 0.02, 0.01, 0.035), size=2, bevel=0.004)
    dark = M.simple('Passage', (0.02, 0.018, 0.016), 0.9)
    prim('cube', 'Passage', dark, None, loc=(gate_x, y + th - 0.05, gate_h / 2), scale=(gate_w / 2, 0.04, gate_h / 2),
         size=2)
    # crenellations + a string course
    prim('cube', 'WallCourse', cm, None, loc=((x0 + x1) / 2, y - 0.04, h - 0.04), scale=((x1 - x0) / 2, 0.08, 0.06),
         size=2, bevel=0.015)
    bm = bmesh.new()
    rnd = []
    x = x0 + 0.2
    while x < x1:
        mat = Matrix.Translation((x, y + 0.2, h + 0.26)) @ Matrix.Diagonal((0.46, 0.42, 0.52, 1))
        r = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
        rnd.extend([rng.uniform()] * len(r['verts']))
        x += 0.78
    me = bpy.data.meshes.new('Merlons')
    bm.to_mesh(me)
    bm.free()
    mo = L.obj('Merlons', me, cm)
    L.set_point_attr(me, 'rand', np.array(rnd))
    b = mo.modifiers.new('bev', 'BEVEL')
    b.width = 0.025
    b.segments = 2
    L.apply_mods(mo)
    L.curvature_attr(mo)
    return w


def tower(name, x, y, r, h, roof_h, seed=1):
    wm = M.wall_brick(name + 'Stone', cyl=r, brick=(0.5, 0.26))
    prim('cylinder', name, wm, None, loc=(x, y, h / 2), radius=r, depth=h, vertices=64)
    cm = M.stone_blocks('WallCap', (0.34, 0.26, 0.17), (0.45, 0.35, 0.24), haze=True)
    prim('cylinder', name + 'Corbel', cm, None, loc=(x, y, h - 0.1), radius=r + 0.14, depth=0.24, vertices=64,
         bevel=0.03)
    roof = M.roof_slate(radius=r * 1.25)
    prim('cone', name + 'Roof', roof, None, loc=(x, y, h + roof_h / 2 - 0.05), radius1=r * 1.28, radius2=0.03,
         depth=roof_h, vertices=64)
    g = M.gold()
    ell(name + 'Finial', (0.09, 0.09, 0.09), g, None, loc=(x, y, h + roof_h))
    prim('cylinder', name + 'Spire', g, None, loc=(x, y, h + roof_h + 0.3), radius=0.018, depth=0.55, vertices=12)
    # windows: dark arched slits facing the camera
    dark = M.simple('Window', (0.012, 0.011, 0.012), 0.6)
    for k, (zz, ang) in enumerate(((h * 0.45, -95), (h * 0.72, -75), (h * 0.72, -118))):
        a = R(ang)
        prim('cube', f'{name}Win{k}', dark, None, loc=(x + r * math.cos(a) * 0.99, y + r * math.sin(a) * 0.99, zz),
             rot=(0, 0, a + R(90)), scale=(0.1, 0.03, 0.22), size=2)
    # pennant on the spire
    pen = L.empty(name + 'PennantP', (x, y, h + roof_h + 0.5))
    return pen


def banner_mesh(name, w, h, nx=14, ny=40):
    """Grid with UVs and a swallowtail bottom; weight group 'wind' grows toward the bottom."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    verts = {}
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx, j / ny
            verts[i, j] = bm.verts.new(((u - 0.5) * w, 0, -v * h))
    notch = 0.2
    for j in range(ny):
        for i in range(nx):
            u, v = (i + 0.5) / nx, (j + 0.5) / ny
            # swallowtail: remove the triangle between the two tails
            if v > 1 - notch and abs(u - 0.5) < (v - (1 - notch)) / notch * 0.5:
                continue
            f = bm.faces.new((verts[i, j], verts[i + 1, j], verts[i + 1, j + 1], verts[i, j + 1]))
            for lp in f.loops:
                co = lp.vert.co
                lp[uvl].uv = (co.x / w + 0.5, 1 + co.z / h)
    for v in [v for v in bm.verts if not v.link_faces]:
        bm.verts.remove(v)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def banner(name, loc, w=0.78, h=2.3, phase=0.0):
    m = M.banner('Banner', os.path.join(HERE, 'tex', 'banner_emblem.png'))
    me = banner_mesh(name, w, h)
    o = L.obj(name, me, m)
    o.location = loc
    L.smooth_shade(me)
    vg = o.vertex_groups.new(name='wind')
    for v in me.vertices:
        vg.add([v.index], min(1.0, (-v.co.z / h) ** 1.2 + 0.05), 'REPLACE')
    tx = bpy.data.textures.new(name + 'Wind', 'CLOUDS')
    tx.noise_scale = 0.9
    tx.noise_depth = 2
    drv = L.empty(name + 'WindDrv', (loc[0] + phase, loc[1], loc[2]))
    md = o.modifiers.new('wind', 'DISPLACE')
    md.texture = tx
    md.texture_coords = 'OBJECT'
    md.texture_coords_object = drv
    md.direction = 'Y'
    md.strength = 0.16
    md.mid_level = 0.5
    md.vertex_group = 'wind'
    sol = o.modifiers.new('sol', 'SOLIDIFY')
    sol.thickness = 0.012
    sub = o.modifiers.new('sub', 'SUBSURF')
    sub.levels = 1
    sub.render_levels = 1
    # pole + gold caps
    wood = M.wood('PoleWood', (0.12, 0.065, 0.03), haze=True)
    g = M.gold()
    prim('cylinder', name + 'Pole', wood, None, loc=(loc[0], loc[1] - 0.02, loc[2] + 0.03), rot=(0, R(90), 0),
         radius=0.025, depth=w + 0.2, vertices=16)
    for s in (-1, 1):
        ell(name + f'PoleCap{s}', (0.04, 0.04, 0.04), g, None, loc=(loc[0] + s * (w / 2 + 0.1), loc[1] - 0.02,
                                                                   loc[2] + 0.03))
    return o, drv


def animate_wind(drv, frames=270, speed=(0.5, 0.0, 0.9)):
    p0 = Vector(drv.location)
    for f in (0, frames):
        drv.location = p0 + Vector(speed) * (f / 30.0)
        drv.keyframe_insert('location', frame=f)
    L.linearize(drv)


# ── vegetation ─────────────────────────────────────────────────────────────────
def canopy(name, center, radius, n=9, seed=2, m=None, squash=0.85):
    rng = np.random.default_rng(seed)
    el = []
    c = Vector(center)
    for i in range(n):
        d = Vector(rng.normal(0, 1, 3)).normalized() * radius * rng.uniform(0.2, 0.75)
        d.z *= squash
        r = radius * rng.uniform(0.4, 0.62)
        el.append(E(c + d, (r, r, r * squash), s=2.0))
    el.append(E(c, (radius * 0.7, radius * 0.7, radius * 0.62), s=2.0))
    me = L.metaball(name, el, radius * 0.06)
    o = L.obj(name, me, m or M.foliage())
    # leafy clumps: random bumps
    co = L.co_get(me)
    nr = L.normals_get(me)
    pts = co[rng.choice(len(co), size=min(len(co), 140), replace=False)]
    disp = np.zeros(len(co))
    for p in pts:
        d2 = ((co - p) ** 2).sum(1) / (radius * 0.18) ** 2
        disp = np.maximum(disp, np.exp(-d2) * radius * 0.08)
    L.co_set(me, co + nr * disp[:, None])
    L.smooth_shade(me)
    return o


def tree(name, x, y, h=3.2, r=1.0, seed=3, leaf=None):
    bark = M.wood('Bark', (0.09, 0.06, 0.04), haze=True)
    prim('cone', name + 'Trunk', bark, None, loc=(x, y, h * 0.32), radius1=0.16 * r, radius2=0.07 * r,
         depth=h * 0.66, vertices=16)
    return canopy(name + 'Crown', (x, y, h * 0.7), r, 10, seed, leaf)


def bush(name, x, y, r=0.45, seed=4, leaf=None):
    return canopy(name, (x, y, r * 0.6), r, 6, seed, leaf, squash=0.75)


def ivy(name, x, y, z, w, h, seed=6, leaf=None):
    rng = np.random.default_rng(seed)
    el = []
    for i in range(int(w * h * 14)):
        px = x + rng.uniform(-w / 2, w / 2)
        pz = z + rng.uniform(0, h) * rng.uniform(0.3, 1.0)
        r = rng.uniform(0.08, 0.16)
        el.append(E((px, y - 0.02, pz), (r, r * 0.45, r), s=2.0))
    me = L.metaball(name, el, 0.03)
    o = L.obj(name, me, leaf or M.foliage('Ivy', (0.04, 0.11, 0.025), (0.12, 0.25, 0.04)))
    L.smooth_shade(me)
    return o


def mountains(y=70, seed=9):
    rng = np.random.default_rng(seed)
    nx, ny = 120, 20
    bm = bmesh.new()
    W, D = 260, 40
    grid = {}
    xs = np.linspace(-W / 2, W / 2, nx)
    ph = rng.uniform(0, 6, 4)
    for j in range(ny):
        for i, x in enumerate(xs):
            v = j / (ny - 1)
            hgt = (9 + 7 * np.sin(x * 0.035 + ph[0]) + 4 * np.sin(x * 0.09 + ph[1]) + 2 * np.sin(x * 0.21 + ph[2])
                   + 1.2 * np.sin(x * 0.5 + ph[3]))
            hgt *= np.sin(np.pi * v) ** 0.6
            grid[i, j] = bm.verts.new((x, y + (v - 0.5) * D, max(0, hgt) - 1))
    for j in range(ny - 1):
        for i in range(nx - 1):
            bm.faces.new((grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]))
    me = bpy.data.meshes.new('Mountains')
    bm.to_mesh(me)
    bm.free()
    L.smooth_shade(me)
    return L.obj('Mountains', me, M.far('MountainFar', (0.2, 0.3, 0.32), dens=0.025, mx=0.78))


def keep(x=1.6, y=24):
    """A distant keep silhouette (hazy), so the kingdom continues past the wall."""
    st = M.far('KeepFar', (0.55, 0.5, 0.45), dens=0.03, mx=0.62)
    roof = M.far('KeepRoofFar', (0.06, 0.12, 0.35), dens=0.03, mx=0.62)
    prim('cube', 'Keep', st, None, loc=(x, y, 4.0), scale=(1.6, 1.4, 4.0), size=2)
    prim('cone', 'KeepRoof', roof, None, loc=(x, y, 9.2), radius1=2.0, radius2=0.05, depth=2.6, vertices=4,
         rot=(0, 0, R(45)))
    for s in (-1, 1):
        prim('cylinder', f'KeepTurret{s}', st, None, loc=(x + s * 1.7, y - 1.3, 5.2), radius=0.55, depth=10.4,
             vertices=24)
        prim('cone', f'KeepTurretRoof{s}', roof, None, loc=(x + s * 1.7, y - 1.3, 11.2), radius1=0.72,
             radius2=0.02, depth=1.8, vertices=24)


# ── sky ────────────────────────────────────────────────────────────────────────
def sky(zenith=(0.16, 0.34, 0.78), horizon=(0.72, 0.8, 0.88), ground=(0.32, 0.29, 0.25), strength=1.0,
        clouds=0.55, sun_dir=(-0.5, -0.6, 0.62), warm=(1.0, 0.85, 0.6), cam_strength=0.95):
    w = bpy.data.worlds.new('Sky')
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputWorld')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    # Generated on the world = view direction
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (*ground, 1)
    cr.elements[1].position = 1.0
    cr.elements[1].color = (*zenith, 1)
    e = cr.elements.new(0.5)
    e.color = (*horizon, 1)
    e2 = cr.elements.new(0.47)
    e2.color = (*[x * 0.85 for x in horizon], 1)
    e3 = cr.elements.new(0.62)
    e3.color = (*[(a + b) / 2 for a, b in zip(horizon, zenith)], 1)
    mp = nt.nodes.new('ShaderNodeMapRange')
    mp.inputs['From Min'].default_value = -1
    mp.inputs['From Max'].default_value = 1
    nt.links.new(sep.outputs['Z'], mp.inputs['Value'])
    nt.links.new(mp.outputs['Result'], ramp.inputs['Fac'])
    # painted clouds: stretched noise on the dome, only above the horizon
    mapn = nt.nodes.new('ShaderNodeMapping')
    mapn.inputs['Scale'].default_value = (1.0, 1.0, 3.2)
    nt.links.new(tc.outputs['Generated'], mapn.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 2.2
    nz.inputs['Detail'].default_value = 6
    nz.inputs['Roughness'].default_value = 0.55
    nt.links.new(mapn.outputs['Vector'], nz.inputs['Vector'])
    cm = nt.nodes.new('ShaderNodeMapRange')
    cm.inputs['From Min'].default_value = 0.52
    cm.inputs['From Max'].default_value = 0.72
    nt.links.new(nz.outputs['Fac'], cm.inputs['Value'])
    hm = nt.nodes.new('ShaderNodeMapRange')
    hm.inputs['From Min'].default_value = 0.03
    hm.inputs['From Max'].default_value = 0.25
    nt.links.new(sep.outputs['Z'], hm.inputs['Value'])
    cf = nt.nodes.new('ShaderNodeMath')
    cf.operation = 'MULTIPLY'
    nt.links.new(cm.outputs['Result'], cf.inputs[0])
    nt.links.new(hm.outputs['Result'], cf.inputs[1])
    cf2 = nt.nodes.new('ShaderNodeMath')
    cf2.operation = 'MULTIPLY'
    cf2.inputs[1].default_value = clouds
    nt.links.new(cf.outputs[0], cf2.inputs[0])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    nt.links.new(cf2.outputs[0], mix.inputs[0])
    nt.links.new(ramp.outputs['Color'], mix.inputs[6])
    mix.inputs[7].default_value = (1.0, 0.97, 0.92, 1)
    bg = nt.nodes.new('ShaderNodeBackground')
    lp = nt.nodes.new('ShaderNodeLightPath')
    sm = nt.nodes.new('ShaderNodeMix')
    sm.data_type = 'FLOAT'
    nt.links.new(lp.outputs['Is Camera Ray'], sm.inputs[0])
    sm.inputs[2].default_value = strength
    sm.inputs[3].default_value = cam_strength
    nt.links.new(sm.outputs[0], bg.inputs['Strength'])
    nt.links.new(mix.outputs[2], bg.inputs['Color'])
    nt.links.new(bg.outputs[0], out.inputs['Surface'])
    return w


# ── workshop props ─────────────────────────────────────────────────────────────
def crate(name, loc, size=0.5, rz=0.0, m=None):
    m = m or M.wood('CrateWood', (0.24, 0.13, 0.06))
    md = M.wood('CrateFrame', (0.14, 0.075, 0.035))
    iron = M.iron()
    root = L.empty(name, loc, rot=(0, 0, rz))
    s = size / 2
    prim('cube', name + 'Box', m, root, loc=(0, 0, s), scale=(s * 0.97, s * 0.97, s * 0.97), size=2, bevel=0.01)
    for sx in (-1, 1):
        for sy in (-1, 1):
            prim('cube', f'{name}Post{sx}{sy}', md, root, loc=(sx * (s - 0.03), sy * (s - 0.03), s),
                 scale=(0.035, 0.035, s), size=2, bevel=0.008)
    for z in (0.04, size - 0.04):
        for sy in (-1, 1):
            prim('cube', f'{name}RailX{z}{sy}', md, root, loc=(0, sy * (s - 0.02), z), scale=(s, 0.025, 0.035), size=2,
                 bevel=0.006)
        for sx in (-1, 1):
            prim('cube', f'{name}RailY{z}{sx}', md, root, loc=(sx * (s - 0.02), 0, z), scale=(0.025, s, 0.035), size=2,
                 bevel=0.006)
    prim('cube', name + 'Diag', md, root, loc=(0, -s - 0.005, s), rot=(0, R(45), 0), scale=(s * 1.25, 0.02, 0.03),
         size=2, bevel=0.006)
    return root


def barrel(name, loc, r=0.26, h=0.62):
    w = M.wood('BarrelWood', (0.22, 0.12, 0.055))
    iron = M.iron()
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=32, location=(loc[0], loc[1], loc[2] + h / 2))
    o = bpy.context.active_object
    o.name = name
    me = o.data
    co = L.co_get(me)
    zz = co[:, 2] / (h / 2)
    k = 1 + 0.14 * (1 - zz ** 2)
    co[:, 0] *= k
    co[:, 1] *= k
    L.co_set(me, co)
    o.data.materials.append(w)
    sub = o.modifiers.new('sub', 'SUBSURF')
    sub.levels = 2
    L.apply_mods(o)
    L.smooth_shade(o.data)
    L.curvature_attr(o)
    for zb in (0.12, 0.5, 0.88):
        rr = r * (1 + 0.14 * (1 - (2 * zb - 1) ** 2)) + 0.006
        prim('torus', f'{name}Hoop{zb}', iron, None, loc=(loc[0], loc[1], loc[2] + h * zb), major_radius=rr,
             minor_radius=0.012, major_segments=40, minor_segments=8)
    return o


def rope_coil(name, loc, r=0.22, turns=5):
    rope = M.simple('Rope', (0.36, 0.28, 0.17), 0.85)
    pts = []
    for i in range(turns * 24):
        a = i / 24 * 2 * math.pi
        rr = r - 0.025 * (i // 24) * 0.4
        pts.append((loc[0] + rr * math.cos(a), loc[1] + rr * math.sin(a), loc[2] + 0.025 + 0.03 * (i / 24)))
    return _tube(name, pts, 0.022, rope, None)


def workbench(name, loc, rz=0.0):
    w = M.wood('BenchWood', (0.2, 0.11, 0.05), haze=True)
    root = L.empty(name, loc, rot=(0, 0, rz))
    prim('cube', name + 'Top', w, root, loc=(0, 0, 0.72), scale=(0.9, 0.32, 0.04), size=2, bevel=0.01)
    for sx in (-1, 1):
        for sy in (-1, 1):
            prim('cube', f'{name}Leg{sx}{sy}', w, root, loc=(sx * 0.8, sy * 0.24, 0.35), scale=(0.04, 0.04, 0.35),
                 size=2, bevel=0.006)
    prim('cube', name + 'Shelf', w, root, loc=(0, 0, 0.18), scale=(0.82, 0.26, 0.02), size=2, bevel=0.006)
    iron = M.iron()
    # tools: mallet, chisel, a gold offcut
    prim('cylinder', name + 'MalletHead', M.wood('MalletWood', (0.3, 0.17, 0.08)), root, loc=(-0.4, -0.05, 0.82),
         rot=(0, R(90), R(20)), radius=0.06, depth=0.18, vertices=20, bevel=0.01)
    prim('cylinder', name + 'MalletHandle', w, root, loc=(-0.25, -0.1, 0.78), rot=(0, R(90), R(-60)), radius=0.015,
         depth=0.34, vertices=12)
    prim('cube', name + 'Chisel', iron, root, loc=(0.2, -0.12, 0.765), rot=(0, 0, R(30)), scale=(0.12, 0.012, 0.006),
         size=2, bevel=0.002)
    prim('cube', name + 'Offcut', M.gold(), root, loc=(0.5, 0.05, 0.79), rot=(0, 0, R(-15)),
         scale=(0.09, 0.05, 0.03), size=2, bevel=0.008)
    return root


def mallet(name, loc, rz=0.0):
    w = M.wood('MalletWood', (0.3, 0.17, 0.08))
    root = L.empty(name, loc, rot=(0, 0, rz))
    prim('cylinder', name + 'Head', w, root, loc=(0, 0, 0.07), rot=(R(90), 0, 0), radius=0.07, depth=0.2,
         vertices=20, bevel=0.012)
    prim('cylinder', name + 'Handle', M.wood('PoleWood', (0.12, 0.065, 0.03)), root, loc=(0.2, 0, 0.03),
         rot=(0, R(84), 0), radius=0.018, depth=0.42, vertices=12)
    return root


def grass_tufts(name, region, n=60, seed=8, h=0.12):
    rng = np.random.default_rng(seed)
    bm = bmesh.new()
    x0, x1, y0, y1 = region
    for i in range(n):
        cx, cy = rng.uniform(x0, x1), rng.uniform(y0, y1)
        for k in range(7):
            a = rng.uniform(0, 2 * math.pi)
            lean = rng.uniform(0.1, 0.5)
            hh = h * rng.uniform(0.6, 1.3)
            base = Vector((cx + 0.02 * math.cos(a), cy + 0.02 * math.sin(a), 0))
            tip = base + Vector((math.cos(a) * lean * hh, math.sin(a) * lean * hh, hh))
            side = Vector((-math.sin(a), math.cos(a), 0)) * 0.008
            v = [bm.verts.new(base - side), bm.verts.new(base + side), bm.verts.new(tip)]
            bm.faces.new(v)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    g = M.foliage('Grass', (0.07, 0.16, 0.03), (0.25, 0.4, 0.08), haze=False)
    o = L.obj(name, me, g)
    return o

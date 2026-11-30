"""Monument props: AAV letters (antique gold), stone pedestal + bronze plaque,
the crown, and the workshop catapult (winch, torsion skein, release pin)."""
import math
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler
import lib3 as L
from lib3 import R
import mats3 as M
from knight3 import prim, ell, shell, _tube

FONT = 'C:/Windows/Fonts/palab.ttf'          # Palatino Linotype Bold
CAP = 1.0


def _text_mesh(name, body, size, extrude, bevel, spacing=1.0, res=4):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    cu.size = size
    cu.extrude = extrude
    cu.bevel_depth = bevel
    cu.bevel_resolution = res
    cu.align_x = 'CENTER'
    cu.align_y = 'BOTTOM_BASELINE'
    cu.space_character = spacing
    cu.resolution_u = 10
    o = bpy.data.objects.new(name, cu)
    L.link(o)
    o.rotation_euler = (R(90), 0, 0)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o)
    # bake the stand-up rotation into the mesh
    me.transform(Matrix.Rotation(R(90), 4, 'X'))
    return me


def _finish_hard(o, remesh=None):
    """Clean shading for extruded text: weighted normals + curvature for painted edges."""
    if remesh:
        L.voxel_remesh(o, remesh)
    me = o.data
    L.smooth_shade(me)
    md = o.modifiers.new('wn', 'WEIGHTED_NORMAL')
    md.keep_sharp = True
    md.weight = 100
    L.curvature_attr(o, smooth=1)
    return o


def letter(ch, name, m):
    """base (bottom centre on the pedestal) → tip (front-bottom edge) → spin (centre) → mesh."""
    me = _text_mesh(name + '_m', ch, 1.0, 0.11, 0.016, res=4)
    co = L.co_get(me)
    mn, mx = co.min(0), co.max(0)
    s = CAP / (mx[2] - mn[2])
    co = (co - np.array([(mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mn[2]])) * s
    L.co_set(me, co)
    w = (mx[0] - mn[0]) * s
    d = (mx[1] - mn[1]) * s
    base = L.empty(name, (0, 0, 0))
    tip = L.empty(name + '_tip', (0, -d / 2, 0), base)
    spin = L.empty(name + '_spin', (0, d / 2, CAP / 2), tip)
    o = L.obj(name + '_mesh', me, m, spin)
    o.location = (0, 0, -CAP / 2)
    _finish_hard(o)
    return {'base': base, 'tip': tip, 'spin': spin, 'mesh': o, 'w': w, 'd': d}


# ── stone pedestal with the bronze plaque ──────────────────────────────────────
def pedestal(width, depth=1.25, height=0.46, front_y=-0.28, m_stone=None):
    """Cut-stone monument base: two courses of ashlar blocks + an overhanging cap slab."""
    m_stone = m_stone or M.stone_blocks('Pedestal', (0.36, 0.33, 0.29), (0.5, 0.46, 0.4), edge=1.3)
    bm = bmesh.new()
    rnd = []
    rng = np.random.default_rng(3)
    cy = front_y + depth / 2

    def block(cx, cy_, cz, sx, sy, sz, rz=0.0):
        mat = Matrix.Translation((cx, cy_, cz)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Diagonal((sx, sy, sz, 1))
        r = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
        v = rng.uniform()
        rnd.extend([v] * len(r['verts']))

    # plinth foot
    block(0, cy, 0.04, width + 0.16, depth + 0.16, 0.08)
    # two courses of blocks
    courses = [(0.08, 0.17), (0.25, 0.17)]
    for ci, (z0, h) in enumerate(courses):
        x = -width / 2
        k = 0
        lens = []
        while x < width / 2 - 1e-6:
            bl = min(rng.uniform(0.55, 0.85) if (k + ci) % 2 else rng.uniform(0.4, 0.6), width / 2 - x)
            lens.append((x, bl))
            x += bl
            k += 1
        for x0, bl in lens:
            gap = 0.012
            block(x0 + bl / 2, cy, z0 + h / 2, bl - gap, depth - 0.02, h - gap)
    # cap slab
    block(0, cy, height - 0.025, width + 0.1, depth + 0.1, 0.05)
    me = bpy.data.meshes.new('Pedestal')
    bm.to_mesh(me)
    bm.free()
    o = L.obj('Pedestal', me, m_stone)
    L.set_point_attr(me, 'rand', np.array(rnd))
    b = o.modifiers.new('bev', 'BEVEL')
    b.width = 0.018
    b.segments = 3
    L.apply_mods(o)
    L.smooth_shade(o.data)
    wn = o.modifiers.new('wn', 'WEIGHTED_NORMAL')
    L.curvature_attr(o, smooth=1)
    return o, height, front_y


def plaque(front_y, z, m_frame, m_enamel, m_text, width=2.1, height=0.27):
    """Bronze plaque bolted to the pedestal: pivot on its left bracket (for the crooked start)."""
    root = L.empty('Plaque', (-width / 2 + 0.06, front_y - 0.005, z + height / 2 - 0.03))
    rp = root.location.copy()

    def W(v):
        return Vector(v) - rp
    # back plate + raised beveled frame
    prim('cube', 'PlaqueFrame', m_frame, root, loc=W((0, front_y - 0.02, z)), scale=(width / 2, 0.018, height / 2),
         bevel=0.012, size=2)
    prim('cube', 'PlaqueField', m_enamel, root, loc=W((0, front_y - 0.04, z)),
         scale=(width / 2 - 0.05, 0.004, height / 2 - 0.045), bevel=0.004, size=2)
    for sx in (-1, 1):
        for sz in (-1, 1):
            ell(f'PlaqueRivet{sx}{sz}', (0.016, 0.01, 0.016), m_frame, root,
                loc=W((sx * (width / 2 - 0.028), front_y - 0.042, z + sz * (height / 2 - 0.028))))
    me = _text_mesh('PlaqueText', 'KINGDOM 1974', 0.15, 0.008, 0.0035, spacing=1.32, res=3)
    co = L.co_get(me)
    mn, mx = co.min(0), co.max(0)
    co = co - np.array([(mn[0] + mx[0]) / 2, mx[1], (mn[2] + mx[2]) / 2])
    L.co_set(me, co)
    t = L.obj('PlaqueText', me, m_text, root)
    t.location = W((0, front_y - 0.043, z))
    _finish_hard(t)
    return root


# ── crown ──────────────────────────────────────────────────────────────────────
def crown(scale=1.0):
    g = M.gold()
    root = L.empty('Crown', (0, 0, 0))
    c = L.empty('CrownBody', (0, 0, 0), root)
    r, h = 0.25, 0.13
    prim('cylinder', 'CrownBand', g, c, loc=(0, 0, h / 2), radius=r, depth=h, vertices=64, bevel=0.01)
    prim('torus', 'CrownRimLow', g, c, loc=(0, 0, 0.012), major_radius=r + 0.004, minor_radius=0.017,
         major_segments=64, minor_segments=10)
    prim('torus', 'CrownRimTop', g, c, loc=(0, 0, h), major_radius=r + 0.002, minor_radius=0.013, major_segments=64,
         minor_segments=10)
    velvet = M.cloth('Velvet', (0.02, 0.05, 0.22), (0.004, 0.01, 0.05), sheen=1.0, weave=900)
    ell('CrownCap', (r * 0.9, r * 0.9, r * 0.44), velvet, c, loc=(0, 0, h - 0.02), seg=32)
    ruby = M.simple('Ruby', (0.32, 0.008, 0.03), 0.06, coat=1.0)
    sapph = M.simple('Sapphire', (0.012, 0.05, 0.3), 0.06, coat=1.0)
    pearl = M.simple('Pearl', (0.75, 0.72, 0.66), 0.25, coat=0.6)
    n = 6
    for i in range(n):
        a = 2 * math.pi * i / n - math.pi / 2
        x, y = r * math.cos(a), r * math.sin(a)
        p = L.empty(f'CrownPt{i}', (x, y, h), c, rot=(0, 0, a + math.pi / 2))
        prim('cone', f'CrownSpike{i}', g, p, loc=(0, 0, 0.09), rot=(R(-7), 0, 0), radius1=0.058, radius2=0.012,
             depth=0.2, vertices=24, bevel=0.004)
        ell(f'CrownPearl{i}', (0.026, 0.026, 0.026), pearl, p, loc=(0, 0.012, 0.2))
        gm = ruby if i % 2 == 0 else sapph
        prim('cylinder', f'CrownSet{i}', g, p, loc=(0, -0.012, -h / 2 + 0.004), rot=(R(90), 0, 0), radius=0.04,
             depth=0.012, vertices=24, bevel=0.003)
        ell(f'CrownGem{i}', (0.03, 0.016, 0.034), gm, p, loc=(0, -0.022, -h / 2 + 0.004))
    ell('CrownOrb', (0.045, 0.045, 0.045), g, c, loc=(0, 0, h + r * 0.44 - 0.01))
    prim('cylinder', 'CrownCrossV', g, c, loc=(0, 0, h + r * 0.44 + 0.07), radius=0.011, depth=0.1, vertices=16)
    prim('cylinder', 'CrownCrossH', g, c, loc=(0, 0, h + r * 0.44 + 0.08), rot=(0, R(90), 0), radius=0.011,
         depth=0.065, vertices=16)
    root.scale = (scale,) * 3
    return {'root': root, 'body': c}


# ── catapult ───────────────────────────────────────────────────────────────────
def catapult(loc, rot_z, scale=1.0):
    """Pivots: root; arm (rot x: 0 = cocked, ~R(100) = fired); crank (winch handle, rot x);
    pin (release pin, loc). Local frame: the arm throws toward +Y."""
    w = M.wood('CatWood', (0.26, 0.14, 0.065))
    wd = M.wood('CatWoodDark', (0.15, 0.08, 0.038))
    iron = M.iron()
    rope = M.simple('Rope', (0.36, 0.28, 0.17), 0.85)
    leather = M.leather('CatLeather', (0.09, 0.045, 0.02))
    root = L.empty('Catapult', loc, rot=(0, 0, rot_z))
    Lh, Wd = 0.95, 0.5
    for s in (-1, 1):
        prim('cube', f'CatRail{s}', w, root, loc=(s * Wd / 2, 0, 0.13), scale=(0.035, Lh / 2, 0.035), size=2,
             bevel=0.008)
        for e in (-1, 1):
            wh = L.empty(f'CatWheelP{s}{e}', (s * (Wd / 2 + 0.06), e * Lh * 0.36, 0.11), root)
            prim('cylinder', f'CatWheel{s}{e}', wd, wh, rot=(0, R(90), 0), radius=0.11, depth=0.045, vertices=32,
                 bevel=0.008)
            prim('torus', f'CatTyre{s}{e}', iron, wh, rot=(0, R(90), 0), major_radius=0.108, minor_radius=0.012,
                 major_segments=32, minor_segments=8)
            prim('cylinder', f'CatHub{s}{e}', iron, wh, rot=(0, R(90), 0), radius=0.03, depth=0.07, vertices=16)
        prim('cube', f'CatUpA{s}', w, root, loc=(s * Wd / 2, -0.1, 0.36), rot=(R(-18), 0, 0),
             scale=(0.032, 0.032, 0.25), size=2, bevel=0.006)
        prim('cube', f'CatUpB{s}', w, root, loc=(s * Wd / 2, 0.1, 0.36), rot=(R(18), 0, 0),
             scale=(0.032, 0.032, 0.25), size=2, bevel=0.006)
        for kz in (0.2, 0.5):
            prim('cube', f'CatBand{s}{kz}', iron, root, loc=(s * Wd / 2, 0.0, kz + 0.06),
                 scale=(0.04, 0.12, 0.012), size=2, bevel=0.003)
    for e in (-1, 1):
        prim('cube', f'CatCross{e}', w, root, loc=(0, e * Lh * 0.46, 0.13), scale=(Wd / 2 + 0.035, 0.035, 0.035),
             size=2, bevel=0.008)
    # padded stop bar (the arm slams into it)
    prim('cube', 'CatStop', w, root, loc=(0, 0.15, 0.7), scale=(Wd / 2 + 0.04, 0.035, 0.035), size=2, bevel=0.008)
    prim('cylinder', 'CatPad', leather, root, loc=(0, 0.11, 0.7), rot=(0, R(90), 0), radius=0.045, depth=0.2,
         vertices=24, bevel=0.01)
    # torsion skein around the axle
    prim('cylinder', 'CatAxle', iron, root, loc=(0, 0, 0.6), rot=(0, R(90), 0), radius=0.02, depth=Wd + 0.1,
         vertices=16)
    for i in range(7):
        prim('torus', f'CatSkein{i}', rope, root, loc=(-0.15 + 0.05 * i, 0, 0.6), rot=(0, R(90), 0),
             major_radius=0.045, minor_radius=0.014, major_segments=20, minor_segments=8)
    arm = L.empty('CatArm', (0, 0, 0.6), root)
    prim('cube', 'CatArmBeam', w, arm, loc=(0, -0.36, 0.0), scale=(0.03, 0.42, 0.028), size=2, bevel=0.007)
    cup = L.empty('CatCup', (0, -0.78, 0.05), arm)
    bowl = shell('CatBowl', 0.13, -1.0, 0.0, wd, cup, loc=(0, 0, 0.04), scale=(1, 1, 0.6), thick=0.02)
    prim('torus', 'CatBowlRim', iron, cup, loc=(0, 0, 0.04), major_radius=0.13, minor_radius=0.008,
         major_segments=32, minor_segments=8)
    # winch at the back + crank
    for s in (-1, 1):
        prim('cube', f'CatWinchPost{s}', w, root, loc=(s * (Wd / 2 - 0.02), 0.4, 0.26), scale=(0.03, 0.03, 0.12),
             size=2, bevel=0.005)
    prim('cylinder', 'CatDrum', wd, root, loc=(0, 0.4, 0.34), rot=(0, R(90), 0), radius=0.045, depth=Wd - 0.1,
         vertices=24, bevel=0.006)
    for i in range(5):
        prim('torus', f'CatDrumRope{i}', rope, root, loc=(-0.08 + 0.04 * i, 0.4, 0.34), rot=(0, R(90), 0),
             major_radius=0.048, minor_radius=0.01, major_segments=20, minor_segments=8)
    crank = L.empty('CatCrank', (Wd / 2 + 0.04, 0.4, 0.34), root)
    prim('cube', 'CatCrankArm', iron, crank, loc=(0.0, 0, 0.07), scale=(0.012, 0.012, 0.08), size=2, bevel=0.003)
    prim('cylinder', 'CatCrankGrip', wd, crank, loc=(0.04, 0, 0.14), rot=(0, R(90), 0), radius=0.014, depth=0.08,
         vertices=12)
    # release pin + lanyard ring
    pin = L.empty('CatPin', (0, -0.1, 0.27), root)
    prim('cylinder', 'CatPinM', iron, pin, rot=(0, R(90), 0), radius=0.014, depth=0.16, vertices=12)
    prim('torus', 'CatPinRing', iron, pin, loc=(0.1, 0, 0), rot=(R(90), 0, 0), major_radius=0.025,
         minor_radius=0.006, major_segments=16, minor_segments=6)
    root.scale = (scale,) * 3
    tension = _rope_curve('CatRope', rope, 0.009)
    return {'root': root, 'arm': arm, 'cup': cup, 'crank': crank, 'pin': pin, 'rope': tension}


def _rope_curve(name, m, r, n=5):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = r
    cu.bevel_resolution = 3
    sp = cu.splines.new('NURBS')
    sp.points.add(n - 1)
    for i, p in enumerate(sp.points):
        p.co = (0, 0, i * 0.1, 1)
    sp.use_endpoint_u = True
    sp.order_u = 3
    sp.resolution_u = 16
    o = bpy.data.objects.new(name, cu)
    L.link(o)
    o.data.materials.append(m)
    return o


def set_curve(o, pts, frame=None):
    sp = o.data.splines[0]
    for p, q in zip(sp.points, pts):
        p.co = (q[0], q[1], q[2], 1)
        if frame is not None:
            p.keyframe_insert('co', frame=frame)

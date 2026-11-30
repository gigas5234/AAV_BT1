"""The bear, rebuilt: one organic, skinned body (no stacked balls).

Bear-local space: faces -Y, Z up, feet at Z=0, about 2.45 tall standing.
Expression controls (pivots): lidL/lidR (upper eyelids), lowL/lowR, browL/browR,
eyeL/eyeR (gaze), jaw, earL/earR. Body: hips, body, neck, head, arm/fore/paw L R,
leg/foot L R.
"""
import math
import bpy
import numpy as np
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree
import lib3 as L
from lib3 import E, R
import mats3 as M

SWAP = {'armL': 'armR', 'armR': 'armL', 'foreL': 'foreR', 'foreR': 'foreL', 'pawL': 'pawR', 'pawR': 'pawL',
        'legL': 'legR', 'legR': 'legL', 'footL': 'footR', 'footR': 'footL', 'browL': 'browR', 'browR': 'browL',
        'earL': 'earR', 'earR': 'earL'}

FUR_COLORS = {
    'back': (0.042, 0.021, 0.0095), 'body': (0.07, 0.036, 0.016), 'belly': (0.095, 0.052, 0.024),
    'ruff': (0.08, 0.042, 0.019), 'head': (0.075, 0.04, 0.018), 'cheek': (0.105, 0.06, 0.029),
    'brow': (0.03, 0.016, 0.008), 'ear': (0.048, 0.026, 0.013), 'earin': (0.14, 0.085, 0.05),
    'muzzle': (0.28, 0.175, 0.088), 'chin': (0.12, 0.072, 0.036), 'paw': (0.03, 0.018, 0.01),
    'eyering': (0.04, 0.022, 0.011),
}
FUR_LAYERS = {
    'locks': dict(spacing=0.1, L=0.3, W=0.085, A=0.04, jit=0.3, soft=8.0, floor=0.1, shape='shingle'),
    'coarse': dict(spacing=0.058, L=0.16, W=0.05, A=0.018, jit=0.3, soft=8.0, floor=0.15, shape='shingle'),
    'medium': dict(spacing=0.038, L=0.09, W=0.03, A=0.009, jit=0.25, soft=8.0, floor=0.15, shape='shingle'),
    'fine': dict(spacing=0.024, L=0.045, W=0.016, A=0.0025, jit=0.2, soft=6.0, floor=0.3, shape='shingle'),
}
FUR_MAP = {
    'body': [('coarse', 1.0)], 'back': [('coarse', 0.9), ('locks', 0.6)],
    'ruff': [('locks', 1.3), ('coarse', 0.5)], 'belly': [('coarse', 0.85)],
    'head': [('medium', 1.0)], 'cheek': [('locks', 0.95), ('coarse', 0.4)], 'brow': [('medium', 1.2)],
    'ear': [('medium', 0.6)], 'earin': [('fine', 0.4)], 'paw': [('medium', 0.6)], 'muzzle': [('fine', 0.8)],
    'chin': [('fine', 1.0)], 'eyering': [('fine', 0.3)],
}


def _along(a, b):
    """Rotation matrix whose Z axis points from a to b."""
    d = (Vector(b) - Vector(a)).normalized()
    return Vector((0, 0, 1)).rotation_difference(d).to_matrix()


def limb(a, b, ra, rb, n, bone, reg, fam, s=2.0, sq=1.0):
    """Elements along a segment (z axis of each ellipsoid along the limb)."""
    out = []
    rot = _along(a, b)
    a, b = Vector(a), Vector(b)
    seglen = (b - a).length
    for i in range(n):
        u = (i + 0.5) / n
        r = ra + (rb - ra) * u
        e = E(a.lerp(b, u), (r, r * sq, max(r, seglen / n * 0.75)), bone=bone, reg=reg,
              flow=tuple(b - a), s=s, fam=fam)
        e.rot = rot
        e.size = e.ax / L._k(s)
        out.append(e)
    return out


def elements():
    el = []
    # ── torso + head (one family: fuses naturally into the neck) ─────────────
    el += [
        E((0, 0.08, 0.95), (0.40, 0.36, 0.33), bone='hips', reg='body', flow=(0, 0.3, -1)),
        E((0, -0.05, 1.2), (0.45, 0.39, 0.38), bone='body', reg='belly', flow=(0, -0.1, -1)),
        E((0, -0.11, 1.48), (0.46, 0.37, 0.32), bone='body', reg='belly', flow=(0, -0.2, -1)),
        E((0, 0.16, 1.36), (0.41, 0.3, 0.42), bone='body', reg='back', flow=(0, 0.5, -1)),
        E((0, 0.12, 1.7), (0.4, 0.29, 0.24), bone='body', reg='back', flow=(0, 0.8, -0.5)),
        E((0.35, -0.04, 1.6), (0.24, 0.26, 0.24), bone='body', reg='back', flow=(0.3, 0.2, -1)),
        E((0, -0.18, 1.8), (0.31, 0.28, 0.24), bone='neck', reg='ruff', flow=(0, 0.5, -1)),
        E((0.19, -0.15, 1.79), (0.18, 0.2, 0.2), bone='neck', reg='ruff', flow=(0.7, 0.3, -0.7)),
        E((0, -0.32, 1.78), (0.2, 0.16, 0.16), bone='neck', reg='ruff', flow=(0, -0.2, -1)),     # throat
        E((0, 0.43, 0.9), (0.07, 0.06, 0.07), bone='hips', reg='body', flow=(0, 0.5, -1)),         # tail
        # head — grizzly skull: broad cheeks, sloping brow, long muzzle, small side-set ears
        E((0, -0.28, 2.1), (0.3, 0.27, 0.215), bone='head', reg='head', flow=(0, 1, 0.3)),
        E((0, -0.15, 2.06), (0.27, 0.24, 0.22), bone='head', reg='head', flow=(0, 1, -0.4)),
        E((0, -0.46, 2.15), (0.18, 0.13, 0.085), bone='head', reg='head', flow=(0, 1, 0.6)),       # brow slope
        E((0.22, -0.34, 1.99), (0.165, 0.17, 0.15), bone='head', reg='cheek', flow=(1, 0.7, -0.4)),
        E((0.13, -0.53, 2.188), (0.08, 0.05, 0.034), bone='browL', reg='brow', flow=(1, 0.5, 0.4), s=2.8),
        E((0, -0.6, 2.055), (0.108, 0.19, 0.078), bone='head', reg='muzzle', flow=(0, 1, 0.3)),    # bridge
        E((0, -0.66, 2.014), (0.125, 0.15, 0.056), bone='head', reg='muzzle', flow=(0, 1, -0.2)),    # upper lip
        E((0.075, -0.63, 1.998), (0.07, 0.11, 0.046), bone='head', reg='muzzle', flow=(0.4, 1, -0.4)),
        E((0, -0.74, 2.02), (0.085, 0.07, 0.062), bone='head', reg='muzzle', flow=(0, 1, 0)),      # tip
        E((0.13, -0.5, 2.115), (0.07, 0.05, 0.062), bone='head', reg='eyering', flow=(1, 0.5, 0)),
        # ears
        E((0.27, -0.13, 2.27), (0.072, 0.04, 0.066), rot=(0, 0, -28), bone='earL', reg='ear',
          flow=(0.3, 0, 1), s=2.4),
        E((0.265, -0.165, 2.28), (0.045, 0.02, 0.042), rot=(0, 0, -28), bone='earL', reg='earin',
          flow=(0, 0, 1), s=2.4),
        # carving
        E((0.13, -0.555, 2.12), (0.052, 0.05, 0.048), bone='head', reg='head', neg=True, s=2.5),    # eye socket
        E((0.268, -0.18, 2.29), (0.042, 0.026, 0.042), rot=(0, 0, -28), bone='earL', reg='ear', neg=True,
          s=2.5),
    ]
    el = L.sym(el, SWAP)
    for e in el:
        e.fam = 'body'
    # ── lower jaw: its own family, so the mouth is a real opening ──────────
    jaw = [E((0, -0.6, 1.884), (0.096, 0.155, 0.038), bone='jaw', reg='chin', flow=(0, 1, -0.3), fam='jaw'),
           E((0, -0.5, 1.88), (0.12, 0.12, 0.055), bone='jaw', reg='chin', flow=(0, 0.6, -1), fam='jaw'),
           E((0, -0.4, 1.9), (0.13, 0.1, 0.06), bone='head', reg='chin', flow=(0, 0.6, -1), fam='jaw', w=0.6)]
    el += jaw
    el_body_done = True
    # ── arms (A-pose, own families) ─────────────────────────────────────────
    for s, side in ((1, 'L'), (-1, 'R')):
        J = Vector((s * 0.5, -0.05, 1.6))
        d1 = Vector((s * math.sin(R(24)), -0.08, -math.cos(R(24)))).normalized()
        Eb = J + d1 * 0.44
        d2 = Vector((s * math.sin(R(14)), -0.24, -math.cos(R(14)))).normalized()
        W = Eb + d2 * 0.4
        fam = 'arm' + side
        el += [E(J + d1 * 0.06, (0.2, 0.21, 0.2), bone='arm' + side, reg='body', flow=tuple(d1), fam=fam)]
        el += limb(J + d1 * 0.08, Eb, 0.175, 0.15, 3, 'arm' + side, 'body', fam)
        el += limb(Eb, W, 0.15, 0.135, 3, 'fore' + side, 'body', fam)
        pc = W + d2 * 0.1 + Vector((0, -0.04, 0))
        el += [E(pc, (0.165, 0.155, 0.13), bone='paw' + side, reg='paw', flow=tuple(d2), fam=fam)]
        for i, dx in enumerate((-0.09, -0.03, 0.03, 0.09)):
            tc = pc + Vector((dx * s * -1, -0.1, -0.07 + 0.012 * (1 - abs(dx) / 0.09)))
            el += [E(tc, (0.045, 0.05, 0.042), bone='paw' + side, reg='paw', flow=(0, -1, -0.3), fam=fam, s=2.6)]
    # ── legs ────────────────────────────────────────────────────────────────
    for s, side in ((1, 'L'), (-1, 'R')):
        H = Vector((s * 0.25, 0.06, 0.88))
        K = Vector((s * 0.27, 0.0, 0.47))
        A = Vector((s * 0.27, 0.08, 0.13))
        fam = 'leg' + side
        el += [E(H.lerp(K, 0.4), (0.23, 0.25, 0.3), bone='leg' + side, reg='body', flow=(0, 0.2, -1), fam=fam)]
        el += limb(K, A, 0.17, 0.14, 2, 'leg' + side, 'body', fam)
        el += [E((s * 0.27, -0.1, 0.072), (0.155, 0.25, 0.075), bone='foot' + side, reg='paw', flow=(0, -1, 0),
                 fam=fam)]
    return el


def _pivots(parent):
    P = {}
    root = P['root'] = parent
    P['hips'] = L.empty('B_hips', (0, 0.06, 0.9), root)
    P['body'] = L.empty('B_body', (0, -0.06, 0.3), P['hips'])
    P['neck'] = L.empty('B_neck', (0, -0.12, 0.55), P['body'])
    P['head'] = L.empty('B_head', (0, -0.1, 0.23), P['neck'])
    hw = Vector((0, -0.22, 1.98))
    P['jaw'] = L.empty('B_jaw', Vector((0, -0.36, 1.97)) - hw, P['head'])
    for s, side in ((1, 'L'), (-1, 'R')):
        P['brow' + side] = L.empty('B_brow' + side, Vector((s * 0.13, -0.53, 2.19)) - hw, P['head'])
        P['ear' + side] = L.empty('B_ear' + side, Vector((s * 0.25, -0.12, 2.2)) - hw, P['head'])
        J = Vector((s * 0.5, -0.05, 1.6))
        d1 = Vector((s * math.sin(R(24)), -0.08, -math.cos(R(24)))).normalized()
        Eb = J + d1 * 0.44
        d2 = Vector((s * math.sin(R(14)), -0.24, -math.cos(R(14)))).normalized()
        W = Eb + d2 * 0.4
        body_w = Vector((0, 0.0, 1.2))
        P['arm' + side] = L.empty('B_arm' + side, J - body_w, P['body'])
        P['fore' + side] = L.empty('B_fore' + side, Eb - J, P['arm' + side])
        P['paw' + side] = L.empty('B_paw' + side, W - Eb, P['fore' + side])
        H = Vector((s * 0.25, 0.06, 0.88))
        A = Vector((s * 0.27, 0.08, 0.13))
        P['leg' + side] = L.empty('B_leg' + side, H, root)
        P['foot' + side] = L.empty('B_foot' + side, A - H, P['leg' + side])
    return P


def build(name='Bear', res=0.012, voxel=0.0105, fur_on=True):
    el = elements()
    fams = {}
    for e in el:
        fams.setdefault(e.fam, []).append(e)
    meshes = [L.metaball(f'{name}_{f}', es, res) for f, es in fams.items()]
    me = L.join_meshes(name + '_mesh', meshes)
    for m in meshes:
        bpy.data.meshes.remove(m)
    o = L.obj(name + '_skin', me)
    L.voxel_remesh(o, voxel)
    L.fillet_junctions(o.data, [e for e in el if e.fam != 'jaw'], 'fam', 0.55, 14)
    L.laplacian(o.data, 0.35, 2)
    o.data.update()
    # colour + fur
    L.region_color(o, el, FUR_COLORS, 'base_col')
    if fur_on:
        L.fur(o, el, FUR_LAYERS, FUR_MAP, seed=1974)
    L.smooth_shade(o.data)
    o.data.materials.append(M.fur_mat())

    root = L.empty(name + '_root', (0, 0, 0), size=0.2)
    P = _pivots(root)
    bpy.context.view_layer.update()

    # eyes: place on the actual surface (ray from the front)
    dg = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(o, dg)
    eye_r = 0.054
    for s, side in ((1, 'L'), (-1, 'R')):
        x, z = s * 0.13, 2.12
        hit, nrm, _, _ = bvh.ray_cast(Vector((x, -2.0, z)), Vector((0, 1, 0)))
        y = hit.y + eye_r * 0.62 if hit else -0.5
        c = Vector((x, y, z))
        head_w = P['head'].matrix_world.translation
        ep = P['eye' + side] = L.empty(f'{name}_eye{side}', c - head_w, P['head'])
        _eyeball(f'{name}_eyeball{side}', eye_r, ep)
        lp = P['lid' + side] = L.empty(f'{name}_lid{side}', c - head_w, P['head'])
        _lid(f'{name}_lidm{side}', eye_r * 1.06, lp, upper=True)
        lw = P['low' + side] = L.empty(f'{name}_low{side}', c - head_w, P['head'])
        _lid(f'{name}_lowm{side}', eye_r * 1.05, lw, upper=False)

    # nose (rigid on the head)
    hit, _, _, _ = bvh.ray_cast(Vector((0, -2.0, 2.035)), Vector((0, 1, 0)))
    ny = hit.y if hit else -0.75
    nose_el = [E((0, ny - 0.005, 2.035), (0.078, 0.05, 0.05), s=2.4),
               E((0, ny + 0.01, 2.07), (0.066, 0.05, 0.035), s=2.4),
               E((0, ny + 0.0, 2.0), (0.03, 0.04, 0.03), s=2.4),
               E((0.033, ny - 0.045, 2.03), (0.02, 0.025, 0.013), neg=True, s=3.0),
               E((-0.033, ny - 0.045, 2.03), (0.02, 0.025, 0.013), neg=True, s=3.0)]
    nme = L.metaball(name + '_nose', nose_el, 0.006)
    hw = P['head'].matrix_world.translation
    nose = L.obj(name + '_nose', nme, M.bear_nose(), P['head'])
    nose.matrix_parent_inverse = Matrix.Translation(-hw)
    L.smooth_shade(nme)
    L.laplacian(nme, 0.5, 3)

    # mouth interior, tongue, teeth
    mouth = M.simple('MouthIn', (0.12, 0.02, 0.025), 0.5)
    tongue = M.simple('Tongue', (0.55, 0.16, 0.17), 0.4, sss=0.3)
    tooth = M.simple('Tooth', (0.72, 0.66, 0.52), 0.35, sss=0.1)
    _ell(name + '_cavity', (0, -0.56, 1.935), (0.085, 0.17, 0.045), mouth, P['head'])
    _ell(name + '_tongue', (0, -0.6, 1.915), (0.065, 0.12, 0.022), tongue, P['jaw'])
    for s in (1, -1):
        _cone(name + f'_fangU{s}', (s * 0.065, -0.72, 1.955), 0.011, 0.028, (R(180), 0, 0), tooth, P['head'])

    # claws (rigid on the paws), the old Bear Trap shackle on the right wrist
    claw = M.painted_hard('Claw', (0.05, 0.04, 0.032), (0.42, 0.37, 0.3), (0.015, 0.012, 0.01), rough=0.4)
    cmesh = _claw_mesh()
    for s, side in ((1, 'L'), (-1, 'R')):
        pw = P['paw' + side].matrix_world.translation
        J = Vector((s * 0.5, -0.05, 1.6))
        d1 = Vector((s * math.sin(R(24)), -0.08, -math.cos(R(24)))).normalized()
        Eb = J + d1 * 0.44
        d2 = Vector((s * math.sin(R(14)), -0.24, -math.cos(R(14)))).normalized()
        W = Eb + d2 * 0.4
        pc = W + d2 * 0.1 + Vector((0, -0.04, 0))
        for i, dx in enumerate((-0.09, -0.03, 0.03, 0.09)):
            tc = pc + Vector((dx * s * -1, -0.14, -0.09 + 0.012 * (1 - abs(dx) / 0.09)))
            c = L.obj(f'{name}_claw{side}{i}', cmesh, claw, P['paw' + side])
            c.location = tc - pw
            c.rotation_euler = (R(-35), 0, 0)
    iron = M.iron()
    fw = P['foreR'].matrix_world.translation
    J = Vector((-0.5, -0.05, 1.6))
    d1 = Vector((-math.sin(R(24)), -0.08, -math.cos(R(24)))).normalized()
    Eb = J + d1 * 0.44
    d2 = Vector((-math.sin(R(14)), -0.24, -math.cos(R(14)))).normalized()
    cuff_c = Eb + d2 * 0.3
    bpy.ops.mesh.primitive_torus_add(major_radius=0.172, minor_radius=0.03, major_segments=40, minor_segments=10)
    cuff = bpy.context.active_object
    cuff.name = name + '_cuff'
    cuff.data.materials.append(iron)
    cuff.parent = P['foreR']
    cuff.location = cuff_c - fw
    cuff.rotation_euler = Vector((0, 0, 1)).rotation_difference(d2).to_euler()
    cuff.scale = (1, 1, 1.6)
    L.apply_mods(cuff)
    for i in range(3):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.04, minor_radius=0.012, major_segments=20, minor_segments=8)
        lk = bpy.context.active_object
        lk.name = f'{name}_link{i}'
        lk.data.materials.append(iron)
        lk.parent = P['foreR']
        lk.location = cuff_c - fw + Vector((-0.12 - 0.055 * i, 0.06, -0.04 - 0.05 * i))
        lk.rotation_euler = (R(90 * (i % 2)), R(30), R(20))
    for ob in (cuff,):
        L.curvature_attr(ob)

    # rig + skin
    bones = {k: v for k, v in P.items() if k in (
        'hips', 'body', 'neck', 'head', 'jaw', 'browL', 'browR', 'earL', 'earR', 'armL', 'foreL', 'pawL',
        'armR', 'foreR', 'pawR', 'legL', 'footL', 'legR', 'footR')}
    ao = L.make_rig(name + '_rig', bones)
    L.skin(o, ao, el, power=2.4, grow=1.5)
    P['skin'] = o
    P['rig'] = ao
    return P


def _ell(name, c, ax, m, parent):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=32, ring_count=16)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(m)
    L.smooth_shade(o.data)
    bpy.context.view_layer.update()
    pw = parent.matrix_world.translation
    o.parent = parent
    o.location = Vector(c) - pw
    o.scale = ax
    return o


def _cone(name, c, r, h, rot, m, parent):
    bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=0.0, depth=h, vertices=12)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(m)
    L.smooth_shade(o.data)
    pw = parent.matrix_world.translation
    o.parent = parent
    o.location = Vector(c) - pw
    o.rotation_euler = rot
    return o


def _claw_mesh():
    """A curved, tapered claw along -Y bending down."""
    import bmesh
    bm = bmesh.new()
    rings = []
    n, segs = 8, 7
    for i in range(segs + 1):
        u = i / segs
        r = 0.016 * (1 - u) ** 0.8 + 0.0015
        y = -0.07 * u
        z = -0.035 * u * u
        ring = [bm.verts.new((r * math.cos(2 * math.pi * k / n), y, z + r * 0.8 * math.sin(2 * math.pi * k / n)))
                for k in range(n)]
        rings.append(ring)
    for i in range(segs):
        for k in range(n):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % n], rings[i + 1][(k + 1) % n], rings[i + 1][k]))
    bm.faces.new(rings[0][::-1])
    me = bpy.data.meshes.new('Claw')
    bm.to_mesh(me)
    bm.free()
    L.smooth_shade(me)
    o = bpy.data.objects.new('tmpclaw', me)
    L.link(o)
    L.curvature_attr(o)
    bpy.data.objects.remove(o)
    return me


def _eyeball(name, r, parent):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=48, ring_count=24)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(M.eye('BearEye', iris=(0.30, 0.13, 0.035), iris_edge=(0.03, 0.012, 0.005),
                                  pupil_r=0.34, iris_r=0.66, white=(0.55, 0.48, 0.4)))
    L.smooth_shade(o.data)
    o.parent = parent
    o.location = (0, 0, 0)
    return o


def _lid(name, r, parent, upper=True):
    """Upper lid: a half shell (z>0) that rotates forward/down over the eye about local X.
    rot.x = 0 → lid top half covers the upper half of the eye (half-closed)."""
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=r)
    lim = 0.0 if upper else -0.45 * r
    for v in list(bm.verts):
        if (upper and v.co.z < -0.002) or (not upper and (v.co.z > lim or v.co.y > 0.2 * r)):
            bm.verts.remove(v)
    # thicken: solidify via modifier later
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    L.smooth_shade(me)
    lidmat = M.simple('BearLid', (0.028, 0.015, 0.008), 0.75)
    o = L.obj(name, me, lidmat, parent)
    md = o.modifiers.new('sol', 'SOLIDIFY')
    md.thickness = r * 0.1
    md.offset = 1.0
    sub = o.modifiers.new('sub', 'SUBSURF')
    sub.levels = 1
    sub.render_levels = 1
    return o


# ── expression controls ────────────────────────────────────────────────────────
def lid_angle(openness):
    """openness 1 = wide open, 0.45 = the bored half-lid (edge at the pupil top), 0 = closed."""
    return float(np.radians(np.interp(openness, [0, 0.2, 0.45, 0.65, 1.0], [78, 40, 2, -18, -48])))


def face(P, lidL=0.55, lidR=0.55, browL=0.0, browR=0.0, tiltL=0.0, tiltR=0.0, gaze=(0.0, 0.0), jaw=0.0,
         ears=0.0, frame=None):
    """Set (and optionally key) the facial pivots. brow: +raise / -lower (units), tilt: radians
    (+ = inner end down = cross), gaze: (yaw, pitch) radians (+pitch = down)."""
    if 'rest' not in P:
        P['rest'] = {k: tuple(v.location) for k, v in P.items() if hasattr(v, 'location')}
    rest = P['rest']
    sets = []
    for side, op, br, tl in (('L', lidL, browL, tiltL), ('R', lidR, browR, tiltR)):
        s = 1 if side == 'L' else -1
        sets.append((P['lid' + side], dict(rot=(lid_angle(op), 0, 0))))
        sets.append((P['low' + side], dict(rot=(R(-8) + R(10) * (1 - op), 0, 0))))
        x, y, z = rest['brow' + side]
        sets.append((P['brow' + side], dict(loc=(x, y - 0.25 * max(br, 0), z + br), rot=(0, tl * s, 0))))
        sets.append((P['eye' + side], dict(rot=(gaze[1], 0, gaze[0]))))
        sets.append((P['ear' + side], dict(rot=(ears, 0, 0))))
    sets.append((P['jaw'], dict(rot=(jaw - R(9), 0, 0))))
    for o, kw in sets:
        if 'loc' in kw:
            o.location = kw['loc']
        if 'rot' in kw:
            o.rotation_euler = kw['rot']
        if frame is not None:
            if 'loc' in kw:
                o.keyframe_insert('location', frame=frame)
            if 'rot' in kw:
                o.keyframe_insert('rotation_euler', frame=frame)


EXPR = {
    'bored': dict(lidL=0.42, lidR=0.42, browL=-0.004, browR=-0.004),
    'notice': dict(lidL=0.92, lidR=0.92, browL=0.03, browR=0.03, gaze=(R(-12), R(6)), ears=R(-8)),
    'look_down': dict(lidL=0.5, lidR=0.5, browL=0.006, browR=0.006, gaze=(0, R(24))),
    'annoyed': dict(lidL=0.36, lidR=0.5, browL=-0.022, browR=0.012, tiltL=R(10), tiltR=R(-6), gaze=(R(10), R(8)),
                    ears=R(14)),
    'yawn': dict(lidL=0.0, lidR=0.0, browL=0.024, browR=0.024, jaw=R(27), ears=R(18)),
    'content': dict(lidL=0.0, lidR=0.33, browL=0.004, browR=0.012, gaze=(R(-6), R(4)), jaw=R(2)),
}

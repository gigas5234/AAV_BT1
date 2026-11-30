"""Soldiers, rebuilt: stylised medieval knights (big head, small sturdy body), one
organic skinned body (tunic, sleeves, trousers, gloves, boots) + rigid matte armour.

Knight-local: faces -Y, Z up, feet at Z=0, about 1.0 tall (scaled ~0.62 in the scene).
Kinds:  'K1' steady infantry (kettle hat, breastplate, short cape)
        'K2' stocky infantry (crooked barbute, ginger moustache, round shield on his back)
        'K3' the young rope-hand (light skullcap with a feather, cape)
        'AR' the archer (blue hood + short cloak, leather jerkin, quiver; bow on his back)
"""
import math
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree
import lib3 as L
from lib3 import E, R
import mats3 as M

SWAP = {'armL': 'armR', 'armR': 'armL', 'foreL': 'foreR', 'foreR': 'foreL', 'handL': 'handR', 'handR': 'handL',
        'legL': 'legR', 'legR': 'legL', 'footL': 'footR', 'footR': 'footL'}
APOSE = 35.0


def arm_geo(s):
    J = Vector((s * 0.13, 0.0, 0.55))
    d1 = Vector((s * math.sin(R(APOSE)), 0.0, -math.cos(R(APOSE))))
    Eb = J + d1 * 0.13
    d2 = Vector((s * math.sin(R(APOSE - 6)), -0.18, -math.cos(R(APOSE - 6)))).normalized()
    W = Eb + d2 * 0.115
    return J, d1, Eb, d2, W


def leg_geo(s):
    return Vector((s * 0.062, 0.0, 0.33)), Vector((s * 0.066, -0.005, 0.18)), Vector((s * 0.066, 0.0, 0.065))


def _cap(e, s):
    e.s = s
    e.size = e.ax / L._k(s)
    return e


def body_elements(kind, girth=1.0):
    g = girth
    el = []
    # torso: padded tunic (gambeson) + flared skirt
    el += [
        E((0, 0.0, 0.5), (0.14 * g, 0.112 * g, 0.105), bone='body', reg='cloth'),
        E((0, -0.008, 0.425), (0.132 * g, 0.108 * g, 0.08), bone='body', reg='cloth'),
        E((0, 0.0, 0.36), (0.126 * g, 0.1 * g, 0.06), bone='hips', reg='cloth'),
        E((0, 0.0, 0.3), (0.142 * g, 0.116 * g, 0.068), bone='hips', reg='skirt'),
        E((0, 0.0, 0.245), (0.15 * g, 0.122 * g, 0.04), bone='hips', reg='skirt'),
        E((0.115 * g, 0.0, 0.55), (0.062, 0.062, 0.056), bone='body', reg='cloth'),
        E((0, 0.0, 0.605), (0.052, 0.05, 0.04), bone='neck', reg='cloth'),
    ]
    el = L.sym(el, SWAP)
    for e in el:
        e.fam = 'body'
    for s, side in ((1, 'L'), (-1, 'R')):
        J, d1, Eb, d2, W = arm_geo(s)
        J = J + Vector((s * 0.01 * (g - 1) * 10, 0, 0))
        fam = 'arm' + side
        el += [E(J + d1 * 0.02, (0.052, 0.052, 0.05), bone='arm' + side, reg='cloth', fam=fam)]
        from bear3 import limb
        el += limb(J + d1 * 0.03, Eb, 0.044, 0.04, 2, 'arm' + side, 'cloth', fam)
        el += limb(Eb, W - d2 * 0.02, 0.04, 0.037, 2, 'fore' + side, 'cloth', fam)
        # glove: cuff + mitten + thumb (big work gloves for the infantry)
        gl = 1.15 if kind in ('K1', 'K2') else 1.0
        el += [E(W - d2 * 0.005, (0.043 * gl, 0.043 * gl, 0.022), bone='hand' + side, reg='leather', fam=fam)]
        hc = W + d2 * 0.045
        el += [E(hc, (0.04 * gl, 0.034 * gl, 0.048 * gl), bone='hand' + side, reg='leather', fam=fam)]
        el += [E(hc + Vector((-s * 0.01, -0.035, 0.015)), (0.016 * gl, 0.016 * gl, 0.026 * gl),
                 rot=(30, 0, 0), bone='hand' + side, reg='leather', fam=fam)]
        H, K, A = leg_geo(s)
        fam = 'leg' + side
        el += limb(H, K, 0.055 * g, 0.047, 2, 'leg' + side, 'pants', fam)
        el += limb(K, A, 0.047, 0.044, 2, 'foot' + side, 'boot', fam)
        el += [E((s * 0.066, -0.006, 0.15), (0.05, 0.05, 0.03), bone='foot' + side, reg='boot', fam=fam),   # cuff
               E((s * 0.066, -0.035, 0.032), (0.05, 0.078, 0.034), bone='foot' + side, reg='boot', fam=fam),
               E((s * 0.066, -0.09, 0.03), (0.042, 0.04, 0.028), bone='foot' + side, reg='boot', fam=fam)]
    return el


def head_elements(kind):
    el = [
        E((0, 0.0, 0.76), (0.158, 0.148, 0.148), bone='head', reg='skin'),
        E((0, -0.045, 0.7), (0.138, 0.11, 0.085), bone='head', reg='skin'),
        E((0.085, -0.1, 0.705), (0.05, 0.04, 0.04), bone='head', reg='cheek'),
        E((0, -0.105, 0.655), (0.06, 0.05, 0.035), bone='head', reg='skin'),        # chin
        E((0, -0.16, 0.728), (0.034, 0.03, 0.032), bone='head', reg='nose', s=2.6),
        E((0, -0.14, 0.75), (0.02, 0.03, 0.025), bone='head', reg='nose', s=2.6),
        E((0.155, 0.0, 0.735), (0.022, 0.034, 0.044), bone='head', reg='ear', s=2.6),
        E((0.058, -0.152, 0.765), (0.036, 0.022, 0.038), bone='head', reg='skin', neg=True, s=2.6),   # eye socket
    ]
    el = L.sym(el)
    for e in el:
        e.fam = 'head'
    return el


SKIN = {'skin': (0.5, 0.27, 0.17), 'cheek': (0.56, 0.22, 0.15), 'nose': (0.58, 0.25, 0.17), 'ear': (0.52, 0.24, 0.16)}


def palette():
    return {
        'blue': M.cloth('TunicBlue', (0.026, 0.07, 0.31), (0.006, 0.016, 0.085), rough=0.86),
        'blue_skin': M.cloth('TunicBlueSk', (0.026, 0.07, 0.31), (0.006, 0.016, 0.085), rough=0.86),
        'ivory': M.cloth('Ivory', (0.6, 0.52, 0.38), (0.25, 0.2, 0.13), sheen=0.4),
        'pants': M.cloth('Trousers', (0.07, 0.055, 0.045), (0.025, 0.018, 0.014), sheen=0.3),
        'leather': M.leather('Leather', (0.105, 0.052, 0.024)),
        'leather_dark': M.leather('LeatherDark', (0.07, 0.035, 0.018)),
        'boot': M.leather('Boot', (0.07, 0.036, 0.018)),
        'steel': M.steel(),
        'steel_dark': M.steel_dark(),
        'gold': M.gold(),
        'skin': M.skin(),
        'wood': M.wood(),
        'string': M.simple('String', (0.55, 0.48, 0.36), 0.8),
        'feather': M.simple('Feather', (0.75, 0.7, 0.6), 0.7, sheen=0.5),
        'hair_ginger': M.simple('HairGinger', (0.2, 0.06, 0.018), 0.85, sheen=0.5),
        'hair_brown': M.simple('HairBrown', (0.07, 0.035, 0.016), 0.7, sheen=0.6),
        'eye': M.eye('KnightEye', iris=(0.12, 0.06, 0.025), iris_edge=(0.02, 0.01, 0.005), pupil_r=0.42,
                     iris_r=0.72, white=(0.78, 0.76, 0.72)),
        'mouth': M.simple('MouthDark', (0.12, 0.025, 0.02), 0.6),
        'lid': M.simple('LidSkin', (0.46, 0.24, 0.15), 0.6, sss=0.2),
    }


REG_MAT = {'cloth': 'blue', 'skirt': 'blue', 'pants': 'pants', 'leather': 'leather', 'boot': 'boot'}


def _assign_faces(o, elems, regmat, slots):
    me = o.data
    n = len(me.polygons)
    c = np.empty(n * 3)
    me.polygons.foreach_get('center', c)
    c = c.reshape(-1, 3)
    regs = L.group_fields(elems, c, 'reg', grow=1.2)
    names, W = L.weights_from(regs, n, 1.0)
    best = np.array(names)[W.argmax(1)]
    idx = np.array([slots.index(regmat.get(b, slots[0])) for b in best], np.int32)
    me.polygons.foreach_set('material_index', idx)


def pleats(o, elems, region='skirt', k=11, amp=0.008):
    me = o.data
    co = L.co_get(me)
    nr = L.normals_get(me)
    regs = L.group_fields(elems, co, 'reg', grow=1.3)
    names, W = L.weights_from(regs, len(co), 2.0)
    if region not in names:
        return
    w = W[:, names.index(region)]
    w = np.clip((w - 0.3) / 0.5, 0, 1)
    ang = np.arctan2(co[:, 1], co[:, 0])
    low = np.clip((0.33 - co[:, 2]) / 0.1, 0, 1)
    d = amp * np.sin(ang * k + 0.6 * np.sin(ang * 3)) * w * low
    L.co_set(me, co + nr * d[:, None])


def shell(name, r, zmin, zmax, m, parent, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), thick=0.008, seg=40,
          ymax=None, ymin=None, bevel=True):
    """A thick spherical shell segment (armour plate / helmet / lid)."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    for v in list(bm.verts):
        z, y = v.co.z / r, v.co.y / r
        if z < zmin - 1e-4 or z > zmax + 1e-4 or (ymax is not None and y > ymax) or (ymin is not None and y < ymin):
            bm.verts.remove(v)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = L.obj(name, me, m, parent)
    o.location = loc
    o.scale = scale
    o.rotation_euler = rot
    md = o.modifiers.new('sol', 'SOLIDIFY')
    md.thickness = thick
    md.offset = -1
    if bevel:
        b = o.modifiers.new('bev', 'BEVEL')
        b.width = thick * 0.4
        b.segments = 2
        b.limit_method = 'ANGLE'
    sub = o.modifiers.new('sub', 'SUBSURF')
    sub.levels = 1
    sub.render_levels = 1
    L.smooth_shade(me)
    L.apply_mods(o)
    L.curvature_attr(o)
    return o


def prim(kind, name, m, parent, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), bevel=0.0, subd=0, **kw):
    getattr(bpy.ops.mesh, 'primitive_%s_add' % kind)(**kw)
    o = bpy.context.active_object
    o.name = name
    if m is not None:
        o.data.materials.append(m)
    o.parent = parent
    o.location = loc
    o.rotation_euler = rot
    o.scale = scale
    if bevel:
        b = o.modifiers.new('bev', 'BEVEL')
        b.width = bevel
        b.segments = 2
    if subd:
        s = o.modifiers.new('sub', 'SUBSURF')
        s.levels = subd
        s.render_levels = subd
    L.smooth_shade(o.data)
    L.apply_mods(o)
    if o.scale[0] != 1 or o.scale[1] != 1 or o.scale[2] != 1:
        pass
    L.curvature_attr(o)
    return o


def ell(name, ax, m, parent, loc=(0, 0, 0), rot=(0, 0, 0), seg=24):
    return prim('uv_sphere', name, m, parent, loc, rot, ax, segments=seg, ring_count=seg // 2, radius=1)


def _pivots(n, root, girth):
    P = {'root': root}
    P['hips'] = L.empty(f'{n}_hips', (0, 0, 0.34), root)
    P['body'] = L.empty(f'{n}_body', (0, 0, 0.08), P['hips'])
    P['neck'] = L.empty(f'{n}_neck', (0, 0, 0.18), P['body'])
    P['head'] = L.empty(f'{n}_head', (0, 0, 0.04), P['neck'])
    for s, side in ((1, 'L'), (-1, 'R')):
        J, d1, Eb, d2, W = arm_geo(s)
        J = J + Vector((s * 0.01 * (girth - 1) * 10, 0, 0))
        P['arm' + side] = L.empty(f'{n}_arm{side}', J - Vector((0, 0, 0.42)), P['body'])
        P['fore' + side] = L.empty(f'{n}_fore{side}', Eb - J, P['arm' + side])
        P['hand' + side] = L.empty(f'{n}_hand{side}', W - Eb, P['fore' + side])
        H, K, A = leg_geo(s)
        P['leg' + side] = L.empty(f'{n}_leg{side}', H, root)
        P['foot' + side] = L.empty(f'{n}_foot{side}', K - H, P['leg' + side])
    return P


def _wpos(o):
    bpy.context.view_layer.update()
    return o.matrix_world.translation.copy()


def _at(o, parent, world):
    """Parent o to parent keeping a rest world position (parent has identity rotation at rest)."""
    o.parent = parent
    o.location = Vector(world) - _wpos(parent)


def build(n, kind='K1', girth=1.0):
    pal = palette()
    root = L.empty(f'{n}_root', (0, 0, 0), size=0.1)
    P = _pivots(n, root, girth)
    # ── body (one skinned mesh, several cloth/leather materials) ────────────
    el = body_elements(kind, girth)
    fams = {}
    for e in el:
        fams.setdefault(e.fam, []).append(e)
    meshes = [L.metaball(f'{n}_{f}', es, 0.0065) for f, es in fams.items()]
    me = L.join_meshes(f'{n}_bodymesh', meshes)
    for m in meshes:
        bpy.data.meshes.remove(m)
    o = L.obj(f'{n}_body_skin', me)
    L.voxel_remesh(o, 0.0058)
    L.fillet_junctions(o.data, el, 'fam', 0.5, 10)
    L.laplacian(o.data, 0.3, 2)
    pleats(o, el, 'skirt', 13, 0.006)
    regmat = dict(REG_MAT)
    tunic = 'ivory' if kind == 'K3' else 'blue_skin'
    regmat.update({'cloth': tunic, 'skirt': 'blue_skin'})
    if kind == 'AR':
        regmat.update({'cloth': 'leather', 'skirt': 'leather'})
    slots = []
    for v in regmat.values():
        if v not in slots:
            slots.append(v)
    for sl in slots:
        o.data.materials.append(pal[sl])
    _assign_faces(o, el, regmat, slots)
    L.set_point_attr(o.data, 'rest', L.co_get(o.data))
    L.curvature_attr(o)
    L.smooth_shade(o.data)
    # ── head (skin) ──────────────────────────────────────────────────────────
    hel = head_elements(kind)
    hme = L.metaball(f'{n}_headmesh', hel, 0.005)
    ho = L.obj(f'{n}_head_skin', hme, pal['skin'])
    L.laplacian(hme, 0.3, 2)
    L.region_color(ho, hel, SKIN, 'base_col')
    L.smooth_shade(hme)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(ho, dg)
    hw = _wpos(P['head'])
    # eyes, lids, brows, mouth
    er = 0.034
    for s, side in ((1, 'L'), (-1, 'R')):
        x, z = s * 0.058, 0.765
        hit = bvh.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0)))[0]
        y = (hit.y if hit else -0.14) + er * 0.62
        ep = P['eye' + side] = L.empty(f'{n}_eye{side}', Vector((x, y, z)) - hw, P['head'])
        e = ell(f'{n}_eyeball{side}', (er, er, er * 1.15), pal['eye'], ep)
        lp = P['lid' + side] = L.empty(f'{n}_lid{side}', Vector((x, y, z)) - hw, P['head'])
        sh = shell(f'{n}_lidm{side}', er * 1.12, 0.0, 1.0, pal['lid'], lp, scale=(1, 1, 1.15), thick=0.003,
                   seg=24, bevel=False)
        bp = P['brow' + side] = L.empty(f'{n}_brow{side}', Vector((x * 1.04, y - 0.006, z + 0.04)) - hw, P['head'])
        hair = pal['hair_ginger'] if kind == 'K2' else pal['hair_brown']
        ell(f'{n}_browm{side}', (0.04, 0.014, 0.0135), hair, bp, rot=(0, R(-10) * s, 0), seg=16)
    hit = bvh.ray_cast(Vector((0, -1, 0.675)), Vector((0, 1, 0)))[0]
    my = (hit.y if hit else -0.12) + 0.004
    mp = P['mouth'] = L.empty(f'{n}_mouth', Vector((0, my, 0.675)) - hw, P['head'])
    ell(f'{n}_mouthm', (0.03, 0.01, 0.009), pal['mouth'], mp, seg=16)
    if kind == 'K2':      # big ginger moustache
        for s in (1, -1):
            ell(f'{n}_stache{s}', (0.045, 0.018, 0.016), pal['hair_ginger'], P['head'],
                loc=Vector((s * 0.036, my - 0.012, 0.698)) - hw, rot=(0, R(-24) * s, R(14) * s), seg=16)
    # ── armour & kit (rigid on pivots) ───────────────────────────────────────
    st, gd = pal['steel'], pal['gold']
    bw = _wpos(P['body'])
    hpw = _wpos(P['hips'])
    if kind in ('K1', 'K2'):
        # breastplate: a shell over the chest
        bp = shell(f'{n}_breast', 0.15 * girth, -0.35, 0.65, st, P['body'], loc=Vector((0, -0.012, 0.47)) - bw,
                   scale=(1.0, 0.82, 1.0), thick=0.01, ymax=0.15)
        # pauldrons: two layered plates per shoulder
        for s, side in ((1, 'L'), (-1, 'R')):
            J = arm_geo(s)[0] + Vector((s * 0.01 * (girth - 1) * 10, 0, 0))
            aw = _wpos(P['arm' + side])
            for i in range(2):
                shell(f'{n}_paul{side}{i}', 0.07 - 0.012 * i, -0.15, 1.0, st, P['arm' + side],
                      loc=Vector((s * 0.01 * i, 0, 0.012 - 0.026 * i)), rot=(0, R(-28) * s, 0),
                      scale=(1, 1.05, 0.8), thick=0.006)
            # knee cops
            H, K, A = leg_geo(s)
            kp = P['foot' + side]
            shell(f'{n}_knee{side}', 0.034, -0.4, 1.0, st, kp, loc=Vector((0, -0.04, 0.0)), rot=(R(80), 0, 0),
                  thick=0.005)
        # gold crest badge on the chest
        ell(f'{n}_badge', (0.03, 0.012, 0.036), gd, P['body'], loc=Vector((0, -0.11 * girth - 0.012, 0.49)) - bw)
        ell(f'{n}_badgegem', (0.012, 0.008, 0.014), M.simple('Sapphire', (0.02, 0.06, 0.35), 0.2, coat=1.0),
            P['body'], loc=Vector((0, -0.11 * girth - 0.022, 0.493)) - bw)
    # belt + buckle
    prim('torus', f'{n}_belt', pal['leather_dark'], P['hips'], loc=Vector((0, 0, 0.345)) - hpw,
         scale=(1.0, 0.82, 1.0), major_radius=0.13 * girth, minor_radius=0.014, major_segments=40, minor_segments=8)
    prim('cube', f'{n}_buckle', gd, P['hips'], loc=Vector((0, -0.112 * girth, 0.345)) - hpw, scale=(0.022, 0.008, 0.02),
         bevel=0.003, size=2)
    # collar (mail coif ring)
    prim('torus', f'{n}_collar', pal['steel_dark'] if kind != 'AR' else pal['leather'], P['neck'],
         loc=(0, 0, -0.02), scale=(1, 0.95, 1.5), major_radius=0.06, minor_radius=0.022, major_segments=32,
         minor_segments=10)
    hpw2 = hw
    if kind == 'K1':        # kettle hat
        shell(f'{n}_helm', 0.168, 0.05, 1.0, st, P['head'], loc=Vector((0, 0.012, 0.815)) - hw,
              scale=(1, 1, 0.95), thick=0.01)
        prim('cylinder', f'{n}_brim', st, P['head'], loc=Vector((0, 0.012, 0.826)) - hw, scale=(1, 1, 1),
             rot=(R(-9), 0, 0), bevel=0.004, radius=0.25, depth=0.012, vertices=48)
        prim('torus', f'{n}_helmband', gd, P['head'], loc=Vector((0, 0.012, 0.84)) - hw, major_radius=0.168,
             minor_radius=0.008, major_segments=48, minor_segments=8)
        pl = P['plume'] = L.empty(f'{n}_plume', Vector((0, 0.03, 0.975)) - hw, P['head'])
        ell(f'{n}_plumem', (0.024, 0.08, 0.04), pal['blue'], pl, loc=(0, 0.05, 0.02), rot=(R(-20), 0, 0))
        ell(f'{n}_plumebase', (0.018, 0.018, 0.012), gd, pl)
    elif kind == 'K2':      # crooked barbute with a nasal
        hb = L.empty(f'{n}_helmtilt', Vector((0, 0, 0.812)) - hw, P['head'], rot=(R(-6), R(10), R(4)))
        shell(f'{n}_helm', 0.172, 0.04, 1.0, st, hb, loc=(0, 0.01, 0.0), scale=(1, 1.02, 1.04), thick=0.011,
              ymin=None)
        prim('torus', f'{n}_helmrim', gd, hb, loc=(0, 0.01, 0.008), major_radius=0.172, minor_radius=0.007,
             major_segments=48, minor_segments=8)
        for s in (1, -1):
            ell(f'{n}_rivet{s}', (0.009, 0.009, 0.009), gd, hb, loc=(s * 0.15, -0.08, 0.012))
        # round shield on the back
        shp = L.empty(f'{n}_shieldp', Vector((0, 0.12 * girth, 0.47)) - bw, P['body'], rot=(R(-80), 0, R(180)))
        prim('cylinder', f'{n}_shield', M.cloth('ShieldBlue', (0.03, 0.08, 0.34), (0.008, 0.02, 0.09), sheen=0.2,
                                                    weave=180), shp, scale=(1, 1, 1), radius=0.12, depth=0.018,
             vertices=48, bevel=0.003)
        prim('torus', f'{n}_shieldrim', gd, shp, major_radius=0.12, minor_radius=0.009, major_segments=48,
             minor_segments=8)
        ell(f'{n}_boss', (0.032, 0.032, 0.018), st, shp, loc=(0, 0, 0.01))
    elif kind == 'K3':      # light skullcap + feather
        shell(f'{n}_helm', 0.162, 0.25, 1.0, st, P['head'], loc=Vector((0, 0.015, 0.79)) - hw, thick=0.009)
        prim('torus', f'{n}_helmrim', gd, P['head'], loc=Vector((0, 0.015, 0.83)) - hw, major_radius=0.153,
             minor_radius=0.007, major_segments=48, minor_segments=8)
        pl = P['plume'] = L.empty(f'{n}_plume', Vector((0.06, 0.06, 0.9)) - hw, P['head'])
        ell(f'{n}_feather', (0.012, 0.1, 0.022), pal['feather'], pl, loc=(0, 0.07, 0.03), rot=(R(-25), 0, 0))
        # a leather vest over the ivory tunic
        shell(f'{n}_vest', 0.146, -0.45, 0.6, pal['leather'], P['body'], loc=Vector((0, 0.0, 0.47)) - bw,
              scale=(1.0, 0.82, 1.0), thick=0.008)
    else:                   # archer: blue hood + short cloak, quiver, bow on the back
        shell(f'{n}_hood', 0.18, -0.3, 1.0, pal['blue'], P['head'], loc=Vector((0, 0.02, 0.77)) - hw,
              thick=0.012, ymin=-0.42, scale=(1.02, 1.04, 1.06))
        prim('cone', f'{n}_hoodtip', pal['blue'], P['head'], loc=Vector((0, 0.17, 0.86)) - hw, rot=(R(-62), 0, 0),
             radius1=0.06, radius2=0.004, depth=0.18, vertices=24, subd=1)
        shell(f'{n}_mantle', 0.16, -0.2, 0.75, pal['blue'], P['body'], loc=Vector((0, 0.0, 0.53)) - bw,
              scale=(1.05, 0.9, 1.0), thick=0.01)
        q = L.empty(f'{n}_quiverp', Vector((0.05, 0.11, 0.5)) - bw, P['body'], rot=(R(-12), R(18), 0))
        prim('cylinder', f'{n}_quiver', pal['leather'], q, radius=0.03, depth=0.2, vertices=24, bevel=0.003)
        for i in range(4):
            ell(f'{n}_fletch{i}', (0.008, 0.016, 0.03), pal['feather'], q, loc=(0.012 * (i - 1.5), 0, 0.12))
        bow = P['bow'] = L.empty(f'{n}_bow', Vector((-0.02, 0.135, 0.5)) - bw, P['body'], rot=(0, R(-20), 0))
        pts = [(0, 0, 0.22), (0, 0.05, 0.11), (0, 0.065, 0.0), (0, 0.05, -0.11), (0, 0, -0.22)]
        _tube(f'{n}_bowwood', pts, 0.008, pal['wood'], bow)
        _tube(f'{n}_bowstring', [(0, 0, 0.22), (0, 0, 0), (0, 0, -0.22)], 0.0018, pal['string'], bow)
        # leather bracer
        for s, side in ((1, 'L'), (-1, 'R')):
            Eb = arm_geo(s)[2]
            prim('cylinder', f'{n}_bracer{side}', pal['leather_dark'], P['fore' + side], loc=(0, -0.02, -0.05),
                 rot=(R(10), R(APOSE) * s * -1, 0), radius=0.043, depth=0.06, vertices=24, bevel=0.003)
    if kind in ('K1', 'K3'):   # short cape
        cp = P['cape'] = L.empty(f'{n}_cape', Vector((0, 0.075, 0.585)) - bw, P['body'])
        shell(f'{n}_capem', 0.16, -0.95, 0.15, pal['blue'], cp, loc=(0, -0.02, -0.06), scale=(1.1, 0.55, 1.35),
              thick=0.008, ymin=0.05)
    # ── rig ──────────────────────────────────────────────────────────────────
    bones = {k: P[k] for k in ('hips', 'body', 'neck', 'head', 'armL', 'foreL', 'handL', 'armR', 'foreR', 'handR',
                               'legL', 'footL', 'legR', 'footR')}
    ao = L.make_rig(f'{n}_rig', bones)
    L.skin(o, ao, el, power=2.4, grow=1.4)
    ho.parent = None
    L.skin_rigid(ho, ao, 'head')
    P['skin'] = o
    P['headskin'] = ho
    P['rig'] = ao
    P['kind'] = kind
    return P


def _tube(name, pts, r, m, parent):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = r
    cu.bevel_resolution = 3
    sp = cu.splines.new('NURBS')
    sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (*q, 1)
    sp.use_endpoint_u = True
    sp.order_u = min(4, len(pts))
    sp.resolution_u = 12
    o = bpy.data.objects.new(name, cu)
    L.link(o)
    o.data.materials.append(m)
    o.parent = parent
    return o


# ── expression helper ──────────────────────────────────────────────────────────
def face(P, lid=0.75, lidR=None, brow=0.0, browR=None, tilt=0.0, mouth=0.2, mouth_w=1.0, gaze=(0, 0)):
    """lid 1 = wide, 0 = shut; brow + raise; tilt + = worried (inner up); mouth 0 shut … 1 wide open."""
    lidR = lid if lidR is None else lidR
    browR = brow if browR is None else browR
    for side, ld, br in (('L', lid, brow), ('R', lidR, browR)):
        s = 1 if side == 'L' else -1
        P['lid' + side].rotation_euler = (float(np.radians(np.interp(ld, [0, 0.5, 0.75, 1], [80, 8, -22, -45]))), 0, 0)
        if 'rest_' + side not in P:
            P['rest_' + side] = tuple(P['brow' + side].location)
        x, y, z = P['rest_' + side]
        P['brow' + side].location = (x, y, z + br)
        P['brow' + side].rotation_euler = (0, -tilt * s, 0)
        P['eye' + side].rotation_euler = (gaze[1], 0, gaze[0])
    P['mouth'].scale = (mouth_w * (1 - 0.25 * mouth), 1, 0.35 + 2.6 * mouth)

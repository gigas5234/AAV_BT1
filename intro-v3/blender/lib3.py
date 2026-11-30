"""ROYAL WORKSHOP (intro v3) — core helpers.

Organic characters are modelled as implicit surfaces (Blender metaballs, one
"family" per body part), fused with a voxel remesh, filleted where parts meet,
then skinned to an armature whose bones copy a hierarchy of pivot empties (the
animation drives the empties, exactly like v2, but the mesh now bends).

Element spec E(...) uses the *visible* semi-axes of an isolated element, so the
numbers read like a sculptor's measurements (scene units, character-local,
facing -Y, Z up, feet at Z=0).
"""
import math
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler, kdtree

R = math.radians
THRESH = 0.6


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = 30
    return s


def link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o)
    return o


def empty(name, loc=(0, 0, 0), parent=None, rot=(0, 0, 0), size=0.05):
    o = bpy.data.objects.new(name, None)
    o.empty_display_size = size
    link(o)
    o.location = loc
    o.rotation_euler = rot
    if parent is not None:
        o.parent = parent
    return o


def obj(name, me, m=None, parent=None, coll=None):
    o = bpy.data.objects.new(name, me)
    link(o, coll)
    if m is not None:
        if isinstance(m, (list, tuple)):
            for mm in m:
                o.data.materials.append(mm)
        else:
            o.data.materials.append(m)
    if parent is not None:
        o.parent = parent
    return o


def smooth_shade(me, on=True):
    me.polygons.foreach_set('use_smooth', [on] * len(me.polygons))


# ── metaball elements ──────────────────────────────────────────────────────────
def _k(s):
    return math.sqrt(1 - (THRESH / s) ** (1 / 3))


class E:
    """Metaball element. c = centre, ax = visible semi-axes (isolated), rot = euler (deg).
    bone = skin bone, reg = surface region (colour / fur), flow = fur direction,
    neg = carve, s = stiffness (higher = tighter blend)."""

    def __init__(self, c, ax, rot=(0, 0, 0), bone='body', reg='body', flow=(0, 0.2, -1), neg=False, s=2.0,
                 fam='main', w=1.0):
        self.c = Vector(c)
        self.ax = Vector(ax)
        self.rot = Euler(tuple(R(a) for a in rot)).to_matrix()
        self.bone, self.reg, self.neg, self.s, self.fam, self.w = bone, reg, neg, s, fam, w
        self.flow = Vector(flow).normalized()
        self.size = self.ax / _k(s)

    def mirror(self, **kw):
        e = E((-self.c.x, self.c.y, self.c.z), self.ax, (0, 0, 0), self.bone, self.reg,
              (-self.flow.x, self.flow.y, self.flow.z), self.neg, self.s, self.fam, self.w)
        # mirror rotation: M R M with M = diag(-1,1,1)
        M = Matrix.Diagonal((-1, 1, 1))
        e.rot = M @ self.rot @ M
        for k, v in kw.items():
            setattr(e, k, v)
        e.size = e.ax / _k(e.s)
        return e


def sym(lst, swap=None):
    """Return lst + mirrored copies of elements whose x != 0. swap maps bone/region names L<->R."""
    swap = swap or {}
    out = list(lst)
    for e in lst:
        if abs(e.c.x) > 1e-6:
            m = e.mirror()
            m.bone = swap.get(e.bone, e.bone)
            m.reg = swap.get(e.reg, e.reg)
            m.fam = swap.get(e.fam, e.fam)
            out.append(m)
    return out


def metaball(name, elems, res=0.014):
    """Fuse elements of one family into a mesh (returns bpy mesh)."""
    mb = bpy.data.metaballs.new(name)
    mb.resolution = res
    mb.render_resolution = res
    mb.threshold = THRESH
    o = bpy.data.objects.new(name, mb)
    link(o)
    for e in elems:
        el = mb.elements.new()
        el.type = 'ELLIPSOID'
        el.co = e.c
        el.radius = 1.0
        el.size_x, el.size_y, el.size_z = e.size
        el.rotation = e.rot.to_quaternion()
        el.stiffness = e.s
        el.use_negative = e.neg
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o)
    bpy.data.metaballs.remove(mb)
    return me


def join_meshes(name, meshes):
    bm = bmesh.new()
    for me in meshes:
        bm.from_mesh(me)
    out = bpy.data.meshes.new(name)
    bm.to_mesh(out)
    bm.free()
    return out


def apply_mods(o):
    """Bake the modifier stack into the mesh data."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    old = o.data
    o.modifiers.clear()
    o.data = me
    if old.users == 0:
        bpy.data.meshes.remove(old)
    return o


def voxel_remesh(o, voxel):
    md = o.modifiers.new('vox', 'REMESH')
    md.mode = 'VOXEL'
    md.voxel_size = voxel
    md.use_smooth_shade = True
    apply_mods(o)
    return o


# ── numpy mesh access ──────────────────────────────────────────────────────────
def co_get(me):
    a = np.empty(len(me.vertices) * 3, np.float64)
    me.vertices.foreach_get('co', a)
    return a.reshape(-1, 3)


def co_set(me, a):
    me.vertices.foreach_set('co', a.reshape(-1).astype(np.float32))
    me.update()


def normals_get(me):
    a = np.empty(len(me.vertices) * 3, np.float64)
    me.vertices.foreach_get('normal', a)
    return a.reshape(-1, 3)


def edges_get(me):
    a = np.empty(len(me.edges) * 2, np.int64)
    me.edges.foreach_get('vertices', a)
    return a.reshape(-1, 2)


def laplacian(me, factor, iters=1):
    """Per-vertex weighted Laplacian smoothing (factor: array or float)."""
    co = co_get(me)
    ed = edges_get(me)
    n = len(co)
    f = np.broadcast_to(np.asarray(factor, np.float64), (n,))[:, None]
    deg = np.bincount(ed.ravel(), minlength=n).astype(np.float64)[:, None]
    deg[deg == 0] = 1
    for _ in range(iters):
        acc = np.zeros_like(co)
        np.add.at(acc, ed[:, 0], co[ed[:, 1]])
        np.add.at(acc, ed[:, 1], co[ed[:, 0]])
        co = co + f * (acc / deg - co)
    co_set(me, co)


def vsmooth(me, vals, iters=2):
    """Smooth a per-vertex scalar/vector field over the mesh graph."""
    ed = edges_get(me)
    n = len(me.vertices)
    v = np.array(vals, np.float64)
    shp = v.shape
    v = v.reshape(n, -1)
    deg = np.bincount(ed.ravel(), minlength=n).astype(np.float64)[:, None] + 1
    for _ in range(iters):
        acc = v.copy()
        np.add.at(acc, ed[:, 0], v[ed[:, 1]])
        np.add.at(acc, ed[:, 1], v[ed[:, 0]])
        v = acc / deg
    return v.reshape(shp)


# ── implicit fields ────────────────────────────────────────────────────────────
def field(e, pts, grow=1.0):
    """Metaball field of one element at points (N,3). grow > 1 widens it (for weights)."""
    rot = np.array(e.rot)
    q = (pts - np.array(e.c)) @ rot          # into the element frame
    q = q / (np.array(e.size) * grow)
    d2 = (q * q).sum(1)
    f = np.where(d2 < 1, e.s * np.clip(1 - d2, 0, 1) ** 3, 0.0)
    return -f if e.neg else f


def group_fields(elems, pts, key, grow=1.6):
    """Sum of (positive) element fields grouped by attribute `key` → {name: (N,)}."""
    out = {}
    for e in elems:
        if e.neg:
            continue
        g = getattr(e, key)
        f = field(e, pts, grow) * e.w
        out[g] = out.get(g, 0) + f
    return out


def weights_from(groups, n, power=2.0, floor=1e-6):
    names = list(groups)
    W = np.stack([np.asarray(groups[k]) + 0 for k in names], 1) if names else np.zeros((n, 0))
    W = np.clip(W, 0, None) ** power
    s = W.sum(1, keepdims=True)
    lonely = s[:, 0] < floor
    if lonely.any():   # far from everything: nearest by unclamped distance fallback
        W[lonely] = 0
        W[lonely, 0] = 1
        s = W.sum(1, keepdims=True)
    return names, W / s


def fillet_junctions(me, elems, fam_key='fam', strength=0.5, iters=12):
    """Smooth only where two families meet (voxel-union creases)."""
    co = co_get(me)
    fams = group_fields(elems, co, fam_key, grow=1.25)
    if len(fams) < 2:
        return
    F = np.stack(list(fams.values()), 1)
    F = np.clip(F, 0, None)
    srt = np.sort(F, 1)
    j = srt[:, -2] / (srt[:, -1] + 1e-9)          # 1 where two families are equally strong
    j = np.clip((j - 0.08) / 0.5, 0, 1) ** 0.8
    j = vsmooth(me, j, 4)
    laplacian(me, j * strength, iters)


# ── curvature (for hand-painted edge highlights / cavity) ──────────────────────
def curvature_attr(o, name='curv', scale=0.32, smooth=2):
    me = o.data
    co = co_get(me)
    nr = normals_get(me)
    ed = edges_get(me)
    n = len(co)
    d = co[ed[:, 1]] - co[ed[:, 0]]
    L = np.linalg.norm(d, axis=1) + 1e-9
    # convexity: neighbour lies below the tangent plane → convex
    c0 = -(d * nr[ed[:, 0]]).sum(1) / L
    c1 = (d * nr[ed[:, 1]]).sum(1) / L
    acc = np.zeros(n)
    np.add.at(acc, ed[:, 0], c0)
    np.add.at(acc, ed[:, 1], c1)
    deg = np.bincount(ed.ravel(), minlength=n) + 1e-9
    c = acc / deg
    c = vsmooth(me, c, smooth)
    sc = scale if scale else (np.percentile(np.abs(c), 96) + 1e-9)
    v = np.clip(0.5 + 0.5 * c / sc, 0, 1)
    set_point_attr(me, name, v)
    return v


def set_point_attr(me, name, vals, kind=None):
    vals = np.asarray(vals, np.float32)
    if vals.ndim == 1:
        a = me.attributes.get(name) or me.attributes.new(name, 'FLOAT', 'POINT')
        a.data.foreach_set('value', vals)
    elif vals.shape[1] == 3 and kind != 'color':
        a = me.attributes.get(name) or me.attributes.new(name, 'FLOAT_VECTOR', 'POINT')
        a.data.foreach_set('vector', vals.reshape(-1))
    else:
        if vals.shape[1] == 3:
            vals = np.concatenate([vals, np.ones((len(vals), 1), np.float32)], 1)
        a = me.attributes.get(name) or me.attributes.new(name, 'FLOAT_COLOR', 'POINT')
        a.data.foreach_set('color', vals.reshape(-1))
    return a


# ── skinning ───────────────────────────────────────────────────────────────────
def make_rig(name, pivots, bone_len=0.05):
    """Armature with one bone per pivot empty (rest = the empty's rest world position,
    identity orientation). Each bone copies its empty's world transform."""
    bpy.context.view_layer.update()
    arm = bpy.data.armatures.new(name)
    ao = bpy.data.objects.new(name, arm)
    link(ao)
    bpy.context.view_layer.objects.active = ao
    bpy.ops.object.mode_set(mode='EDIT')
    for bn, em in pivots.items():
        b = arm.edit_bones.new(bn)
        p = em.matrix_world.translation
        b.head = p
        b.tail = p + Vector((0, bone_len, 0))
        b.roll = 0
        b.use_deform = True
    bpy.ops.object.mode_set(mode='OBJECT')
    for bn, em in pivots.items():
        c = ao.pose.bones[bn].constraints.new('COPY_TRANSFORMS')
        c.target = em
    ao.hide_render = True
    return ao


def skin(o, ao, elems, power=2.2, grow=1.6, bones_ok=None):
    me = o.data
    co = co_get(me)
    groups = group_fields(elems, co, 'bone', grow)
    if bones_ok:
        groups = {k: v for k, v in groups.items() if k in bones_ok}
    names, W = weights_from(groups, len(co), power)
    W = vsmooth(me, W, 2)
    W /= W.sum(1, keepdims=True)
    o.vertex_groups.clear()
    for i, bn in enumerate(names):
        vg = o.vertex_groups.new(name=bn)
        w = W[:, i]
        idx = np.nonzero(w > 0.003)[0]
        for k in idx:                                    # add() per weight value
            vg.add([int(k)], float(w[k]), 'REPLACE')
    md = o.modifiers.new('rig', 'ARMATURE')
    md.object = ao
    md.use_deform_preserve_volume = True
    return names, W


def skin_rigid(o, ao, bone):
    """Whole mesh follows one bone (accessories that must stay in the armature space)."""
    vg = o.vertex_groups.new(name=bone)
    vg.add(list(range(len(o.data.vertices))), 1.0, 'REPLACE')
    md = o.modifiers.new('rig', 'ARMATURE')
    md.object = ao


# ── fur clumps ─────────────────────────────────────────────────────────────────
class _Grid:
    """Tiny spatial hash for blue-noise rejection."""

    def __init__(self, cell):
        self.c = cell
        self.g = {}

    def near(self, p, r):
        cx, cy, cz = (int(math.floor(v / self.c)) for v in p)
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                for k in (-1, 0, 1):
                    for q in self.g.get((cx + i, cy + j, cz + k), ()):
                        if (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2 + (q[2] - p[2]) ** 2 < r * r:
                            return True
        return False

    def add(self, p):
        key = tuple(int(math.floor(v / self.c)) for v in p)
        self.g.setdefault(key, []).append(p)


def blue_noise(co, mask, spacing, rng):
    idx = np.nonzero(mask)[0]
    rng.shuffle(idx)
    g = _Grid(spacing)
    out = []
    for i in idx:
        p = co[i]
        if g.near(p, spacing):
            continue
        g.add(p)
        out.append(i)
    return np.array(out, np.int64)


def fur(o, elems, layers, region_layer, seed=7, k=7):
    """Sculpted fur clumps: tear-drop tufts that lie along the local fur flow.

    layers: {layer: dict(spacing, L, W, A, jit)}
    region_layer: {region: [(layer, amp), ...]}  (a region can feed several layers)
    Writes attributes: fur_h (0..1 tuft height), fur_t (root→tip), fur_w (across), fur_rand.
    """
    rng = np.random.default_rng(seed)
    me = o.data
    co = co_get(me)
    nr = normals_get(me)
    n = len(co)
    regs = group_fields(elems, co, 'reg', grow=1.5)
    rnames, RW = weights_from(regs, n, 2.0)
    RW = vsmooth(me, RW, 3)
    RW /= RW.sum(1, keepdims=True)
    flow = np.zeros((n, 3))
    for e in elems:
        if e.neg:
            continue
        f = field(e, co, 1.5)
        flow += f[:, None] * np.array(e.flow)
    flow = vsmooth(me, flow, 3)
    flow -= (flow * nr).sum(1, keepdims=True) * nr
    flow /= np.linalg.norm(flow, axis=1, keepdims=True) + 1e-9

    disp = np.zeros(n)
    attr_t = np.zeros(n)
    attr_w = np.zeros(n)
    attr_r = np.zeros(n)
    attr_h = np.zeros(n)
    wbest = np.zeros(n)
    for lname, P in layers.items():
        lw = np.zeros(n)
        for ri, rn in enumerate(rnames):
            for lay, amp in region_layer.get(rn, ()):
                if lay == lname:
                    lw += RW[:, ri] * amp
        mask = lw > 0.02
        if not mask.any():
            continue
        sidx = blue_noise(co, mask, P['spacing'], rng)
        if len(sidx) == 0:
            continue
        kd = kdtree.KDTree(len(sidx))
        for j, i in enumerate(sidx):
            kd.insert(co[i], j)
        kd.balance()
        S = co[sidx]
        Sf = flow[sidx].copy()
        Sn = nr[sidx]
        ang = rng.normal(0, P.get('jit', 0.25), len(sidx))
        Ss = np.cross(Sn, Sf)
        Sf = Sf * np.cos(ang)[:, None] + Ss * np.sin(ang)[:, None]
        Ss = np.cross(Sn, Sf)
        samp = np.clip(lw[sidx], 0.3, 2.0)
        sl = P['L'] * rng.uniform(0.75, 1.25, len(sidx)) * (0.75 + 0.25 * samp)
        sw = P['W'] * rng.uniform(0.8, 1.2, len(sidx)) * (0.85 + 0.15 * samp)
        sa = P['A'] * rng.uniform(0.6, 1.25, len(sidx))
        sr = rng.uniform(0, 1, len(sidx))
        rad = P['L'] * 2.0
        nb = np.full((n, k), -1, np.int64)
        for i in np.nonzero(mask)[0]:
            res = kd.find_range(co[i], rad)
            if not res:
                continue
            res.sort(key=lambda r: r[2])
            for c_, r in enumerate(res[:k]):
                nb[i, c_] = r[1]
        acc = np.zeros(n)
        best = np.zeros(n)
        bt = np.zeros(n)
        bw = np.zeros(n)
        br = np.zeros(n)
        p = P.get('soft', 3.0)
        for c_ in range(k):
            j = nb[:, c_]
            ok = j >= 0
            jj = np.where(ok, j, 0)
            rel = co - S[jj]
            u = (rel * Sf[jj]).sum(1)
            w = (rel * Ss[jj]).sum(1)
            Lj = sl[jj]
            t = (u + 0.25 * Lj) / (1.25 * Lj)
            inside = ok & (t > 0) & (t < 1)
            tt = np.clip(t, 0, 1)
            if P.get('shape') == 'shingle':      # rises toward the tip, then drops: layered locks
                ss = np.clip((tt - 0.76) / 0.24, 0, 1)
                prof = np.where(inside, (tt ** 1.1) * (1 - ss * ss * (3 - 2 * ss)) / 0.74, 0)
                wid = sw[jj] * (0.55 + 0.45 * np.sqrt(np.clip(1 - tt ** 3, 0, 1))) *                     np.sqrt(np.clip(1 - np.clip((tt - 0.7) / 0.3, 0, 1) ** 2, 0, 1)) + 1e-6
            else:
                prof = np.where(inside, (tt ** 0.4) * (1 - tt) ** 0.8 / 0.45, 0)
                wid = sw[jj] * np.sqrt(np.clip(1 - tt ** 2.4, 0, 1)) * (0.6 + 0.4 * (1 - tt)) + 1e-6
            lat = np.clip(1 - (w / wid) ** 2, 0, 1)
            h = sa[jj] * prof * lat ** 0.8
            acc += h ** p
            upd = h > best
            best = np.where(upd, h, best)
            bt = np.where(upd, tt, bt)
            bw = np.where(upd, w / wid, bw)
            br = np.where(upd, sr[jj], br)
        soft = acc ** (1.0 / p)                       # soft-max: clumps merge, no deep pits
        base = P['A'] * P.get('floor', 0.25)
        hlay = np.maximum(soft, base * mask)
        disp += hlay * lw
        sel = lw > wbest
        wbest = np.where(sel, lw, wbest)
        attr_t = np.where(sel, bt, attr_t)
        attr_w = np.where(sel, bw, attr_w)
        attr_r = np.where(sel, br, attr_r)
        attr_h = np.where(sel, np.clip(soft / (P['A'] + 1e-9), 0, 1), attr_h)
    disp = vsmooth(me, disp, 1)
    co2 = co + nr * disp[:, None]
    co_set(me, co2)
    side = np.cross(nr, flow)
    side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9
    set_point_attr(me, 'fur_side', side)
    set_point_attr(me, 'rest', co2)
    set_point_attr(me, 'fur_h', np.clip(attr_h, 0, 1))
    set_point_attr(me, 'fur_t', attr_t)
    set_point_attr(me, 'fur_w', attr_w)
    set_point_attr(me, 'fur_rand', attr_r)
    return rnames, RW


def region_color(o, elems, colors, name='base_col', power=2.0, smooth=3):
    """Vertex colour blended from region colours (by element fields)."""
    me = o.data
    co = co_get(me)
    regs = group_fields(elems, co, 'reg', grow=1.5)
    names, W = weights_from(regs, len(co), power)
    W = vsmooth(me, W, smooth)
    W /= W.sum(1, keepdims=True)
    C = np.array([colors.get(nm, (0.5, 0.5, 0.5)) for nm in names])
    col = W @ C
    set_point_attr(me, name, col, kind='color')
    return names, W


def region_scalar(o, elems, values, name, power=2.0, smooth=3, default=0.0):
    me = o.data
    co = co_get(me)
    regs = group_fields(elems, co, 'reg', grow=1.5)
    names, W = weights_from(regs, len(co), power)
    W = vsmooth(me, W, smooth)
    W /= W.sum(1, keepdims=True)
    v = W @ np.array([values.get(nm, default) for nm in names])
    set_point_attr(me, name, v)
    return v


# ── keying ─────────────────────────────────────────────────────────────────────
def key(o, frame, loc=None, rot=None, scale=None):
    if loc is not None:
        o.location = loc
        o.keyframe_insert('location', frame=frame)
    if rot is not None:
        o.rotation_euler = rot
        o.keyframe_insert('rotation_euler', frame=frame)
    if scale is not None:
        o.scale = scale
        o.keyframe_insert('scale', frame=frame)


def fcurves(o):
    ad = o.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, 'fcurves'):
        return list(act.fcurves)
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                out += list(bag.fcurves)
    return out


def linearize(o):
    for fc in fcurves(o):
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'


def bounds(o):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx

"""Hand-painted-style PBR materials for ROYAL WORKSHOP (EEVEE).

Every hard-surface material reads a per-vertex `curv` attribute (0 cavity · 0.5 flat ·
1 convex edge) to paint worn edge highlights and dark crevices, the way a texture
artist would, instead of relying on mirror reflections. Organic materials read
`base_col` / fur attributes written by the modelling code.
"""
import bpy

_CACHE = {}


class NB:
    """Tiny node-building helper."""

    def __init__(self, m):
        m.use_nodes = True
        self.nt = m.node_tree
        for nd in list(self.nt.nodes):
            self.nt.nodes.remove(nd)
        self.out = self.new('ShaderNodeOutputMaterial')

    def new(self, t, **kw):
        nd = self.nt.nodes.new(t)
        for k, v in kw.items():
            if k.startswith('_'):
                setattr(nd, k[1:], v)
            else:
                self.set(nd, k, v)
        return nd

    def set(self, nd, name, v):
        sock = nd.inputs[name]
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, sock)
        else:
            if hasattr(sock, 'default_value'):
                if isinstance(v, (tuple, list)) and len(v) == 3 and len(sock.default_value) == 4:
                    v = (*v, 1)
                sock.default_value = v

    def link(self, a, b):
        self.nt.links.new(a, b)

    # common pieces
    def attr(self, name, kind='GEOMETRY'):
        a = self.new('ShaderNodeAttribute', _attribute_name=name, _attribute_type=kind)
        return a

    def math(self, op, a, b=None, clamp=False):
        nd = self.new('ShaderNodeMath', _operation=op, _use_clamp=clamp)
        self.set(nd, 0, a) if not isinstance(a, bpy.types.NodeSocket) else self.link(a, nd.inputs[0])
        if b is not None:
            if isinstance(b, bpy.types.NodeSocket):
                self.link(b, nd.inputs[1])
            else:
                nd.inputs[1].default_value = b
        return nd.outputs[0]

    def mapr(self, v, a, b, c=0.0, d=1.0, interp='SMOOTHSTEP'):
        nd = self.new('ShaderNodeMapRange', _interpolation_type=interp)
        self.link(v, nd.inputs['Value'])
        nd.inputs['From Min'].default_value = a
        nd.inputs['From Max'].default_value = b
        nd.inputs['To Min'].default_value = c
        nd.inputs['To Max'].default_value = d
        return nd.outputs['Result']

    def mix(self, fac, a, b, blend='MIX'):
        nd = self.new('ShaderNodeMix', _data_type='RGBA', _blend_type=blend)
        for sock, v in ((nd.inputs[0], fac), (nd.inputs[6], a), (nd.inputs[7], b)):
            if isinstance(v, bpy.types.NodeSocket):
                self.link(v, sock)
            elif isinstance(v, (int, float)):
                sock.default_value = v
            else:
                sock.default_value = (*v, 1) if len(v) == 3 else v
        return nd.outputs[2]

    def mixf(self, fac, a, b):
        nd = self.new('ShaderNodeMix', _data_type='FLOAT')
        for sock, v in ((nd.inputs[0], fac), (nd.inputs[2], a), (nd.inputs[3], b)):
            if isinstance(v, bpy.types.NodeSocket):
                self.link(v, sock)
            else:
                sock.default_value = v
        return nd.outputs[0]

    def noise(self, scale, detail=4, rough=0.5, vec=None, dist=0.0, dims='3D'):
        nd = self.new('ShaderNodeTexNoise', _noise_dimensions=dims)
        nd.inputs['Scale'].default_value = scale
        nd.inputs['Detail'].default_value = detail
        nd.inputs['Roughness'].default_value = rough
        nd.inputs['Distortion'].default_value = dist
        if vec is not None:
            self.link(vec, nd.inputs['Vector'])
        return nd

    def coord(self, kind='Object', scale=None):
        tc = self.new('ShaderNodeTexCoord')
        s = tc.outputs[kind]
        if scale is not None:
            mp = self.new('ShaderNodeMapping')
            mp.inputs['Scale'].default_value = scale
            self.link(s, mp.inputs['Vector'])
            s = mp.outputs['Vector']
        return s

    def bump(self, h, strength, dist=0.01, normal=None):
        b = self.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist
        self.link(h, b.inputs['Height'])
        if normal is not None:
            self.link(normal, b.inputs['Normal'])
        return b.outputs['Normal']

    def ao(self, dist=0.1, samples=8):
        a = self.new('ShaderNodeAmbientOcclusion')
        a.inputs['Distance'].default_value = dist
        a.samples = samples
        return a.outputs['AO']

    def bsdf(self, **kw):
        b = self.new('ShaderNodeBsdfPrincipled')
        for k, v in kw.items():
            self.set(b, k, v)
        return b

    def finish(self, shader):
        self.link(shader, self.out.inputs['Surface'])


def _new(name):
    if name in _CACHE:
        return None, _CACHE[name]
    m = bpy.data.materials.new(name)
    _CACHE[name] = m
    return NB(m), m


def painted_hard(name, base, edge, cavity, metallic=0.0, rough=0.5, edge_rough=None, cav_rough=None,
                 var=0.08, var_scale=3.0, grain=None, scratches=0.0, coat=0.0, sheen=0.0, ao=0.06,
                 edge_lo=0.56, edge_hi=0.8, spec=0.5, haze=False):
    """Hard surface with hand-painted edge wear (needs a `curv` vertex attribute)."""
    nb, m = _new(name)
    if nb is None:
        return m
    curv = nb.attr('curv').outputs['Fac']
    e = nb.mapr(curv, edge_lo, edge_hi)
    c = nb.mapr(curv, 0.44, 0.2)
    obj = nb.coord('Object')
    big = nb.noise(var_scale, 3, 0.5, obj)
    v = nb.mapr(big.outputs['Fac'], 0.3, 0.7, -1, 1, 'LINEAR')
    col = nb.mix(0.5, base, base)
    # painterly low-frequency value variation
    shade = nb.math('MULTIPLY', v, var)
    col = nb.mix(nb.math('ABSOLUTE', shade), base,
                 tuple(min(1, x * 1.35) for x in base) if var > 0 else base)
    col = nb.mix(nb.mapr(big.outputs['Fac'], 0.5, 0.25), col, tuple(x * 0.75 for x in base))
    col = nb.mix(e, col, edge)
    col = nb.mix(c, col, cavity)
    a = nb.ao(ao) if ao else None
    if a is not None:
        col = nb.mix(nb.math('SUBTRACT', 1.0, a), col, tuple(x * 0.45 for x in cavity), 'MIX')
    r = nb.mixf(e, rough, edge_rough if edge_rough is not None else rough)
    r = nb.mixf(c, r, cav_rough if cav_rough is not None else rough)
    nrm = None
    if scratches:
        sc = nb.coord('Object', (1.0, 1.0, 1.0))
        n1 = nb.noise(90, 2, 0.5, sc, dist=0.0)
        st = nb.mapr(n1.outputs['Fac'], 0.62, 0.66)
        r = nb.mixf(nb.math('MULTIPLY', st, scratches), r, max(0.15, rough - 0.25))
    if grain:
        gs, gst = grain
        g = nb.noise(gs, 8, 0.6, obj)
        nrm = nb.bump(g.outputs['Fac'], gst, 0.004)
    b = nb.bsdf(**{'Base Color': col, 'Metallic': metallic, 'Roughness': r, 'Coat Weight': coat,
                   'Sheen Weight': sheen, 'Specular IOR Level': spec})
    if nrm is not None:
        nb.link(nrm, b.inputs['Normal'])
    nb.finish(haze_wrap(nb, b.outputs[0]) if haze else b.outputs[0])
    return m


def haze_wrap(nb, shader, color=(0.62, 0.72, 0.86), dens=0.028, start=7.0, mx=0.6):
    """Aerial perspective: blend toward the sky colour with camera distance."""
    cd = nb.new('ShaderNodeCameraData')
    d = nb.math('SUBTRACT', cd.outputs['View Distance'], start)
    d = nb.math('MAXIMUM', d, 0.0)
    f = nb.math('MULTIPLY', d, -dens)
    f = nb.math('EXPONENT', f)
    f = nb.math('SUBTRACT', 1.0, f)
    f = nb.math('MULTIPLY', f, mx)
    em = nb.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*color, 1)
    em.inputs['Strength'].default_value = 1.0
    ms = nb.new('ShaderNodeMixShader')
    nb.link(f, ms.inputs[0])
    nb.link(shader, ms.inputs[1])
    nb.link(em.outputs[0], ms.inputs[2])
    return ms.outputs[0]


# ── library ────────────────────────────────────────────────────────────────────
def steel():          # matte, hand-painted armour (not chrome)
    return painted_hard('ArmorSteel', (0.19, 0.205, 0.225), (0.78, 0.78, 0.76), (0.04, 0.04, 0.05),
                        metallic=0.55, rough=0.6, edge_rough=0.34, cav_rough=0.78, var=0.12, var_scale=6,
                        scratches=0.6, grain=(220, 0.05), edge_lo=0.55, edge_hi=0.74)


def steel_dark():
    return painted_hard('ArmorSteelDark', (0.2, 0.21, 0.23), (0.62, 0.62, 0.6), (0.04, 0.04, 0.045),
                        metallic=0.75, rough=0.55, edge_rough=0.34, cav_rough=0.75, var=0.12, var_scale=6,
                        scratches=0.4, grain=(220, 0.06))


def iron():
    return painted_hard('Iron', (0.06, 0.056, 0.055), (0.3, 0.27, 0.24), (0.02, 0.016, 0.015),
                        metallic=0.55, rough=0.72, edge_rough=0.48, var=0.15, var_scale=8, grain=(160, 0.12))


def gold():           # brushed antique gold: champagne edges, darker crevices, hammered
    nb, m = _new('AntiqueGold')
    if nb is None:
        return m
    curv = nb.attr('curv').outputs['Fac']
    e = nb.mapr(curv, 0.56, 0.82)
    c = nb.mapr(curv, 0.44, 0.18)
    obj = nb.coord('Object')
    base = (0.72, 0.47, 0.17)
    big = nb.noise(4, 3, 0.5, obj)
    col = nb.mix(nb.mapr(big.outputs['Fac'], 0.35, 0.68), (0.62, 0.39, 0.13), base)
    col = nb.mix(e, col, (0.98, 0.84, 0.55))                    # champagne highlights
    col = nb.mix(c, col, (0.26, 0.14, 0.04))                    # dark crevices
    a = nb.ao(0.05)
    col = nb.mix(nb.math('SUBTRACT', 1.0, a), col, (0.18, 0.09, 0.03))
    brushed = nb.coord('Object', (1.5, 60.0, 60.0))
    br = nb.noise(6, 6, 0.6, brushed)
    r = nb.mapr(br.outputs['Fac'], 0.3, 0.7, 0.24, 0.36, 'LINEAR')
    r = nb.mixf(e, r, 0.2)
    r = nb.mixf(c, r, 0.5)
    vor = nb.new('ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = 34
    nb.link(obj, vor.inputs['Vector'])
    ham = nb.bump(vor.outputs['Distance'], 0.05, 0.004)
    b = nb.bsdf(**{'Base Color': col, 'Metallic': 1.0, 'Roughness': r, 'Specular Tint': (1.0, 0.78, 0.42)})
    nb.link(ham, b.inputs['Normal'])
    nb.finish(b.outputs[0])
    return m


def bronze_plaque():
    return painted_hard('PlaqueBronze', (0.42, 0.26, 0.1), (0.95, 0.78, 0.48), (0.08, 0.045, 0.02),
                        metallic=1.0, rough=0.42, edge_rough=0.24, cav_rough=0.6, var=0.1, var_scale=8,
                        grain=(260, 0.04))


def enamel():
    nb, m = _new('NavyEnamel')
    if nb is None:
        return m
    obj = nb.coord('Object')
    n = nb.noise(20, 4, 0.5, obj)
    col = nb.mix(nb.mapr(n.outputs['Fac'], 0.4, 0.6), (0.012, 0.03, 0.1), (0.02, 0.05, 0.15))
    b = nb.bsdf(**{'Base Color': col, 'Roughness': 0.35, 'Coat Weight': 0.6, 'Coat Roughness': 0.25})
    nb.finish(b.outputs[0])
    return m


def cloth(name, base, dark=None, sheen=0.7, weave=420.0, rough=0.86, haze=False):
    nb, m = _new(name)
    if nb is None:
        return m
    dark = dark or tuple(x * 0.45 for x in base)
    obj = nb.coord('Object')
    big = nb.noise(5, 3, 0.5, obj)
    col = nb.mix(nb.mapr(big.outputs['Fac'], 0.3, 0.7), dark, base)
    a = nb.ao(0.08)
    col = nb.mix(nb.math('SUBTRACT', 1.0, a), col, tuple(x * 0.3 for x in dark))
    # weave: two perpendicular fine wave textures
    w1 = nb.new('ShaderNodeTexWave', _wave_type='BANDS', _bands_direction='X')
    w1.inputs['Scale'].default_value = weave
    w2 = nb.new('ShaderNodeTexWave', _wave_type='BANDS', _bands_direction='Z')
    w2.inputs['Scale'].default_value = weave
    nb.link(obj, w1.inputs['Vector'])
    nb.link(obj, w2.inputs['Vector'])
    h = nb.math('MULTIPLY', w1.outputs['Fac'], w2.outputs['Fac'])
    fold = nb.noise(18, 2, 0.5, obj, dist=0.6)
    hb = nb.bump(h, 0.12, 0.002)
    hb = nb.bump(fold.outputs['Fac'], 0.1, 0.01, hb)
    b = nb.bsdf(**{'Base Color': col, 'Roughness': rough, 'Sheen Weight': sheen, 'Sheen Roughness': 0.35,
                   'Sheen Tint': tuple(min(1, x * 2.4 + 0.25) for x in base)})
    nb.link(hb, b.inputs['Normal'])
    nb.finish(haze_wrap(nb, b.outputs[0]) if haze else b.outputs[0])
    return m


def royal_blue():
    return cloth('RoyalBlueCloth', (0.028, 0.075, 0.33), (0.008, 0.02, 0.1))


def leather(name='Leather', base=(0.2, 0.1, 0.045)):
    return painted_hard(name, base, tuple(min(1, x * 2.1) for x in base), tuple(x * 0.25 for x in base),
                        rough=0.62, edge_rough=0.5, cav_rough=0.8, var=0.18, var_scale=7, grain=(320, 0.18),
                        sheen=0.15, spec=0.4)


def wood(name='Wood', base=(0.3, 0.165, 0.075), haze=False):
    nb, m = _new(name)
    if nb is None:
        return m
    obj = nb.coord('Object', (1.0, 1.0, 1.0))
    curv = nb.attr('curv').outputs['Fac']
    e = nb.mapr(curv, 0.56, 0.8)
    c = nb.mapr(curv, 0.44, 0.2)
    wv = nb.new('ShaderNodeTexWave', _wave_type='RINGS', _rings_direction='Z')
    wv.inputs['Scale'].default_value = 2.2
    wv.inputs['Distortion'].default_value = 6.0
    wv.inputs['Detail'].default_value = 3
    sc = nb.coord('Object', (12.0, 12.0, 1.2))
    nb.link(sc, wv.inputs['Vector'])
    g = nb.mapr(wv.outputs['Fac'], 0.2, 0.9)
    col = nb.mix(g, tuple(x * 0.62 for x in base), base)
    big = nb.noise(4, 3, 0.5, obj)
    col = nb.mix(nb.mapr(big.outputs['Fac'], 0.35, 0.7), tuple(x * 0.8 for x in base), col)
    col = nb.mix(e, col, tuple(min(1, x * 2.0 + 0.05) for x in base))
    col = nb.mix(c, col, tuple(x * 0.25 for x in base))
    a = nb.ao(0.06)
    col = nb.mix(nb.math('SUBTRACT', 1.0, a), col, tuple(x * 0.2 for x in base))
    hb = nb.bump(wv.outputs['Fac'], 0.18, 0.003)
    b = nb.bsdf(**{'Base Color': col, 'Roughness': 0.68, 'Specular IOR Level': 0.35})
    nb.link(hb, b.inputs['Normal'])
    nb.finish(haze_wrap(nb, b.outputs[0]) if haze else b.outputs[0])
    return m


def skin():
    nb, m = _new('Skin')
    if nb is None:
        return m
    bc = nb.attr('base_col').outputs['Color']
    a = nb.ao(0.03)
    col = nb.mix(nb.math('SUBTRACT', 1.0, a), bc, (0.35, 0.12, 0.08))
    obj = nb.coord('Object')
    n = nb.noise(160, 4, 0.5, obj)
    hb = nb.bump(n.outputs['Fac'], 0.03, 0.002)
    b = nb.bsdf(**{'Base Color': col, 'Roughness': 0.58, 'Subsurface Weight': 0.3,
                   'Subsurface Radius': (0.9, 0.35, 0.2), 'Subsurface Scale': 0.015, 'Specular IOR Level': 0.4})
    nb.link(hb, b.inputs['Normal'])
    nb.finish(b.outputs[0])
    return m


def fur_mat(name='BearFur', strand_freq=11.0, tip=(1.65, 1.5, 1.35), tip_amt=0.55):
    """Painted fur: strand lines that follow the fur flow (rest-space, no swimming),
    clump ridges a little lighter, roots and gaps darker."""
    nb, m = _new(name)
    if nb is None:
        return m
    bc = nb.attr('base_col').outputs['Color']
    h = nb.attr('fur_h').outputs['Fac']
    t = nb.attr('fur_t').outputs['Fac']
    rnd = nb.attr('fur_rand').outputs['Fac']
    rest = nb.attr('rest').outputs['Vector']
    w = nb.attr('fur_w').outputs['Fac']
    # strands: lines along each clump (local across-coordinate), broken up by noise
    dn = nb.noise(60, 3, 0.6, rest)
    wv = nb.math('ADD', w, nb.math('MULTIPLY', nb.math('SUBTRACT', dn.outputs['Fac'], 0.5), 0.5))
    st = nb.math('SINE', nb.math('MULTIPLY', wv, strand_freq))
    st2 = nb.math('SINE', nb.math('MULTIPLY', wv, strand_freq * 2.3 + 1.7))
    strands = nb.math('ADD', nb.math('MULTIPLY', st, 0.6), nb.math('MULTIPLY', st2, 0.4))
    sv = nb.mapr(strands, -1.0, 1.0, 0.0, 1.0, 'LINEAR')
    # colour
    tipv = nb.math('MULTIPLY', nb.mapr(t, 0.3, 0.85), nb.mapr(h, 0.2, 0.8))
    tipcol = nb.mix(1.0, bc, tip, 'MULTIPLY')
    col = nb.mix(nb.math('MULTIPLY', tipv, tip_amt), bc, tipcol)
    rootd = nb.mapr(h, 0.3, 0.0)
    col = nb.mix(nb.math('MULTIPLY', rootd, 0.5), col, nb.mix(1.0, bc, (0.55, 0.48, 0.44), 'MULTIPLY'))
    col = nb.mix(nb.math('MULTIPLY', rnd, 0.22), col, nb.mix(1.0, col, (1.1, 1.0, 0.9), 'MULTIPLY'))
    col = nb.mix(nb.math('MULTIPLY', nb.mapr(sv, 0.5, 0.0), 0.35), col,
                 nb.mix(1.0, col, (0.62, 0.58, 0.55), 'MULTIPLY'))
    col = nb.mix(nb.math('MULTIPLY', nb.mapr(sv, 0.6, 1.0), 0.25), col,
                 nb.mix(1.0, col, (1.35, 1.28, 1.2), 'MULTIPLY'))
    a = nb.ao(0.06, 8)
    col = nb.mix(nb.math('SUBTRACT', 1.0, a), col, nb.mix(1.0, bc, (0.25, 0.2, 0.18), 'MULTIPLY'))
    nrm = nb.bump(sv, 0.45, 0.0025)
    rough = nb.mapr(sv, 0.0, 1.0, 0.86, 0.66, 'LINEAR')
    b = nb.bsdf(**{'Base Color': col, 'Roughness': rough, 'Sheen Weight': 0.55, 'Sheen Roughness': 0.4,
                   'Sheen Tint': (1.0, 0.82, 0.62), 'Subsurface Weight': 0.04, 'Subsurface Radius': (0.8, 0.4, 0.2),
                   'Subsurface Scale': 0.02, 'Specular IOR Level': 0.35})
    nb.link(nrm, b.inputs['Normal'])
    nb.finish(b.outputs[0])
    return m


def bear_nose():
    nb, m = _new('BearNose')
    if nb is None:
        return m
    obj = nb.coord('Object')
    vor = nb.new('ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = 220
    nb.link(obj, vor.inputs['Vector'])
    hb = nb.bump(vor.outputs['Distance'], 0.25, 0.002)
    b = nb.bsdf(**{'Base Color': (0.022, 0.016, 0.016), 'Roughness': 0.28, 'Coat Weight': 0.45,
                   'Coat Roughness': 0.18, 'Specular IOR Level': 0.6})
    nb.link(hb, b.inputs['Normal'])
    nb.finish(b.outputs[0])
    return m


def simple(name, color, rough=0.5, metallic=0.0, sss=0.0, coat=0.0, emit=None, es=0.0, sheen=0.0,
           transmission=0.0, ior=1.45, haze=False):
    nb, m = _new(name)
    if nb is None:
        return m
    kw = {'Base Color': color, 'Roughness': rough, 'Metallic': metallic}
    if sss:
        kw.update({'Subsurface Weight': sss, 'Subsurface Radius': (0.8, 0.3, 0.2), 'Subsurface Scale': 0.02})
    if coat:
        kw.update({'Coat Weight': coat, 'Coat Roughness': 0.1})
    if emit:
        kw.update({'Emission Color': emit, 'Emission Strength': es})
    if sheen:
        kw.update({'Sheen Weight': sheen})
    if transmission:
        kw.update({'Transmission Weight': transmission, 'IOR': ior})
    b = nb.bsdf(**kw)
    nb.finish(haze_wrap(nb, b.outputs[0]) if haze else b.outputs[0])
    return m


def eye(name, iris=(0.32, 0.16, 0.05), iris_edge=(0.05, 0.025, 0.01), pupil_r=0.36, iris_r=0.62,
        white=(0.82, 0.78, 0.7), axis='-Y'):
    """Eyeball looking along its object -Y: sclera, iris ring with limbal edge, pupil, glossy cornea."""
    nb, m = _new(name)
    if nb is None:
        return m
    obj = nb.coord('Object')
    sep = nb.new('ShaderNodeSeparateXYZ')
    nb.link(obj, sep.inputs[0])
    vl = nb.new('ShaderNodeVectorMath', _operation='LENGTH')
    nb.link(obj, vl.inputs[0])
    # cosine of the angle to the look axis
    cosang = nb.math('DIVIDE', nb.math('MULTIPLY', sep.outputs['Y'], -1.0), vl.outputs['Value'])
    rr = nb.math('SQRT', nb.math('SUBTRACT', 1.0, nb.math('MULTIPLY', cosang, cosang)))   # sin = radial
    front = nb.math('GREATER_THAN', cosang, 0.0)
    rad = nb.mixf(front, 2.0, rr)
    iris_m = nb.mapr(rad, iris_r, iris_r - 0.04)
    pupil_m = nb.mapr(rad, pupil_r + 0.02, pupil_r)
    ring = nb.mapr(rad, iris_r - 0.16, iris_r - 0.02)
    icol = nb.mix(ring, iris, iris_edge)
    n = nb.noise(40, 3, 0.6, obj)
    icol = nb.mix(nb.math('MULTIPLY', n.outputs['Fac'], 0.4), icol, tuple(min(1, x * 1.8) for x in iris))
    col = nb.mix(iris_m, white, icol)
    col = nb.mix(pupil_m, col, (0.005, 0.004, 0.004))
    b = nb.bsdf(**{'Base Color': col, 'Roughness': 0.35, 'Coat Weight': 1.0, 'Coat Roughness': 0.03,
                   'Subsurface Weight': 0.1, 'Subsurface Radius': (0.5, 0.3, 0.3), 'Subsurface Scale': 0.005})
    nb.finish(b.outputs[0])
    return m


# ── environment ────────────────────────────────────────────────────────────────
def stone_blocks(name='StoneBlocks', a=(0.27, 0.24, 0.2), b=(0.4, 0.36, 0.29), haze=False, moss=0.0, edge=1.45):
    """Cut stone: per-block colour (`rand` attribute), worn light edges, dark joints, chisel bump."""
    nb, m = _new(name)
    if nb is None:
        return m
    rnd = nb.attr('rand').outputs['Fac']
    curv = nb.attr('curv').outputs['Fac']
    e = nb.mapr(curv, 0.56, 0.8)
    c = nb.mapr(curv, 0.44, 0.22)
    obj = nb.coord('Object')
    col = nb.mix(rnd, a, b)
    warm = nb.math('FRACT', nb.math('MULTIPLY', rnd, 7.13))
    col = nb.mix(nb.math('MULTIPLY', warm, 0.35), col, nb.mix(1.0, col, (1.12, 0.98, 0.84), 'MULTIPLY'))
    n1 = nb.noise(9, 5, 0.6, obj)
    col = nb.mix(nb.mapr(n1.outputs['Fac'], 0.35, 0.7, 0.0, 0.35, 'LINEAR'), col,
                 nb.mix(1.0, col, (0.7, 0.68, 0.64), 'MULTIPLY'))
    if moss:
        mn = nb.noise(4, 4, 0.6, obj)
        mm = nb.math('MULTIPLY', nb.mapr(mn.outputs['Fac'], 0.52, 0.68), nb.mapr(curv, 0.5, 0.3))
        col = nb.mix(nb.math('MULTIPLY', mm, moss), col, (0.09, 0.13, 0.03))
    col = nb.mix(e, col, nb.mix(1.0, col, (edge, edge * 0.97, edge * 0.9), 'MULTIPLY'))
    col = nb.mix(c, col, nb.mix(1.0, col, (0.35, 0.33, 0.3), 'MULTIPLY'))
    ao = nb.ao(0.08)
    col = nb.mix(nb.math('SUBTRACT', 1.0, ao), col, (0.03, 0.025, 0.02))
    n2 = nb.noise(38, 6, 0.65, obj)
    hb = nb.bump(n2.outputs['Fac'], 0.35, 0.01)
    b_ = nb.bsdf(**{'Base Color': col, 'Roughness': nb.mapr(curv, 0.5, 0.9, 0.85, 0.7, 'LINEAR'),
                    'Specular IOR Level': 0.35})
    nb.link(hb, b_.inputs['Normal'])
    nb.finish(haze_wrap(nb, b_.outputs[0]) if haze else b_.outputs[0])
    return m


def _cyl_uv(nb, radius, scale=(1, 1)):
    """(angle*radius, z) coordinates for wrapping a brick pattern around a cylinder/cone."""
    obj = nb.coord('Object')
    sep = nb.new('ShaderNodeSeparateXYZ')
    nb.link(obj, sep.inputs[0])
    at = nb.new('ShaderNodeMath', _operation='ARCTAN2')
    nb.link(sep.outputs['Y'], at.inputs[0])
    nb.link(sep.outputs['X'], at.inputs[1])
    u = nb.math('MULTIPLY', at.outputs[0], radius * scale[0])
    v = nb.math('MULTIPLY', sep.outputs['Z'], scale[1])
    cmb = nb.new('ShaderNodeCombineXYZ')
    nb.link(u, cmb.inputs['X'])
    nb.link(v, cmb.inputs['Y'])
    return cmb.outputs[0]


def wall_brick(name='WallStone', base=(0.3, 0.215, 0.14), mortar=(0.075, 0.055, 0.038), brick=(0.62, 0.3),
               haze=True, cyl=None, plane='XZ', moss=0.0):
    """Ashlar wall: brick texture with per-stone tint, mortar joints, bump; optional cylinder wrap."""
    nb, m = _new(name)
    if nb is None:
        return m
    if cyl:
        vec = _cyl_uv(nb, cyl)
    else:
        obj = nb.coord('Object')
        sep = nb.new('ShaderNodeSeparateXYZ')
        nb.link(obj, sep.inputs[0])
        cmb = nb.new('ShaderNodeCombineXYZ')
        a_, b_ = {'XZ': ('X', 'Z'), 'YZ': ('Y', 'Z'), 'XY': ('X', 'Y')}[plane]
        nb.link(sep.outputs[a_], cmb.inputs['X'])
        nb.link(sep.outputs[b_], cmb.inputs['Y'])
        vec = cmb.outputs[0]
    dn = nb.noise(1.3, 2, 0.5, vec)
    dv = nb.new('ShaderNodeVectorMath', _operation='SCALE')
    nb.link(dn.outputs['Color'], dv.inputs[0])
    dv.inputs['Scale'].default_value = 0.06
    vadd = nb.new('ShaderNodeVectorMath', _operation='ADD')
    nb.link(vec, vadd.inputs[0])
    nb.link(dv.outputs[0], vadd.inputs[1])
    vec = vadd.outputs[0]
    bt = nb.new('ShaderNodeTexBrick')
    bt.inputs['Scale'].default_value = 1.0
    bt.inputs['Brick Width'].default_value = brick[0]
    bt.inputs['Row Height'].default_value = brick[1]
    bt.inputs['Mortar Size'].default_value = 0.018
    bt.inputs['Mortar Smooth'].default_value = 0.35
    bt.inputs['Bias'].default_value = 0.0
    bt.inputs['Color1'].default_value = (*base, 1)
    bt.inputs['Color2'].default_value = (*(x * 0.78 for x in base), 1)
    bt.inputs['Mortar'].default_value = (*mortar, 1)
    bt.offset = 0.5
    bt.squash = 1.0
    nb.link(vec, bt.inputs['Vector'])
    obj = nb.coord('Object')
    vb = nb.new('ShaderNodeTexVoronoi')
    vb.inputs['Scale'].default_value = 3.2
    nb.link(vec, vb.inputs['Vector'])
    bw = nb.new('ShaderNodeRGBToBW')
    nb.link(vb.outputs['Color'], bw.inputs[0])
    bcol = nb.mix(nb.mapr(bw.outputs[0], 0.2, 0.8, 0.0, 0.7, 'LINEAR'), bt.outputs['Color'],
                  nb.mix(1.0, bt.outputs['Color'], (0.62, 0.55, 0.48), 'MULTIPLY'))
    bw2 = nb.math('FRACT', nb.math('MULTIPLY', bw.outputs[0], 13.7))
    bcol = nb.mix(nb.mapr(bw2, 0.6, 1.0, 0.0, 0.5, 'LINEAR'), bcol,
                  nb.mix(1.0, bcol, (1.25, 1.12, 0.95), 'MULTIPLY'))
    n1 = nb.noise(2.5, 4, 0.6, obj)
    col = nb.mix(nb.mapr(n1.outputs['Fac'], 0.35, 0.7, 0, 0.4, 'LINEAR'), bcol,
                 nb.mix(1.0, bcol, (0.72, 0.7, 0.66), 'MULTIPLY'))
    n3 = nb.noise(12, 5, 0.6, obj)
    col = nb.mix(nb.mapr(n3.outputs['Fac'], 0.4, 0.65, 0, 0.25, 'LINEAR'), col,
                 nb.mix(1.0, col, (1.2, 1.15, 1.05), 'MULTIPLY'))
    if moss:
        mn = nb.noise(1.6, 4, 0.6, obj)
        low = nb.new('ShaderNodeSeparateXYZ')
        nb.link(obj, low.inputs[0])
        mm = nb.math('MULTIPLY', nb.mapr(mn.outputs['Fac'], 0.5, 0.66), nb.mapr(low.outputs['Z'], 1.6, 0.0))
        col = nb.mix(nb.math('MULTIPLY', mm, moss), col, (0.08, 0.12, 0.03))
    zz = nb.new('ShaderNodeSeparateXYZ')
    nb.link(obj, zz.inputs[0])
    gn = nb.noise(3.0, 4, 0.6, obj)
    grime = nb.math('MULTIPLY', nb.mapr(zz.outputs['Z'], 1.4, 0.0), nb.mapr(gn.outputs['Fac'], 0.3, 0.6, 0.5, 1.0, 'LINEAR'))
    col = nb.mix(nb.math('MULTIPLY', grime, 0.55), col, nb.mix(1.0, col, (0.45, 0.4, 0.33), 'MULTIPLY'))
    ao = nb.ao(0.15)
    col = nb.mix(nb.math('SUBTRACT', 1.0, ao), col, (0.04, 0.035, 0.03))
    n2 = nb.noise(30, 6, 0.65, obj)
    h = nb.math('ADD', nb.math('MULTIPLY', bt.outputs['Fac'], -1.0), nb.math('MULTIPLY', n2.outputs['Fac'], 0.35))
    hb = nb.bump(h, 1.0, 0.025)
    bsdf = nb.bsdf(**{'Base Color': col, 'Roughness': 0.88, 'Specular IOR Level': 0.3})
    nb.link(hb, bsdf.inputs['Normal'])
    nb.finish(haze_wrap(nb, bsdf.outputs[0]) if haze else bsdf.outputs[0])
    return m


def roof_slate(name='RoofSlate', base=(0.035, 0.09, 0.3), radius=1.3, haze=True):
    nb, m = _new(name)
    if nb is None:
        return m
    vec = _cyl_uv(nb, radius)
    bt = nb.new('ShaderNodeTexBrick')
    bt.inputs['Scale'].default_value = 1.0
    bt.inputs['Brick Width'].default_value = 0.18
    bt.inputs['Row Height'].default_value = 0.1
    bt.inputs['Mortar Size'].default_value = 0.012
    bt.inputs['Color1'].default_value = (*base, 1)
    bt.inputs['Color2'].default_value = (*(x * 0.7 for x in base), 1)
    bt.inputs['Mortar'].default_value = (*(x * 0.3 for x in base), 1)
    bt.offset = 0.5
    nb.link(vec, bt.inputs['Vector'])
    obj = nb.coord('Object')
    n1 = nb.noise(3, 4, 0.6, obj)
    col = nb.mix(nb.mapr(n1.outputs['Fac'], 0.35, 0.7, 0, 0.35, 'LINEAR'), bt.outputs['Color'],
                 nb.mix(1.0, bt.outputs['Color'], (1.4, 1.3, 1.15), 'MULTIPLY'))
    hb = nb.bump(nb.math('MULTIPLY', bt.outputs['Fac'], -1.0), 0.5, 0.02)
    bsdf = nb.bsdf(**{'Base Color': col, 'Roughness': 0.6, 'Specular IOR Level': 0.4})
    nb.link(hb, bsdf.inputs['Normal'])
    nb.finish(haze_wrap(nb, bsdf.outputs[0]) if haze else bsdf.outputs[0])
    return m


def banner(name, emblem_path, base=(0.022, 0.06, 0.28), gold=(0.62, 0.4, 0.12), haze=True):
    """Royal blue banner: gold border + crown emblem (UV), cloth weave, sheen."""
    nb, m = _new(name)
    if nb is None:
        return m
    uv = nb.coord('UV')
    img = bpy.data.images.load(emblem_path, check_existing=True)
    tex = nb.new('ShaderNodeTexImage')
    tex.image = img
    tex.interpolation = 'Cubic'
    nb.link(uv, tex.inputs['Vector'])
    obj = nb.coord('Object')
    n1 = nb.noise(6, 3, 0.5, obj)
    blue = nb.mix(nb.mapr(n1.outputs['Fac'], 0.3, 0.7), tuple(x * 0.6 for x in base), base)
    col = nb.mix(tex.outputs['Alpha'], blue, nb.mix(nb.mapr(n1.outputs['Fac'], 0.3, 0.7), gold,
                                                    tuple(min(1, x * 1.35) for x in gold)))
    w1 = nb.new('ShaderNodeTexWave', _wave_type='BANDS', _bands_direction='X')
    w1.inputs['Scale'].default_value = 300
    nb.link(obj, w1.inputs['Vector'])
    hb = nb.bump(w1.outputs['Fac'], 0.08, 0.002)
    met = nb.math('MULTIPLY', tex.outputs['Alpha'], 0.6)
    bsdf = nb.bsdf(**{'Base Color': col, 'Roughness': nb.mixf(tex.outputs['Alpha'], 0.85, 0.45), 'Metallic': met,
                      'Sheen Weight': 0.6, 'Sheen Tint': (0.5, 0.6, 1.0)})
    nb.link(hb, bsdf.inputs['Normal'])
    nb.finish(haze_wrap(nb, bsdf.outputs[0]) if haze else bsdf.outputs[0])
    m.use_backface_culling = False
    return m


def foliage(name='Leaves', base=(0.03, 0.085, 0.018), light=(0.11, 0.22, 0.035), haze=True):
    """Painted foliage: lighter on top (sky-lit), darker underneath, clumpy noise."""
    nb, m = _new(name)
    if nb is None:
        return m
    geo = nb.new('ShaderNodeNewGeometry')
    sep = nb.new('ShaderNodeSeparateXYZ')
    nb.link(geo.outputs['Normal'], sep.inputs[0])
    up = nb.mapr(sep.outputs['Z'], -0.3, 0.9)
    obj = nb.coord('Object')
    vor = nb.new('ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = 9
    nb.link(obj, vor.inputs['Vector'])
    n1 = nb.noise(5, 4, 0.6, obj)
    col = nb.mix(up, tuple(x * 0.45 for x in base), light)
    col = nb.mix(nb.mapr(vor.outputs['Distance'], 0.0, 0.5, 0.0, 0.5, 'LINEAR'), col, tuple(x * 0.5 for x in base))
    col = nb.mix(nb.mapr(n1.outputs['Fac'], 0.4, 0.7, 0, 0.4, 'LINEAR'), col, (0.32, 0.38, 0.08))
    ao = nb.ao(0.2)
    col = nb.mix(nb.math('SUBTRACT', 1.0, ao), col, (0.01, 0.025, 0.008))
    hb = nb.bump(vor.outputs['Distance'], 0.6, 0.03)
    bsdf = nb.bsdf(**{'Base Color': col, 'Roughness': 0.75, 'Subsurface Weight': 0.15,
                      'Subsurface Radius': (0.3, 0.6, 0.2), 'Subsurface Scale': 0.05, 'Sheen Weight': 0.3})
    nb.link(hb, bsdf.inputs['Normal'])
    nb.finish(haze_wrap(nb, bsdf.outputs[0]) if haze else bsdf.outputs[0])
    return m


def dirt(name='Dirt'):
    nb, m = _new(name)
    if nb is None:
        return m
    obj = nb.coord('Object')
    n1 = nb.noise(6, 5, 0.6, obj)
    col = nb.mix(nb.mapr(n1.outputs['Fac'], 0.3, 0.7), (0.05, 0.04, 0.03), (0.11, 0.09, 0.06))
    n2 = nb.noise(40, 4, 0.6, obj)
    col = nb.mix(nb.mapr(n2.outputs['Fac'], 0.55, 0.7, 0, 0.6, 'LINEAR'), col, (0.06, 0.1, 0.025))
    hb = nb.bump(n2.outputs['Fac'], 0.4, 0.01)
    b = nb.bsdf(**{'Base Color': col, 'Roughness': 0.95})
    nb.link(hb, b.inputs['Normal'])
    nb.finish(b.outputs[0])
    return m


def far(name, color, haze=True, dens=0.03, mx=0.85):
    """Distant shapes (mountains, keep): flat painted colour + strong aerial perspective."""
    nb, m = _new(name)
    if nb is None:
        return m
    geo = nb.new('ShaderNodeNewGeometry')
    sep = nb.new('ShaderNodeSeparateXYZ')
    nb.link(geo.outputs['Normal'], sep.inputs[0])
    up = nb.mapr(sep.outputs['Z'], 0.0, 1.0)
    obj = nb.coord('Object')
    n1 = nb.noise(0.08, 4, 0.6, obj)
    col = nb.mix(up, tuple(x * 0.7 for x in color), tuple(min(1, x * 1.25) for x in color))
    col = nb.mix(nb.mapr(n1.outputs['Fac'], 0.4, 0.6, 0, 0.3, 'LINEAR'), col, (0.12, 0.2, 0.1))
    b = nb.bsdf(**{'Base Color': col, 'Roughness': 0.9})
    nb.finish(haze_wrap(nb, b.outputs[0], dens=dens, start=4.0, mx=mx))
    return m

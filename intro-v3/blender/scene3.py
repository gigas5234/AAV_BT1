"""ROYAL WORKSHOP (AAV intro v3) — scene assembly + render CLI.

    blender -b -P scene3.py -- --var A --still 269 --res 540 --out ../out/kA.png
    blender -b -P scene3.py -- --var A --anim --res 1080 --out ../out/final/f_
"""
import sys, os, math, argparse, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Euler, Matrix
import lib3 as L
from lib3 import R
import mats3 as M
import props3 as PR
import env3 as EN
import knight3 as KN
import bear3 as BR

FRAMES = 270
KSCALE = 0.62          # soldiers (modelled 1.0 tall)
BSCALE = 1.0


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
        d.angle = angle or R(2.5)
    else:
        d.shadow_soft_size = size
    o = bpy.data.objects.new(name, d)
    L.link(o)
    o.location = loc
    aim(o, target)
    return o


VARIANTS = {
    # A — bright kingdom plaza, warm morning sun
    'A': dict(sun=(5.6, (1.0, 0.9, 0.76), 42, -58, R(2.5)), sky=dict(strength=0.34, clouds=0.5), expo=-0.35,
              plants=0, banners=2, rim=650, fill=260, haze=(0.66, 0.75, 0.88)),
    # B — the royal workshop with lush greenery (ivy, planters, more trees)
    'B': dict(sun=(4.6, (1.0, 0.9, 0.78), 40, -52, R(5)), expo=-0.25, sky=dict(strength=0.42, clouds=0.42,
              zenith=(0.2, 0.4, 0.78), horizon=(0.76, 0.84, 0.88)), plants=2, banners=2, rim=520, fill=300,
              haze=(0.68, 0.78, 0.86)),
    # C — castle walls and blue banners, golden hour, premium contrast
    'C': dict(sun=(6.5, (1.0, 0.76, 0.52), 24, -68, R(2)), expo=-0.12, sky=dict(strength=0.3, clouds=0.6,
              zenith=(0.12, 0.27, 0.68), horizon=(0.85, 0.78, 0.7)), plants=1, banners=4, rim=900, fill=200,
              haze=(0.78, 0.74, 0.72)),
}


def build(var='A', fast=False):
    s = L.reset()
    V = VARIANTS[var]
    t0 = time.time()
    rig = {'var': var}
    # ── monument ─────────────────────────────────────────────────────────────
    g = M.gold()
    Lt = {}
    for k, ch in (('A1', 'A'), ('A2', 'A'), ('V', 'V')):
        Lt[k] = PR.letter(ch, k, g)
    gap = 0.07
    total = sum(Lt[k]['w'] for k in Lt) + 2 * gap
    ped, top, front_y = PR.pedestal(total + 0.95)
    x = -total / 2
    LY = 0.42
    for k in ('A1', 'A2', 'V'):
        Lt[k]['x'] = x + Lt[k]['w'] / 2
        x += Lt[k]['w'] + gap
        Lt[k]['base'].location = (Lt[k]['x'], LY, top)
    rig.update(L=Lt, top=top, front_y=front_y, LY=LY, total=total)
    rig['apex'] = {k: L.bounds(Lt[k]['mesh'])[1].z for k in Lt}
    rig['plaque'] = PR.plaque(front_y, 0.215, M.bronze_plaque(), M.enamel(), g, width=1.78, height=0.25)
    rig['crown'] = PR.crown(1.0)
    rig['cat'] = PR.catapult((-1.12, -2.0, 0), R(-25), 0.95)
    # ── characters ───────────────────────────────────────────────────────────
    for n, kind, gth in (('K1', 'K1', 1.0), ('K2', 'K2', 1.16), ('K3', 'K3', 0.94), ('AR', 'AR', 0.96)):
        P = KN.build(n, kind, gth)
        P['root'].scale = (KSCALE,) * 3
        rig[n] = P
    B = BR.build('Bear')
    B['root'].scale = (BSCALE,) * 3
    rig['B'] = B
    print('chars', time.time() - t0)
    # ── environment ──────────────────────────────────────────────────────────
    EN.ground()
    EN.cobbles(-6.0, 6.0, -6.0, 6.2, holes=[(-(total + 1.1) / 2, (total + 1.1) / 2, front_y - 0.05, front_y + 1.3)])
    EN.wall(h=4.0, gate_x=-1.85, gate_w=1.25, gate_h=2.2, moss=0.6 if V['plants'] else 0.25)
    EN.tower('TowerL', -3.55, 7.0, 0.95, 5.9, 2.4)
    EN.tower('TowerR', 3.6, 7.15, 0.9, 5.5, 2.25)
    EN.mountains()
    rig['wind'] = []
    bxs = {2: (-0.55, 1.75), 4: (-2.85, -0.62, 1.78, 3.0)}[V['banners']]
    for i, bx in enumerate(bxs):
        o, drv = EN.banner(f'Banner{i}', (bx, 6.1, 3.86), w=0.74, h=2.2, phase=i * 1.7)
        rig['wind'].append(drv)
    leaf = M.foliage()
    EN.tree('TreeL', -2.4, 8.6, 6.0, 1.5, 3, leaf)
    EN.tree('TreeR', 2.6, 9.2, 5.6, 1.4, 5, leaf)
    EN.bush('BushL', -3.0, 5.75, 0.45, 4, leaf)
    EN.bush('BushR', 2.8, 5.7, 0.42, 7, leaf)
    if V['plants'] >= 1:
        EN.tree('TreeM', 0.6, 10.5, 5.2, 1.3, 9, leaf)
        EN.bush('BushL2', -0.9, 5.8, 0.36, 12, leaf)
    if V['plants'] >= 2:
        EN.ivy('IvyL', -2.9, 6.18, 0.2, 1.4, 3.0, 6)
        EN.ivy('IvyR', 2.7, 6.18, 0.2, 1.4, 2.6, 8)
        for i, (px, py) in enumerate(((-2.35, 0.9), (2.4, 0.95))):
            pot = M.stone_blocks('Terracotta', (0.32, 0.12, 0.05), (0.4, 0.16, 0.07))
            o = KN.prim('cylinder', f'Pot{i}', pot, None, loc=(px, py, 0.18), radius=0.2, depth=0.36, vertices=24,
                        bevel=0.02)
            L.set_point_attr(o.data, 'rand', [0.5] * len(o.data.vertices))
            EN.bush(f'PotBush{i}', px, py, 0.3, 20 + i, leaf).location.z += 0.32
    EN.grass_tufts('GrassWall', (-6, 6, 5.3, 6.15), 90, 8)
    EN.grass_tufts('GrassFront', (-2.2, -1.4, -2.6, -0.8), 16, 9)
    EN.grass_tufts('GrassFrontR', (1.3, 2.4, -2.4, -0.6), 14, 10)
    EN.crate('CrateA', (1.55, -1.7, 0), 0.5, R(14))
    EN.crate('CrateB', (2.05, -1.05, 0), 0.44, R(-8))
    EN.crate('CrateC', (1.62, -1.6, 0.5), 0.38, R(32))
    EN.barrel('Barrel', (2.35, -0.15, 0))
    EN.rope_coil('RopeCoil', (-1.75, -1.1, 0))
    EN.mallet('Mallet', (0.95, -2.2, 0.0), R(30))
    EN.workbench('Bench', (-2.6, 3.6, 0), R(8))
    # ── light ────────────────────────────────────────────────────────────────
    energy, col, elev, azim, ang = V['sun']
    d = Vector((math.sin(R(azim)) * math.cos(R(elev)), -math.cos(R(azim)) * math.cos(R(elev)), math.sin(R(elev))))
    sun = light('SUN', 'Sun', tuple(d * 20), (0, 0, 0), energy, col, angle=ang)
    rig['sun'] = sun
    rig['expo'] = V.get('expo', 0.0)
    EN.sky(**V['sky'])
    light('AREA', 'Fill', (7, -7, 3), (0, 0.5, 1.2), V['fill'], (0.75, 0.85, 1.0), size=8)
    light('AREA', 'Rim', (2.5, 5.0, 5.5), (0, 0.8, 1.4), V['rim'], (1.0, 0.88, 0.72), size=4)
    for m in bpy.data.materials:            # re-tint the aerial perspective per variant
        if m.node_tree:
            for n in m.node_tree.nodes:
                if n.type == 'EMISSION' and n.inputs['Color'].default_value[:3] == (0.62, 0.72, 0.86) or \
                        (n.type == 'EMISSION' and abs(n.inputs['Color'].default_value[0] - 0.62) < 1e-3):
                    n.inputs['Color'].default_value = (*V['haze'], 1)
    # ── camera ───────────────────────────────────────────────────────────────
    cd = bpy.data.cameras.new('Cam')
    cd.lens = 29
    cd.sensor_fit = 'VERTICAL'
    cd.sensor_height = 24
    cam = bpy.data.objects.new('Cam', cd)
    L.link(cam)
    s.camera = cam
    cam.location = (0.12, -8.4, 2.55)
    aim(cam, (0.08, 0.6, 0.95))
    cd.dof.use_dof = True
    cd.dof.focus_distance = 8.9
    cd.dof.aperture_fstop = 2.6
    rig['cam'] = cam
    print('built', time.time() - t0)
    return rig


def render_settings(res, samples=48, mblur=False, expo=0.0):
    s = bpy.context.scene
    s.render.engine = 'BLENDER_EEVEE'
    s.render.resolution_x = res
    s.render.resolution_y = int(round(res * 16 / 9))
    s.render.resolution_percentage = 100
    s.render.fps = 30
    s.frame_start, s.frame_end = 0, FRAMES - 1
    e = s.eevee
    e.taa_render_samples = samples
    e.use_raytracing = True
    e.ray_tracing_options.resolution_scale = '2'
    e.use_shadows = True
    e.shadow_ray_count = 2
    e.shadow_step_count = 10
    e.use_fast_gi = True
    e.fast_gi_distance = 1.5
    s.render.use_motion_blur = mblur
    if mblur:
        s.render.motion_blur_shutter = 0.3
    try:
        s.view_settings.view_transform = 'AgX'
        s.view_settings.look = 'AgX - Medium High Contrast'
        s.view_settings.exposure = expo
    except Exception as ex:
        print('view', ex)
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGB'


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument('--var', default='A')
    ap.add_argument('--still', type=int, default=None)
    ap.add_argument('--stills', default=None)
    ap.add_argument('--anim', action='store_true')
    ap.add_argument('--start', type=int, default=0)
    ap.add_argument('--end', type=int, default=FRAMES - 1)
    ap.add_argument('--res', type=int, default=540)
    ap.add_argument('--samples', type=int, default=48)
    ap.add_argument('--mblur', action='store_true')
    ap.add_argument('--out', default='../out/test.png')
    ap.add_argument('--save', default=None)
    ap.add_argument('--noanim', action='store_true')
    a = ap.parse_args(argv)
    rig = build(a.var)
    if not a.noanim:
        import anim3
        anim3.animate(rig)
    render_settings(a.res, a.samples, a.mblur, rig.get('expo', 0.0))
    s = bpy.context.scene
    if a.save:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save))
    if a.still is not None or a.stills:
        frames = [a.still] if a.still is not None else [int(f) for f in a.stills.split(',')]
        for f in frames:
            s.frame_set(f)
            out = a.out if a.still is not None else a.out.replace('#', f'{f:03d}')
            s.render.filepath = os.path.abspath(out)
            bpy.ops.render.render(write_still=True)
    if a.anim:
        s.frame_start, s.frame_end = a.start, a.end
        s.render.filepath = os.path.abspath(a.out)
        bpy.ops.render.render(animation=True)


if __name__ == '__main__':
    main()

"""ROYAL WORKSHOP — the 9-second performance (270 frames @ 30 fps).

0.0–2.0  Royal Construction: two knights shove the first A home (one slips), the rope
         knight lowers the second A.  Banners breathe in the wind.
2.0–4.0  Unexpected Help: the A lands, tips over the knights — a bear lumbers in and
         stops it with one paw. Freeze: knights look up, bear looks down (0.4 s).
         He nudges it upright with a finger.
4.0–6.7  Crown Operation: the bear flicks the upside-down Λ into a V (annoyed). The
         archer cranks the winch (wood strains, rope tight), pulls the pin — the crown
         flies a long arc while the knights' heads follow it one after another.
6.7–9.0  The Royal Signature: the crown lands on the A (squash, wobble) — the jolt drops
         the crooked plaque level. Cheers. The bear yawns and slowly closes one eye.
"""
import math
import bpy
from mathutils import Vector, Matrix, Euler, Quaternion
import lib3 as L
from lib3 import key, linearize, R
import knight3 as KN
import bear3 as BR
import props3 as PR
import env3 as EN

FPS = 30
N = 270
TAU = 2 * math.pi

# ── TIMING (seconds) ───────────────────────────────────────────────────────────
T_A1_STOP = 1.5
T_SLIP = 0.82
T_A2_LAND = 2.45
T_TIP0, T_CATCH = 2.62, 3.12
T_BEAR0, T_BEAR1 = 1.95, 3.0          # bear walks in
T_FREEZE0, T_FREEZE1 = 3.22, 3.66     # the stare
T_UP0, T_UP1 = 3.7, 3.98              # one-finger nudge upright
T_ANNOY = 4.05
T_FLICK, T_V_LAND = 4.42, 4.78
T_CRANK0, T_CRANK1 = 4.15, 5.2
T_PIN = 5.42
T_FIRE = 5.47
T_LAUNCH, T_LAND = 5.6, 6.66
T_CHEER = 6.8
T_YAWN0, T_YAWN1 = 7.15, 7.85
T_WINK0, T_WINK1 = 8.05, 8.6
CAM_W0, CAM_W1 = 1.9, 3.45            # camera widens


# ── curves ─────────────────────────────────────────────────────────────────────
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, w):
    return a + (b - a) * w


def seg(t, a, b):
    return clamp((t - a) / (b - a)) if b > a else float(t >= a)


def ease_io(x):
    x = clamp(x)
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def ease_out(x, p=3):
    return 1 - (1 - clamp(x)) ** p


def ease_in(x, p=2):
    return clamp(x) ** p


def back_out(x, s=1.7):
    x = clamp(x) - 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


EASE = {'io': ease_io, 'out': ease_out, 'in': ease_in, 'lin': clamp, 'back': back_out, 's': smooth}


def spring(t, t0, amp, freq=3.0, decay=5.0):
    if t < t0:
        return 0.0
    d = t - t0
    return amp * math.exp(-decay * d) * math.sin(TAU * freq * d)


def bump(t, t0, t1):
    x = seg(t, t0, t1)
    return math.sin(math.pi * x) if 0 < x < 1 else 0.0


def track(t, pts):
    if t <= pts[0][0]:
        return pts[0][1]
    for i in range(1, len(pts)):
        if t <= pts[i][0]:
            t0, v0 = pts[i - 1][0], pts[i - 1][1]
            t1, v1 = pts[i][0], pts[i][1]
            e = pts[i][2] if len(pts[i]) > 2 else 'io'
            w = EASE[e](seg(t, t0, t1))
            if isinstance(v0, tuple):
                return tuple(lerp(a, b, w) for a, b in zip(v0, v1))
            return lerp(v0, v1, w)
    return pts[-1][1]


# ── knight poses ───────────────────────────────────────────────────────────────
def kp(**kw):
    p = dict(hips=(0, 0, 0), head=(0, 0, 0), armL=(R(4), R(-6), 0), armR=(R(4), R(6), 0), foreL=R(-12),
             foreR=R(-12), legL=(0, 0, 0), legR=(0, 0, 0), kneeL=0.0, kneeR=0.0, squash=1.0, lift=0.0,
             lid=0.78, brow=0.0, tilt=0.0, mouth=0.15, mw=1.0, gaze=(0.0, 0.0))
    p.update(kw)
    return p


def kmix(a, b, w):
    out = {}
    for k in a:
        va, vb = a[k], b[k]
        out[k] = tuple(lerp(x, y, w) for x, y in zip(va, vb)) if isinstance(va, tuple) else lerp(va, vb, w)
    return out


def kblend(t, keys):
    if t <= keys[0][0]:
        return dict(keys[0][1])
    for i in range(1, len(keys)):
        if t <= keys[i][0]:
            e = keys[i][2] if len(keys[i]) > 2 else 'io'
            return kmix(keys[i - 1][1], keys[i][1], EASE[e](seg(t, keys[i - 1][0], keys[i][0])))
    return dict(keys[-1][1])


STAND = kp()
PUSH = kp(hips=(R(34), 0, 0), armL=(R(-70), R(-8), 0), armR=(R(-70), R(8), 0), foreL=R(-20), foreR=R(-20),
          head=(R(-24), 0, 0), legL=(R(-16), 0, 0), legR=(R(34), 0, 0), kneeL=R(18), kneeR=R(6), squash=0.97,
          lid=0.35, brow=-0.008, tilt=R(10), mouth=0.1, mw=1.3)
SLIP = kp(hips=(R(10), 0, R(-6)), armL=(R(-120), R(-40), 0), armR=(R(-40), R(50), 0), foreL=R(-30), foreR=R(-10),
          head=(R(-6), 0, R(8)), legL=(R(-60), 0, 0), legR=(R(30), 0, 0), kneeL=R(4), kneeR=R(24), lid=1.0,
          brow=0.02, tilt=R(-8), mouth=0.8, mw=0.7)
LOOKUP = kp(hips=(R(-8), 0, 0), head=(R(-30), 0, 0), armL=(R(-6), R(-12), 0), armR=(R(-6), R(12), 0), lid=0.95,
            brow=0.016, mouth=0.3, mw=0.8, gaze=(0, R(-18)))
SHOCK = kp(hips=(R(-12), 0, 0), head=(R(-24), 0, 0), armL=(R(-140), R(34), 0), armR=(R(-140), R(-34), 0),
           foreL=R(-40), foreR=R(-40), legL=(R(-10), R(-8), 0), legR=(R(12), R(8), 0), kneeL=R(20), kneeR=R(20),
           squash=0.94, lid=1.0, brow=0.024, tilt=R(-10), mouth=1.0, mw=0.65, gaze=(0, R(-16)))
BRACE = kp(hips=(R(-4), 0, 0), head=(R(-30), 0, 0), armL=(R(-168), R(18), 0), armR=(R(-168), R(-18), 0),
           foreL=R(-8), foreR=R(-8), legL=(R(-14), R(-12), 0), legR=(R(14), R(12), 0), kneeL=R(30), kneeR=R(30),
           squash=0.9, lid=0.2, brow=-0.01, tilt=R(14), mouth=0.2, mw=1.4)
STARE = kp(hips=(R(-10), 0, 0), head=(R(-40), 0, R(18)), armL=(R(-100), R(-12), 0), armR=(R(-100), R(12), 0),
           foreL=R(-20), foreR=R(-20), lid=1.0, brow=0.024, mouth=0.45, mw=0.6, gaze=(R(8), R(-20)))
CHEER1 = kp(hips=(R(-8), 0, 0), armL=(R(-158), R(40), 0), armR=(R(-158), R(-40), 0), foreL=R(-10), foreR=R(-10),
            head=(R(-18), 0, 0), lid=0.35, brow=0.018, mouth=1.0, mw=1.3)
CHEER2 = kp(hips=(R(-4), 0, R(-6)), armL=(R(8), R(-10), 0), armR=(R(-150), R(-42), 0), foreL=R(-20), foreR=R(-60),
            head=(R(-14), 0, R(-10)), lid=0.4, brow=0.015, mouth=0.9, mw=1.4)
ROPE = kp(hips=(R(-22), 0, 0), armL=(R(-160), R(-4), 0), armR=(R(-168), R(4), 0), foreL=R(-14), foreR=R(-10),
          head=(R(-24), 0, 0), legL=(R(-30), 0, 0), legR=(R(10), 0, 0), kneeL=R(10), kneeR=R(14), lid=0.4,
          brow=-0.006, tilt=R(10), mouth=0.2, mw=1.3, gaze=(0, R(-14)))
TIPTOE = kp(hips=(R(12), 0, 0), armL=(R(-176), R(10), 0), armR=(R(-176), R(-10), 0), foreL=R(-2), foreR=R(-2),
            legL=(R(-22), 0, 0), legR=(R(24), 0, 0), kneeL=R(4), kneeR=R(4), head=(R(-30), 0, 0), lid=1.0,
            brow=0.022, tilt=R(-8), mouth=0.9, mw=0.6)
SIT = kp(hips=(R(-34), 0, 0), armL=(R(-60), R(-40), 0), armR=(R(-60), R(40), 0), foreL=R(-20), foreR=R(-20),
         head=(R(8), 0, R(8)), legL=(R(-84), R(-10), 0), legR=(R(-78), R(10), 0), kneeL=R(30), kneeR=R(24),
         lift=-0.15, lid=0.3, brow=-0.004, mouth=0.25)
CRANK = kp(hips=(R(26), 0, 0), armL=(R(-75), R(-4), 0), armR=(R(-75), R(4), 0), foreL=R(-30), foreR=R(-30),
           head=(R(-14), 0, 0), legL=(R(-18), R(-8), 0), legR=(R(22), R(8), 0), kneeL=R(26), kneeR=R(10),
           squash=0.96, lid=0.45, brow=-0.008, tilt=R(10), mouth=0.15, mw=1.3)
YANK = kp(hips=(R(-22), 0, R(8)), armL=(R(-40), R(-20), 0), armR=(R(-30), R(20), 0), foreL=R(-50), foreR=R(-70),
          head=(R(-16), 0, R(-12)), legL=(R(-30), R(-8), 0), legR=(R(10), R(8), 0), kneeL=R(10), kneeR=R(30),
          lid=0.95, brow=0.02, mouth=0.7, mw=0.8)
CLAP = kp(hips=(R(-6), 0, 0), armL=(R(-80), R(-6), R(-30)), armR=(R(-80), R(6), R(30)), foreL=R(-50), foreR=R(-50),
          head=(R(-24), 0, 0), lid=0.4, brow=0.016, mouth=1.0, mw=1.2)


class Follow:
    def __init__(self, k=180.0, c=11.0):
        self.a, self.v, self.k, self.c = 0.0, 0.0, k, c

    def step(self, target, dt=1 / FPS):
        acc = -self.k * (self.a - target) - self.c * self.v
        self.v += acc * dt
        self.a += self.v * dt
        return self.a


def walk(p, t, speed, amp=R(30)):
    ph = TAU * speed * t
    q = dict(p)
    q['legL'] = (p['legL'][0] + amp * math.sin(ph), p['legL'][1], p['legL'][2])
    q['legR'] = (p['legR'][0] - amp * math.sin(ph), p['legR'][1], p['legR'][2])
    q['kneeL'] = p['kneeL'] + amp * 0.9 * max(0.0, math.sin(ph + 1.4))
    q['kneeR'] = p['kneeR'] + amp * 0.9 * max(0.0, -math.sin(ph + 1.4))
    q['armL'] = (p['armL'][0] - amp * 0.4 * math.sin(ph), p['armL'][1], p['armL'][2])
    q['armR'] = (p['armR'][0] + amp * 0.4 * math.sin(ph), p['armR'][1], p['armR'][2])
    q['lift'] = p['lift'] + 0.03 * abs(math.sin(ph)) * (amp / R(30))
    return q


def tremble(p, t, amt):
    q = dict(p)
    q['squash'] = p['squash'] + amt * math.sin(TAU * 13 * t)
    q['hips'] = (p['hips'][0], p['hips'][1], p['hips'][2] + amt * 0.6 * math.sin(TAU * 11 * t + 1))
    return q


def blink(t, times, dur=0.14):
    v = 1.0
    for b in times:
        if b <= t <= b + dur:
            v = min(v, abs(math.cos(math.pi * (t - b) / dur)))
    return v


def hops(t, t0, h1=0.22, h2=0.13):
    up = max(0.0, bump(t, t0, t0 + 0.34) * h1) + max(0.0, bump(t, t0 + 0.42, t0 + 0.7) * h2)
    land = bump(t, t0 + 0.32, t0 + 0.42) + bump(t, t0 + 0.68, t0 + 0.8)
    return up, 0.35 * up - 0.12 * land


def arm_euler(pose_rot, side, apose):
    s = 1 if side == 'L' else -1
    Rp = Euler(pose_rot, 'XYZ').to_matrix()
    Rd = Matrix.Rotation(R(apose) * s, 3, 'Y')
    return (Rp @ Rd).to_euler('XYZ')


def apply_knight(P, f, root, rz, p, plume, cape, scale):
    x, y, z = root
    key(P['root'], f, loc=(x, y, z + p['lift'] * scale), rot=(0, 0, rz))
    key(P['hips'], f, rot=p['hips'])
    sq = p['squash']
    key(P['body'], f, scale=(1 / math.sqrt(sq), 1 / math.sqrt(sq), sq))
    key(P['neck'], f, rot=(p['head'][0] * 0.4, p['head'][1] * 0.4, p['head'][2] * 0.4))
    key(P['head'], f, rot=(p['head'][0] * 0.6, p['head'][1] * 0.6, p['head'][2] * 0.6))
    for side in ('L', 'R'):
        key(P['arm' + side], f, rot=tuple(arm_euler(p['arm' + side], side, KN.APOSE)))
        key(P['fore' + side], f, rot=(p['fore' + side], 0, 0))
        key(P['leg' + side], f, rot=p['leg' + side])
        key(P['foot' + side], f, rot=(p['knee' + side], 0, 0))
    KN.face(P, lid=p['lid'], brow=p['brow'], tilt=p['tilt'], mouth=p['mouth'], mouth_w=p['mw'], gaze=p['gaze'])
    for side in ('L', 'R'):
        for k in ('lid', 'brow', 'eye'):
            o = P[k + side]
            o.keyframe_insert('rotation_euler', frame=f)
            if k == 'brow':
                o.keyframe_insert('location', frame=f)
    P['mouth'].keyframe_insert('scale', frame=f)
    if 'plume' in P:
        key(P['plume'], f, rot=(plume, 0, 0))
    if 'cape' in P:
        key(P['cape'], f, rot=(cape, 0, 0))


def look_at_angles(head_pos, target, rz):
    """(pitch, yaw) for a character facing -Y rotated by rz to look at target."""
    d = Vector(target) - Vector(head_pos)
    d = Matrix.Rotation(-rz, 3, 'Z') @ d
    yaw = math.atan2(d.x, -d.y)
    pitch = -math.atan2(d.z, math.hypot(d.x, d.y))
    return pitch, yaw


# ── two-bone IK for the bear's arm ─────────────────────────────────────────────
def ik_arm(B, side, target, pole=Vector((0, 0.6, -1.0))):
    """Rotations for arm/fore pivots so the paw reaches `target` (world)."""
    bpy.context.view_layer.update()
    arm, fore, paw = B['arm' + side], B['fore' + side], B['paw' + side]
    S = arm.matrix_world.translation.copy()
    Mp = arm.parent.matrix_world.to_3x3().normalized()
    sc = arm.parent.matrix_world.to_scale()[0]
    a = fore.location.length * sc
    b = (paw.location.length + 0.16) * sc
    T = Vector(target)
    d = T - S
    dist = min(max(d.length, abs(a - b) + 1e-3), a + b - 1e-3)
    dn = d.normalized()
    pl = (Mp @ pole)
    pl = (pl - dn * pl.dot(dn)).normalized()
    cosA = (a * a + dist * dist - b * b) / (2 * a * dist)
    A = math.acos(clamp(cosA, -1, 1))
    u = (dn * math.cos(A) + pl * math.sin(A)).normalized()
    Ew = S + u * a
    v = (T - Ew).normalized()
    rest_u = fore.location.normalized()
    rest_v = paw.location.normalized()
    Ra = (rest_u.rotation_difference(Mp.inverted() @ u)).to_matrix()
    Rf = rest_v.rotation_difference((Mp @ Ra).inverted() @ v).to_matrix()
    return Ra.to_euler('XYZ'), Rf.to_euler('XYZ')


def slerp_e(e0, e1, w):
    q0 = Euler(e0, 'XYZ').to_quaternion()
    q1 = Euler(e1, 'XYZ').to_quaternion()
    return q0.slerp(q1, clamp(w)).to_euler('XYZ')


# ── main ───────────────────────────────────────────────────────────────────────
def animate(rig):
    sc = bpy.context.scene
    top, LY = rig['top'], rig['LY']
    Lt = rig['L']
    xA1, xA2, xV = Lt['A1']['x'], Lt['A2']['x'], Lt['V']['x']
    hw = Lt['A2']['w'] / 2
    K1, K2, K3, AR, B = rig['K1'], rig['K2'], rig['K3'], rig['AR'], rig['B']
    crown, cat, cam = rig['crown'], rig['cat'], rig['cam']
    KS = K1['root'].scale[0]
    apex = rig['apex']
    for drv in rig.get('wind', []):
        EN.animate_wind(drv, N)
    follow = {n: (Follow(), Follow(140, 9)) for n in ('K1', 'K2', 'K3', 'AR')}
    prev = {}
    keyed = set()

    def K(o, f, **kw):
        key(o, f, **kw)
        keyed.add(o)

    # catapult frame
    cr = cat['root']
    cs = cr.scale[0]
    crz = cr.rotation_euler.z
    Rz = Matrix.Rotation(crz, 3, 'Z')
    cpos = Vector(cr.location)

    def cat_local(v):
        return cpos + Rz @ (Vector(v) * cs)

    def cup_world(theta):
        # arm pivot at (0,0,0.6); cup at (0,-0.78,0.05) in arm space, rotated by theta about X
        c = Matrix.Rotation(theta, 3, 'X') @ Vector((0, -0.78, 0.09))
        return cat_local(Vector((0, 0, 0.6)) + c)

    COCK = R(26)
    target = Vector((xA2, LY, apex['A2'] - 0.045))
    theta_launch = R(-78)
    launch = cup_world(theta_launch)
    flight = T_LAND - T_LAUNCH
    g = 9.0
    v0 = (target - launch) / flight + Vector((0, 0, 0.5 * g * flight))

    def crown_pos(t):
        if t < T_LAUNCH:
            return None
        d = min(t, T_LAND) - T_LAUNCH
        return launch + v0 * d - Vector((0, 0, 0.5 * g * d * d))

    # camera keys
    cam0_loc, cam0_tgt = Vector((-0.5, -4.9, 1.72)), Vector((-0.62, 0.5, 0.92))
    cam1_loc, cam1_tgt = Vector(cam.location), Vector((0.08, 0.6, 0.95))
    lens0, lens1 = 31.0, cam.data.lens

    ar_home = Vector(cat_local((0.62, 0.42, 0)))
    ar_home.z = 0
    ar_face = crz - R(90)            # stands on the catapult's +X side, faces the crank (local -X)

    for f in range(N):
        t = f / FPS
        sc.frame_current = f

        # ── A1: shoved left in surges ────────────────────────────────────────
        x0 = xA1 + 0.95
        prog = track(t, [(0.0, 0.0), (0.4, 0.22), (0.62, 0.25, 's'), (T_SLIP, 0.27, 's'), (1.05, 0.62),
                         (1.18, 0.66, 's'), (T_A1_STOP, 1.0, 'out')])
        a1x = lerp(x0, xA1, prog)
        jig = 0.01 * math.sin(TAU * 9 * t) * (bump(t, 0.4, 0.62) + bump(t, 1.05, 1.18))
        rock = spring(t, T_A1_STOP, -0.06, 2.6, 4.5) + spring(t, T_LAND + 0.05, 0.015, 3.5, 6)
        hit1 = spring(t, T_LAND + 0.05, 1.0, 3.2, 6)
        K(Lt['A1']['base'], f, loc=(a1x + jig, LY, top), rot=(0, rock, 0), scale=(1, 1, 1 - 0.025 * hit1))

        # ── A2: lowered on the rope, lands, tips left, caught, nudged upright ─
        a2z = track(t, [(0.0, 3.6), (0.9, 3.45), (1.6, 1.7, 'lin'), (1.7, 1.42, 'in'), (1.8, 1.5, 'out'),
                        (2.28, 0.55, 'io'), (T_A2_LAND, 0.0, 'in')])
        sway = 0.05 * math.sin(TAU * 0.9 * t + 0.6) * (1 - seg(t, 2.0, 2.4)) if t < T_A2_LAND else 0.0
        land_sq = spring(t, T_A2_LAND, 0.08, 3.4, 7)
        lean2 = 0.0
        if t >= T_A2_LAND:
            lean2 = track(t, [(T_A2_LAND, 0.0), (T_A2_LAND + 0.1, -0.05, 'out'), (T_TIP0, 0.02, 'io'),
                              (T_CATCH, 0.6, 'in'), (T_CATCH + 0.07, 0.55, 'out'), (T_UP0, 0.56, 's'),
                              (T_UP1, -0.035, 'io'), (T_UP1 + 0.12, 0.0, 'out')])
            lean2 += spring(t, T_UP1 + 0.12, 0.025, 3.0, 6)
        phi = -lean2 + sway
        pivot = -hw if phi <= 0 else hw
        dx = pivot - pivot * math.cos(phi)
        dz = pivot * math.sin(phi)
        crown_hit = spring(t, T_LAND, 1.0, 3.0, 5.5) if t >= T_LAND else 0.0
        a2sq = 1 - land_sq * 0.5 - 0.06 * crown_hit
        K(Lt['A2']['base'], f, loc=(xA2 + dx, LY, top + a2z + dz), rot=(0, phi, 0),
          scale=(1 + 0.035 * crown_hit, 1, a2sq))
        A2top = Vector((xA2 + dx + math.sin(phi) * (apex['A2'] - top), LY,
                        top + a2z + dz + math.cos(phi) * (apex['A2'] - top)))

        # ── V: upside down (Λ) until the flick ───────────────────────────────
        fl = seg(t, T_FLICK, T_V_LAND)
        hop = 0.5 * math.sin(math.pi * fl) if 0 < fl < 1 else 0.0
        spin = math.pi * (1 - ease_io(fl)) if fl < 1 else 0.0
        vland = spring(t, T_V_LAND, 1.0, 3.3, 6) if t >= T_V_LAND else 0.0
        vcr = spring(t, T_LAND + 0.08, 0.015, 3.0, 6)
        K(Lt['V']['base'], f, loc=(xV, LY, top + hop), rot=(0, vcr, 0), scale=(1 + 0.03 * vland, 1, 1 - 0.05 * vland))
        K(Lt['V']['spin'], f, rot=(0, spin, 0))

        # ── plaque: crooked (right side high), the landing jolt drops it level ─
        pl = R(-5.5) if t < T_LAND + 0.02 else R(-5.5) * (1 - ease_in(seg(t, T_LAND + 0.02, T_LAND + 0.12), 2))
        pl += spring(t, T_LAND + 0.12, R(1.6), 4.2, 7)
        K(rig['plaque'], f, rot=(0, pl, 0))

        # ── catapult: crank, strain, fire ────────────────────────────────────
        crank = track(t, [(T_CRANK0, 0.0), (T_CRANK1, 2 * TAU, 'io')])
        theta = COCK + R(9) * smooth(seg(t, T_CRANK0, T_CRANK1))
        strain = R(1.2) * math.sin(TAU * 5 * t) * bump(t, T_CRANK0 + 0.2, T_PIN)
        theta += strain
        if t >= T_FIRE:
            theta = track(t, [(T_FIRE, COCK + R(9)), (T_FIRE + 0.13, R(-104), 'in'), (T_FIRE + 0.2, R(-92), 'out'),
                              (T_FIRE + 0.36, R(-99), 's'), (T_FIRE + 0.9, R(-96))])
        K(cat['arm'], f, rot=(theta, 0, 0))
        K(cat['crank'], f, rot=(crank, 0, 0))
        pin_out = 0.12 * ease_out(seg(t, T_PIN, T_PIN + 0.08))
        K(cat['pin'], f, loc=(-pin_out, -0.1, 0.27))
        K(cr, f, rot=(spring(t, T_FIRE + 0.1, 0.035, 4, 7), 0, crz))
        # winch rope: drum → arm (taut while cocked, whips slack after release)
        arm_pt = cat_local(Vector((0, 0, 0.6)) + Matrix.Rotation(theta, 3, 'X') @ Vector((0, -0.5, -0.03)))
        drum = cat_local((0, 0.4, 0.38))
        if t < T_FIRE:
            mid = (arm_pt + drum) / 2 + Vector((0, 0, -0.004 * (1 - smooth(seg(t, T_CRANK0, T_CRANK1)))))
            pts = [drum, drum.lerp(arm_pt, 0.25), mid, drum.lerp(arm_pt, 0.75), arm_pt]
        else:
            slack = ease_out(seg(t, T_FIRE, T_FIRE + 0.3))
            end = drum.lerp(cat_local((0.05, -0.25, 0.18)), slack)
            wob = spring(t, T_FIRE, 0.08, 6, 6)
            pts = [drum, drum.lerp(end, 0.3) + Vector((0, 0, wob)), drum.lerp(end, 0.55) + Vector((0, 0, -wob)),
                   drum.lerp(end, 0.8) + Vector((0, 0, wob * 0.5)), end]
        PR.set_curve(cat['rope'], pts, f)

        # ── crown ────────────────────────────────────────────────────────────
        if t < T_LAUNCH:
            c = cup_world(theta) + Vector((0, 0, 0.02))
            crot = (theta * 0.6, 0, crz)
            csq = 1.0 - 0.06 * bump(t, T_FIRE - 0.02, T_FIRE + 0.06)
        elif t < T_LAND:
            c = crown_pos(t)
            u = (t - T_LAUNCH) / flight
            crot = (TAU * ease_out(u, 1.6) + R(30) * (1 - u) + R(-46) * u, R(10) * math.sin(TAU * u),
                    lerp(crz, crz + R(25), u))
            crot = (crot[0] if u < 0.999 else 0.0, crot[1], crot[2])
            csq = 1.0 + 0.04 * bump(t, T_LAUNCH, T_LAUNCH + 0.2)
        else:
            c = target + Vector((0, 0, 0.05 * max(0.0, spring(t, T_LAND, 1.0, 2.2, 6.0))))
            c.z -= (1 - a2sq) * (apex['A2'] - top)
            settle = 1 - ease_out(seg(t, T_LAND, T_LAND + 0.25))
            crot = (R(4) * spring(t, T_LAND, 1.0, 2.6, 5), spring(t, T_LAND, 0.05, 2.6, 5), crz + R(25) * settle)
            csq = 1 - 0.1 * spring(t, T_LAND, 1.0, 3.2, 6)
        if T_LAUNCH <= t < T_LAND:
            u = (t - T_LAUNCH) / flight
            if u > 0.82:      # last tumble eases to upright so it lands flat
                w = smooth((u - 0.82) / 0.18)
                crot = (lerp(crot[0] % TAU if crot[0] % TAU < math.pi else crot[0] % TAU - TAU, 0.0, w),
                        lerp(crot[1], 0.0, w), crot[2])
        K(crown['root'], f, loc=tuple(c), rot=crot)
        K(crown['body'], f, scale=(1 / math.sqrt(csq), 1 / math.sqrt(csq), csq))
        cpos_t = Vector(c)

        def crown_at(td):
            cp = crown_pos(td)
            return cp if cp is not None else (cup_world(theta) if td < T_LAUNCH else target)

        # ── K1 & K2 ──────────────────────────────────────────────────────────
        stall = bump(t, 0.4, 0.62) + bump(t, 1.05, 1.18)
        moving = 1.0 - 0.6 * stall
        bonk = bump(t, T_A1_STOP, T_A1_STOP + 0.25)
        hwA1 = Lt['A1']['w'] / 2
        k1x = a1x + hwA1 + 0.1
        k2x = k1x + 0.2
        g1 = (xA1 + xA2) / 2 - 0.01
        g2 = (xA2 + xV) / 2 + 0.01
        if t < T_A1_STOP + 0.5:
            p1 = tremble(walk(PUSH, t, 3.2 + 2.5 * stall, R(26) * moving), t, 0.02 * stall)
            p2 = dict(PUSH, armL=(R(-82), R(-6), 0), armR=(R(-82), R(6), 0))
            p2 = tremble(walk(p2, t + 0.13, 3.2 + 2.5 * stall, R(26) * moving), t + 0.05, 0.02 * stall)
            # K2 slips at T_SLIP: legs fly, recovers
            sl = bump(t, T_SLIP - 0.05, T_SLIP + 0.42)
            p2 = kmix(p2, SLIP, sl)
            p1['squash'] -= 0.1 * bonk
            p1['lid'] = lerp(p1['lid'], 0.1, bonk)
            p1 = kmix(p1, STAND, seg(t, T_A1_STOP + 0.25, T_A1_STOP + 0.5))
            p2 = kmix(p2, STAND, seg(t, T_A1_STOP + 0.15, T_A1_STOP + 0.45))
            k1 = ((k1x, LY - 0.04, top), R(-90))
            k2 = ((k2x - 0.05 * bonk - 0.06 * sl, LY - 0.15, top), R(-84))
        else:
            dizzy = bump(t, T_A1_STOP + 0.15, T_A1_STOP + 0.9)
            look_up = kp(hips=(R(-6), 0, 0), head=(R(-26), 0, 0), lid=0.9, brow=0.012, mouth=0.3, mw=0.8,
                         gaze=(0, R(-14)))
            p1 = kblend(t, [(T_A1_STOP + 0.5, STAND), (1.95, look_up), (T_TIP0 + 0.05, look_up),
                            (T_TIP0 + 0.2, SHOCK, 'out'), (T_CATCH - 0.05, BRACE, 'out'), (T_FREEZE0, BRACE),
                            (T_FREEZE0 + 0.12, STARE, 'out'), (T_UP1 + 0.25, STARE), (4.4, look_up),
                            (T_FIRE, look_up), (T_LAND, LOOKUP), (T_CHEER, CHEER1, 'out')])
            p1['head'] = (p1['head'][0], p1['head'][1], p1['head'][2] + R(12) * dizzy * math.sin(TAU * 2.2 * t))
            p2 = kblend(t, [(T_A1_STOP + 0.45, STAND), (1.95, look_up), (T_TIP0 + 0.08, look_up),
                            (T_TIP0 + 0.24, SHOCK, 'out'), (T_CATCH - 0.02, BRACE, 'out'), (T_FREEZE0 + 0.04, BRACE),
                            (T_FREEZE0 + 0.2, STARE, 'out'), (T_UP1 + 0.3, STARE), (4.45, look_up),
                            (T_FIRE, look_up), (T_LAND, LOOKUP), (T_CHEER + 0.1, CHEER2, 'out')])
            under = seg(t, T_TIP0 + 0.1, T_CATCH) * (1 - seg(t, T_UP1, T_UP1 + 0.25))
            for p in (p1, p2):
                p['squash'] -= 0.1 * under * (1 - 0.5 * seg(t, T_CATCH, T_CATCH + 0.2))
                if T_TIP0 + 0.1 < t < T_CATCH + 0.1:
                    p.update(tremble(p, t, 0.022))
            k1xy = track(t, [(T_A1_STOP + 0.5, (k1x, LY - 0.04)), (1.95, (-0.56, 0.02)), (T_TIP0, (-0.56, 0.02)),
                             (T_TIP0 + 0.18, (-0.6, -0.05), 'out'), (4.5, (-0.6, -0.05)), (4.95, (g1, -0.02))])
            k2xy = track(t, [(T_A1_STOP + 0.45, (k2x, LY - 0.15)), (1.95, (-0.25, -0.1)), (T_TIP0, (-0.25, -0.1)),
                             (T_TIP0 + 0.2, (-0.3, -0.12), 'out'), (4.55, (-0.3, -0.12)), (5.0, (g2, -0.05))])
            m1 = bump(t, T_A1_STOP + 0.5, 1.95) + bump(t, 4.5, 4.95)
            m2 = bump(t, T_A1_STOP + 0.45, 1.95) + bump(t, 4.55, 5.0)
            p1 = walk(p1, t, 3.4, R(30) * clamp(m1 * 1.5))
            p2 = walk(p2, t + 0.1, 3.4, R(30) * clamp(m2 * 1.5))
            rz1 = track(t, [(T_A1_STOP + 0.5, R(-90)), (1.9, R(-12)), (T_TIP0, R(-12)), (T_TIP0 + 0.15, R(18)),
                            (4.5, R(18)), (4.95, R(4))])
            rz2 = track(t, [(T_A1_STOP + 0.45, R(-84)), (1.85, R(-40)), (2.05, R(-6)), (T_TIP0, R(-6)),
                            (T_TIP0 + 0.15, R(26)), (4.55, R(26)), (5.0, R(-8))])
            for p, t0 in ((p1, T_CHEER), (p2, T_CHEER + 0.1)):
                up, sq = hops(t, t0)
                p['lift'] += up
                p['squash'] += sq
            k1 = ((k1xy[0], k1xy[1], top), rz1)
            k2 = ((k2xy[0], k2xy[1], top), rz2)
        # sequential crown tracking (K1 first, then K2)
        for p, (root, rz), dl in ((p1, k1, 0.0), (p2, k2, 0.09)):
            if T_FIRE - 0.1 < t < T_CHEER + 0.2:
                hp = Vector(root) + Vector((0, 0, 0.8 * KS))
                pt, yw = look_at_angles(hp, crown_at(t - 0.12 - dl), rz)
                w = smooth(seg(t, T_FIRE - 0.1 + dl, T_FIRE + 0.15 + dl)) * (1 - smooth(seg(t, T_LAND + 0.1,
                                                                                               T_CHEER + 0.2)))
                p['head'] = (lerp(p['head'][0], clamp(pt, R(-55), R(20)), w), p['head'][1],
                             lerp(p['head'][2], clamp(yw, R(-70), R(70)), w))
        for name, P, (root, rz), p in (('K1', K1, k1, p1), ('K2', K2, k2, p2)):
            p['lid'] *= blink(t, {'K1': [2.2, 4.7, 8.35], 'K2': [2.35, 4.85, 8.6]}[name])
            vel = 0.0
            if name in prev:
                vel = math.hypot(root[0] - prev[name][0], root[1] - prev[name][1]) * FPS
            prev[name] = root
            fp, fc = follow[name]
            plume = fp.step(clamp(-0.3 * vel - 0.5 * p['hips'][0] + 0.8 * p['lift'], -0.9, 0.9))
            cape = fc.step(clamp(0.5 * vel + 2.0 * p['lift'], 0, 1.0))
            apply_knight(P, f, root, rz, p, plume, cape, KS)

        # ── K3: lowers A2 on the rope, tiptoes, falls, then waves ────────────
        k3x = track(t, [(0.0, xV + 0.6), (0.9, xV + 0.6), (2.2, xV + 0.45, 'lin'), (T_A2_LAND, xV + 0.43)])
        k3lift = 0.08 * seg(t, 1.85, 2.2) * (1 - seg(t, T_A2_LAND - 0.05, T_A2_LAND + 0.05))
        waveL = kp(armL=(R(-155), R(40), 0), foreL=R(-30), armR=(R(4), R(10), 0), head=(R(-12), 0, R(10)),
                   lid=0.4, brow=0.016, mouth=1.0, mw=1.2)
        p3 = kblend(t, [(0.0, kp(armL=(R(-160), R(-4), 0), armR=(R(-168), R(4), 0), head=(R(-24), 0, 0), lid=0.8)),
                        (0.9, ROPE), (1.9, ROPE), (2.15, TIPTOE), (T_A2_LAND, TIPTOE),
                        (T_A2_LAND + 0.16, SIT, 'out'), (T_UP1 + 0.2, SIT),
                        (T_UP1 + 0.45, dict(SIT, head=(R(-36), 0, R(28)), lid=1.0, brow=0.02, mouth=0.5)),
                        (T_FIRE - 0.1, dict(SIT, head=(R(-36), 0, R(28)), lid=1.0, brow=0.02, mouth=0.5)),
                        (T_FIRE + 0.3, dict(LOOKUP, lift=-0.0)), (T_LAND, LOOKUP),
                        (T_CHEER + 0.2, waveL, 'out')])
        p3['lift'] += k3lift
        if 0.9 < t < 1.9:
            p3 = walk(p3, t, 2.2, R(12))
        if t > T_CHEER + 0.2:
            calm = 1 - smooth(seg(t, 7.7, 8.1))
            p3['armL'] = (p3['armL'][0], p3['armL'][1], p3['armL'][2] + R(25) * math.sin(TAU * 2.4 * t) * calm)
        up, sq = hops(t, T_CHEER + 0.25, 0.14, 0.08)
        p3['lift'] += up
        p3['squash'] += sq
        p3['lid'] *= blink(t, [1.2, 4.9, 8.1])
        if T_A2_LAND + 0.2 < t < T_UP1 + 0.3:
            p3['head'] = (p3['head'][0], p3['head'][1] + R(10) * math.sin(TAU * 1.4 * t), p3['head'][2])
        k3root = (k3x, LY - 0.28, top)
        rz3 = R(-28)
        if T_FIRE - 0.1 < t < T_CHEER + 0.2:
            hp = Vector(k3root) + Vector((0, 0, 0.6 * KS))
            pt, yw = look_at_angles(hp, crown_at(t - 0.32), rz3)
            w = smooth(seg(t, T_FIRE + 0.1, T_FIRE + 0.35)) * (1 - smooth(seg(t, T_LAND + 0.1, T_CHEER + 0.2)))
            p3['head'] = (lerp(p3['head'][0], clamp(pt, R(-55), R(20)), w), p3['head'][1],
                          lerp(p3['head'][2], clamp(yw, R(-70), R(70)), w))
        fp, fc = follow['K3']
        apply_knight(K3, f, k3root, rz3, p3, fp.step(-0.4 * p3['hips'][0] + 0.8 * p3['lift']),
                     fc.step(0.3 + 2.0 * p3['lift']), KS)

        # ── archer: idle → crank → yank the pin → watch → clap ───────────────
        idle = kp(head=(R(-6), 0, R(20)), armL=(R(-30), R(-10), R(-20)), armR=(R(-30), R(10), R(20)), foreL=R(-70),
                  foreR=R(-70), lid=0.6)
        crank_p = dict(CRANK)
        cph = crank
        crank_p['armL'] = (CRANK['armL'][0] + R(24) * math.sin(cph), CRANK['armL'][1], 0)
        crank_p['armR'] = (CRANK['armR'][0] + R(24) * math.sin(cph), CRANK['armR'][1], 0)
        crank_p['hips'] = (CRANK['hips'][0] + R(6) * math.sin(cph), 0, 0)
        pa = kblend(t, [(0.0, idle), (3.0, idle), (3.3, dict(idle, head=(R(-26), 0, R(-34)), lid=1.0, brow=0.02,
                                                              mouth=0.5)),
                        (3.95, dict(idle, head=(R(-26), 0, R(-34)), lid=1.0, brow=0.02, mouth=0.5)),
                        (T_CRANK0, crank_p), (T_CRANK1, crank_p), (T_PIN - 0.05, dict(CRANK, hips=(R(10), 0, 0))),
                        (T_PIN + 0.06, YANK, 'out'), (T_FIRE + 0.25, YANK), (T_LAND, LOOKUP),
                        (T_CHEER + 0.05, CLAP, 'out')])
        if T_CRANK0 <= t <= T_CRANK1:
            pa = kmix(pa, crank_p, 1.0)
        if t > T_CHEER + 0.05:
            cl = 0.5 + 0.5 * math.sin(TAU * 3.2 * t) * (1 - smooth(seg(t, 7.75, 8.05)))
            pa['armL'] = (pa['armL'][0], pa['armL'][1], R(-30) + R(30) * cl)
            pa['armR'] = (pa['armR'][0], pa['armR'][1], R(30) - R(30) * cl)
        pa['lid'] *= blink(t, [1.6, 3.9, 6.95, 8.4])
        up, sq = hops(t, T_CHEER + 0.08, 0.12, 0.07)
        pa['lift'] += up
        pa['squash'] += sq
        if T_FIRE - 0.05 < t < T_CHEER + 0.1:
            hp = ar_home + Vector((0, 0, 0.6 * KS))
            pt, yw = look_at_angles(hp, crown_at(t - 0.05), ar_face)
            w = smooth(seg(t, T_FIRE, T_FIRE + 0.2)) * (1 - smooth(seg(t, T_LAND + 0.1, T_CHEER + 0.1)))
            pa['head'] = (lerp(pa['head'][0], clamp(pt, R(-55), R(20)), w), pa['head'][1],
                          lerp(pa['head'][2], clamp(yw, R(-80), R(80)), w))
        fp, fc = follow['AR']
        apply_knight(AR, f, tuple(ar_home), ar_face, pa, fp.step(0), fc.step(0), KS)

        # ── the bear ─────────────────────────────────────────────────────────
        BY = 1.62
        steps = [(T_BEAR0, 3.45), (T_BEAR0 + 0.36, 2.55), (T_BEAR0 + 0.72, 1.62), (T_BEAR1, 0.72)]
        bx = track(t, [(0.0, 3.9), (steps[0][0], 3.9)] + [(tt, xx, 's') for tt, xx in steps[1:]] +
                   [(T_UP0, 0.72), (T_FLICK - 0.18, 0.98, 'io'), (T_FLICK + 0.25, 1.0)])
        walking = seg(t, T_BEAR0, T_BEAR1)
        ph = (t - T_BEAR0) / 0.36 * math.pi
        stepping = 0.0 < walking < 1.0
        bob = -0.05 * abs(math.cos(ph)) if stepping else 0.0
        bob += -0.035 * spring(t, T_BEAR1, 1.0, 2.2, 6) if t > T_BEAR1 else 0.0
        lean = track(t, [(0.0, R(12)), (T_BEAR0, R(12)), (T_BEAR1, R(16)), (T_CATCH, R(24), 'out'),
                         (T_UP0, R(24)), (T_UP1, R(20), 'io'), (T_FLICK - 0.2, R(20)), (T_FLICK, R(26), 'io'),
                         (T_FLICK + 0.3, R(18), 'io'), (T_YAWN0, R(16)), (T_YAWN0 + 0.3, R(8), 'io'),
                         (T_YAWN1 + 0.2, R(15), 'io')])
        brz = track(t, [(0.0, R(-30)), (T_BEAR1, R(-22)), (T_UP1, R(-12)), (T_FLICK - 0.3, R(-12)),
                        (T_FLICK, R(-20)), (T_FLICK + 0.4, R(-10))])
        sway = R(6) * math.sin(ph) if stepping else 0.0
        K(B['root'], f, loc=(bx, BY, bob), rot=(0, 0, brz))
        K(B['hips'], f, rot=(lean, R(3) * math.sin(ph) if stepping else 0.0, sway + R(2) * math.sin(TAU * 0.25 * t)))
        br = 0.012 * math.sin(TAU * 0.42 * t)
        K(B['body'], f, scale=(1 + br, 1 + br, 1 - br * 0.5))
        for s_, side in ((1, 'L'), (-1, 'R')):
            stp = (math.sin(ph) * s_ * R(22)) if stepping else 0.0
            K(B['leg' + side], f, rot=(stp, 0, 0))
            K(B['foot' + side], f, rot=(max(0.0, -stp) * 0.8, 0, 0))
        # head / neck
        hx = track(t, [(0.0, R(-4)), (T_BEAR1 - 0.2, R(-4)), (T_TIP0 + 0.25, R(10)), (T_CATCH, R(14)),
                       (T_FREEZE0 + 0.05, R(26), 'out'), (T_FREEZE1, R(26)), (T_UP1, R(10)), (T_ANNOY, R(14)),
                       (T_FLICK, R(18)), (T_FLICK + 0.35, R(6)), (T_LAUNCH, R(-2)), (T_LAUNCH + 0.45, R(-16)),
                       (T_LAND, R(2), 'io'), (T_YAWN0, R(-2)), (T_YAWN0 + 0.3, R(-22), 'io'),
                       (T_YAWN1 - 0.15, R(-20)), (T_YAWN1 + 0.2, R(2), 'io'), (9.0, R(4))])
        hz = track(t, [(0.0, R(10)), (T_BEAR1 - 0.2, R(10)), (T_CATCH, R(-22)), (T_FREEZE0, R(-30)),
                       (T_FREEZE1, R(-30)), (T_UP1, R(-12)), (T_ANNOY, R(14)), (T_FLICK + 0.3, R(8)),
                       (T_LAUNCH, R(-14)), (T_LAUNCH + 0.4, R(-22)), (T_LAND, R(-8)), (T_YAWN0, R(-6)),
                       (T_YAWN1, R(-4)), (T_WINK0, R(-10)), (9.0, R(-12))])
        hy = R(-6) * bump(t, T_FREEZE0, T_FREEZE1 + 0.1) + R(-7) * bump(t, T_YAWN0, T_YAWN1) + \
            R(8) * smooth(seg(t, T_WINK0, T_WINK1))
        K(B['neck'], f, rot=(hx * 0.45, hy * 0.4, hz * 0.45))
        K(B['head'], f, rot=(hx * 0.55, hy * 0.6, hz * 0.55))
        # arms: rest pose (hanging, slightly bent) + IK for the catch / nudge / flick
        restR = (arm_euler((R(-16), R(6), 0), 'R', 24), (R(-34), 0, 0))
        restL = (arm_euler((R(-16), R(-6), 0), 'L', 24), (R(-34), 0, 0))
        if stepping:
            swing = R(12) * math.sin(ph)
            restR = (arm_euler((R(-16) + swing, R(6), 0), 'R', 24), (R(-34), 0, 0))
            restL = (arm_euler((R(-16) - swing, R(-6), 0), 'L', 24), (R(-34), 0, 0))
        armR, foreR = restR
        armL, foreL = restL
        wR = smooth(seg(t, T_TIP0 + 0.12, T_CATCH - 0.04)) * (1 - smooth(seg(t, T_UP1 + 0.05, T_UP1 + 0.4)))
        if wR > 0:
            K(B['root'], f, loc=(bx, BY, bob), rot=(0, 0, brz))
            tgt = A2top + Vector((0.02, -0.06, 0.1))
            ia, ifo = ik_arm(B, 'R', tgt)
            armR = slerp_e(armR, ia, wR)
            foreR = slerp_e(foreR, ifo, wR)
        wL = smooth(seg(t, T_FLICK - 0.32, T_FLICK - 0.04)) * (1 - smooth(seg(t, T_FLICK + 0.06, T_FLICK + 0.4)))
        if wL > 0:
            vtop = Vector((xV - 0.08, LY - 0.05, top + 1.02 + 0.05 * math.sin(math.pi * seg(t, T_FLICK - 0.1,
                                                                                          T_FLICK + 0.1))))
            ia, ifo = ik_arm(B, 'L', vtop, pole=Vector((0.3, 0.5, -1)))
            armL = slerp_e(armL, ia, wL)
            foreL = slerp_e(foreL, ifo, wL)
        K(B['armR'], f, rot=tuple(armR))
        K(B['foreR'], f, rot=tuple(foreR))
        K(B['armL'], f, rot=tuple(armL))
        K(B['foreL'], f, rot=tuple(foreL))
        K(B['pawR'], f, rot=(R(-10) * wR, 0, 0))
        K(B['pawL'], f, rot=(R(-25) * wL, 0, 0))
        # face
        if t < T_TIP0 + 0.15:
            fx = dict(BR.EXPR['bored'])
        elif t < T_FREEZE0:
            fx = dict(BR.EXPR['notice'])
        elif t < T_UP1 + 0.2:
            fx = dict(BR.EXPR['look_down'])
        elif t < T_FLICK + 0.35:
            fx = dict(BR.EXPR['annoyed']) if t > T_ANNOY else dict(BR.EXPR['bored'])
        elif t < T_YAWN0:
            fx = dict(BR.EXPR['bored'])
            fx['gaze'] = (R(-14), R(-12)) if t < T_LAND else (R(-6), R(4))
            fx['lidL'] = fx['lidR'] = 0.6 if T_LAUNCH < t < T_LAND + 0.2 else 0.42
        elif t < T_YAWN1 + 0.1:
            fx = dict(BR.EXPR['yawn'])
            y = smooth(seg(t, T_YAWN0, T_YAWN0 + 0.3)) * (1 - smooth(seg(t, T_YAWN1 - 0.25, T_YAWN1 + 0.05)))
            fx['jaw'] = R(24) * y
            fx['lidL'] = fx['lidR'] = lerp(0.42, 0.0, smooth(seg(t, T_YAWN0, T_YAWN0 + 0.2)))
        else:
            fx = dict(BR.EXPR['content'])
            w = smooth(seg(t, T_WINK0, T_WINK1))
            fx['lidL'] = lerp(0.35, 0.0, w)
            fx['lidR'] = lerp(0.35, 0.3, w)
        base = dict(lidL=0.45, lidR=0.45, browL=0.0, browR=0.0, tiltL=0.0, tiltR=0.0, gaze=(0.0, 0.0), jaw=0.0,
                    ears=0.0)
        base.update(fx)
        # smooth the expression switches with a short blend toward the previous frame
        if 'bear_prev' in prev:
            pb = prev['bear_prev']
            for k_ in ('lidL', 'lidR', 'browL', 'browR', 'tiltL', 'tiltR', 'jaw', 'ears'):
                base[k_] = lerp(pb[k_], base[k_], 0.38)
            base['gaze'] = (lerp(pb['gaze'][0], base['gaze'][0], 0.38), lerp(pb['gaze'][1], base['gaze'][1], 0.38))
        prev['bear_prev'] = dict(base)
        bl = blink(t, [1.0, 2.2, 4.0, 6.85], 0.22)
        base['lidL'] *= bl
        base['lidR'] *= bl
        BR.face(B, frame=f, **base)

        # ── ropes ────────────────────────────────────────────────────────────
        zip_ = ease_in(seg(t, T_A2_LAND + 0.04, T_A2_LAND + 0.3), 2) * 8.0
        hook = A2top + Vector((0, 0, 0.01))
        if 'rope1' not in rig:
            rope_m = bpy.data.materials.get('Rope') or bpy.data.materials.get('String')
            rig['rope1'] = PR._rope_curve('RopeA2', rope_m, 0.012, 4)
            rig['rope2'] = PR._rope_curve('RopeK3', rope_m, 0.012, 4)
        PR.set_curve(rig['rope1'], [hook + Vector((0, 0, zip_ + i * 2.5)) for i in range(4)], f)
        th = Vector((k3root[0], k3root[1], top + p3['lift'] * KS)) + Vector((0.0, -0.04, 0.62))
        slack = bump(t, T_A2_LAND - 0.02, T_A2_LAND + 0.2) * 0.25
        PR.set_curve(rig['rope2'], [th + Vector((0.05 * i + slack * (i == 1), 0, zip_ + i * 2.5)) for i in range(4)],
                     f)

        # ── camera ───────────────────────────────────────────────────────────
        wcam = ease_io(seg(t, CAM_W0, CAM_W1))
        loc = cam0_loc.lerp(cam1_loc, wcam) + Vector((0.12 * ease_io(seg(t, 0, CAM_W0)), 0, 0)) * (1 - wcam)
        tgt = cam0_tgt.lerp(cam1_tgt, wcam)
        # crown reaction: the frame lifts a little with the flight, then settles
        tgt += Vector((0, 0, 0.32 * bump(t, T_LAUNCH - 0.05, T_LAND + 0.45)))
        shake = (spring(t, T_A2_LAND, 0.006, 9, 10) + spring(t, T_BEAR1, 0.005, 7, 9)
                 + spring(t, T_V_LAND, 0.003, 9, 12) + spring(t, T_LAND, 0.007, 8, 9))
        for k_, (tt, _) in enumerate(steps[:-1]):
            shake += spring(t, tt + 0.18, 0.0025, 8, 12)
        cam.location = loc + Vector((0, 0, shake * 1.5))
        d = tgt - cam.location
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        cam.rotation_euler.x += shake
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_euler', frame=f)
        cam.data.lens = lerp(lens0, lens1, wcam)
        cam.data.keyframe_insert('lens', frame=f)
        cam.data.dof.focus_distance = (tgt - cam.location).length
        cam.data.dof.keyframe_insert('focus_distance', frame=f)
    for o in list(keyed) + [cam]:
        linearize(o)

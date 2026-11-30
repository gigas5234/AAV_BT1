"""Soldier design sheet: the four soldiers side by side + face expressions."""
import sys, os, time, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Euler, Matrix
import lib3 as L
import studio as S
import knight3 as K

R = math.radians
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
out = os.path.abspath(argv[0] if argv else '../out/sk')
res = int(argv[1]) if len(argv) > 1 else 600
L.reset()
t0 = time.time()
chars = []
for i, (n, kind, g) in enumerate((('K1', 'K1', 1.0), ('K2', 'K2', 1.16), ('K3', 'K3', 0.94), ('AR', 'AR', 0.96))):
    P = K.build(n, kind, g)
    P['root'].location = ((i - 1.5) * 0.55, 0, 0)
    # relaxed arms: rotate the A-pose down
    for s, side in ((1, 'L'), (-1, 'R')):
        P['arm' + side].rotation_euler = (R(4), R(APO := K.APOSE - 12) * s, 0)
        P['fore' + side].rotation_euler = (R(-12), 0, 0)
    K.face(P)
    chars.append(P)
print('BUILD', time.time() - t0)
S.studio()
S.eevee(int(res * 1.6), res, 32)
S.camera((0, -5.2, 0.75), (0, 0, 0.48), 50, portrait=False)
S.shoot(f'{out}_front.png')
S.camera((-2.9, -4.3, 0.95), (0, 0, 0.48), 50, portrait=False)
S.shoot(f'{out}_q34.png')
# expressions on K1 and AR
S.eevee(res, res, 32)
expr = {'neutral': dict(), 'strain': dict(lid=0.3, brow=-0.01, tilt=R(12), mouth=0.15, mouth_w=1.3),
        'shock': dict(lid=1.0, brow=0.022, tilt=R(-8), mouth=0.9, mouth_w=0.7),
        'cheer': dict(lid=0.45, brow=0.015, mouth=1.0, mouth_w=1.25),
        'lookup': dict(lid=0.95, brow=0.016, mouth=0.35, gaze=(0, R(-22)))}
for who in (0, 1, 3):
    P = chars[who]
    x = P['root'].location.x
    S.camera((x - 0.25, -1.55, 0.8), (x, -0.05, 0.75), 85, portrait=True)
    for nm, kw in expr.items():
        K.face(P, **kw)
        S.shoot(f'{out}_x{who}_{nm}.png')
    K.face(P)
print('DONE', time.time() - t0)

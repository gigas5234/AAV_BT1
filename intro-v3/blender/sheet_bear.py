"""Bear design sheet: front / 3-4 / side turnaround + 6 expressions."""
import sys, os, time, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import lib3 as L
import studio as S
import bear3

R = math.radians
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
out = os.path.abspath(argv[0] if argv else '../out/sheet_bear')
res = int(argv[1]) if len(argv) > 1 else 600
L.reset()
P = bear3.build()
S.studio()
# a relaxed, slightly hunched stance for the sheet
P['hips'].rotation_euler = (R(8), 0, 0)
P['neck'].rotation_euler = (R(4), 0, 0)
for s, side in ((1, 'L'), (-1, 'R')):
    P['arm' + side].rotation_euler = (R(-6), R(-10) * s, 0)
    P['fore' + side].rotation_euler = (R(-14), 0, 0)
bear3.face(P, **bear3.EXPR['bored'])
S.eevee(res, int(res * 1.25), 32)
views = [('front', (0, -7.0, 1.7)), ('q34', (-4.6, -5.4, 1.9)), ('side', (-7.0, -0.3, 1.7))]
for nm, loc in views:
    S.camera(loc, (0, -0.05, 1.25), 42, portrait=True)
    S.shoot(f'{out}_{nm}.png')
S.eevee(res, res, 32)
cam = S.camera((-0.95, -3.9, 2.3), (0, -0.4, 2.02), 85, portrait=True)
for name, kw in bear3.EXPR.items():
    P['head'].rotation_euler = (0, 0, 0)
    P['neck'].rotation_euler = (R(4), 0, 0)
    if name == 'look_down':
        P['neck'].rotation_euler = (R(16), 0, R(-6))
    if name == 'yawn':
        P['neck'].rotation_euler = (R(-12), 0, 0)
    if name == 'notice':
        P['neck'].rotation_euler = (R(-4), 0, R(-8))
    bear3.face(P, **{**dict(lidL=0.55, lidR=0.55, browL=0, browR=0, tiltL=0, tiltR=0, gaze=(0, 0), jaw=0, ears=0),
                     **kw})
    S.shoot(f'{out}_x_{name}.png')

S.eevee(res, res, 32)
bear3.face(P, **bear3.EXPR['bored'])
P['neck'].rotation_euler = (R(4), 0, 0)
S.camera((-1.6, -2.6, 2.0), (-0.25, -0.2, 1.75), 60, portrait=True)
S.shoot(f'{out}_closeup.png')

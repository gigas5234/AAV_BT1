import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import scene3 as SC
import bear3, knight3
R = math.radians
argv = sys.argv[sys.argv.index('--') + 1:]
var, res, out = argv[0], int(argv[1]), os.path.abspath(argv[2])
rig = SC.build(var)
Lt, top = rig['L'], rig['top']
xA1, xA2, xV = Lt['A1']['x'], Lt['A2']['x'], Lt['V']['x']
rig['K1']['root'].location = ((xA1 + xA2) / 2 - 0.02, 0.1, top)
rig['K2']['root'].location = ((xA2 + xV) / 2 + 0.02, 0.08, top)
rig['K3']['root'].location = (xV + 0.62, 0.12, top)
rig['K3']['root'].rotation_euler = (0, 0, R(-20))
rig['AR']['root'].location = (-0.5, -2.25, 0)
rig['AR']['root'].rotation_euler = (0, 0, R(25))
for k in ('K1', 'K2', 'K3', 'AR'):
    P = rig[k]
    for s, side in ((1, 'L'), (-1, 'R')):
        P['arm' + side].rotation_euler = (R(-150), R(-12) * s, 0) if k != 'AR' else (R(4), R(knight3.APOSE - 12) * s, 0)
        P['fore' + side].rotation_euler = (R(-15), 0, 0)
    knight3.face(P, lid=0.5, brow=0.015, mouth=1.0, mouth_w=1.2)
B = rig['B']
B['root'].location = (0.55, 1.65, 0)
B['root'].rotation_euler = (0, 0, R(-12))
B['hips'].rotation_euler = (R(26), 0, 0)
B['neck'].rotation_euler = (R(-6), 0, R(-8))
for s, side in ((1, 'L'), (-1, 'R')):
    B['arm' + side].rotation_euler = (R(-30), R(-8) * s, 0)
    B['fore' + side].rotation_euler = (R(-30), 0, 0)
bear3.face(B, **bear3.EXPR['content'])
c = rig['crown']['root']
c.location = (xA2, rig['LY'], rig['apex']['A2'] - 0.05)
rig['plaque'].rotation_euler = (0, 0, 0)
SC.render_settings(res, 24, expo=rig.get('expo', 0.0))
s = bpy.context.scene
s.render.filepath = out
t0 = time.time()
bpy.ops.render.render(write_still=True)
print('RENDER', time.time() - t0)

import sys, os, time, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import lib3 as L
import studio as S
import bear3

R = math.radians
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
out = os.path.abspath(argv[0] if argv else '../out/t_bear')
fur_on = '--nofur' not in argv
L.reset()
t0 = time.time()
P = bear3.build(fur_on=fur_on)
print('BUILD', time.time() - t0, 'verts', len(P['skin'].data.vertices))
S.studio()
S.eevee(720, 900, 24)
views = [('front', (0, -6.5, 2.0)), ('q34', (-4.2, -5.0, 2.2)), ('side', (-6.5, -0.4, 2.0)),
         ('face', (-0.9, -3.0, 2.15))]
for nm, loc in views:
    tgt = (0, -0.3, 2.0) if nm == 'face' else (0, -0.1, 1.3)
    lens = 85 if nm == 'face' else 45
    cam = S.camera(loc, tgt, lens, portrait=False)
    S.shoot(f'{out}_{nm}.png')
print('DONE', time.time() - t0)

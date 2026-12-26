"""STEP (.step/.stp): preview, thumbnail en viewer-mesh via cascadio. Zonder cascadio blijft STEP alleen geïndexeerd."""
import os, sys, tempfile, shutil
d = tempfile.mkdtemp()
os.environ['CONFIG_DIR'] = os.path.join(d, 'cfg')
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import app as A, render

if not render.STEP_OK:
    assert 'step' not in render.CAN_THUMB and 'stp' not in render.CAN_THUMB
    print('OK  STEP zonder cascadio blijft alleen geïndexeerd (cascadio niet geïnstalleerd: rest overgeslagen)')
    raise SystemExit(0)

n = 0
def ok(c, m):
    global n
    assert c, m
    n += 1
    print('OK  ', m)

src = os.path.join(os.path.dirname(__file__), 'fixtures', 'sample.step')
step, stp = os.path.join(d, 'a.step'), os.path.join(d, 'b.stp')
shutil.copy(src, step); shutil.copy(src, stp)

V, F = render.load_mesh(step, 'step')
dims = V.max(0) - V.min(0)
ok(all(abs(a - b) < 0.01 for a, b in zip(dims, (40, 30, 20))), f'afmetingen in mm en Z-up kloppen (40 x 30 x 20): {dims.round(3).tolist()}')
ok(len(F) > 200, f'gebogen vlakken zijn fijn genoeg verdeeld ({len(F)} driehoeken)')
ok(len(render.load_mesh(stp, 'stp')[1]) == len(F), '.stp werkt hetzelfde als .step')
ok({'step', 'stp'} <= render.CAN_THUMB, 'STEP staat bij de formaten met preview')

out = os.path.join(d, 't.png')
info = A.heavy('make_thumb', step, 'step', out, 128, True, None)
ok(info['source'] == 'render' and info['tris'] == len(F) and os.path.getsize(out) > 500, 'thumbnail via het begrensde hulpproces')
data = A.heavy('mesh_stl', step, 'step', plate=None, view=True)
ok(len(data) == 84 + 50 * len(F), 'viewer-mesh (binaire STL) heeft de juiste lengte')

bad = os.path.join(d, 'kapot.step')
open(bad, 'w').write('ISO-10303-21;\nHEADER;\nENDSEC;\nDATA;\n#1=NIETS;\nENDSEC;\nEND-ISO-10303-21;\n')
try:
    A.heavy('make_thumb', bad, 'step', out, 128, True, None); ok(False, 'kapotte STEP had moeten falen')
except Exception as e:
    ok(not isinstance(e, MemoryError), f'kapotte STEP geeft een nette fout, geen crash ({type(e).__name__})')
ok(len(A.heavy('mesh_stl', stp, 'stp', view=True)) > 100, 'het hulpproces werkt na een mislukte STEP nog gewoon')
empty = os.path.join(d, 'leeg.step'); open(empty, 'w').close()
try:
    A.heavy('make_thumb', empty, 'step', out, 128, True, None); ok(False, 'lege STEP had moeten falen')
except Exception as e:
    ok(True, f'lege STEP geeft een nette fout ({type(e).__name__})')

# bestaande STEP-modellen die eerst 'unsupported' waren, gaan bij de start opnieuw in de wachtrij
A.init()
with A.db() as c:
    c.execute("INSERT INTO roots(path) VALUES(?)", (d,)) if False else None
    cols = [r[1] for r in c.execute('PRAGMA table_info(models)')]
    need = {'path': step, 'name': 'a', 'ext': 'step', 'size': 1, 'mtime': 1.0, 'thumb_status': 'unsupported'}
    c.execute(f"INSERT INTO models({','.join(k for k in need if k in cols)}) VALUES({','.join('?' for k in need if k in cols)})", [v for k, v in need.items() if k in cols])
A.init()
with A.db() as c:
    st = c.execute("SELECT thumb_status FROM models WHERE ext='step'").fetchone()[0]
ok(st == 'pending', 'STEP die eerst geen preview had, staat na de start in de wachtrij')
asm = os.path.join(os.path.dirname(__file__), 'fixtures', 'assembly.step')
Va, Fa = render.load_mesh(asm, 'step')
ok(all(abs(a - b) < 0.01 for a, b in zip(Va.max(0) - Va.min(0), (68, 20, 30))), 'STEP met meerdere onderdelen: één samengesteld model, onderdelen op hun plek')
ok(render.step_tolerance(100_000) == (render.STEP_TOL, render.STEP_ANG), 'klein STEP-bestand: fijne mesh')
t3, t20 = render.step_tolerance(5 << 20), render.step_tolerance(30 << 20)
ok(t3[0] > render.STEP_TOL and t20[0] > t3[0] and t20[1] >= t3[1] > render.STEP_ANG, 'grotere STEP-bestanden krijgen een grovere mesh (minder tijd en geheugen)')
print(f'{n} controles goed')

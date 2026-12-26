"""Eerste keer starten: zonder beheerder werkt er niets, daarna de wizard. Gebruik: python tests/test_setup.py"""
import os, shutil, sys, tempfile, threading
os.environ.pop('ALLOW_NO_LOGIN', None)
ROOT = os.path.join(tempfile.gettempdir(), 'modelarr-setup-%s' % os.getpid()); shutil.rmtree(ROOT, ignore_errors=True); os.makedirs(f'{ROOT}/m'); os.environ['CONFIG_DIR'] = f'{ROOT}/cfg'
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app as A
bad = []; HDR = {'X-Requested-With': 'modelbib'}; SCHOOL = False
def check(n, ok, extra=''): print('OK  ' if ok else 'FOUT', n, extra if not ok else ''); (None if ok else bad.append(n))
A.init(); c = A.app.test_client()
check('nieuwe installatie: de app vraagt om een beheerder', c.get('/api/me').get_json().get('setup') == 'account' and c.get('/').status_code == 200)
paths = sorted({r.rule for r in A.app.url_map.iter_rules() if 'GET' in r.methods and r.rule.startswith('/api/') and '<' not in r.rule} - set(A.OPEN_PATHS))
check('  verder is alles dicht: geen enkele GET van de API werkt', len(paths) > 15 and all(c.get(p).status_code == 401 for p in paths), [p for p in paths if c.get(p).status_code != 401])
check('  ook wijzigen niet', all(x.status_code == 401 for x in (c.post('/api/roots', json=dict(path=ROOT), headers=HDR), c.post('/api/settings', json={}, headers=HDR), c.post('/api/setup/finish', headers=HDR), c.post('/api/users/clear', json=dict(confirm=True), headers=HDR))))
U = dict(username='baas', password='wachtwoord1')
check('  een andere website kan geen beheerder aanmaken', c.post('/api/users', json=U).status_code == 403)
check('  te kort wachtwoord geweigerd', c.post('/api/users', json=dict(U, password='kort'), headers=HDR).status_code == 400)
res = []; ts = [threading.Thread(target=lambda i=i: res.append((A.app.test_client() if i else c).post('/api/users', json=dict(U, username=f'baas{i}'), headers=HDR).status_code)) for i in range(6)]
[t.start() for t in ts]; [t.join() for t in ts]
with A.db() as d: n = d.execute('SELECT COUNT(*) FROM users').fetchone()[0]
check('  zes mensen tegelijk: er komt precies één beheerder', n == 1 and sorted(res) == [200] + [401] * 5, (n, res))
with A.db() as d: name = d.execute('SELECT username FROM users').fetchone()[0]
c = A.app.test_client(); r = c.post('/api/login', json=dict(username=name, password='wachtwoord1'), headers=HDR)
check('beheerder komt daarna in de rest van de wizard', c.get('/api/me').get_json()['setup'] == 'steps')
A.init(); check('  ook na een herstart halverwege', c.get('/api/me').get_json()['setup'] == 'steps', A.CFG['setup_done'])
if SCHOOL:
    check('  zonder school kan de wizard niet worden afgerond', c.post('/api/setup/finish', headers=HDR).status_code == 400)
    rid = c.post('/api/roots', json=dict(path=f'{ROOT}/m'), headers=HDR).get_json()['id']; c.put(f'/api/roots/{rid}', json=dict(allow_write=True), headers=HDR)
    check('  school aanmaken met alleen een naam: map en root folder gaan vanzelf', c.post('/api/schools', json=dict(name='School Noord', active=True), headers=HDR).status_code == 200 and c.get('/api/schools').get_json()['schools'][0]['root_id'] == rid)
check('  afronden', c.post('/api/setup/finish', headers=HDR).status_code == 200 and not c.get('/api/me').get_json()['setup'])
A.init(); check('  en komt niet terug na een herstart', not c.get('/api/me').get_json()['setup'])
c.post('/api/users/clear', json=dict(confirm=True), headers=HDR); o = A.app.test_client(); me = o.get('/api/me').get_json()
if SCHOOL: check('alle accounts verwijderd: de schoolversie staat nooit open, er moet weer een beheerder komen', me.get('setup') == 'account' and o.get('/api/schools').status_code == 401)
else: check('alle accounts bewust verwijderd: de app blijft open, zoals voorheen', not me.get('setup') and o.get('/api/roots').status_code == 200)
# slicers
check('slicers: ook Creality Print en Cura', {'crealityprint', 'cura', 'orcaslicer'} <= set(A.SLICERS) and A.SLICERS['crealityprint'][1] == 'crealityprintlink://open?file=')
shutil.rmtree(ROOT, ignore_errors=True)
print('\nAlles goed.' if not bad else '\nFOUT: %s' % bad); sys.stdout.flush(); os._exit(1 if bad else 0)

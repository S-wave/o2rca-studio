#!/usr/bin/env python3
"""An .oap from Studio's side to the phone's: made with a phone that is a folder here, then looked at and put in by the real worker (o2rca-oap), and everything that could be wrong with one."""
import base64, hashlib, io, json, os, shutil, struct, subprocess, sys, tarfile, time, zipfile
from pathlib import Path
HERE = Path(__file__).resolve().parent; T, H = HERE / 'tmp-oap', HERE / 'tmp-phone'
for d in (T, H): shutil.rmtree(d, ignore_errors=True)
T.mkdir(); H.mkdir(); os.environ.update(XDG_CONFIG_HOME=str(T / 'config'), O2_PHONE=str(HERE / 'fake-phone.py')); (T / 'config').mkdir(); sys.path.insert(0, str(HERE.parent))
import oap, phone as Far, project as P
WORKER = HERE.parent.parent / 'flashzip/system/usr/local/sbin/o2rca-oap'; RUN = T / 'run'; RUN.mkdir(); APPS = H / 'o2rca/apps'
bad = n = 0
def ok(what, yes):
    global bad, n
    n += 1
    if not yes: bad += 1; print('FAIL', what)
def worker(what, path=None, **env):
    if path: (RUN / 'file').write_text(f'{path}\n'); (RUN / 'state').unlink(missing_ok=True)
    r = subprocess.run(['python3', '-I', str(WORKER), what], env={**os.environ, 'O2_HOME': str(H), 'O2_OAP_RUN': str(RUN), 'O2_SOCK': str(H / 'sock'), 'O2_FONTS': str(HERE.parent / 'fonts'), 'O2_MACHINE': str(os.uname().machine == 'x86_64' and 62 or 183), **env}, capture_output=True, text=True)
    if r.stderr: print(r.stderr[-600:])
    return (RUN / 'state').read_text().strip()
def told(): return dict((l.split(' ', 1) + [''])[:2] for l in (RUN / 'app').read_text().splitlines())
def look(p): s = worker('look', p); return s, told() if s == 'ready' else {}
shell = subprocess.Popen([str(HERE / 'fake-phone.py'), '--shell']); time.sleep(.4); log = lambda: (H / 'log').read_text()
try:
    pr = P.Project.new(T / 'apps/tea', 'Tea timer'); f = pr.forms['form1']; f.add('button', 55, 380)['events']['click'] = 'hit'; pr.tile, pr.icon, pr.version, pr.about = 'Tea timer', 'sun', '1.0', 'Tells you when the tea is ready.'
    pr.code_path('form1').write_text('#include "form1.h"\nvoid hit(Control *sender) { printf("hit\\n"); }\n'); (pr.folder / 'files/sub').mkdir(parents=True); (pr.folder / 'files/help.py').write_text('print("hi")\n'); (pr.folder / 'files/sub/run.sh').write_text('#!/bin/sh\n'); (pr.folder / 'files/sub/run.sh').chmod(0o755)
    prog, problems, said = pr.build(); ok('it builds', prog and not problems)
    ssh = Far.way(); t = time.time(); program = Far.program(ssh, pr); ok('the program comes back from the phone', program[:4] == b'\x7fELF'); A = T / oap.file_name(pr); size = oap.make(A, pr, 'Test Maker', program=program); print(f'{A.name}: {size} bytes, {time.time() - t:.1f} s')
    ok('its name', A.name == 'tea-timer-1.0.oap'); ok('no source and nobody\'s folder in it', str(Path.home()).encode() not in program and b'form1.c' not in program)
    ok('the key is only ours to read', oap.KEY.stat().st_mode & 0o77 == 0); key = oap.maker(); ok('and stays the same', key and oap.maker() == key); whole = b''.join(zipfile.ZipFile(A).read(i) for i in zipfile.ZipFile(A).namelist()); ok('and is not in the file', oap.KEY.read_bytes().split(b'\n')[1] not in whole)
    s, a = look(A); ok(f'looked at: {s}', s == 'ready'); ok(f'what it is: {a}', (a.get('name'), a.get('version'), a.get('by'), a.get('about'), a.get('sign'), a.get('kind'), a.get('have'), a.get('has'), a.get('icon')) == ('Tea timer', '1.0', 'Test Maker', 'Tells you when the tea is ready.', 'ok', 'new', '', 'program', str(P.ICONS.index('sun'))))
    ok('looking puts nothing in', not (APPS / pr.id).exists()); s = worker('install'); mine = APPS / pr.id; ok(f'put in: {s}', s == 'done ' + pr.id); ok('all of it', (mine / 'app').read_bytes() == program and (mine / 'files/sub/run.sh').stat().st_mode & 0o100 and (mine / 'files/help.py').read_text() == 'print("hi")\n' and not (mine / 'files/help.py').stat().st_mode & 0o111)
    ok('its tile', (mine / 'tile').read_text() == f'name Tea timer\nicon {P.ICONS.index("sun")}\nslot 0\n'); ok('the shell is told', f'tiles {pr.id}\n' in log()); ok('nothing left over', [p.name for p in APPS.iterdir()] == [pr.id])
    ok('it runs', b'hello' in subprocess.run(['sh', '-c', f'timeout 2 {mine}/app'], env={**os.environ, 'O2APP_SOCK': str(H / 'sock'), 'O2APP_ID': pr.id, 'O2RCA_FONTDIR': str(HERE.parent / 'fonts')}, capture_output=True).stdout + (b'hello' if f'hello {pr.id}' in log() else b''))
    # newer, the same, older; the slot and what was saved stay
    (mine / 'saved').write_text('mine'); (APPS / 'zz').mkdir(); (APPS / 'zz/tile').write_text('name z\nslot 1\n')
    s, a = look(A); ok('the same', a.get('kind') == 'same' and a.get('from') == 'same'); (pr.folder / 'files/help.py').unlink(); pr.version = '1.10'; B = T / 'b.oap'; oap.make(B, pr, 'Test Maker', program=program); s, a = look(B); ok(f'1.10 is newer than 1.0: {a}', a.get('kind') == 'newer' and a.get('have') == '1.0' and a.get('from') == 'same'); ok('goes in', worker('install').startswith('done')); ok('with what it saved, in its slot, without the old file', (mine / 'saved').exists() and 'slot 0' in (mine / 'tile').read_text() and not (mine / 'files/help.py').exists())
    s, a = look(A); ok('1.0 is older than 1.10', a.get('kind') == 'older'); pr.version = '1.10.0'; oap.make(B, pr, '', program=program); s, a = look(B); ok('1.10.0 is 1.10', a.get('kind') == 'same' and a.get('by') == '')
    # somebody else's
    os.environ['XDG_CONFIG_HOME'] = str(T / 'other'); old = oap.HOME, oap.KEY; oap.HOME = T / 'other'; oap.KEY = oap.HOME / 'maker.key'; pr.version = '2.0'; C = T / 'c.oap'; oap.make(C, pr, 'Somebody', program=program); s, a = look(C); ok('another maker is seen', a.get('from') == 'other' and a.get('sign') == 'ok'); oap.HOME, oap.KEY = old
    # put there by Studio in between
    r = Far.agent(ssh, pr, 'publish'); r.communicate(); ok('Studio puts it there, too', r.returncode == 0 and not (mine / 'oap').exists()); s, a = look(B); ok('and that is said', a.get('from') == 'studio' and a.get('have') == '-')
    # its code
    pr.version = '3.0'; D = T / 'd.oap'; code = Far.code(pr, files=False); oap.make(D, pr, 'Test Maker', code=code); ok('no names of the PC in the code', all(not m.uname and not m.uid for m in tarfile.open(fileobj=io.BytesIO(code)))); s, a = look(D); ok('code is seen', a.get('has') == 'code'); t = time.time(); s = worker('install'); ok(f'built and put in: {s}', s.startswith('done')); print(f'from code: {time.time() - t:.1f} s'); ok('a program', (mine / 'app').read_bytes()[:4] == b'\x7fELF' and not (mine / 'code.tar.gz').exists() and not list((H / '.cache/o2rca-studio').glob('*.oap')))
    # what is wrong with some
    def remade(change, name='x.oap', resign=False):
        z = zipfile.ZipFile(A); parts = {i.filename: (z.read(i), i.external_attr) for i in z.infolist()}; change(parts); p = T / name
        if resign: parts['app.sig'] = (oap.signature(parts['app.oap'][0]), 0)
        with zipfile.ZipFile(p, 'w') as o:
            for k, (d, m) in parts.items(): i = zipfile.ZipInfo(k); i.external_attr = m; o.writestr(i, d)
        return p
    def put(k, d, m=0): return lambda q: q.__setitem__(k, (d, m))
    was = (mine / 'app').read_bytes()
    def refused(what, p, words, first='look'):
        s = worker('look', p); s = worker('install') if first == 'install' and s == 'ready' else s; ok(f'{what}: {s}', s.startswith('fail') and words in s and (mine / 'app').read_bytes() == was and [q.name for q in sorted(APPS.iterdir())] == sorted([pr.id, 'zz']))
    evil = program[:-9] + b'\1' * 9; refused('another program inside', remade(put('app', evil)), 'damaged', 'install'); refused('one file more', remade(put('files/more', b'x')), 'added'); refused('one less', remade(lambda q: q.pop('files/help.py')), 'added')
    refused('another name', remade(lambda q: q.__setitem__('app.oap', (q['app.oap'][0].replace(b'Tea', b'Pea'), 0))), 'signature'); refused('no signature that fits', remade(put('app.sig', b'x' * 64)), 'signature')
    def more(name, d, m=0): return lambda q: (q.__setitem__(name, (d, m)), q.__setitem__('app.oap', (q['app.oap'][0] + f'sum {hashlib.sha256(d).hexdigest()} {name}\n'.encode(), 0)))
    for name in ('files/../../../evil', '/etc/evil', 'files//x', 'evil', 'files/a\\b', 'files/..'): refused('a file outside ' + name, remade(more(name, b'x'), resign=True), 'folder')
    refused('a link', remade(more('files/link', b'/etc/passwd', 0o120777 << 16), resign=True), 'not a file')
    refused('for a newer phone', remade(lambda q: q.__setitem__('app.oap', (q['app.oap'][0].replace(b'oap 1\n', b'oap 2\n'), 0)), resign=True), 'update'); refused('an odd id', remade(lambda q: q.__setitem__('app.oap', (q['app.oap'][0].replace(b'id tea', b'id ../tea'), 0)), resign=True), 'does not say')
    (T / 'half.oap').write_bytes(A.read_bytes()[:9000]); refused('half a file', T / 'half.oap', 'arrive whole'); (T / 'no.oap').write_text('hello'); refused('no zip', T / 'no.oap', 'not an'); refused('gone', T / 'nowhere.oap', 'no longer there'); refused('a folder', T, 'no longer there')
    worker('look', A); s = worker('install', O2_MACHINE='1'); ok('for another machine: ' + s, 'another kind of machine' in s and (mine / 'app').read_bytes() == was)
    worker('look', A); shutil.copy(B, T / 'swap.oap'); (RUN / 'file').write_text(f'{T}/swap.oap\n'); s = worker('install'); ok('another file than the one looked at: ' + s, 'changed since' in s)
    U = remade(lambda q: q.pop('app.sig'), 'unsigned.oap'); s, a = look(U); ok('without a signature it can go in, and it is said', s == 'ready' and a.get('sign') == 'none' and a.get('from') == 'other')
    broken = io.BytesIO(); z = tarfile.open(fileobj=broken, mode='w:gz'); src = tarfile.open(fileobj=io.BytesIO(code))
    for m in src: d = src.extractfile(m).read(); d = d.replace(b'void hit', b'viod hit'); m.size = len(d); z.addfile(m, io.BytesIO(d))
    z.close(); oap.make(D, pr, '', code=broken.getvalue()); s, a = look(D); s = worker('install'); ok('code with a mistake: ' + s, s.startswith('fail Its code did not build here: ') and (mine / 'app').read_bytes() == was)
    for i in range(2, 24): (APPS / f'full{i}').mkdir(); (APPS / f'full{i}/tile').write_text(f'name x\nslot {i}\n')
    pr.id = 'another-1'; oap.make(D, pr, '', program=program); worker('look', D); s = worker('install'); ok('no room for one more: ' + s, 'Delete one first' in s and not (APPS / 'another-1').exists())
    # Studio's own words
    try: pr.version = 'one'; oap.make(D, pr, '', program=program); ok('a version of letters', False)
    except oap.Not: ok('a version of letters', True)
    pr.code_path('form1').write_text('char *key = "sk-or-v1-0123456789abcdef0123";\nint token;\n'); ok(f'a key in the code is seen: {oap.secrets_in(pr)}', oap.secrets_in(pr) == [('form1.c', 1)])
    pr.version = '1.2'; pr.save(); q = P.Project(pr.folder); ok('version and words are kept', (q.version, q.about) == ('1.2', 'Tells you when the tea is ready.'))
    ok('no files left lying about', not list(T.glob('*.new')) and not list(APPS.glob('.new*')))
finally:
    shell.terminate()
print(n, 'checks,', bad, 'failed'); sys.exit(bad > 0)

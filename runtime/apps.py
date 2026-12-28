"""The user's own apps on the phone. list | delete ID | delete ID saved | reports ID | forget ID. Sent and run by O²RCA Studio, as the ordinary user."""
import json, os, re, shutil, socket, subprocess, sys
from pathlib import Path

APPS, SOCK = Path(os.environ.get('O2_APPS', Path.home() / 'o2rca/apps')), os.environ.get('O2_SOCK', '/run/o2rca-app.sock')
SAVED, BUILT = Path.home() / '.local/share/o2rca-apps', Path.home() / '.cache/o2rca-studio'


def size(d):
    return sum(f.lstat().st_size for f in d.rglob('*') if not f.is_dir()) if d.is_dir() else 0


def gone(base, name):
    """One app's folder, right inside `base`, never what a link points to."""
    d = base / name
    if d.is_dir() and not d.is_symlink() and d.resolve().parent == base.resolve():
        shutil.rmtree(d)


if sys.argv[1] == 'list':
    out = []
    for d in sorted(APPS.glob('*')):
        if (d / 'tile').is_file():
            t = dict(l.split(' ', 1) for l in (d / 'tile').read_text(errors='replace').splitlines() if ' ' in l)
            out.append({'id': d.name, 'name': t.get('name', d.name), 'back': t.get('back') == '1', 'saved': size(SAVED / d.name) if not SAVED.exists() or os.access(SAVED, os.X_OK) else -1})   # -1: root's, and closed to us
    print(json.dumps(out))
elif sys.argv[1] in ('reports', 'forget') and re.fullmatch(r'[a-z0-9][a-z0-9-]{0,38}', sys.argv[2]):
    journal = lambda *a: subprocess.run(['journalctl', '--no-pager', '-u', f'o2rca-app@{sys.argv[2]}', *a], capture_output=True, text=True).stdout
    files = sorted((f for base in (BUILT, APPS) for f in (base / sys.argv[2] / 'crashes').glob('*.txt')), key=lambda f: f.name)
    if sys.argv[1] == 'forget':
        for f in files:
            f.unlink()
        sys.exit()
    out = []
    for f in files[-20:]:
        t = f.read_text(errors='replace')
        if '\nplace tile\n' in t:   # nobody was watching: what it printed is in the phone's own log
            at = int(f.name.split('-')[0])
            t += 'printed\n' + '\n'.join(l for l in journal('-o', 'cat', '-n', '30', '--since', f'@{at - 600}', '--until', f'@{at + 1}').splitlines() if not re.match(r'o2-|o2rca-app@|Start|Stop|-- ', l))
        out.append({'file': f.name, 'text': t})
    for l in journal('-o', 'short-unix', '-g', "result 'oom-kill'", '-n', '5', '--since', '-14d').splitlines():
        if m := re.match(r'(\d+)', l):
            out.append({'file': m[1] + '-memory', 'text': f'kind memory\ntime {m[1]}\nplace tile\nend\n'})
    print(json.dumps(out))
elif sys.argv[1] == 'delete':
    name = sys.argv[2]
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,38}', name):
        sys.exit('That is no app.')
    done = False
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as s:   # the shell does it: the app ran as root, and so may own files there
            s.settimeout(5), s.connect(SOCK), s.send(' '.join(['delete', name, *sys.argv[3:4]]).encode())
            done = s.recv(99) == b'ok'
    except OSError:
        pass
    if done:
        sys.exit()
    (APPS / name / 'tile').unlink(missing_ok=True)   # first its tile: then the shell ends it
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as s:
            s.settimeout(5), s.connect(SOCK), s.send(f'tiles {name}'.encode()), s.recv(99)
    except OSError:
        pass
    gone(APPS, name), gone(BUILT, name)
    if sys.argv[3:] == ['saved']:
        gone(SAVED, name)

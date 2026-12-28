"""The way to the phone: its debug bridge (Settings > Developer there; the o2 command uses it too), or plain ssh without it."""
import io, json, os, subprocess, sys, tarfile
from pathlib import Path
import project as P

WAYS = Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config')) / 'o2rca-studio-phone'   # one way a line, as ssh would be told
ROOM = '.cache/o2rca-studio'
OPTIONS = ['-o', 'BatchMode=yes', '-o', 'ConnectTimeout=4', '-o', 'ServerAliveInterval=5', '-o', 'ServerAliveCountMax=2', '-o', 'ControlMaster=auto', '-o', 'ControlPersist=90',
           '-o', f"ControlPath={os.environ.get('XDG_RUNTIME_DIR', '/tmp')}/o2rca-studio-%C"]


class Away(Exception):
    pass


BRIDGE = Path(os.environ.get('O2_BRIDGE', P.HERE.parent / 'bridge/pc'))
if (BRIDGE / 'bridge.py').exists():
    sys.path.append(str(BRIDGE))
    import bridge
else:
    bridge = None


def way(tell=print):
    """ssh and its words for the first way that answers. tell: what the user has to do meanwhile, on the phone."""
    if bridge:
        try:
            return bridge.connect(tell)
        except bridge.Away as e:
            raise Away(str(e))
    ways = [w.split() for w in WAYS.read_text().splitlines() if w.strip()] if WAYS.exists() else [[os.environ.get('USER', 'user') + '@172.16.42.1']]
    if fake := os.environ.get('O2_PHONE'):   # tests: a program in ssh's place
        return [fake]
    for w in ways:
        if subprocess.run(['ssh', *OPTIONS, *w, 'true'], stdin=subprocess.DEVNULL, capture_output=True).returncode == 0:
            return ['ssh', *OPTIONS, *w]
    raise Away('The phone does not answer. Is its cable in?')


def job(project, debug=False):
    return {'debug': debug, 'id': project.id, 'tile': project.tile or project.name, 'icon': P.ICONS.index(project.icon) if project.icon in P.ICONS else -1,
            'back': project.back == '1', 'files': [[str(p.name), d] for p, d in project.sources()]}


def push(ssh, project, debug=False):
    """What the phone needs to build it: the app's own code, what Studio wrote around it, the shared part."""
    pack = io.BytesIO()
    with tarfile.open(fileobj=pack, mode='w:gz', compresslevel=3) as t:
        if (project.folder / 'files').is_dir():
            t.add(project.folder / 'files', 'files', filter=lambda i: None if '__pycache__' in i.name else i)
        for p in project.pictures():
            t.add(p, p.name)
        for p, _ in project.sources():
            t.add(p, p.name)
        for p in [*project.folder.glob('*.h'), *(project.folder / 'build' / f'{n}.h' for n in project.forms)]:
            t.add(p, p.name)
        for p in sorted(P.RUNTIME.rglob('*')):
            if p.is_file() and 'inc' not in p.relative_to(P.RUNTIME).parts and p.suffix in ('.c', '.h'):
                t.add(p, 'runtime/' + str(p.relative_to(P.RUNTIME)))
        t.add(P.RUNTIME / 'agent.py', 'agent.py')
        text = json.dumps(job(project, debug)).encode()
        i = tarfile.TarInfo('job')
        i.size = len(text)
        t.addfile(i, io.BytesIO(text))
    r = subprocess.run([*ssh, f'mkdir -p {ROOM}/{project.id} && tar xzmf - -C {ROOM}/{project.id}'], input=pack.getvalue(), capture_output=True)
    if r.returncode:
        raise Away('Could not send the app: ' + r.stderr.decode(errors='replace').strip()[-300:])


def agent(ssh, project, *words, **how):
    return subprocess.Popen([*ssh, f"exec python3 -u {ROOM}/{project.id}/agent.py {' '.join(words)}"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **how)


def apps(*words):
    """The apps on the phone: apps('list'), or apps('delete', id), with 'saved' also what it kept, apps('reports', id), apps('forget', id)."""
    r = subprocess.run([*way(), 'python3 - ' + ' '.join(words)], input=(P.RUNTIME / 'apps.py').read_bytes(), capture_output=True)
    if r.returncode:
        raise Away((r.stderr.decode(errors='replace').strip().splitlines() or ['The phone does not answer.'])[-1])
    return json.loads(r.stdout) if words[0] in ('list', 'reports') else None

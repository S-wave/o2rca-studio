"""The way to the phone: its debug bridge (bridge.py here, Settings > Developer > Let computers debug on the phone)."""
import io, json, subprocess, tarfile
import bridge
import project as P

ROOM = '.cache/o2rca-studio'
Away = bridge.Away
asking = lambda text: None   # Studio's window sets it: the phone asks its owner something right now (text), or no longer (None)


def way(tell=print):
    """ssh and its words for the first way that answers. tell: what the user has to do meanwhile, on the phone."""
    told = []
    def say(text):
        told.append(text), tell(text), asking(text)
    try:
        return bridge.connect(say)
    finally:
        if told:
            asking(None)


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
        for p in [*project.folder.glob('*.h'), *(project.folder / 'build' / f'{n}.h' for n in project.forms), *(project.folder / 'build').glob('cs_types.h')]:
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

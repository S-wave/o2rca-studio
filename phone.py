"""The way to the phone: its debug bridge (bridge.py here, Settings > Developer > Let computers debug on the phone)."""
import io, json, subprocess, tarfile, threading
import bridge
import project as P

ROOM = '.cache/o2rca-studio'
Away = bridge.Away
ONE = threading.Lock()   # several windows may want the phone at once: one looks for it, the others then find the way open
asking = lambda text: None   # Studio's window sets it: the phone asks its owner something right now (text), or no longer (None)


def way(tell=print):
    """ssh and its words for the first way that answers. tell: what the user has to do meanwhile, on the phone."""
    told = []
    def say(text):
        told.append(text), tell(text), asking(text)
    try:
        with ONE:
            return bridge.connect(say)
    finally:
        if told:
            asking(None)


def job(project, debug=False):
    return {'debug': debug, 'id': project.id, 'tile': project.tile or project.name, 'icon': P.ICONS.index(project.icon) if project.icon in P.ICONS else -1,
            'back': project.back == '1', 'files': [[str(p.name), d] for p, d in project.sources()]}


def nobody(i):
    """Whose computer it was packed on is nobody's business."""
    i.uid = i.gid = 0
    i.uname = i.gname = ''
    return i


def code(project, debug=False, files=True):
    """What the phone needs to build it, packed: the app's own code, what Studio wrote around it, the shared part."""
    pack = io.BytesIO()
    with tarfile.open(fileobj=pack, mode='w:gz', compresslevel=3) as t:
        if files and (project.folder / 'files').is_dir():
            t.add(project.folder / 'files', 'files', filter=lambda i: None if '__pycache__' in i.name else nobody(i))
        for p in project.pictures():
            t.add(p, p.name, filter=nobody)
        for p, _ in project.sources():
            t.add(p, p.name, filter=nobody)
        for p in [*project.folder.glob('*.h'), *(project.folder / 'build' / f'{n}.h' for n in project.forms), *(project.folder / 'build').glob('cs_types.h')]:
            t.add(p, p.name, filter=nobody)
        for p in sorted(P.RUNTIME.rglob('*')):
            if p.is_file() and 'inc' not in p.relative_to(P.RUNTIME).parts and p.suffix in ('.c', '.h'):
                t.add(p, 'runtime/' + str(p.relative_to(P.RUNTIME)), filter=nobody)
        t.add(P.RUNTIME / 'agent.py', 'agent.py', filter=nobody)
        text = json.dumps(job(project, debug)).encode()
        i = tarfile.TarInfo('job')
        i.size = len(text)
        t.addfile(i, io.BytesIO(text))
    return pack.getvalue()


def push(ssh, project, debug=False):
    r = subprocess.run([*ssh, f'mkdir -p {ROOM}/{project.id} && tar xzmf - -C {ROOM}/{project.id}'], input=code(project, debug), capture_output=True)
    if r.returncode:
        raise Away('Could not send the app: ' + r.stderr.decode(errors='replace').strip()[-300:])


def agent(ssh, project, *words, **how):
    return subprocess.Popen([*ssh, f"exec python3 -u {ROOM}/{project.id}/agent.py {' '.join(words)}"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **how)


def program(ssh, project):
    """The app as the phone runs it, built over there: for an .oap."""
    push(ssh, project)
    p = agent(ssh, project, 'build', 'strip')
    said = p.communicate()[0].decode(errors='replace').strip()
    if p.returncode:
        raise Away(said.splitlines()[-1] if said else 'The phone does not answer.')
    r = subprocess.run([*ssh, f'cat {ROOM}/{project.id}/app.oap'], capture_output=True)
    if r.returncode or r.stdout[:4] != b'\x7fELF':
        raise Away('The program did not come back from the phone.')
    return r.stdout


def apps(*words):
    """The apps on the phone: apps('list'), or apps('delete', id), with 'saved' also what it kept, apps('reports', id), apps('forget', id)."""
    r = subprocess.run([*way(), 'python3 - ' + ' '.join(words)], input=(P.RUNTIME / 'apps.py').read_bytes(), capture_output=True)
    if r.returncode:
        raise Away((r.stderr.decode(errors='replace').strip().splitlines() or ['The phone does not answer.'])[-1])
    return json.loads(r.stdout) if words[0] in ('list', 'reports') else None

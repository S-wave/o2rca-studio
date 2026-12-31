"""An .oap, O²RCA Application Package: one file with a whole app in it. It opens in Files on the phone, which asks before it installs.

It is a zip:
    app.oap       what it is, a line each: oap 1, id, name, icon, back, version, by, about, made, has, key, and "sum <sha256> <file>" for all below
    app.sig       the maker's signature of app.oap (Ed25519). The phone knows by it that a newer one is from the same maker
    app           the program, as the phone runs it       (has program)
    code.tar.gz   or its C code: the phone builds it      (has code)
    files/...     what lies beside it: the Python part and the rest of the project's files folder
"""
import base64, hashlib, os, re, subprocess, time, zipfile
from pathlib import Path
import project as P

HOME = Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config')) / 'o2rca-studio'
KEY = HOME / 'maker.key'   # made by itself, once. Whoever has it can make updates that look like this maker's
SECRETS = re.compile(r'''\b(sk-[\w-]{16,}|gh[pousr]_\w{20,}|github_pat_\w{20,}|AIza[\w-]{30,}|xox[abpr]-[\w-]{10,}|AKIA[A-Z0-9]{16}|glpat-[\w-]{16,}|\d{8,10}:AA[\w-]{30,})|(?i:api_?key|secret|token|password|passwd)\w*\s*=\s*"[^"\s]{12,}"''')


class Not(Exception):
    """Why there is no .oap, in words for the maker."""


def version_problem(v):
    return '' if re.fullmatch(r'\d{1,5}(\.\d{1,5}){0,3}', v) else 'A version is numbers with points, like 1.0 or 2.3.1.'


def one_line(text, most):
    return ''.join(c for c in ' '.join(text.split()) if c.isprintable())[:most].strip()


def maker():
    """The maker's public key as one word, '' without openssl: then nothing is signed."""
    try:
        if not KEY.exists():
            HOME.mkdir(parents=True, exist_ok=True)
            new = KEY.with_suffix('.new')
            os.close(os.open(new, os.O_CREAT | os.O_WRONLY | os.O_TRUNC, 0o600))
            subprocess.run(['openssl', 'genpkey', '-algorithm', 'ed25519', '-out', str(new)], check=True, capture_output=True)
            os.replace(new, KEY)
        return base64.b64encode(subprocess.run(['openssl', 'pkey', '-in', str(KEY), '-pubout', '-outform', 'DER'], check=True, capture_output=True).stdout).decode()
    except (OSError, subprocess.CalledProcessError):
        return ''


def signature(text):
    a, b = HOME / 'signing', HOME / 'signing.sig'   # openssl wants files for this
    try:
        a.write_bytes(text)
        subprocess.run(['openssl', 'pkeyutl', '-sign', '-inkey', str(KEY), '-rawin', '-in', str(a), '-out', str(b)], check=True, capture_output=True)
        return b.read_bytes()
    finally:
        a.unlink(missing_ok=True), b.unlink(missing_ok=True)


def secrets_in(project):
    """[(file, line)] with something that looks like a key or a password: everyone who has the file can read it out of the app."""
    out = []
    for p in [*sorted(project.folder.glob('*.c')), *sorted(project.folder.glob('*.cs')), *sorted((project.folder / 'files').rglob('*.py'))]:
        if p.suffix == '.c' and p.with_suffix('.cs').exists():
            continue   # made from the other
        out += [(p.name, n) for n, l in enumerate(p.read_text(errors='replace').splitlines(), 1) if SECRETS.search(l)]
    return out


def file_name(project):
    return (re.sub(r'[^\w-]+', '-', (project.tile or project.name).lower()).strip('-') or 'app') + f'-{project.version or "1.0"}.oap'


def make(path, project, by, program=None, code=None):
    """program: its bytes, built for the phone. Or code: what phone.py's code() packed. Gives how big it is."""
    if (program is None) == (code is None):
        raise Not('An .oap has the program or its code.')
    if bad := version_problem(project.version or '1.0'):
        raise Not(bad)
    parts = [('app', program, 0o755)] if program else [('code.tar.gz', code, 0o644)]
    base = project.folder / 'files'
    for f in sorted(base.rglob('*')) if base.is_dir() else []:
        rel = f.relative_to(base)
        if f.is_file() and not f.is_symlink() and '__pycache__' not in rel.parts:
            name = 'files/' + rel.as_posix()
            if not re.fullmatch(r'[^\x00-\x1f\x7f\\]{1,200}', name):
                raise Not(f'The name of "{rel}" does not work on the phone.')
            parts.append((name, f.read_bytes(), 0o755 if f.stat().st_mode & 0o100 else 0o644))
    key = maker()
    lines = ['oap 1', f'id {project.id}', f'name {one_line(project.tile or project.name, 40)}', f'icon {P.ICONS.index(project.icon) if project.icon in P.ICONS else -1}', f'back {int(project.back == "1")}',
             f'version {project.version or "1.0"}', f'by {one_line(by, 40)}', f'about {one_line(project.about, 200)}', f'made {time.strftime("%Y-%m-%d")}', f'has {"program" if program else "code"}', f'key {key}',
             *(f'sum {hashlib.sha256(d).hexdigest()} {n}' for n, d, _ in parts)]
    text = ('\n'.join(l.rstrip() for l in lines) + '\n').encode()
    new = Path(str(path) + '.new')
    try:
        with zipfile.ZipFile(new, 'w', zipfile.ZIP_DEFLATED) as z:
            for name, data, mode in [('app.oap', text, 0o644), *([('app.sig', signature(text), 0o644)] if key else []), *parts]:
                i = zipfile.ZipInfo(name, time.localtime()[:6])
                i.external_attr, i.compress_type = (0o100000 | mode) << 16, zipfile.ZIP_DEFLATED
                z.writestr(i, data)
        os.replace(new, path)
    finally:
        new.unlink(missing_ok=True)
    return Path(path).stat().st_size

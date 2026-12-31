"""O²RCA Studio's hand on the phone: builds what was sent, runs it, or gives it a tile. The app itself runs as root: the shell starts it."""
import hashlib, json, os, re, select, shutil, signal, socket, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
JOB = json.loads((HERE / 'job').read_text())
APPS, SOCK, FONTS = Path(os.environ.get('O2_APPS', Path.home() / 'o2rca/apps')), os.environ.get('O2_SOCK', '/run/o2rca-app.sock'), os.environ.get('O2_FONTS', str(Path.home() / 'o2rca/share'))
MINE, SLOTS = APPS / JOB['id'], 24


def say(text):
    print(text, flush=True)


def shell(word, fds=()):
    """One word to the shell. None: it does not know about apps, or is not there."""
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as s:
            s.settimeout(5)
            s.connect(SOCK)
            socket.send_fds(s, [word.encode()], fds)
            return s.recv(99).decode()
    except OSError:
        return None


def build():
    inc = ['-I', str(HERE / 'runtime'), '-I', '/usr/include/freetype2', '-I', str(HERE)]
    src = sorted((HERE / 'runtime').rglob('*.[ch]'))
    o = HERE.parent / ('o2app-' + hashlib.md5(b''.join(p.read_bytes() for p in src)).hexdigest()[:12] + '.o')
    jobs = [(p, ['-g', '-O0' if JOB.get('debug') else '-O2', '-Wall', '-Wno-format-zero-length', '-fno-omit-frame-pointer', '-fsanitize=bounds', '-fsanitize-trap=bounds', '-fstack-protector-strong', *defs], HERE / (Path(p).stem + '.o')) for p, defs in JOB['files']]
    if not o.exists():
        jobs.append(('runtime/o2app.c', ['-O3', '-g', '-w'], o))
    run = [(p, out, subprocess.Popen(['gcc', '-fPIE', '-fdiagnostics-color=never', *flags, *inc, '-c', p, '-o', str(out) + '.new'], cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)) for p, flags, out in jobs]
    ok = True
    for p, out, r in run:
        said = r.communicate()[0]
        if r.returncode:
            ok = False
            say(said)
        else:
            os.replace(str(out) + '.new', out)
    if ok:
        r = subprocess.run(['gcc', '-pie', *[str(HERE / (Path(p).stem + '.o')) for p, _ in JOB['files']], str(o), '-l:libfreetype.so.6', '-lm', '-ldl', '-o', str(HERE / 'app.new')], capture_output=True, text=True)
        ok = r.returncode == 0
        if not ok:
            say(r.stdout + r.stderr)
    if not ok:
        sys.exit(3)
    os.replace(HERE / 'app.new', HERE / 'app')


def place(program, m):
    """o2-fell 11 a1 b2 -> o2-fell-at 11 form1.c 23"""
    at = subprocess.run(['addr2line', '-i', '-e', str(program), *m[2].split()], capture_output=True, text=True).stdout if m[2] else ''
    names = {Path(p).name for p, _ in JOB['files']} - {'app.gen.c', 'cs.gen.c'}
    names |= {n + 's' for n in names}   # form1.c, and form1.cs it came from
    f, n = next(((Path(f).name, n) for f, n in re.findall(r'^(.+):(\d+)', at, re.M) if Path(f).name in names), ('-', '0'))
    return f'o2-fell-at {m[1]} {f} {n}\n'


def run():
    state = shell('state')
    if state is None:
        say("The phone's shell does not know about apps yet. It needs its update first.")
        sys.exit(4)
    if shell('draws') != '1':
        say("The phone's shell is older than this Studio. It needs its update first.")
        sys.exit(4)
    if state == 'locked':
        say('The phone is locked. Your app shows up when you unlock it.')
    MINE.mkdir(parents=True, exist_ok=True)
    if JOB.get('debug'):   # it holds itself at the start, for gdb: runtime/falls.h
        (MINE / 'debug').write_text('debug.sock\n')
    else:
        (MINE / 'debug').unlink(missing_ok=True)
    out, w = os.pipe()
    if shell('try %s\t%s' % (JOB['id'], JOB['tile']), [w]) != 'ok':
        say('The phone could not start it.')
        sys.exit(4)
    os.close(w)
    say('o2-running')
    left, asked, code = b'', False, 0
    watch = [out, 0]
    while out in watch:
        for fd in select.select(watch, [], [])[0]:
            b = os.read(fd, 65536)
            if fd == 0:   # Studio wants it to end, or is gone
                if not b:
                    watch.remove(0)
                if not asked:
                    asked = True
                    shell('untry')
            elif not b:
                watch.remove(out)
            else:
                *lines, left = (left + b).split(b'\n')
                for l in lines:
                    t = l.decode(errors='replace')
                    if m := re.fullmatch(r'o2-exit (\d+)', t):
                        code = int(m[1])
                        if code == 137 and not asked:
                            say('o2-killed')
                        continue
                    m = re.fullmatch(r'o2-fell (\d+)((?: [0-9a-f]+)*)', t)
                    sys.stdout.write(place(HERE / 'app', m) if m else t + '\n')
                sys.stdout.flush()
    if left:
        say(left.decode(errors='replace'))
    sys.exit(code and not asked and 1)


def tiles():
    """slot -> id"""
    out = {}
    for t in APPS.glob('*/tile'):
        if m := re.search(r'^slot (\d+)$', t.read_text(errors='replace'), re.M):
            out[int(m[1])] = t.parent.name
    return out


def publish():
    have = tiles()
    slot = next((s for s, i in have.items() if i == JOB['id']), None)
    if slot is None:
        slot = next((s for s in range(SLOTS) if s not in have), None)
    if slot is None:
        say(f'There are {SLOTS} apps on the phone already. Take one off first.')
        sys.exit(5)
    MINE.mkdir(parents=True, exist_ok=True)
    for name, data, mode in (('app', (HERE / 'app').read_bytes(), 0o755), ('tile', f"name {JOB['tile']}\nicon {JOB['icon']}\nslot {slot}\n{'back 1' + chr(10) if JOB.get('back') else ''}".encode(), 0o644)):
        new = MINE / (name + '.new')
        new.write_bytes(data)
        new.chmod(mode)
        os.replace(new, MINE / name)
    if (HERE / 'files').is_dir():
        shutil.copytree(HERE / 'files', MINE / 'files', dirs_exist_ok=True)
    (MINE / 'oap').unlink(missing_ok=True)   # from Studio now, not from an .oap
    if shell('tiles ' + JOB['id']) is None:
        say("It is on the phone, but the phone's shell does not know about apps yet. Its tile comes with the shell's update.")
        sys.exit(4)


def strip():
    """For an .oap: without the names and lines that only the debugger reads."""
    r = subprocess.run(['strip', '-o', str(HERE / 'app.oap'), str(HERE / 'app')], capture_output=True, text=True)
    if r.returncode:
        say(r.stderr)
        sys.exit(3)


def remove():
    """The tile and the program go. What the app itself has saved stays."""
    for name in ('tile', 'app', 'oap'):
        (MINE / name).unlink(missing_ok=True)
    shell('tiles ' + JOB['id'])


for word in sys.argv[1:]:
    {'build': build, 'strip': strip, 'run': run, 'publish': publish, 'remove': remove}[word]()

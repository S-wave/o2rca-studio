"""Every example of the help in C#: there is one, the translator takes it, and gcc takes what it makes. No window."""
import subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cs, helptext as H, project as P, sharp
bad = n = 0
def ok(what, yes):
    global bad, n
    n += 1
    if not yes: bad += 1; print('FAIL', what)
sharp.takes('int n;'); one = sharp.one_of_each; jobs = []
T = Path(tempfile.mkdtemp()); [(T / f'{k}.h').write_text(f.header()) for k, f in one.forms.items()]
for p in H.read():
    if p.title.startswith('C: '): continue
    for b in p.blocks:
        if b[0] != 'code' or b[2] not in ('c', 'cs'): continue
        s = b[1] if b[2] == 'cs' else sharp.in_sharp(b[1]); ok(f'{p.title}: {sharp.takes.why}\n{b[1]}', s and sharp.takes(s))
        if s: jobs.append((p.title, s))
def tried(j):
    title, s = j; import re
    code = s if re.search(r'^(?!return|else)\w[\w<>\[\] ]* \w+\([^;]*\)\s*(\{.*|//.*)?$', s, re.M) else 'void demo_()\n{\n' + s + '\n}\n'
    code += '\nvoid got(bool ok, string text) { }\n' if 'got(' not in code else ''; w = cs.World(one, {'form1': code}); c = w.units['form1'].c()
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / 'cs_types.h').write_text(w.header()); r = subprocess.run(['gcc', '-fsyntax-only', '-Wall', '-Wno-unused', '-Wno-parentheses', '-Wno-format-zero-length', '-DO2_IN_form1', '-I', d, '-I', str(T), '-I', str(P.RUNTIME), '-x', 'c', '-'], input=c, capture_output=True, text=True)
    return title, s, r.stderr
with ThreadPoolExecutor(4) as ex:
    for title, s, e in ex.map(tried, jobs): ok(f'{title}: {e[:600]}\n{s}', not e.strip())
print(n, 'checks,', bad, 'failed'); sys.exit(bad > 0)

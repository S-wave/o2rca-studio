"""Studio leaves out of a .form what is as usual: the runtime must mean the same by "as usual"."""
import subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent)); T = Path(__file__).resolve().parent / 'tmp-defaults'; T.mkdir(exist_ok=True)
import project as P
SAME = {'interval': 'interval', 'max': 'max', 'min': 'min', 'value': 'value', 'step': 'step', 'columns': 'columns', 'fontsize': 'size', 'shade': 'shade', 'checked': 'checked', 'filled': 'filled', 'selected': 'selected', 'enabled': 'enabled', 'visible': 'visible', 'multiline': 'multiline', 'stay': None}
form = 'form form1\n\n' + '\n\n'.join(f'{k} {k}9\n  at 0 0 100 100' for k in P.KINDS)
(T / 'a.c').write_text('#include "o2app.h"\n#include "o2app-inside.h"\nint main(void) { Form *f = o2_form_read(strdup(%s), NULL); for (int i = 0; i < f->count; i++) { Control *c = f->controls[i]; %s } }' % ('"' + form.replace('\n', '\\n') + '"', ' '.join(f'printf("%s {k} %g\\n", c->name, (double)c->{v});' for k, v in SAME.items() if v)))
r = subprocess.run(['gcc', '-w', '-I', str(P.RUNTIME), str(T / 'a.c'), str(P.runtime()), '-l:libfreetype.so.6', '-lm', '-o', str(T / 'a')], capture_output=True, text=True); print(r.stderr[-600:], end='')
got = {tuple(l.split()[:2]): float(l.split()[2]) for l in subprocess.run([str(T / 'a')], capture_output=True, text=True).stdout.splitlines()}; n = bad = 0
for k, v in P.KINDS.items():
    for p in v[2]:
        if SAME.get(p[0]) and isinstance(p[3], (int, float)):
            n += 1
            if got.get((k + '9', p[0])) != p[3]: bad += 1; print('FAIL', k, p[0], 'Studio', p[3], 'app', got.get((k + '9', p[0])))
print(n, 'checks,', bad, 'failed'); sys.exit(bad > 0)

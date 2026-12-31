"""A button beside the text box, with the keyboard up and a finger that is not quite still: it is tapped, and the keyboard stays."""
import sys
from pathlib import Path
sys.argv = sys.argv[:1]
src = (Path(__file__).resolve().parent / 'app-test.py').read_text().split("pr = P.Project.new(")[0].replace("/ 'tmp'", "/ 'tmp-beside'")
exec(compile(src, 'app-test.py', 'exec'))
pr = P.Project.new(T / 'beside', 'beside'); f = pr.forms['form1']; f.title = 'beside'
f.add('textbox', 39, 1308, 845, 132); b = f.add('button', 900, 1308, 141, 132); b['events']['click'] = 'sent'; s = f.add('switch', 55, 1100, 470, 110); s['events']['changed'] = 'lit'
pr.code_path('form1').write_text('#include "form1.h"\n#include <stdio.h>\nvoid sent(Control *c) { printf("sent\\n"); fflush(stdout); }\nvoid lit(Control *c) { printf("lit\\n"); fflush(stdout); }\n')
prog, problems, said = pr.build(); ok('it builds', prog and not problems)
if not prog: print(said[:1500]); sys.exit(1)
a = App(prog); a.listen(.4); out = b''; KEYS = 1000
def count(w):
    global out; a.listen(.15)
    while select.select([a.p.stdout], [], [], 0)[0] and (d := os.read(a.p.stdout.fileno(), 9999)): out += d
    return out.decode().count(w)
def shaky(x, y):   # as a real finger does it: a frame is drawn in between
    a.send(f'down {x} {y}'); a.listen(.05); a.send(f'move {x + 2} {y + 1}'); a.send(f'move {x + 1} {y + 3}'); a.send(f'up {x + 1} {y + 3}')
a.tap(300, 1370); ok('the keyboard comes', a.heard.count('keyboard 1') == 1); a.send(f'cover 0 0 {KEYS}'); a.listen(.5)
up = 1440 + 40 - (P.HIGH - KEYS); ok('the page has moved', up > 100)
for i in range(3): shaky(970, 1370 - up)
ok(f'the button beside the box is tapped, three times ({count("sent")})', count('sent') == 3); shaky(200, 1150 - up); ok('so is a switch', count('lit') == 1); ok('the keyboard stays', 'keyboard 0' not in a.heard)
a.send('down 970 %d' % (1370 - up), 'cover 0 0 0'); a.listen(.4); a.send('move 971 %d' % (1371 - up), 'up 971 %d' % (1371 - up)); ok('the page moves while the finger is down: still a tap', count('sent') == 4)
a.end(); print(n, 'checks,', bad, 'failed'); sys.exit(bad > 0)

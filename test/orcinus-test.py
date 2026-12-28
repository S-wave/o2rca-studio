"""Orcinus as a part of an app: he talks letter by letter, says when he is done, blinks, changes his face, and fits where he is put."""
import re, sys, time
from pathlib import Path
sys.argv = sys.argv[:1]
src = (Path(__file__).resolve().parent / 'app-test.py').read_text().split("pr = P.Project.new(")[0].replace("/ 'tmp'", "/ 'tmp-orcinus'")
exec(compile(src, 'app-test.py', 'exec'))
from PIL import Image
pr = P.Project.new(T / 'orca', 'orca'); f = pr.forms['form1']; f.title = ''
def put(x, y, w, h, **k): c = f.add('orcinus', x, y, w, h); c.update(k); return c
a1 = put(55, 40, 970, 420); a1['events'] = {'click': 'orcinus1_click', 'changed': 'orcinus1_changed'}; a1['text'] = 'Android moved out. It left no forwarding address, and Ёлка agrees.'
put(55, 500, 470, 620, text='A narrow place. My words go over me.', face='smug'); put(555, 500, 470, 620, text='', face='singing', filled=0)
put(55, 1160, 300, 200, text='Small.', face='angry'); put(385, 1160, 640, 200, text='This is a far too long sentence for such a small place, so the letters get smaller until all of it fits beside me.', face='bored')
for i, w in enumerate(('calm', 'closed', 'curious', 'focused', 'happy', 'surprised')): put(55 + i * 163, 1420, 155, 150, face=w, text='')
put(55, 1620, 970, 480, text='Привет. Two lines,\nif I am asked for them.', shade=160)
f.events['load'] = 'form1_load'; pr.save(); ok('he survives the disk', P.Form.read(f.text()).text() == f.text())
pr.code_path('form1').write_text('''#include "form1.h"
#include <stdio.h>
static int said;
void form1_load(Form *form) { (void)form; }
void orcinus1_click(Control *sender) { set_face(sender, "surprised"); set_face(sender, "no such face"); set_text(sender, said % 2 ? "You have tapped an orca." : "You have tapped an orca. Twice."); printf("tapped\\n"); fflush(stdout); }
void orcinus1_changed(Control *sender) { said++; printf("done %d %s\\n", said, sender->text); fflush(stdout); }
''')
prog, errs, out = pr.build(); ok('builds without a warning', prog and not errs and not out.strip()); print(out[:1500])
a = App(prog)
while "frame " not in a.heard and a.p.poll() is None and len(a.heard) < 9999: a.listen(.03)
a.listen(.25); early = a.picture('early.png'); a.listen(.5); middle = a.picture('middle.png'); a.listen(1.6); late = a.picture('late.png')
def ink(b, x, y, w, h): return sum(1 for j in range(y, y + h, 3) for i in range(x, x + w, 3) if b[(j * P.WIDE + i) * 4] > 100)
n1, n2, n3 = (ink(b, 600, 40, 425, 300) for b in (early, middle, late)); ok(f'letter by letter {n1} {n2} {n3}', n1 < n2 < n3)
ok('nothing leaves its place', all(ink(late, *r) == 0 for r in ((0, 0, 54, 2160), (1026, 0, 54, 2160), (55, 1121, 970, 38), (55, 1361, 970, 58))))
shapes = set(); end = time.time() + 7.5
while time.time() < end: a.listen(.04); shapes.add(a.picture()[(200 * P.WIDE + 55) * 4:(300 * P.WIDE) * 4])
ok(f'he blinks: {len(shapes)} looks', len(shapes) == 2)
a.heard = ''; a.tap(300, 300); a.listen(.88); frames = a.heard; a.listen(.4); a.picture('tapped.png'); a.tap(300, 300); a.listen(.3); a.listen(1); out = a.end(); print(out)
ok('he says when he is done, once each', re.findall(r'done (\d)', out) == ['1', '2', '3'] and out.count('tapped\n') == 2 and 'an orca.\n' in out)
t = [l for l in frames.split('\n') if l.startswith('frame ')]; ok(f'quick enough on a computer: {len(t)} pictures in a second', len(t) >= 5)   # eleven of him at once
w = Image.new('RGB', (4 * 550, 1100), (70, 70, 120))
for i, g in enumerate(('early', 'middle', 'late', 'tapped')): w.paste(Image.open(T / (g + '.png')).resize((540, 1081)), (i * 550 + 5, 10))
w.save(T / 'all.png'); print(n, 'checks,', bad, 'failed'); sys.exit(bad > 0)

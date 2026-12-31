#!/usr/bin/env python3
"""LetterWidth: in the picture, in C and C#, in an app's own drawing; and what is too long gets narrower before it gets smaller."""
import sys
from pathlib import Path
sys.argv = sys.argv[:1]
src = (Path(__file__).resolve().parent / 'app-test.py').read_text().split("pr = P.Project.new(")[0].replace("/ 'tmp'", "/ 'tmp-width'")
exec(compile(src, 'app-test.py', 'exec'))
from PIL import Image
def ink(name, box):
    """how wide and how high what is drawn there is, and how much of it"""
    c = Image.open(T / name).convert('L').crop(box).point(lambda v: 255 if v > 100 else 0); b = c.getbbox() or (0, 0, 0, 0)
    return b[2] - b[0], b[3] - b[1], sum(1 for v in c.tobytes() if v)
for name, sharp in (('in-c', False), ('in-cs', True)):
    pr = P.Project.new(T / name, name, sharp); f = pr.forms['form1']; f.title = 'width'
    def put(n, kind, y, h, w=970, **k): c = f.add(kind, 55, y, w, h); c['name'] = n; c.update(k); return c
    for i, w in enumerate((100, 40, 0)): put(f'label{i + 1}', 'label', 340 + i * 110, 90, text='flipper', heading=1, fontsize=9, letterwidth=w)
    put('label4', 'label', 670, 90, text='flipper', fontsize=9, letterwidth=0); put('label6', 'label', 1725, 90, text='flipper', fontsize=9); put('label5', 'label', 780, 90, text='vex 0789', heading=1, fontsize=9, letterwidth=10)
    put('tile1', 'tile', 900, 300, 480, text='bluetooth lab', heading=1, fontsize=9)
    put('canvas1', 'canvas', 1250, 300)['events']['paint'] = 'canvas1_paint'; put('button1', 'button', 1600, 110, text='go')['events']['click'] = 'button1_click'
    draw = 'draw_words(0, 0, 9 + 32, grey(255), "flipper"); letter_width(0); draw_words(0, 100, 9 + 32, grey(255), "flipper"); ' + ('draw_words(0, 200, 9 + 32, grey(255), $"{words_width(9 + 32, "flipper")}");' if sharp else 'draw_words(0, 200, 9 + 32, grey(255), "%d", words_width(9 + 32, "flipper"));')
    pr.code_path('form1').write_text(f'void canvas1_paint(Control sender)\n{{\n\t{draw}\n}}\nvoid button1_click(Control sender)\n{{\n\tlabel1.LetterWidth = 0;\n}}\n' if sharp else f'#include "form1.h"\nvoid canvas1_paint(Control *sender)\n{{\n\t{draw}\n}}\nvoid button1_click(Control *sender)\n{{\n\tlabel1->letter_width = 0;\n}}\n')
    prog, problems, said = pr.build(); ok(f'{name} builds', prog and not problems)
    if not prog: print(problems[:6], said[:1500]); sys.exit(1)
    a = App(prog); a.listen(.4); a.picture(name + '.png'); at = lambda y, h=100, w=1080: ink(name + '.png', (55, y, w, y + h))
    wide, mid, slim, plain = at(335), at(445), at(555), at(665); print(name, wide, mid, slim, plain)
    ok('narrower and narrower', wide[0] > mid[0] * 1.4 > slim[0] * 1.6); ok('as high as ever', abs(wide[1] - slim[1]) <= 1 and abs(wide[1] - mid[1]) <= 1); ok('not grey or thin: strokes keep their weight', slim[2] > wide[2] * .3)
    ok('and never a row of posts: l, i and f have their feet and arms', slim[0] > 200); ok('the plain letters do not change', plain == at(1720))
    tile = ink(name + '.png', (65, 1105, 525, 1190)); ok(f'a long name in a tile is narrow, not small {tile}', 380 < tile[0] <= 445 and tile[1] >= wide[1] - 2)
    first, second = at(1250), at(1350); ok(f'its own drawing {first} {second}', abs(first[0] - wide[0]) < 3 and abs(second[0] - slim[0]) < 3)
    a.tap(500, 1650); a.listen(.3); a.picture(name + '-after.png'); after = ink(name + '-after.png', (55, 335, 1080, 435)); ok('changed by the code', abs(after[0] - slim[0]) < 3); a.end()
print(n, 'checks,', bad, 'failed') if 'n' in globals() else None

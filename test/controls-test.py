"""Every control of the toolbox: drawn, saved and read again, and touched where it can be."""
import re, sys
from pathlib import Path
sys.argv = sys.argv[:1]
src = (Path(__file__).resolve().parent / 'app-test.py').read_text().split("pr = P.Project.new(")[0].replace("/ 'tmp'", "/ 'tmp-controls'")
exec(compile(src, 'app-test.py', 'exec'))
from PIL import Image
pr = P.Project.new(T / 'all', 'all'); f = pr.forms['form1']; pr.forms['form1'].title = ''
ok('every kind is in the toolbox once', sorted(' '.join(P.GROUPS.values()).split()) == sorted(P.KINDS))
Image.effect_mandelbrot((900, 600), (-2, -1.2, 1, 1.2), 60).convert('RGB').save(T / 'my cover.jpg')
shot = pr.add_picture(T / 'my cover.jpg'); ok('a picture is taken in', shot == 'my-cover.png' and (pr.folder / shot).exists())
def put(kind, x, y, w=None, h=None, **k):
    c = f.add(kind, x, y, w, h); c.update(k)
    for e in P.KINDS[kind][3]:
        if e in ('click', 'changed'): c['events'][e] = f'{c["name"]}_{e}'
    return c
pages, code, tests = [], ['#include "form1.h"\n#include <stdio.h>\n'], []
def page():
    global f
    f = pr.add_form() if pages else pr.forms['form1']; f.title = ''; pages.append(f)
page(); put('row', 55, 200); put('toggle', 55, 370); put('toggle', 384, 370, 312, 200, checked=1, icon='wifi', sub='on'); put('toggle', 712, 370, 312, 110, text='wide'); put('check', 55, 600, checked=1); put('radio', 55, 710); put('tabs', 55, 1050)
put('choice', 55, 1170); put('stepper', 55, 1310); put('round', 560, 1300); put('round', 740, 1300, filled=1, icon='send'); put('blocks', 55, 1470); put('colour', 55, 1620); put('line', 55, 2040); put('textbox', 55, 2050, 970, 100, text='', hint='search', icon='globe')
page(); put('keypad', 55, 200, letters=1); put('pindots', 55, 1130); put('keypad', 55, 1200, 970, 700, pin=1); put('fact', 55, 1930); put('signal', 600, 1950); put('battery', 720, 1950); put('battery', 870, 1950, checked=1); put('badge', 600, 2060); put('icon', 720, 2040)
page(); put('ring', 55, 200, sub='done'); put('picture', 420, 200, 300, 330, picture=shot, filled=1); put('picture', 740, 200, 285, 330, picture=shot); put('face', 55, 560); put('face', 200, 560, picture=shot); put('card', 55, 710, 970, 160); put('chart', 55, 890, 970, 300); put('bars', 55, 1210, 970, 330); put('seek', 55, 1560); put('media', 55, 1700, 970, 170); put('wave', 55, 1890)
page(); put('orcinus', 55, 0, 970, 150, text='wide'); put('grid', 55, 160, 970, 600, columns=3); put('lyrics', 55, 780, 970, 420); put('chat', 55, 1220, 970, 440); put('log', 55, 1680, 970, 400)
for g in pages:
    body = ['#include "%s.h"\n#include <stdio.h>\n' % g.name] if g is not f or True else []
    for h, who, e in g.handlers(): body.append(f'void {h}(Control *c)\n{{\n    printf("{h} v=%d c=%d s=%d k=%d\\n", c->value, c->checked, c->selected, c->key); fflush(stdout);\n}}\n')
    g.events['load'] = g.name + '_load'
    more = {'form1': 'toast("ready");', 'form3': 'for (int i = 0; i < 60; i++) { chart_add(chart1, 50 + 40 * ((i * 7 % 20) / 20. - .5)); chart_add(wave1, i * 13 % 90); } for (int i = 0; i < 7; i++) bar_add(bars1, 2 + i * 3 % 8, "d%d", i);',
            'form4': 'for (int i = 0; i < 9; i++) chat_add(chat1, i & 1, "message %d, a somewhat longer one so that it has to go on in a second line", i); for (int i = 0; i < 40; i++) log_add(log1, "$ line %d", i);'}.get(g.name, '')
    body.append(f'void {g.name}_load(Form *f)\n{{\n    (void)f; {more}\n}}\n'); pr.code_path(g.name).write_text('\n'.join(body))
for g in pages: ok(g.name + ' is read back as it was', P.Form.read(g.text()).text() == g.text())
out = {}
for g in pages:
    pr.start = g.name; prog, problems, said = pr.build(); ok(g.name + ' builds without a warning', prog and not problems)
    if not prog: print(said[:1500]); continue
    a = App(prog); a.listen(.5); a.picture(g.name + '.png'); by = {c['name']: c for c in g.controls}
    def at(n, u=.5, v=.5): x, y, w, h = by[n]['at']; return int(x + w * u), int(y + h * v)
    def drag(n, u0, u1, v=.5): x0, y0 = at(n, u0, v); x1, _ = at(n, u1, v); a.send(f'down {x0} {y0}', f'move {(x0 + x1) // 2} {y0}', f'move {x1} {y0}', f'up {x1} {y0}')
    if g.name == 'form1':
        for who, u, v in (('row1', .5, .5), ('toggle1', .5, .5), ('check1', .1, .5), ('radio1', .3, .5), ('tabs1', .9, .5), ('stepper1', .95, .5), ('stepper1', .95, .5), ('stepper1', .05, .5), ('round1', .5, .5), ('blocks1', .45, .5)): a.tap(*at(who, u, v))
        a.tap(*at('choice1')); a.picture('open-choice.png'); a.tap(500, P.HIGH // 2); drag('colour1', .5, .02, 1 / 6); drag('blocks1', .5, 1.)
    if g.name == 'form2':
        for u, v in ((.5, .9), (.1, .1), (.9, .9)): a.tap(*at('keypad1', u, v))
        a.tap(*at('keypad2', .1, .9)); a.tap(*at('keypad2', .9, .9)); a.tap(*at('icon1'))
    if g.name == 'form3':
        for u in (.15, .5, .85): a.tap(*at('media1', u))
        drag("seek1", .3, .5, .3); a.tap(*at('bars1', .99)); a.tap(*at('picture1')); a.tap(*at('face1'))
    if g.name == 'form4':
        a.tap(*at('grid1', .9, .2)); a.tap(*at('lyrics1', .3, .1)); x, y = at('chat1'); before = a.picture(); a.send(f'down {x} {y}', f'move {x} {y + 60}', f'move {x} {y + 200}', f'up {x} {y + 200}'); a.listen(.6); ok('the chat scrolls', a.picture() != before)
    a.picture(g.name + '-after.png'); out[g.name] = a.end()
def said(form, *lines):
    for l in lines: ok(f'{form}: {l}', re.search(l, out.get(form, '')))
said('form1', 'row1_click', r'toggle1_changed .*c=1', r'check1_changed .*c=0', r'radio1_changed .*s=1', r'tabs1_changed .*s=2', r'stepper1_changed v=2', r'stepper1_changed v=1', 'round1_click', r'blocks1_changed v=40', r'blocks1_changed v=100', r'choice1_changed .*s=1', 'colour1_changed')
said('form2', 'keypad1_click .*k=48', 'keypad1_click .*k=49', 'keypad1_click .*k=35', 'keypad2_click .*k=8', 'keypad2_click .*k=13', 'icon1_click')
said('form3', 'media1_click .*k=60', r'media1_click .*c=1 .*k=112', 'media1_click .*k=62', r'seek1_changed v=1[12]\d', r'bars1_changed .*s=6', 'picture1_click', 'face1_click')
said('form4', r'grid1_changed .*s=2', r'lyrics1_changed .*s=0')
if '-v' in sys.argv or bad: print(out)
w = Image.new('RGB', (4 * 550, 1100), (70, 70, 70))
for i, g in enumerate(pages): p = T / (g.name + '.png'); p.exists() and w.paste(Image.open(p).resize((540, 1081)), (i * 550 + 5, 10))
w.save(T / 'all.png'); print(n, 'checks,', bad, 'failed')

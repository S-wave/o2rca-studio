"""Every event a control and a form can have, with a pretend finger, in C and in C#."""
import re, sys
from pathlib import Path
sys.argv = sys.argv[:1]
src = (Path(__file__).resolve().parent / 'app-test.py').read_text().split("pr = P.Project.new(")[0].replace("/ 'tmp'", "/ 'tmp-events'")
exec(compile(src, 'app-test.py', 'exec'))
PLACES = {'button': (55, 330, 470, 110), 'label': (555, 330, 470, 110), 'card': (55, 460, 470, 110), 'switch': (555, 460, 470, 110), 'slider': (55, 590, 970, 100), 'textbox': (55, 710, 470, 110), 'choice': (555, 710, 470, 110), 'tabs': (55, 840, 970, 90),
          'list': (55, 950, 470, 416), 'grid': (555, 950, 470, 416), 'keypad': (55, 1390, 470, 400), 'chat': (555, 1390, 470, 400), 'canvas': (55, 1810, 470, 150), 'bars': (555, 1810, 470, 150), 'picture': (55, 1980, 470, 150), 'check': (555, 1980, 470, 110)}
def made(name, sharp):
    pr = P.Project.new(T / name, name, bool(sharp)); f = pr.forms['form1']; f.title = 'events'; g = pr.add_form(bool(sharp)); g.title = 'two'; g.events['back'] = 'back2'; g.events['close'] = 'close2'
    for k, at in PLACES.items():
        c = f.add(k, *at); c['name'] = k + '1'
        for e in P.KINDS[k][3]:
            if e not in ('paint', 'touch', 'pinch') and not (sharp and e in ('hold', 'enter')): c['events'][e] = f'{k}1_{e}'
    for k in ('list', 'grid'): f.control(k + '1')['rows'] = [f'r{i}' for i in range(12)]
    f.control('choice1')['rows'] = ['a', 'b']; f.control('tabs1')['rows'] = ['a', 'b']
    for e in ('shown', 'hidden', 'resized', 'back'): f.events[e] = 'form1_' + e
    hs = dict.fromkeys(h for h, _, _ in f.handlers())
    if sharp:
        body = 'using System;\nint said = 0;\nvoid form1_load(Form form)\n{\n' + ''.join(f'\t{k}1.LongPress += (s) => Say(s.Name + "_hold", s.Row, (int)s.Key);\n' for k in PLACES if 'hold' in P.KINDS[k][3]) + '\ttextbox1.HitEnter += s => Say("textbox1_enter", 0, 0);\n\ttextbox1.TextChanged += Typed;\n\tbutton1.MouseDown += (s) => Say("mousedown", 0, 0);\n\tthis.Shown += (f) => Say("also_shown", 0, 0);\n\tbars1.Add(3, "a"); bars1.Add(5, "b"); for (int i = 0; i < 30; i++) chat1.Add(0, "m");\n}\nvoid Typed(Control c) { Say("also_changed", 0, 0); }\nvoid Say(string what, int row, int key) { Console.WriteLine($"[{what} {row} {key}]"); }\n'
        f.events['load'] = 'form1_load'
        for h in hs:
            body += f'void {h}(' + ('Form form' if h.startswith('form1') else 'Control sender') + f') {{ Say("{h}", 0, 0); ' + ('if (said++ == 0) KeepOpen = true;' if h == 'form1_back' else 'form2.Show();' if h == 'picture1_click' else '') + ' }\n'
        pr.code_path('form1').write_text(body)
        pr.code_path('form2').write_text('int n = 0;\nvoid back2(Form form) { Console.WriteLine("[back2 0 0]"); if (n++ == 0) form.KeepOpen = true; }\nvoid close2(Form form) { Console.WriteLine("[close2 0 0]"); }\n')
    else:
        f.events['load'] = 'form1_load'
        body = '#include "form1.h"\n#include "form2.h"\n#include <stdio.h>\nstatic int said;\nvoid form1_load(Form *form)\n{\n\tbar_add(bars1, 3, "a"); bar_add(bars1, 5, "b"); for (int i = 0; i < 30; i++) chat_add(chat1, 0, "m");\n}\n'
        for h in hs:
            a = 'Form *form' if h.startswith('form1') else 'Control *sender'
            body += f'void {h}({a})\n{{\n\tprintf("[{h} %d %d]\\n", ' + ('0, 0' if 'form1' in h else 'sender->row, sender->key') + '); fflush(stdout);\n' + ('\tif (!said++) form->keep_open = 1;\n' if h == 'form1_back' else '\tshow_form(form2);\n' if h == 'picture1_click' else '') + '}\n'
        pr.code_path('form1').write_text(body)
        pr.code_path('form2').write_text('#include "form2.h"\n#include <stdio.h>\nstatic int n;\nvoid back2(Form *form) { puts("[back2 0 0]"); if (!n++) form->keep_open = 1; fflush(stdout); }\nvoid close2(Form *form) { puts("[close2 0 0]"); fflush(stdout); }\n')
    prog, problems, said = pr.build(); ok(f'{name} builds', prog and not problems)
    if not prog: print(problems[:6], said[:1500]); sys.exit(1)
    return prog
for name, sharp in (('in-c', 0), ('in-cs', 1)):
    a = App(made(name, sharp)); out = b''; a.listen(.5)
    def new():   # what has happened since the last look
        global out; a.listen(.15); out = b''
        while select.select([a.p.stdout], [], [], .02)[0] and (d := os.read(a.p.stdout.fileno(), 9999)): out += d
        return re.findall(r'\[(\w+) (-?\d+) (-?\d+)\]', out.decode())
    names = lambda: [x[0] for x in new()]
    mid = lambda k: (PLACES[k][0] + PLACES[k][2] // 2, PLACES[k][1] + PLACES[k][3] // 2)
    def hold(x, y): a.send(f'down {x} {y}'); a.send(f'move {x + 4} {y - 3}'); a.listen(.6); a.send(f'up {x + 4} {y - 3}')
    def check(what, got, want): ok(f'{name}: {what}: {got} not {want}', got == want)
    also = lambda *l: [x for x in l if x] if sharp else [x for x in l if x and x not in ('also_shown', 'also_changed', 'mousedown')]
    check('shown at the start', [x for x in names() if x != 'chat1_scrolled'], also('form1_shown', 'also_shown'))
    a.tap(*mid('button')); check('a tap', names(), also('button1_press', 'mousedown', 'button1_release', 'button1_click'))
    a.tap(*mid('button')); time.sleep(.5); new(); a.tap(*mid('button')); a.tap(*mid('button')); check('two', [x for x in names() if x in ('button1_click', 'button1_twice')], ['button1_click', 'button1_click', 'button1_twice'])
    hold(*mid('button')); check('held', names(), also('button1_press', 'mousedown', 'button1_hold', 'button1_release'))
    x, y = mid('button'); a.send(f'down {x} {y}', f'move {x + 60} {y}'); a.listen(.6); a.send(f'up {x + 60} {y}'); check('moved a little: a tap, not held', names(), also('button1_press', 'mousedown', 'button1_release', 'button1_click'))
    for k in ('label', 'card'): a.tap(*mid(k)); hold(*mid(k)); check(k, names(), [k + '1_click', k + '1_hold'])
    for k in ('switch', 'check'): a.tap(*mid(k)); hold(*mid(k)); check(k, names(), [k + '1_changed', k + '1_hold'])
    x, y = mid('slider'); a.send(f'down {x} {y}', f'move {x + 90} {y}', f'up {x + 90} {y}'); got = names(); check('slider', (got[0], got[-1], 'slider1_changed' in got), ('slider1_press', 'slider1_release', True))
    a.tap(*mid('textbox')); check('box', names(), ['textbox1_focus']); a.send('text a'); check('typed', names(), also('textbox1_changed', 'also_changed')); a.send('press enter'); check('enter', names(), ['textbox1_enter']); a.send('unfocus'); check('left', names(), ['textbox1_leave'])
    a.tap(*mid('choice')); check('opens', names(), ['choice1_open']); a.tap(540, 1130); check('chosen, shut', names(), ['choice1_changed', 'choice1_shut']); a.tap(*mid('choice')); a.tap(540, 300); check('shut without', names(), ['choice1_open', 'choice1_shut'])
    a.tap(80, 880); check('the same tab', names(), ['tabs1_click']); a.tap(800, 880); check('another tab', names(), ['tabs1_changed', 'tabs1_click'])
    a.tap(200, 1100); check('a row', names(), ['list1_changed']); hold(200, 1200); check('a held row', new(), [('list1_hold', '2', '0')])
    a.send('down 200 1300', 'move 200 1200', 'move 200 1100'); a.listen(.3); a.send('up 200 1100'); got = new(); ok(f'{name}: scrolled {got}', got and got[0][0] == 'list1_scrolled' and all(g[0] == 'list1_scrolled' for g in got))
    for _ in range(12): a.send('down 200 1300', 'move 200 1100', 'move 200 960', 'up 200 960')
    a.listen(1.5); check('the end, once', names().count('list1_end'), 1)
    a.tap(600, 1000); check('a square', names(), ['grid1_changed']); hold(*mid('keypad')); got = new(); ok(f'{name}: a held key {got}', [g[0] for g in got] == ['keypad1_press', 'keypad1_hold', 'keypad1_release'] and got[1][2] in ('53', '56'))
    a.tap(*mid('chat')); hold(*mid('chat')); got = new(); ok(f'{name}: messages {got}', [g[0] for g in got] == ['chat1_click', 'chat1_hold'])
    hold(*mid('canvas')); a.tap(*mid('canvas')); a.tap(*mid('canvas')); check('canvas', names(), ['canvas1_hold', 'canvas1_twice']); a.tap(700, 1880); hold(700, 1880); check('bars', names(), ['bars1_changed', 'bars1_hold'])
    a.tap(*mid('picture')); got = names(); check('another form', got, ['picture1_press', 'picture1_release', 'picture1_click', 'form1_hidden'])
    a.send('back'); check('it stays once', names(), ['back2']); a.tap(80, 160); check('then it closes', names(), also('back2', 'close2', 'form1_shown', 'also_shown'))
    a.send('seen 0'); check('out of sight', names(), ['form1_hidden']); a.send('seen 1'); check('and back', names(), also('form1_shown', 'also_shown')); a.send('size 2162 1080'); check('turned', names(), ['form1_resized'])
    a.send('back'); check('the first form stays, too', names(), ['form1_back']); a.send('back'); a.listen(.3); ok(f'{name}: and ends', a.p.wait(3) == 0)
old = P.Form.read('form form1\n  title "x"\n\ntextbox t\n  at 1 2 300 100\n  click go\n') if hasattr(P.Form, 'read') else None; ok('an older form: Click of a box is its HitEnter now', old is None or old.controls[0]['events'] == {'enter': 'go'})
print(n, 'checks,', bad, 'failed'); sys.exit(bad > 0)

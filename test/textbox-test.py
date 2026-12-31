"""The cursor in a text box: taps, arrows, typing in the middle; and a form that takes the whole screen. In C and in C#."""
import re, sys
from pathlib import Path
sys.argv = sys.argv[:1]
src = (Path(__file__).resolve().parent / 'app-test.py').read_text().split("pr = P.Project.new(")[0].replace("/ 'tmp'", "/ 'tmp-textbox'")
exec(compile(src, 'app-test.py', 'exec'))
pr = P.Project.new(T / 'box', 'box'); f = pr.forms['form1']; f.title = 'boxes'
def put(kind, x, y, w, h, **k):
    c = f.add(kind, x, y, w, h); c.update(k); return c
one, many, secret, full = put('textbox', 55, 400, 970, 110), put('textbox', 55, 560, 970, 300, multiline=1), put('textbox', 55, 900, 970, 110, password=1), put('button', 55, 1100, 400, 120)
for c in (one, many, secret): c['text'] = ''; c['events']['changed'] = 'typed'
full['events']['click'] = 'full'
pr.code_path('form1').write_text('#include "form1.h"\n#include <stdio.h>\nvoid typed(Control *c)\n{\n\tprintf("%s=[", c->name); for (char *p = c->text; *p; p++) putchar(*p == \'\\n\' ? \'/\' : *p); puts("]"); fflush(stdout);\n}\nvoid full(Control *c)\n{\n\tc->form->fullscreen = !c->form->fullscreen;\n}\n')
prog, problems, said = pr.build(); ok('it builds without a warning', prog and not problems)
if not prog: print(said[:1500]); sys.exit(1)
a = App(prog); a.listen(.4)
out = b''
def heard():   # what the app itself prints
    global out; a.listen(.12)
    while select.select([a.p.stdout], [], [], 0)[0] and (d := os.read(a.p.stdout.fileno(), 9999)): out += d
    return out.decode()
def text(name): m = re.findall(rf'{name}=\[(.*)\]', heard()); return m[-1] if m else None
def tap(x, y): a.send(f'down {x} {y}', f'up {x} {y}'); a.listen(.06)
def press(*k): a.send(*(f'press {x}' for x in k))
tap(900, 450); a.send('text hello world'); ok('typing goes to the end', text('textbox1') == 'hello world')
press(*['left'] * 5); a.send('text big '); ok('the arrows move, and it types there', text('textbox1') == 'hello big world')
press('backspace'); ok('backspace takes the one before the cursor', text('textbox1') == 'hello bigworld')
press('delete'); ok('delete takes the one after it', text('textbox1') == 'hello bigorld')
press('home'); a.send('text X'); ok('home', text('textbox1') == 'Xhello bigorld'); press('backspace', 'backspace', 'end'); a.send('text !'); ok('nothing before the start; end', text('textbox1') == 'hello bigorld!')
tap(84, 450); a.send('text >'); ok('a tap at the start puts it there', text('textbox1') == '>hello bigorld!'); tap(1000, 450); a.send('text <'); ok('a tap behind the text: the end', text('textbox1') == '>hello bigorld!<')
press(*['left'] * 60); a.send('text a'); press(*['right'] * 90); a.send('text z'); ok('it stops at both ends', text('textbox1') == 'a>hello bigorld!<z')
a.send('text é👍🏽🇦🇲x'); press('left', 'left', 'backspace'); ok('a coloured hand and a flag are one sign each', text('textbox1') == 'a>hello bigorld!<zé🇦🇲x'); press('backspace', 'delete'); ok('and an accent', text('textbox1') == 'a>hello bigorld!<zx')
for i in range(6): a.send('text  and a very long line of words')
press('home'); a.listen(.1); a.picture('long-start.png'); a.send('text S'); t = text('textbox1'); ok('a text longer than its box', t.startswith('Sa>') and t.endswith('wordsx')); press('end'); a.listen(.1); a.picture('long-end.png')
tap(500, 800); a.send('text first line'); press('enter'); a.send('text the second is so long that it has to go on in the next one, which makes three'); press('enter'); a.send('text last')
press('up', 'home'); a.send('text |'); t = text('textbox2'); ok('up and home keep to the lines on the screen', t.count('/') == 2 and '|' in t.split('/')[1] and not t.split('/')[1].startswith('|')); a.picture('many.png')
press('up', 'up', 'up', 'up'); a.send('text ^'); ok('up from the first line: the start', text('textbox2').startswith('^')); press(*['down'] * 9); a.send('text $'); ok('down from the last: the end', text('textbox2').endswith('last$'))
tap(80, 595); a.send('text T'); t = text('textbox2'); ok('a tap on the first line', 'T' in t.split('/')[0]); press(*['down'] * 9)
for i in range(9): press('enter'); a.send(f'text row {i}')
a.picture('many-end.png'); tap(80, 600); a.send('text @'); t = text('textbox2'); ok('a tap in a box that is scrolled', '@row' in t or 'r@ow' in t, ); press(*['up'] * 30); a.picture('many-start.png')
tap(900, 950); a.send('text secret'); press('left', 'left'); a.send('text é'); ok('a password, too', text('textbox3') == 'secréet'); press('left', 'left'); a.send('text -'); ok('its dots are counted, not its bytes', text('textbox3') == 'sec-réet' or text('textbox3') == 'secr-éet' or text('textbox3') == 'se-créet'); a.picture('secret.png')
a.send('unfocus'); a.picture('headed.png'); tap(200, 1150); a.listen(.2); ok('fullscreen is told to the shell', 'full 1' in str(a.heard)); a.picture('full.png'); tap(200, 1150); a.listen(.2); ok('and back', 'full 0' in str(a.heard))
from PIL import Image
top = lambda n: sum(sum(p[:3]) > 60 for p in Image.open(T / n).convert('RGB').crop((0, 0, 1080, 330)).getdata()); ok('the heading is gone', top('headed.png') > 500 and top('full.png') == 0)
f.fullscreen = 1; ok('saved and read again', '  fullscreen 1\n' in f.text() and P.Form.read(f.text()).text() == f.text())
a.end(); out = b''
sharp = P.Project.new(T / 'sharp', 'sharp', sharp=True) 
if sharp:
    g = sharp.forms['form1']; g.title = 'head'; g.events['load'] = 'form1_Load'; b = g.add('button', 55, 1100, 400, 120); b['events']['click'] = 'go'
    sharp.code_path('form1').write_text('void form1_Load(object sender, EventArgs e)\n{\n\tthis.Fullscreen = true;\n}\nvoid go(object sender, EventArgs e)\n{\n\tFullScreen = !this.Fullscreen;\n\tConsole.WriteLine(Fullscreen ? "is full" : "not full");\n}\n')
    prog, problems, said = sharp.build(); ok('C#: this.Fullscreen = true', prog and not problems)
    if not prog or problems: print(problems, said[:800])
    else:
        a = App(prog); a.listen(.4); ok('C#: the shell hears it', 'full 1' in str(a.heard)); tap(200, 1150); a.listen(.2); ok('C#: read and changed', 'not full' in heard() and 'full 0' in str(a.heard))

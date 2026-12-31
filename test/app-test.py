"""The runtime and the project side, with no window: a two-form app is built, touched and typed into."""
import mmap, os, select, shutil, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import project as P
T = Path(__file__).resolve().parent / 'tmp'
shutil.rmtree(T, ignore_errors=True); T.mkdir()
bad = n = 0
def ok(what, yes):
    global bad, n
    n += 1
    if not yes: bad += 1; print('FAIL', what)

class App:
    def __init__(self, program):
        self.ri, wi = os.pipe(); ro, self.wo = os.pipe(); self.frame = T / 'frame'; self.frame.unlink(missing_ok=True)
        self.p = subprocess.Popen([program], pass_fds=(wi, ro), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env={**os.environ, 'O2APP_IN': str(ro), 'O2APP_OUT': str(wi), 'O2APP_FRAME': str(self.frame), 'O2RCA_FONTDIR': str(P.FONTS)})
        os.close(wi); os.close(ro); self.heard = ''; self.send(f'size {P.WIDE} {P.HIGH}')
    def send(self, *lines):
        try: os.write(self.wo, ('\n'.join(lines) + '\n').encode())
        except BrokenPipeError: pass
        self.listen(.12)
    def listen(self, t):
        end = time.time() + t
        while time.time() < end and select.select([self.ri], [], [], max(0, end - time.time()))[0]:
            d = os.read(self.ri, 9999)
            if not d: break
            self.heard += d.decode()
    def tap(self, x, y): self.send(f'down {x} {y}', f'up {x} {y}')
    def picture(self, name=None):
        k, w, h = map(int, self.heard.rsplit('frame ', 1)[1].split('\n')[0].split()); b = self.frame.read_bytes()[k * w * h * 4:(k + 1) * w * h * 4]
        if name:
            from PIL import Image
            Image.frombytes('RGB', (w, h), b, 'raw', 'BGRX').save(T / name)
        return b
    def end(self): self.send('quit'); out = self.p.communicate(timeout=5)[0].decode(); return out

pr = P.Project.new(T / 'hello', 'hello'); f = pr.forms['form1']
b = f.add('button', 55, 380); b['text'] = 'tap "me"\\ now'; b['events']['click'] = 'button1_click'
l = f.add('label', 55, 540, 970, 60); s = f.add('switch', 55, 640); s['text'] = 'light'; s['events']['changed'] = 'switch1_changed'
sl = f.add('slider', 55, 780); sl['events']['changed'] = 'slider1_changed'; sl['value'] = 30
t = f.add('textbox', 55, 900); t['events']['changed'] = 'textbox1_changed'
li = f.add('list', 55, 1040, 970, 416); li['rows'] = ['one', 'two', 'three']; li['events']['changed'] = 'list1_changed'
c = f.add('canvas', 55, 1480, 470, 300); c['events'].update(paint='canvas1_paint', touch='canvas1_touch')
ti = f.add('tile', 548, 1480); ti['icon'] = 'wifi'; ti['text'] = 'second'; ti['events']['click'] = 'tile1_click'
tm = f.add('timer'); tm['interval'] = 50; tm['events']['tick'] = 'timer1_tick'
pg = f.add('progress', 55, 1800); pg['value'] = 60; low = f.add('button', 55, 2000); low['anchor'] = 'left,right,bottom'; low['icon'] = 'send'; low['filled'] = 1
f.events['load'] = 'form1_load'
g = pr.add_form(); g.title = 'second page'; gb = g.add('button', 55, 380); gb['events']['click'] = 'button1_click'
pr.save()
again = P.Project(pr.folder)
ok('forms survive the disk', all(again.forms[k].text() == pr.forms[k].text() for k in pr.forms) and again.forms['form1'].control('button1')['text'] == 'tap "me"\\ now' and again.forms['form1'].control('list1')['rows'] == ['one', 'two', 'three'])
prog, errs, said = pr.build(); ok('missing handlers are named', prog is None and len(errs) == 11 and 'button1_click' in errs[1][4])
pr.code_path('form1').write_text('''#include "form1.h"
#include "form2.h"
static int taps, ticks;
void form1_load(Form *form) { printf("load %s\\n", form->name); list_add(list1, "row %d", 4); }
void button1_click(Control *sender) { set_text(label1, "%d taps on %s", ++taps, sender->name); printf("click %d\\n", taps); }
void switch1_changed(Control *sender) { printf("switch %d\\n", sender->checked); }
void slider1_changed(Control *sender) { progress1->value = sender->value; printf("slider %d\\n", sender->value); }
void textbox1_changed(Control *sender) { printf("typed %s\\n", sender->text); }
void list1_changed(Control *sender) { printf("row %d %s\\n", sender->selected, list_text(sender, sender->selected)); }
void canvas1_paint(Control *sender) { draw_box(0, 0, sender->w, sender->h, grey(40)); draw_circle(sender->touch_x, sender->touch_y, 60, 8, grey(255)); draw_icon("heart", 400, 80, 40, rgb(255, 0, 0)); draw_words(20, 20, 5, grey(255), "%d", taps); }
void canvas1_touch(Control *sender) { printf("touch %d %d %d\\n", sender->touch_x, sender->touch_y, sender->touch_down); }
void tile1_click(Control *sender) { set_text(form2_button1, "from form1"); show_form(form2); }
void timer1_tick(Control *sender) { if (++ticks == 3) { printf("tick\\n"); sender->enabled = 0; } }
''')
pr.code_path('form2').write_text('#include "form2.h"\nvoid button1_click(Control *sender)\n{\n\tprintf("two: %s\\n", sender->text);\n\tmessage_box("Hello from %s", form2->name);\n}\n')
prog, errs, said = pr.build(); ok('builds with no word from the compiler', prog and not errs and not said.strip()); print(said[:1500])
a = App(prog); a.listen(.4); a.tap(200, 440); a.tap(200, 440); a.send('down 200 440', 'move 200 900', 'up 200 900')
a.tap(900, 690); a.send('down 100 830', 'move 540 830', 'up 540 830'); a.tap(500, 950); ok('asks for the keyboard', 'keyboard 1' in a.heard); a.send('text hé', 'text y', 'press backspace')
a.tap(300, 1040 + 104 * 3 + 30); ok('the keyboard stays when something else is tapped', a.heard.count('keyboard 0') == 0); a.tap(255, 1630); a.picture('form1.png')
a.send('size 1200 2400'); one = a.picture('big.png'); ok('grows with the screen', len(one) == 1200 * 2400 * 4); a.send(f'size {P.WIDE} {P.HIGH}')
a.send('size 1440 2882 1333'); two = a.picture('sharp.png'); ok('sharper on a sharper screen', len(two) == 1440 * 2882 * 4); a.send('down 1200 920', 'up 1200 920'); a.send('down 1200 920', 'up 1200 920'); a.send(f'size {P.WIDE} {P.HIGH} 1000')
a.tap(700, 1600); a.picture('form2.png'); a.tap(200, 440); a.picture('box.png'); a.tap(200, 440 + 0); a.tap(120, 220); a.tap(80, 160); a.tap(200, 440); a.send('down 540 1100', 'move 540 900', 'up 540 900'); out = a.end().splitlines()
want = ['load form1', 'click 1', 'click 2', 'switch 1', 'slider 50', 'typed hé', 'typed héy', 'typed hé', 'row 3 row 4', 'touch 200 150 1', 'touch 200 150 0', 'switch 0', 'switch 1', 'two: from form1', 'click 3']
got = [l for l in out if l != 'tick' and not l.startswith('slider 4') and l != 'slider 4']; ok('events, in order: ' + repr([w for w in want if w not in got]) + repr([w for w in got if w not in want]), [l for l in got if l in want] == want and all(l in want or l.startswith('slider') for l in got)); ok('timer', out.count('tick') == 1); ok('ends', a.p.returncode == 0)
pr.code_path('form2').write_text('#include "form2.h"\nvoid button1_click(Control *sender)\n{\n\tint x = "no";\n\tnope(3)\n}\n'); prog, errs, _ = pr.build(); ok('errors have their line', prog is None and ('form2.c', 5) in [(e[0], e[1]) for e in errs if e[3] == 'error'])
pr.code_path('form2').write_text('#include "form2.h"\nvoid button1_click(Control *sender)\n{\n\tControl *none = sender->tag;\n\tnone->value = 3;\n}\n'); prog, errs, _ = pr.build(); a = App(prog); a.tap(700, 1600); a.tap(200, 440); out = a.p.communicate(timeout=20)[0].decode(errors='replace'); ok('a crash has its line: ' + repr(P.crash_line(out, pr.folder)), P.crash_line(out, pr.folder)[:2] == ('form2.c', 5))
for what, code, line in (('past an array', 'int a[4] = {0}, i = sender->w;\n\ta[i] = 3; printf("%d", a[i & 3]);', 5), ('by zero', 'int z = sender->checked;\n\tprintf("%d", 5 / z);', 5), ('without end', 'button1_click(sender);\n\tsender->w++;', 4)):
    pr.code_path('form2').write_text('#include "form2.h"\nvoid button1_click(Control *sender)\n{\n\t' + code + '\n}\n'); prog, errs, said = pr.build(); a = App(prog); a.tap(700, 1600); a.tap(200, 440); a.listen(.5); a.p.kill(); out = a.p.communicate(timeout=20)[0].decode(errors='replace'); got = P.crash_line(out, pr.folder); ok('crash ' + what + repr(got), got and got[0] == 'form2.c' and (got[1] == line or (got[1] in (3, 4) and got[2] == 'called itself without end' == 'called itself ' + what)))
ok('a rename leaves text and comments', P.rename_in_code('b1->x="b1"; /* b1 */ b11; b1();', 'b1', 'go') == 'go->x="b1"; /* b1 */ b11; go();')
ok('checks while typing', [e[:2] for e in pr.check('form1', '#include "form1.h"\nint x = nope;\n')] == [('form1.c', 2)] and not pr.check('form1', pr.code_path('form1').read_text()))
ok('names', P.name_problem('int') and P.name_problem('set_text') and P.name_problem('1a') and P.name_problem('b', {'b'}) and not P.name_problem('okButton'))
print(n, 'checks,', bad, 'failed'); sys.exit(bad > 0)

"""Breakpoints, stepping, variables and crashes, in a real app under a real gdb. On the hidden desktop. "phone": the same against the pretend phone."""
import os, shutil, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; T, H = HERE / 'tmp-debug', HERE / 'tmp-phone'; FAR = 'phone' in sys.argv
for d in (T, H) if FAR else (T,): shutil.rmtree(d, ignore_errors=True)
(T / 'config').mkdir(parents=True); H.mkdir(exist_ok=True)
os.environ.update(O2RCA_APPS=str(T / 'apps'), XDG_CONFIG_HOME=str(T / 'config'), O2_PHONE=str(HERE / 'fake-phone.py')); sys.path.insert(0, str(HERE.parent))
import studio as S, project as P
from gi.repository import GLib, Graphene, Gtk
bad = n = 0
def ok(what, yes):
    global bad, n
    n += 1
    if not yes: bad += 1; print('FAIL', what)
def spin(t=.2, until=None):
    end = time.time() + t
    while time.time() < end and not (until and until()):
        while GLib.MainContext.default().iteration(False): pass
        time.sleep(.005)
    return bool(until()) if until else True
def shot(w, name):
    spin(.4); p = Gtk.WidgetPaintable.new(w); s = Gtk.Snapshot(); p.snapshot(s, w.get_width(), w.get_height())
    w.get_native().get_renderer().render_texture(s.to_node(), Graphene.Rect().init(0, 0, w.get_width(), w.get_height())).save_to_png(str(T / name))
CODE = '''#include "form1.h"

typedef struct { int x, y; char name[16]; } Spot;
static int total;

static int twice(int number)
{
	int result = number * 2;
	return result;
}

void hit(Control *sender)
{
	Spot here = {3, 4, "home"};
	int count = 5;

	count = twice(count);
	total += count;
	printf("total %d\\n", total);
	here.x = total;
}

void fall(Control *sender)
{
	Control *c = sender->tag;
	c->x = 1;
}
'''
LINE = lambda text: CODE.split('\n').index(text) + 1
app = S.App(); app.register(None); app.activate(); w = app.window; w.set_default_size(1500, 950); spin(.4)
p = P.Project.new(T / 'apps/hello', 'Hello'); f = p.forms['form1']
b = f.add('button', 55, 380); b['events']['click'] = 'hit'; b['name'] = 'bigButton'
b = f.add('button', 55, 600); b['events']['click'] = 'fall'
p.save() if hasattr(p, 'save') else None
p.code_path('form1').write_text(CODE); w.load(P.Project(p.folder)); spin(.5); w.show_tab('code', 'form1'); spin(.4)
buf, d = w.buffer('form1'), lambda: w.debug.d
marks = lambda kind: [i + 1 for i in range(buf.get_line_count()) if buf.get_source_marks_at_line(i, kind)]
names = lambda: {r.name: r.text.get_text() for r in list(w.debug.vars)}
out = lambda: w.out.get_buffer().get_text(w.out.get_buffer().get_start_iter(), w.out.get_buffer().get_end_iter(), True)
halted = lambda line=None: d() and d().stopped and w.debug.stack and (line is None or marks('here') == [line])
if FAR:
    w.where.set_selected(1); shell = subprocess.Popen([str(HERE / 'fake-phone.py'), '--shell']); spin(.4)
def touch(y):
    if FAR: (H / 'do').write_text(f'down 200 {y}'); spin(.25); (H / 'do').write_text(f'up 200 {y}'); spin(.1)
    else: w.run.app.send(f'down 200 {y}'); spin(.12); w.run.app.send(f'up 200 {y}'); spin(.1)
def key(name): w.lookup_action(name).activate(None); spin(.05)
C = LINE('\tcount = twice(count);')
w.toggle_break('form1', C); ok('a mark', marks('break') == [C]); ok('kept with the project', P.Project(p.folder).breaks == {'form1': [C]})
buf.insert(buf.get_start_iter(), '\n'); ok('moves along with its line', marks('break') == [C + 1]); buf.undo(); ok('and back', marks('break') == [C])
t = time.time(); key('run'); ok('it runs and is free: ' + w.status.get_text(), spin(30, lambda: d() and d().free and d().breaks)); print('F5 to running: %.1f s' % (time.time() - t)); spin(1.2)
ok('not stopped by itself', not d().stopped); touch(620 if FAR else 400) if False else touch(400)
ok('stops at the line', spin(8, lambda: halted(C))); spin(.4)
ok('why: ' + w.debug.note.get_text(), w.debug.note.get_text() == f'Breakpoint: form1.c, line {C}')
v = names(); ok(f'variables {v}', v.get('count') == '5' and 'here' in v and v.get('sender') == 'bigButton')
row = next((r for r in list(w.debug.vars) if r.name == 'here'), None); row and w.debug.open_row(None, row); spin(1, lambda: 'x' in names()); v = names(); ok(f'opens {v}', v.get('x') == '3' and v.get('y') == '4' and 'home' in v.get('name', ''))
row = next((r for r in list(w.debug.vars) if r.name == 'sender'), None); row and w.debug.open_row(None, row); spin(1); ok('a control opens', len(names()) > 12); row and w.debug.open_row(None, row); spin(.2); ok('and closes', len(names()) < 12)
w.debug.entry.set_text('count * 3'); w.debug.entry.emit('activate'); spin(1, lambda: 'count * 3' in names()); ok(f'watch {names().get("count * 3")}', names().get('count * 3') == '15')
shot(w, 'stopped.png')
key('into'); ok('steps into: ' + w.debug.note.get_text(), spin(4, lambda: halted(LINE('\tint result = number * 2;')))); spin(.3); ok(f'its number {names()}', names().get('number') == '5'); ok('two on the way', len(list(w.debug.calls)) == 2)
second = list(w.debug.calls)[1]; w.debug.at(second.level); spin(.4); ok('the caller is shown', marks('caller') == [C] and names().get('count') == '5')
key('out'); ok('steps out', spin(4, lambda: halted(C))); key('over'); ok('steps over', spin(4, lambda: halted(LINE('\ttotal += count;')))); spin(.4); ok(f'count is 10: {names()}', names().get('count') == '10' and names().get('count * 3') == '30')
time.sleep(0); spin(6); ok('six seconds standing still is no crash', d() and d().stopped and 'not answered' not in w.status.get_text() and not getattr(w.run, 'reported', False))
key('run'); ok('F5 goes on', spin(4, lambda: 'total 10' in out() and not d().stopped)); ok('the arrow is gone', marks('here') == [])
w.toggle_break('form1', C); w.toggle_break('form1', LINE('\there.x = total;')); spin(.4); touch(400); ok('a new one, while it runs', spin(6, lambda: halted(LINE('\there.x = total;')))); ok('the old one is gone', 'total 20' in out())
key('over'), spin(.3), key('over'); ok('out of your code it runs on', spin(5, lambda: d() and not d().stopped)); w.toggle_break('form1', LINE('\there.x = total;')); spin(.3)
w.debug.do('pause'); ok('pause: ' + w.debug.note.get_text(), spin(5, lambda: d().stopped and w.debug.note.get_text().startswith('Paused'))); w.debug.do('continue'); spin(.5); ok('on again', not d().stopped)
touch(620); ok('a crash stays open', spin(6, lambda: halted(LINE('\tc->x = 1;')))); spin(.4); ok('says why: ' + w.debug.note.get_text(), 'points nowhere' in w.debug.note.get_text()); ok(f'c is nothing {names()}', names().get('c') == '0x0'); shot(w, 'crash.png')
key('run'); ok('then it ends', spin(8, lambda: w.run is None and w.debug.d is None)); ok('with its line: ' + w.status.get_text(), 'form1.c, line' in w.status.get_text())
w.toggle_break('form1', C); key('run'); spin(30, lambda: d() and d().free); spin(1.2); touch(400); ok('second start stops too', spin(8, lambda: halted(C))); key('stop'); ok('Stop while it stands', spin(8, lambda: w.run is None and w.debug.d is None)); ok('arrow gone, mark stays', marks('here') == [] and marks('break') == [C])
w.toggle_break('form1', C); key('run'); ok('without breakpoints no debugger', spin(30, lambda: w.run is not None and w.run.app and (FAR or w.run.app.texture)) and not d()); spin(1); key('stop'); spin(6, lambda: w.run is None)
if FAR: shell.terminate()
w.close(); spin(.5); print(n, 'checks,', bad, 'failed'); sys.stdout.flush(); os._exit(bad > 0)

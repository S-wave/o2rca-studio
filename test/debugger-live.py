"""Breakpoints on the real phone: a small app of its own runs there for a minute. Nothing is touched or installed."""
import os, shutil, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; T, H = HERE / 'tmp-debug-live', HERE / 'tmp-phone'
for d in (T,): shutil.rmtree(d, ignore_errors=True)
(T / 'config').mkdir(parents=True); H.mkdir(exist_ok=True)
os.environ.update(O2RCA_APPS=str(T / 'apps'), XDG_CONFIG_HOME=str(T / 'config')); sys.path.insert(0, str(HERE.parent))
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

static int beats;

static int twice(int number)
{
	int result = number * 2;
	return result;
}

void beat(Control *sender)
{
	int now = twice(beats);
	beats++;
	if (beats == 30) *(volatile int *)0 = now;
}
'''
LINE = lambda text: CODE.split('\n').index(text) + 1
app = S.App(); app.register(None); app.activate(); w = app.window; w.set_default_size(1500, 950); spin(.4)
p = P.Project.new(T / 'apps/hello', 'Breakpoint test'); f = p.forms['form1']; b = f.add('timer', 55, 380); b['props'].update({'enabled': '1', 'interval': '400'}) if 'props' in b else b.update(enabled=1, interval=400); b['events']['tick'] = 'beat'
p.code_path('form1').write_text(CODE); p.save(); w.load(P.Project(p.folder)); spin(.5); w.show_tab('code', 'form1'); spin(.4); buf, d = w.buffer('form1'), lambda: w.debug.d
marks = lambda kind: [i + 1 for i in range(buf.get_line_count()) if buf.get_source_marks_at_line(i, kind)]; names = lambda: {r.name: r.text.get_text() for r in list(w.debug.vars)}
halted = lambda line=None: d() and d().stopped and w.debug.stack and (line is None or marks('here') == [line]); key = lambda name: (w.lookup_action(name).activate(None), spin(.05))
def took(what, t, until):
    a = time.time(); r = spin(t, until); print(f'  {what}: {(time.time() - a) * 1000:.0f} ms'); return r
out = lambda: w.out.get_buffer().get_text(w.out.get_buffer().get_start_iter(), w.out.get_buffer().get_end_iter(), True)
A = LINE('\tint now = twice(beats);'); w.where.set_selected(1); w.toggle_break('form1', A); key('run')
ok('stops there: ' + w.status.get_text(), took('F5 to the first stop', 60, lambda: halted(A)))
if not halted(A): print(out()[-1500:]); w.stop(); spin(5); os._exit(1)
spin(.6); ok(f'why: {w.debug.note.get_text()} {names()}', 'Breakpoint' in w.debug.note.get_text() and 'sender' in names()); shot(w, 'phone.png')
key('into'); ok('into', took('a step', 6, lambda: halted(LINE('\tint result = number * 2;')))); spin(.5); ok(f'{names()}', names().get('number') == '0'); key('out'); ok('out', took('a step', 6, lambda: halted(A)))
key('over'); ok('over', took('a step', 6, lambda: halted(LINE('\tbeats++;')))); w.debug.entry.set_text('beats + 100'); w.debug.entry.emit('activate'); ok(f'watch {names()}', spin(3, lambda: names().get('beats + 100') == '100'))
spin(7); ok('seven seconds still: no crash, still there', w.run and halted()); key('run'); ok('and again a beat later', took('to the next stop', 5, lambda: halted(A))); spin(.4)
w.toggle_break('form1', A); key('run'); spin(1); ok('runs', not d().stopped); w.debug.do('pause'); ok('pause', took('pause', 5, lambda: d().stopped and w.debug.stack)); w.debug.do('continue')
C = LINE('\tif (beats == 30) *(volatile int *)0 = now;'); ok('the crash stays open', spin(20, lambda: halted(C))); spin(.5); ok(w.debug.note.get_text(), 'points nowhere' in w.debug.note.get_text()); key('run'); ok('then it ends: ' + w.status.get_text(), spin(12, lambda: w.run is None and not d())); ok('and says where: ' + w.status.get_text(), f'line {C}' in w.status.get_text())
w.toggle_break('form1', A); key('run'); ok('again', took('F5 to the first stop, second time', 30, lambda: halted(A))); key('stop'); ok('Stop while it stands', took('stop', 12, lambda: w.run is None and not d()))
w.close(); spin(.5); print(n, 'checks,', bad, 'failed'); sys.stdout.flush(); os._exit(bad > 0)

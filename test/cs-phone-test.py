"""An app in C# on the phone, against a phone that is a folder here. On the hidden desktop."""
import os, shutil, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; T, H = HERE / 'tmp-csphonewin', HERE / 'tmp-phone'
for d in (T, H): shutil.rmtree(d, ignore_errors=True)
(T / 'config').mkdir(parents=True); H.mkdir(); os.environ.update(O2RCA_APPS=str(T / 'apps'), XDG_CONFIG_HOME=str(T / 'config'), O2_PHONE=str(HERE / 'fake-phone.py')); sys.path.insert(0, str(HERE.parent))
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
    return until() if until else True
def shot(w, name):
    spin(.4); p = Gtk.WidgetPaintable.new(w); s = Gtk.Snapshot(); p.snapshot(s, w.get_width(), w.get_height()); w.get_native().get_renderer().render_texture(s.to_node(), Graphene.Rect().init(0, 0, w.get_width(), w.get_height())).save_to_png(str(T / name))
app = S.App(); app.register(None); app.activate(); w = app.window; spin(.4); p = P.Project.new(T / 'apps/hello', 'Hello World', True); f = p.forms['form1']; b = f.add('button', 55, 380); b['events']['click'] = 'hit'; b = f.add('button', 55, 580); b['events']['click'] = 'fall'; f.events['close'] = 'closing'; p.save()
p.code_path('form1').write_text('class Box { public int N; }\nvoid hit(Control sender) { Console.WriteLine("hit"); }\nvoid fall(Control sender)\n{\n\tBox b = null;\n\tb.N = 1;\n}\nvoid closing(Form form) { Console.WriteLine("closing"); }\n')
w.load(P.Project(p.folder)); spin(.6); ok('its own id ' + w.project.id, w.project.id.startswith('hello-world-') and P.Project(p.folder).id != '')
out = lambda: w.out.get_buffer().get_text(w.out.get_buffer().get_start_iter(), w.out.get_buffer().get_end_iter(), True); do = lambda *l: (H / 'do').write_text('\n'.join(l))
w.where.set_selected(1); ok('remembered', S.WHERE.read_text() == 'phone')
w.start(); ok('a shell that is too old says so: ' + w.status.get_text(), spin(40, lambda: w.run is None and not w.busy and 'needs its update' in w.status.get_text())); shot(w, 'old.png')
shell = subprocess.Popen([str(HERE / 'fake-phone.py'), '--shell']); spin(.4); log = lambda: (H / 'log').read_text()
t = time.time(); w.start(); ok('runs there', spin(20, lambda: 'is running on the phone' in w.status.get_text())); print('F5 to running: %.1f s' % (time.time() - t)); ok('says who it is', spin(3, lambda: f'hello {w.project.id} 1 Hello World\n' in log())); ok('and draws', spin(3, lambda: 'frame\n' in log()))
do('down 200 600', 'up 200 600'); ok('its words come back: ' + repr(out()), spin(3, lambda: 'hit\n' in out())); shot(w, 'running.png')
w.stop(); ok('stops', spin(5, lambda: w.run is None)); ok('in good order: ' + repr(out()), 'closing' in out() and 'bye\n' in log() and 'has ended' in w.status.get_text())
w.start(); spin(20, lambda: 'is running on the phone' in w.status.get_text()); spin(3, lambda: log().count('hello') == 2 and log().rstrip().split('\n')[-1].startswith('frame')); do('down 200 850', 'up 200 850'); ok('a crash there', spin(5, lambda: w.run is None)); spin(.3); ok('has its line here: ' + w.status.get_text(), 'pointer that points nowhere (form1.cs, line 6)' in w.status.get_text() and w.current() == ('code', 'form1'))
spin(.5); ok('the line in the .cs: ' + out()[-200:], 'form1.cs, line 6: this is null' in out()); shot(w, 'fell.png')
shell.kill(); print(n, 'checks,', bad, 'failed'); sys.stdout.flush(); os._exit(bad > 0)

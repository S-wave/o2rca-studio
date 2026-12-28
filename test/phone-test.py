"""F5 on the phone and the tile, against a phone that is a folder here. On the hidden desktop."""
import os, shutil, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; T, H = HERE / 'tmp-phonewin', HERE / 'tmp-phone'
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
app = S.App(); app.register(None); app.activate(); w = app.window; spin(.4); p = P.Project.new(T / 'apps/hello', 'Hello World'); f = p.forms['form1']; b = f.add('button', 55, 380); b['events']['click'] = 'hit'; b = f.add('button', 55, 580); b['events']['click'] = 'fall'; f.events['close'] = 'closing'; p.save()
p.code_path('form1').write_text('#include "form1.h"\nvoid hit(Control *sender) { printf("hit\\n"); }\nvoid fall(Control *sender)\n{\n\tControl *c = sender->tag;\n\tc->x = 1;\n}\nvoid closing(Form *form) { printf("closing\\n"); }\n')
w.load(P.Project(p.folder)); spin(.6); ok('its own id ' + w.project.id, w.project.id.startswith('hello-world-') and P.Project(p.folder).id != '')
out = lambda: w.out.get_buffer().get_text(w.out.get_buffer().get_start_iter(), w.out.get_buffer().get_end_iter(), True); do = lambda *l: (H / 'do').write_text('\n'.join(l))
w.where.set_selected(1); ok('remembered', S.WHERE.read_text() == 'phone')
w.start(); ok('a shell that is too old says so: ' + w.status.get_text(), spin(40, lambda: w.run is None and not w.busy and 'needs its update' in w.status.get_text())); shot(w, 'old.png')
shell = subprocess.Popen([str(HERE / 'fake-phone.py'), '--shell']); spin(.4); log = lambda: (H / 'log').read_text()
t = time.time(); w.start(); ok('runs there', spin(20, lambda: 'is running on the phone' in w.status.get_text())); print('F5 to running: %.1f s' % (time.time() - t)); ok('says who it is', spin(3, lambda: f'hello {w.project.id} 1 Hello World\n' in log())); ok('and draws', spin(3, lambda: 'frame\n' in log()))
do('down 200 600', 'up 200 600'); ok('its words come back: ' + repr(out()), spin(3, lambda: 'hit\n' in out())); shot(w, 'running.png')
w.stop(); ok('stops', spin(5, lambda: w.run is None)); ok('in good order: ' + repr(out()), 'closing' in out() and 'bye\n' in log() and 'has ended' in w.status.get_text())
w.start(); spin(20, lambda: 'is running on the phone' in w.status.get_text()); spin(3, lambda: log().count('hello') == 2 and log().rstrip().split('\n')[-1].startswith('frame')); do('down 200 850', 'up 200 850'); ok('a crash there', spin(5, lambda: w.run is None)); spin(.3); ok('has its line here: ' + w.status.get_text(), 'pointer that points nowhere (form1.c, line 6)' in w.status.get_text() and w.current() == ('code', 'form1'))
(H / 'state').write_text('locked'); w.start(); ok('locked is said', spin(20, lambda: 'locked' in out())); w.stop(); spin(5, lambda: w.run is None); (H / 'state').unlink()
w.publish(); spin(.4); win, name, icon, go, off, note = w.publishing; ok('starts with its name', name.get_text() == 'Hello World'); name.set_text('  My   app '); icon.set_selected(P.ICONS.index('heart') + 1); shot(win, 'publish.png'); go.emit('clicked'); ok('published: ' + note.get_text(), spin(20, lambda: note.get_text() == '"My app" is on your phone.'))
A = H / 'o2rca/apps' / w.project.id; tile = lambda: (A / 'tile').read_text(); ok('its tile ' + repr(tile()), tile() == f"name My app\nicon {P.ICONS.index('heart')}\nslot 0\n" and os.access(A / 'app', os.X_OK) and f'tiles {w.project.id}\n' in log())
(H / 'o2rca/apps/other').mkdir(); (H / 'o2rca/apps/other/tile').write_text('name x\nslot 1\n'); (A / 'saved').write_text('mine'); go.emit('clicked'); spin(20, lambda: not w.busy); ok('keeps its place', 'slot 0' in tile()); shot(win, 'done.png')
off.emit('clicked'); ok('taken off: ' + note.get_text(), spin(10, lambda: 'is off the phone' in note.get_text())); ok('what it saved stays', not (A / 'tile').exists() and (A / 'saved').exists()); q = P.Project(p.folder); ok('the project knows', (q.tile, q.icon, q.id) == ('My app', 'heart', w.project.id))
win.close(); K = H / '.local/share/o2rca-apps'
for i, k in (('one', 1), ('two', 2)): (H / 'o2rca/apps' / i / 'files').mkdir(parents=True); (H / 'o2rca/apps' / i / 'tile').write_text(f'name App {i}\nslot {k + 1}\n'); (K / i).mkdir(parents=True); (K / i / 'saved.json').write_text('{}' * 900)
(H / 'precious').mkdir(); (H / 'precious/x').write_text('x'); os.symlink(H / 'precious', H / 'o2rca/apps/link')
w.phone_apps(); pw, rows, note = w.on_phone; every = lambda: {r.app['id']: r for r in list(rows)}; ok('three are listed', spin(9, lambda: set(every()) == {'one', 'two', 'other'})); spin(.2)
every()['one'].ask.emit('clicked'); ok('it asks first', every()['one'].sure.get_visible() and (H / 'o2rca/apps/one').exists()); shot(pw, 'on-phone.png'); list(every()['one'].sure)[0].emit('clicked'); ok('deleted: ' + note.get_text(), spin(9, lambda: set(every()) == {'two', 'other'})); ok('the app, not what it saved', not (H / 'o2rca/apps/one').exists() and (K / 'one/saved.json').exists() and 'tiles one\n' in log())
list(every()['two'].sure)[1].emit('clicked'); spin(9, lambda: set(every()) == {'other'}); ok('and everything', not (H / 'o2rca/apps/two').exists() and not (K / 'two').exists() and (K / 'one').exists())
for i in ('../../precious', 'link'):
    try: S.Far.apps('delete', i, 'saved')
    except S.Far.Away: pass
ok('nothing else can go', (H / 'precious/x').exists() and (H / 'o2rca/apps/other').exists()); pw.close(); os.environ['O2_PHONE'] = '/bin/false'; w.start(); ok('no phone: ' + w.status.get_text(), spin(20, lambda: w.run is None and not w.busy and 'Could not send' in w.status.get_text()))
shell.terminate(); w.close(); spin(.8); print(n, 'checks,', bad, 'failed'); sys.stdout.flush(); os._exit(bad > 0)

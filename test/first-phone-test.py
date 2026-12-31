"""The window with the number, on the hidden desktop: comes when the phone asks, goes when it is answered, and what Studio says without a phone."""
import os, shutil, sys, threading, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; T = HERE / 'tmp-first'; shutil.rmtree(T, ignore_errors=True); (T / 'config').mkdir(parents=True); os.environ.pop('O2_PHONE', None)
os.environ.update(O2RCA_APPS=str(T / 'apps'), XDG_CONFIG_HOME=str(T / 'config'), O2DEV_PC_TTY='none', O2DEV_AT='127.0.0.1', O2DEV_PORT='14799'); sys.path.insert(0, str(HERE.parent))   # nobody is there: never the real phone
import studio as S, project as P, phone as Far, bridge
from gi.repository import GLib, Graphene, Gtk
bad = n = 0
def ok(what, yes):
    global bad, n
    n += 1; bad += not yes
    print('ok  ' if yes else 'FAIL', what, flush=True)
def spin(t=.2, until=None):
    end = time.time() + t
    while time.time() < end and not (until and until()):
        while GLib.MainContext.default().iteration(False): pass
        time.sleep(.005)
    return until() if until else True
app = S.App(); app.register(None); app.activate(); w = app.window; spin(.4); p = P.Project.new(T / 'apps/hello', 'Hello World'); w.load(P.Project(p.folder)); spin(.5); w.where.set_selected(1)
bridge.HOME.mkdir(parents=True, exist_ok=True); bridge.OLD_WAYS.write_text('')
w.start(); ok('no way in is said in plain words: ' + w.status.get_text(), spin(20, lambda: 'Let computers debug' in w.status.get_text()))
real = bridge.connect; answered = threading.Event()
def pretend(tell, only=None):
    tell('Look at your phone: it asks whether to let this computer in. Tap Allow if the number there is 4821.'); answered.wait(10); raise bridge.Away('The phone did not let this computer in. Unlock it, try again and tap Allow there.')
bridge.connect = pretend; spin(.3); w.start(); ok('the window comes', spin(8, lambda: w.asked_on_phone is not None)); q = w.asked_on_phone; spin(.6)
g = Gtk.WidgetPaintable.new(q); s = Gtk.Snapshot(); g.snapshot(s, q.get_width(), q.get_height()); q.get_native().get_renderer().render_texture(s.to_node(), Graphene.Rect().init(0, 0, q.get_width(), q.get_height())).save_to_png(str(T / 'asks.png'))
answered.set(); ok('and goes', spin(8, lambda: w.asked_on_phone is None)); ok('a No is said', spin(5, lambda: 'did not let' in w.status.get_text()))
# ---- Phone > Pair ----
spin(1); name, code = bridge.called(), bridge.code(); go, there = threading.Event(), threading.Event()
def pair(tell=lambda s: None, only=None):
    if not there.is_set(): raise bridge.Away('No phone found. Connect it to this computer with a USB cable and unlock it.')
    if not bridge.paired():
        bridge.state(pairing=True); tell(f'Look at your phone: it asks whether to pair with "{name}". Tap Pair if the number there is {code}.'); go.wait(10); bridge.state(known=True, last='cable network')
    return ['true']
def picture(q, to):
    spin(.4); g = Gtk.WidgetPaintable.new(q); s = Gtk.Snapshot(); g.snapshot(s, q.get_width(), q.get_height()); q.get_native().get_renderer().render_texture(s.to_node(), Graphene.Rect().init(0, 0, q.get_width(), q.get_height())).save_to_png(str(T / to))
bridge.connect = pair; q = w.pair_phone(); what, big, more, part, shut = q.parts
ok('Pair: first it wants the cable: ' + what.get_text(), spin(5, lambda: 'cable' in what.get_text())); picture(q, 'pair1.png'); there.set()
ok('then the number and the name', spin(8, lambda: big.get_visible() and big.get_text() == code and name in what.get_text())); ok('in one window only', w.asked_on_phone is None); picture(q, 'pair2.png'); go.set()
ok('paired', spin(8, lambda: what.get_text() == 'Paired.') and part.get_visible() and 'over the cable' in more.get_text()); picture(q, 'pair3.png'); shut.emit('clicked'); spin(.3); ok('closed', w.pairing is None)
q = w.pair_phone(); what, big, more, part, shut = q.parts; ok('a second time it only says so', spin(5, lambda: 'is paired with' in what.get_text()))
part.emit('clicked'); ok('unpaired: ' + what.get_text(), spin(8, lambda: 'not paired any more' in what.get_text() or 'Forgotten' in what.get_text()) and not bridge.paired()); shut.emit('clicked'); spin(.2)
print(f'{n} checks, {bad} failed', flush=True); os._exit(bad > 0)

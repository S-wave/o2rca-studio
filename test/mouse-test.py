"""The same window with a real pointer and keyboard, made by the hidden desktop itself (never the real one)."""
import os, shutil, sys, time
from pathlib import Path
if 'studio-test-' not in os.environ.get('WAYLAND_DISPLAY', ''): sys.exit('only on the hidden desktop')
T = Path(__file__).resolve().parent / 'tmp-mouse'; shutil.rmtree(T, ignore_errors=True); (T / 'config').mkdir(parents=True)
os.environ['O2RCA_APPS'], os.environ['XDG_CONFIG_HOME'] = str(T / 'apps'), str(T / 'config'); sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import studio as S, project as P
from gi.repository import Gdk, Gio, GLib, Graphene, Gtk
bus = Gio.bus_get_sync(Gio.BusType.SESSION); RD = 'org.gnome.Mutter.RemoteDesktop'
call = lambda path, iface, m, sig=None, *a: bus.call_sync(RD, path, iface, m, GLib.Variant(sig, a) if sig else None, None, 0, 3000, None)
ses = call('/org/gnome/Mutter/RemoteDesktop', RD, 'CreateSession').unpack()[0]; call(ses, RD + '.Session', 'Start'); do = lambda m, sig, *a: call(ses, RD + '.Session', m, sig, *a)
bad = n = 0
def ok(what, yes):
    global bad, n
    n += 1
    if not yes: bad += 1; print('FAIL', what)
def spin(t=.2, until=None):
    end = time.time() + t
    while time.time() < end and not (until and until()):
        while GLib.MainContext.default().iteration(False): pass
        time.sleep(.004)
    return until() if until else True
at = [0, 0]
def to(x, y): do('NotifyPointerMotionRelative', '(dd)', x - at[0], y - at[1]); at[:] = [x, y]; spin(.03)
def go(x, y, k=6):
    a, b = at
    for i in range(1, k + 1): to(a + (x - a) * i / k, b + (y - b) * i / k)
def but(down, b=0x110): do('NotifyPointerButton', '(ib)', b, down); spin(.04)
def click(x, y, times=1, b=0x110):
    go(x, y, 2)
    for _ in range(times): but(True, b); but(False, b)
    spin(.25)
def key(sym, *mods):
    for m in mods: do('NotifyKeyboardKeysym', '(ub)', m, True)
    do('NotifyKeyboardKeysym', '(ub)', sym, True); do('NotifyKeyboardKeysym', '(ub)', sym, False)
    for m in mods: do('NotifyKeyboardKeysym', '(ub)', m, False)
    spin(.03)
def typ(s):
    for ch in s: key(Gdk.unicode_to_keyval(ord(ch)) if ch != '\n' else Gdk.KEY_Return)
def spot(widget, x=None, y=None):
    root = widget.get_root(); q = Graphene.Point(); q.x, q.y = widget.get_width() / 2 if x is None else x, widget.get_height() / 2 if y is None else y
    r, o = widget.compute_point(root, q); return o.x, o.y
app = S.App(); app.register(None); app.activate(); w = app.window; w.fullscreen(); spin(1); do('NotifyPointerMotionRelative', '(dd)', -5000., -5000.); spin(.1)
w.load(P.Project.new(T / 'apps' / 'real', 'real')); spin(1.2); c = w.canvases['form1']; f = lambda x, y: spot(c, c.M + x * c.s, c.M + y * c.s)
key(Gdk.KEY_Shift_L)   # the hidden desktop's keyboard begins to exist with its first key
rows = {r.kind: r for r in w.rows(w.tools) if hasattr(r, "kind")}
click(*spot(rows['button'])); ok('the tool is taken', w.tool == 'button'); go(*f(100, 400)); but(True); go(*f(500, 540)); but(False); spin(.3); b = c.form.control('button1'); ok(f"drawn {b and b['at']}", b and abs(b['at'][0] - 100) < 9 and abs(b['at'][2] - 400) < 9)
go(*f(300, 470)); but(True); go(*f(262, 520)); but(False); spin(.2); ok(f"dragged, on the margin {b['at']}", b['at'][0] == 55)
go(*spot(rows['tile'])); but(True); go(*f(600, 1500), 14); but(False); spin(.4); ok('dragged out of the toolbox: ' + ' '.join(k['name'] for k in c.form.controls), c.form.control('tile1'))
def once(what, name):   # put there once, and the next drag moves it
    n0 = len(c.form.controls); k = c.form.control(name); ok(what + ': no tool is left', k and w.tool is None)
    if not k: return
    was = list(k['at']); x, y = was[0] + was[2] / 2, was[1] + was[3] / 2; go(*f(x, y)); but(True); go(*f(x + 60, y - 90)); but(False); spin(.3)
    ok(f"{what}: dragged {was} {k['at']}", len(c.form.controls) == n0 and k['at'][:2] != was[:2] and k['at'][2:] == was[2:])
once('out of the toolbox', 'tile1')
click(*spot(rows['switch'])); click(*f(100, 900)); spin(.3); once('tapped', 'switch1')
click(*f(500, 1000)); key(Gdk.KEY_Delete); spin(.2)
click(*spot(rows['textbox']), 2); ok('double-click in the toolbox', c.form.control('textbox1'))
click(*spot(rows['label']), 2); spin(.2)
click(*f(200, b['at'][1] + 60)); ok('chosen', c.sel == ['button1']); e = w.edits['Text'].entry; click(*spot(e), 3); typ('press me\n'); spin(.2); ok(f"typed in the grid: {b.get('text')}", b.get('text') == 'press me')
click(*f(200, b['at'][1] + 60)); wide, high = b['at'][2], b['at'][1]; key(Gdk.KEY_Down); key(Gdk.KEY_Right, Gdk.KEY_Shift_L); y = b['at'][1]; ok('arrow keys', b['at'][2] == wide + 8 and y == high + 8)
click(*f(200, y + 60), 2); spin(.4); ok('double-click opens the code', w.current() == ('code', 'form1')); typ('set_text(label1, "%s", textbox1->text);'); ok('typed: ' + w.text('form1')[-70:], 'set_text(label1, "%s", textbox1->text);' in w.text('form1'))
key(Gdk.KEY_F5); ok('F5', spin(15, lambda: w.run and w.run.screen.app and w.run.screen.app.texture is not None)); spin(.6); r = w.run; ok('the phone window has the keys', r.is_active())
r.fullscreen(); spin(.6); bx, by, s = r.screen.box(); p = lambda k: (bx + (c.form.control(k)['at'][0] + 60) * s, by + (c.form.control(k)['at'][1] + 50) * s)
click(*p('textbox1')); typ('Hi, O2!'); click(*p('button1')); spin(.4)
q = Gtk.WidgetPaintable.new(r.screen); sn = Gtk.Snapshot(); q.snapshot(sn, r.get_width(), r.get_height()); r.get_renderer().render_texture(sn.to_node(), None).save_to_png(str(T / 'run.png'))
key(Gdk.KEY_F5, Gdk.KEY_Shift_L); ok('Shift+F5 stops', spin(2, lambda: w.run is None)); spin(.3)
key(Gdk.KEY_F7, Gdk.KEY_Shift_L); spin(.3); ok('Shift+F7: the designer', w.current() == ('design', 'form1')); click(*f(700, 1450), 1, 0x111); spin(.3); ok('right click chooses', c.sel == ['tile1']); key(Gdk.KEY_Escape); spin(.3); c.grab_focus(); key(Gdk.KEY_Delete); ok('Delete', not c.form.control('tile1')); key(ord('z'), Gdk.KEY_Control_L); ok('Ctrl+Z', c.form.control('tile1')); key(ord('s'), Gdk.KEY_Control_L); spin(.2); ok('Ctrl+S', 'tile tile1' in (T / 'apps/real/form1.form').read_text() and not w.unsaved)
print(n, 'checks,', bad, 'failed'); sys.stdout.flush(); w.close(); spin(.6); os._exit(bad > 0)

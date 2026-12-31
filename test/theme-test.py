"""The Studio on a desktop whose theme wants other colours (first seen on a tester's computer: "New app" was white on white) and shows the window's icon."""
import os, shutil, sys, time
from pathlib import Path
T = Path(__file__).resolve().parent / 'tmp-theme'
shutil.rmtree(T, ignore_errors=True); (T / 'config/gtk-4.0').mkdir(parents=True)
(T / 'config/gtk-4.0/gtk.css').write_text('button { color: #fff; } button label { color: #fff; } button:hover label { color: #f0f; }\n')
os.environ['O2RCA_APPS'], os.environ['XDG_CONFIG_HOME'], os.environ['XDG_DATA_HOME'] = str(T / 'apps'), str(T / 'config'), str(T / 'data')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import studio as S
from gi.repository import Gdk, GLib, Graphene, Gtk
bad = 0
def ok(what, yes):
    global bad
    if not yes: bad += 1
    print('ok  ' if yes else 'FAIL', what)
def spin(t):
    end = time.time() + t
    while time.time() < end:
        while GLib.MainContext.default().iteration(False): pass
        time.sleep(.005)
def every(w):
    yield w
    c = w.get_first_child()
    while c: yield from every(c); c = c.get_next_sibling()
app = S.App(); app.register(None); Gtk.Settings.get_default().set_property('gtk-decoration-layout', 'icon:close'); app.activate(); spin(.8); w = app.window
light = lambda c: c.red + c.green + c.blue
for b in every(w):
    if isinstance(b, Gtk.Button) and 'start' in b.get_css_classes():
        b.set_sensitive(True); b.set_state_flags(Gtk.StateFlags.NORMAL, True); spin(.4)
        for l in every(b):
            if isinstance(l, Gtk.Label) and l.get_text(): ok(f'"{l.get_text()}" is dark on its white button', light(l.get_color()) < .5)
ok('Open is light on its dark button', all(light(l.get_color()) > 2 for l in every(w) if isinstance(l, Gtk.Label) and l.get_text() == 'Open'))
ok('the window has its icon', Gtk.IconTheme.get_for_display(Gdk.Display.get_default()).has_icon('o2rca-studio'))
p = Gtk.WidgetPaintable.new(w); s = Gtk.Snapshot(); p.snapshot(s, w.get_width(), w.get_height())
w.get_native().get_renderer().render_texture(s.to_node(), Graphene.Rect().init(0, 0, w.get_width(), w.get_height())).save_to_png(str(T / 'welcome.png'))
print('wrong:', bad); sys.exit(bool(bad))

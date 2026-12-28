import os, sys, time, shutil
from pathlib import Path
T = Path(__file__).resolve().parent / 'tmp-pic'; shutil.rmtree(T, ignore_errors=True); (T / 'config').mkdir(parents=True); shutil.copytree(Path.home() / 'o2rca-apps/counter', T / 'counter')
os.environ['XDG_CONFIG_HOME'] = str(T / 'config'); sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import studio as S
from gi.repository import GLib, Graphene, Gtk
def spin(t):
    e = time.time() + t
    while time.time() < e:
        while GLib.MainContext.default().iteration(False): pass
        time.sleep(.005)
def shot(w, n):
    spin(.5); p = Gtk.WidgetPaintable.new(w); s = Gtk.Snapshot(); p.snapshot(s, w.get_width(), w.get_height()); w.get_native().get_renderer().render_texture(s.to_node(), Graphene.Rect().init(0, 0, w.get_width(), w.get_height())).save_to_png(str(T / n))
a = S.App(); a.register(None); a.activate(); w = a.window; spin(.5); w.load(T / 'counter'); spin(1); w.canvases['form1'].choose(['tile1']); shot(w, 'a.png'); w.wire(w.canvases['form1'].form, w.canvases['form1'].form.control('button1'), None); shot(w, 'b.png')
w.start(); spin(3); r = w.run
def tap(x, y):
    bx, by, s = r.screen.box(); r.screen.touch('down', bx + x * s, by + y * s); r.screen.touch('up', bx + x * s, by + y * s); spin(.2)
tap(200, 450); tap(200, 450); tap(900, 770); spin(1.6); shot(r.screen, 'c.png'); w.close(); spin(1); os._exit(0)

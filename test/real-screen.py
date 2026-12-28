"""The real phone's screen, only looked at: nothing is touched, and no picture is kept. Says how many pictures came and how much of one is not black."""
import os, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import studio as S, phonescreen as L
from gi.repository import Gdk, GLib, Graphene, Gtk
def spin(t=.25, until=None):
    end = time.time() + t
    while time.time() < end and not (until and until()):
        if not GLib.MainContext.default().iteration(False): time.sleep(.001)
    return until() if until else True
Gtk.init(); heard = []; was = L.PhoneScreen.said; L.PhoneScreen.said = lambda self, w: (heard.append(w), was(self, w))[1]
w = L.PhoneScreen(); w.present(); drawn = [0]; w.film.paintable.connect('invalidate-contents', lambda p: drawn.__setitem__(0, drawn[0] + 1)); t = time.time(); spin(20, lambda: drawn[0] > 0 or w.panel.words not in ('', 'Looking for the phone…')); print('first after %.1f s' % (time.time() - t)); drawn[0] = 0; spin(float(sys.argv[1])); print('pictures', drawn[0], 'words', repr(w.panel.words)); print([h for h in heard if not h.startswith('pong')][:14])
p = Gtk.WidgetPaintable.new(w.panel); spin(.4); s = Gtk.Snapshot(); p.snapshot(s, 432, 888); n = s.to_node()
if n: x = w.get_renderer().render_texture(n, Graphene.Rect().init(0, 0, 432, 888)); b = bytearray(432 * 888 * 4); x.download(b, 432 * 4) if False else None; d = Gdk.TextureDownloader.new(x).download_bytes()[0].get_data(); print('not black: %.1f%%' % (100 * sum(1 for i in range(0, len(d), 4) if max(d[i:i + 3]) > 40) / (len(d) / 4)))
w.close(); spin(1.5); os._exit(0)

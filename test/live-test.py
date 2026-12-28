"""The phone's screen in a window. The phone encodes pictures of its own here, so nothing is seen of the real one or done to it."""
import os, sys, time
from pathlib import Path
T = Path(__file__).resolve().parent / 'tmp-live'; T.mkdir(exist_ok=True); sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import studio as S, phonescreen as L
from gi.repository import GLib, Graphene, Gtk
bad = n = 0
def ok(what, yes):
    global bad, n
    n += 1
    if not yes: bad += 1; print('FAIL', what)
def spin(t=.25, until=None):
    end = time.time() + t
    while time.time() < end and not (until and until()):
        if not GLib.MainContext.default().iteration(False): time.sleep(.001)
    return until() if until else True
def shot(w, name):
    spin(.4)
    p = Gtk.WidgetPaintable.new(w); s = Gtk.Snapshot(); p.snapshot(s, w.get_width(), w.get_height()); w.get_native().get_renderer().render_texture(s.to_node(), Graphene.Rect().init(0, 0, w.get_width(), w.get_height())).save_to_png(str(T / name))
Gtk.init(); w = L.PhoneScreen(flags='-DTRY'); w.present(); drawn = [0]; w.film.paintable and w.film.paintable.connect('invalidate-contents', lambda p: drawn.__setitem__(0, drawn[0] + 1))
ok('it shows: ' + w.panel.words, spin(25, lambda: drawn[0] > 5)); drawn[0] = 0; t = time.time(); spin(3); print('%.0f pictures a second here;' % (drawn[0] / (time.time() - t)), w.rate); ok('smooth', drawn[0] > 90)
trip = []
for i in range(20):
    t = time.monotonic(); w.send(f'ping {i}'); spin(1, lambda: str(i) in w.back); trip.append((w.back.get(str(i), t + 1) - t) * 1000)
print('there and back: %.1f ms, at worst %.1f' % (sorted(trip)[10], max(trip))); ok('quick', sorted(trip)[10] < 40)
shot(w.panel, 'up.png'); p = w.panel; bx, by, bw, bh = p.box()
for q, corner in enumerate(((0, 0), (65535, 0), (65535, 65535), (0, 65535))): p.turn = q; x, y, a, b = p.box(); ok(f'the corner when turned {q}: {p.point(x, y)}', p.point(x, y) == corner)
p.turn = 1; shot(p, 'side.png'); p.turn = 0; sent = []; p.send = sent.append; p.words = ''; p.at = (bx + bw / 2, by + bh / 2); p.wheel(None, 0, 1); p.wheel(None, 0, 1); spin(.3)
ys = [int(s.split()[2]) for s in sent if s.startswith('move')]; ok(f'the wheel pulls: {sent[0]} {ys}', sent[0].startswith('down') and sent[-1] == 'up' and ys == sorted(ys, reverse=True) and ys[-1] < 30000)
g = w.live; w.close(); ok('it leaves', spin(4, lambda: g.p.poll() is not None)); print(n, 'checks,', bad, 'failed'); sys.stdout.flush(); os._exit(bad > 0)

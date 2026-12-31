"""Orientation and Autorotate in the grid of the designer, and the window on the PC that turns by itself. On the hidden desktop."""
import os, re, shutil, sys, time
from pathlib import Path
T = Path(__file__).resolve().parent / 'tmp-way-window'; shutil.rmtree(T, ignore_errors=True); (T / 'config').mkdir(parents=True)
os.environ.update(O2RCA_APPS=str(T / 'apps'), XDG_CONFIG_HOME=str(T / 'config')); sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import studio as S, project as P
from gi.repository import GLib, Graphene, Gtk
bad = n = 0
def ok(what, yes):
    global bad, n
    n += 1
    if not yes: bad += 1; print('FAIL', what)
def spin(t=.3, until=None):
    end = time.time() + t
    while time.time() < end and not (until and until()):
        while GLib.MainContext.default().iteration(False): pass
        time.sleep(.005)
    return until() if until else True
def shot(w, name):
    spin(.5); p = Gtk.WidgetPaintable.new(w); s = Gtk.Snapshot(); p.snapshot(s, w.get_width(), w.get_height()); w.get_native().get_renderer().render_texture(s.to_node(), Graphene.Rect().init(0, 0, w.get_width(), w.get_height())).save_to_png(str(T / name))
def apart(f):
    v = [c['wide'] for c in f.shown('wide')]
    return all(a >= 0 and b >= 0 and a + w <= P.LAND[0] and b + h <= P.LAND[1] for a, b, w, h in v) and not any(a < e + g and e < a + w and b < q + k and q < b + h for i, (a, b, w, h) in enumerate(v) for e, q, g, k in v[i + 1:])
app = S.App(); app.register(None); app.activate(); w = app.window; spin(.4); p = P.Project.new(T / 'apps/ways', 'ways'); f = p.forms['form1']; f.add('button', 55, 400, 400, 120)['events']['click'] = 'hit'; f.events['load'] = 'go'; p.save()
p.code_path('form1').write_text('#include "form1.h"\nvoid go(Form *f) { f->orientation = LANDSCAPE; }\nvoid hit(Control *c) { Form *f = c->form; if (f->orientation == LANDSCAPE) f->orientation = PORTRAIT; else { f->orientation = 0; f->autorotate = 1; } }\n')
w.load(P.Project(p.folder)); spin(.8); c = w.canvases['form1']; f = c.form; c.choose([]); w.fill_grid(); spin(.2)
way, turns = w.edits['Orientation'], w.edits['Autorotate']; ok('as a new form is', way.get_selected() == 0 and turns.get_active())
way.set_selected(4); spin(.2); w.edits['Autorotate'].set_active(False); spin(.2); ok('both are kept', (f.orientation, f.autorotate) == ('landscape-reversed', 0) and 'orientation landscape-reversed' in f.text()); shot(w, 'grid.png')
c.step(True); ok('undo one', (f.orientation, f.autorotate) == ('landscape-reversed', 1)); c.step(True); ok('undo both', (f.orientation, f.autorotate) == ('', 1)); c.step(False); c.step(False); ok('redo', (f.orientation, f.autorotate) == ('landscape-reversed', 0)); c.step(True), c.step(True)
w.save() if hasattr(w, 'save') else None; w.start(); ok('runs', spin(15, lambda: w.run and w.run.app and w.run.app.texture)); r = w.run; ok('it turned by itself', spin(3, lambda: r.screen.size == P.LAND)); spin(.5); ok('and draws so', r.app.texture.get_width() == P.LAND[0]); ok('Turn is out', not r.turner.get_sensitive()); r.turn(); ok('and does nothing', r.screen.size == P.LAND)
def tap(x, y): bx, by, s = r.screen.box(); r.screen.touch('down', bx + x * s, by + y * s); r.screen.touch('up', bx + x * s, by + y * s); spin(.5)
b = P.Form.read(p.form_path('form1').read_text() if hasattr(p, 'form_path') else f.text()); b.arrange_wide(); x, y = b.control('button1')['wide'][:2]; tap(x + 50, y + 50); ok('upright again', r.screen.size == (P.WIDE, P.HIGH)); tap(105, 450); ok('Turn is back', r.turner.get_sensitive()); r.turn(); ok('and turns', r.screen.size == P.LAND)
w.stop(); spin(1); print(f'{n} checks, {bad} failed'); sys.exit(bool(bad))

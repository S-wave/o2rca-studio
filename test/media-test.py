"""The media activity in Studio: under the form, its fields, and the bar beneath a running app."""
import os, shutil, sys, time
from pathlib import Path
T = Path(__file__).resolve().parent / 'tmp-media'
shutil.rmtree(T, ignore_errors=True); (T / 'config').mkdir(parents=True)
os.environ['O2RCA_APPS'], os.environ['XDG_CONFIG_HOME'] = str(T / 'apps'), str(T / 'config')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import studio as S
from gi.repository import Gdk, GLib, Graphene, Gtk
bad = n = 0
def ok(what, yes):
    global bad, n
    n += 1
    if not yes: bad += 1; print('FAIL', what)
def spin(t=.25, until=None):
    end = time.time() + t
    while time.time() < end and not (until and until()):
        while GLib.MainContext.default().iteration(False): pass
        time.sleep(.005)
    return until() if until else True
def shot(w, name):
    spin(.35); p = Gtk.WidgetPaintable.new(w); s = Gtk.Snapshot(); p.snapshot(s, w.get_width(), w.get_height())
    r = w.get_native().get_renderer(); r.render_texture(s.to_node(), Graphene.Rect().init(0, 0, w.get_width(), w.get_height())).save_to_png(str(T / name))
def mouse(c, *pts, n=1, state=0):
    at = [(c.M + x * c.s, c.M + y * c.s) for x, y in pts]; c.motion(*at[0]); c.press(*at[0], n, state)
    for p in at[1:]: c.motion(*p, state)
    c.release(); spin(.08)
def body(w, form, text):
    b = w.buffer(form); b.insert_at_cursor(text); spin(.05)
def grid(w, name, value):
    spin(.1); e = w.edits[name]; e = getattr(e, 'entry', e); e.set_text(value); e.emit('activate'); spin(.1)


app = S.App(); app.register(None); app.activate(); spin(.6); w = app.window
w.picked = 1; w.new_app(); w.picked = 1; spin(.2); dlg, e, go = w.asking; e.set_text('radio'); go(); spin(.8); c = w.canvases['form1']; spin(2, lambda: c.viewer.texture is not None)
w.tool_clicked('activity', 2); spin(.2); a = c.form.control('activity1'); ok('it is under the form, not on it', a and c.tray.get_visible() and a['kind'] in S.P.UNSEEN and a.get('hint', 'play') == 'play')
grid(w, 'Buttons', 'previous play next seek like'); ok('its buttons are a field', a['hint'] == 'previous play next seek like'); grid(w, 'Seconds', '200'); grid(w, 'Title', 'A song'); shot(w, '1-design.png')
a['events']['click'] = 'tapped'; a['events']['changed'] = 'moved'; c.form.events['load'] = 'loaded'; w.save() if hasattr(w, 'save') else None
b = w.buffer('form1'); b.set_text('#include "form1.h"\nvoid loaded(Form *form) { activity1->checked = 1; set_sub(activity1, "Somebody"); }\nvoid tapped(Control *c) { printf("key %c %d like %d\\n", c->key, c->checked, mark_of(c, "like")); if (c->key == \'>\') { set_buttons(c, "play"); c->max = 0; } }\nvoid moved(Control *c) { printf("sought %d\\n", c->value); }\n'); spin(.1)
w.start(); r = None; ok('it runs', spin(20, lambda: w.run and w.run.media.get_visible())); r = w.run; m = r.media; spin(.4)
ok(f'title and artist {m.title.get_text()} {m.artist.get_text()}', m.title.get_text() == 'A song' and m.artist.get_text() == 'Somebody'); ok(f'only its buttons {m.buttons}', set(m.buttons) == set('<p>kl') and m.length == 200 and m.playing and m.bar.get_visible())
shot(r, '2-bar.png')
def press(key):
    m.button(key, 0).emit('clicked'); spin(.4)
press('p'); ok('pause', 'key p 0' in r.log and not m.playing); press('p'); ok('play', 'key p 1' in r.log and m.playing); press('l'); ok('like', 'key l 1 like 1' in r.log and m.buttons['l'] == 1)
m.bar.emit('change-value', Gtk.ScrollType.JUMP, 120.0); spin(.5); ok(f'the bar moves it {m.bar.get_value()}', 'sought 120' in r.log and 119 < m.bar.get_value() < 123)
press('>'); ok(f'fewer buttons, no bar {m.buttons}', set(m.buttons) == {'p'} and not m.bar.get_visible()); shot(r, '3-radio.png')
m.row.get_last_child().emit('clicked'); spin(.4); ok('stop takes it away', 'key x 0' in r.log and not m.get_visible()); r.app.stop(); spin(1.5, lambda: w.run is None)
print(f'{n} checks, {bad} failed', flush=True); os._exit(bad > 0)

"""The call in Studio: under the form, its fields, and the bar beneath a running app."""
import os, shutil, sys, time
from pathlib import Path
T = Path(__file__).resolve().parent / 'tmp-call'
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
w.picked = 1; w.new_app(); w.picked = 1; spin(.2); dlg, e, go = w.asking; e.set_text('caller'); go(); spin(.8); c = w.canvases['form1']; spin(2, lambda: c.viewer.texture is not None)
w.tool_clicked('call', 2); spin(.2); a = c.form.control('call1'); ok('it is under the form, not on it', a and c.tray.get_visible() and a['kind'] in S.P.UNSEEN and a.get('hint', 'mute hold') == 'mute hold')
grid(w, 'Caller', 'Ada'); grid(w, 'Line', 'voice call'); grid(w, 'Buttons', 'mute hold keypad'); ok('its fields', a['text'] == 'Ada' and a['hint'] == 'mute hold keypad'); shot(w, '1-design.png')
a['events']['changed'] = 'moved'; a['events']['click'] = 'tapped'; c.form.events['load'] = 'loaded'
b = w.buffer('form1'); b.set_text('#include "form1.h"\nvoid loaded(Form *form) { call1->value = CALL_INCOMING; }\nvoid tapped(Control *c) { printf("key %c %d\\n", c->key, c->checked); }\nvoid moved(Control *c) { printf("now %d by %c\\n", c->value, c->key); }\n')
w.start(); r = None; ok('it runs', spin(20, lambda: w.run and w.run.call.get_visible())); r = w.run; m = r.call; spin(.4)
def names():
    out, x = [], m.row.get_first_child()
    while x: out.append(x.get_label()); x = x.get_next_sibling()
    return out
def press(word):
    x = m.row.get_first_child()
    while x.get_label() != word: x = x.get_next_sibling()
    x.emit('clicked'); spin(.4)
ok(f'who calls {m.who.get_text()} {m.line.get_text()}', m.who.get_text() == 'Ada' and m.line.get_text() == 'incoming call / voice call' and names() == ['answer', 'decline']); shot(r, '2-rings.png')
press('answer'); ok(f'answered {names()}', 'now 4 by a' in r.log and names() == ['mute', 'hold', '1', '2', '3', '#', 'end call']); shot(r, '3-talks.png')
press('mute'); ok('muted', 'key m 1' in r.log and names()[0] == 'muted'); press('muted'); ok('heard again', 'key m 0' in r.log); press('hold'); ok('held', 'now 5 by h' in r.log and 'resume' in names()); press('resume'); ok('resumed', 'now 4 by r' in r.log); press('3'); ok('a digit', 'key 3 0' in r.log)
press('end call'); ok('ended', 'now 0 by e' in r.log and not m.get_visible()); r.app.stop(); spin(1.5, lambda: w.run is None)
print(f'{n} checks, {bad} failed', flush=True); os._exit(bad > 0)

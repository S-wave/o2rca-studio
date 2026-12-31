"""Several apps at once, each in a window of its own, and zooming the designer: with a real keyboard and pointer, on the hidden desktop."""
from pathlib import Path
src = (Path(__file__).resolve().parent / 'mouse-test.py').read_text().split("click(*spot(rows['button']))")[0].replace("'tmp-mouse'", "'tmp-windows'")
exec(compile(src, 'mouse-test.py', 'exec'))
import builtins, functools, subprocess
print = functools.partial(builtins.print, flush=True)   # stopped half-way, what it found is still there
C, SH = Gdk.KEY_Control_L, Gdk.KEY_Shift_L
def picture(win, name):
    for _ in range(9):
        q = Gtk.WidgetPaintable.new(win); sn = Gtk.Snapshot(); q.snapshot(sn, win.get_width(), win.get_height()); node = sn.to_node()
        if node: return win.get_renderer().render_texture(node, None).save_to_png(str(T / name))
        spin(.1)
names = lambda: sorted(x.project.name for x in S.Shared.windows() if x.project); last = lambda: [Path(l).name for l in S.LAST.read_text().splitlines()]
def new(win, name): win.new_app(); spin(.3); a, e, g = win.asking; e.set_text(name); g(); spin(.9); return next(x for x in S.Shared.windows() if x.project and x.project.name == name)
# zooming keeps what is under the pointer there
under = lambda x, y: (lambda q: ((q.x - c.M) / c.s, (q.y - c.M) / c.s))((lambda p: c.view.compute_point(c, p)[1])((lambda p: (setattr(p, 'x', x), setattr(p, 'y', y), p)[2])(Graphene.Point())))
key(Gdk.KEY_Escape); vx, vy = c.view.get_width() * .55, c.view.get_height() * .4; go(*spot(c.view, vx, vy)); spin(.1); s0 = c.s; a = under(*c.over); do('NotifyKeyboardKeysym', '(ub)', C, True)
for _ in range(9): do('NotifyPointerAxisDiscrete', '(ui)', 0, -1); spin(.03)
do('NotifyKeyboardKeysym', '(ub)', C, False); spin(.3); z = under(*c.over); ok(f'Ctrl and wheel: {s0:.2f} to {c.s:.2f}, under it {a} {z}', c.s > s0 * 1.9 and abs(a[1] - z[1]) < 6)   # sideways only once it is wider than the window
c.zoom(1); spin(.3)
a = under(*c.over); do('NotifyKeyboardKeysym', '(ub)', C, True); do('NotifyPointerAxisDiscrete', '(ui)', 0, -1); spin(.03); do('NotifyKeyboardKeysym', '(ub)', C, False); spin(.3); z = under(*c.over); ok(f'to both sides: {c.s:.2f} {a} {z}', c.s > 1.05 and all(abs(p - q) < 6 for p, q in zip(a, z)))
class Two:   # two fingers: a hidden desktop has no touchpad
    at = c.over
    def get_bounding_box_center(self): p = Graphene.Point(); p.x, p.y = self.at; p = c.view.compute_point(c, p)[1]; return True, p.x, p.y
a = under(*c.over); s0 = c.s; c.pinch(Two(), None)
for by in (1.02, 1.04, 1.06, 1.05): c.zoom(c.pinched[0] * by, c.pinched[1])
spin(.3); z = under(*c.over); ok(f'a pinch: {s0:.2f} to {c.s:.2f}, under it {a} {z}', abs(c.s - s0 * 1.05) < .001 and all(abs(p - q) < 6 for p, q in zip(a, z))); ok('it is one of the canvas\'s own gestures', any(isinstance(g, Gtk.GestureZoom) for g in c.observe_controllers()))
key(Gdk.KEY_minus, C); spin(.1); ok('Ctrl and minus zooms it too, not the letters', c.s < s0 * .97 and w.bigness == 14); key(Gdk.KEY_0, C); spin(.3); page = c.view.get_vadjustment(); ok(f'Ctrl+0: all of it again {c.s:.2f}', page.get_upper() <= page.get_page_size() + 1 and not c.by_hand)
# more than one
w.unfullscreen(); w.set_default_size(1500, 900); spin(.5); first = w; second = new(w, 'second'); ok(f'a second one: {names()}', names() == ['real', 'second'] and second is not first and first.project.name == 'real'); ok('it has the keyboard', second.is_active())
third = new(second, 'third'); third2 = new(third, 'fourth'); ok(f'a third and a fourth: {names()}', len(names()) == 4); ok(f'all are written down: {last()}', last() == ['real', 'second', 'third', 'fourth'])
third.bring(Path(first.project.folder)); spin(.4); ok('open already: its window comes to the front', len(names()) == 4 and first.is_active()); first.bring(T); spin(.5); ok('no app in there: nothing changes', len(names()) == 4); key(Gdk.KEY_Escape); spin(.4); ok('its message is gone', first.is_active())
# their code does not mix
for x, t in ((first, 'one'), (second, 'two')): x.show_tab('code', 'form1'); spin(.3); b = x.buffer('form1'); b.insert(b.get_end_iter(), f'// {t}\n')
first.save(), second.save(); ok('every one saves its own', '// one' in first.project.code_path('form1').read_text() and '// two' not in first.project.code_path('form1').read_text() and '// two' in second.project.code_path('form1').read_text())
second.letters(1); ok('letters grow in all', first.bigness == second.bigness == 15); second.letters(None)
# a control with its picture, from one to the other
from PIL import Image
Image.new('RGB', (40, 30), (200, 30, 30)).save(T / 'cat.png'); f = first.project.forms['form1']; name = first.project.add_picture(T / 'cat.png'); f.add('picture', 55, 300)['picture'] = name; first.go('design'); spin(.3); c1 = first.canvases['form1']; c1.choose(['picture1']); first.present(); spin(.3); c1.grab_focus(); key(Gdk.KEY_c, C)
second.go('design'); second.present(); spin(.4); c2 = second.canvases['form1']; c2.grab_focus(); key(Gdk.KEY_v, C); spin(.2); p2 = second.project.forms['form1'].control('picture1'); ok('copied over with its picture', p2 and p2['picture'] == name and (second.project.folder / name).exists()); key(Gdk.KEY_v, C); spin(.1); ok('twice, one picture', len(second.project.forms['form1'].controls) == 2 and len(second.project.pictures()) == 1)
# half a screen
second.unmaximize(); spin(.4); second.set_default_size(900, 880); spin(.5); slim = [x for x in second.rows(second.get_titlebar())]; found = []
def every(x):
    if isinstance(x, S.Slim): found.append(x)
    k = x.get_first_child()
    while k: every(k); k = k.get_next_sibling()
found3 = lambda win: (found.clear(), every(win.get_titlebar()), list(found))[2]; found3(second); ok(f'fits half a screen: {second.get_width()}, {[x.narrow.get_child_visible() for x in found]}', second.get_width() <= 960 and len(found) == 3 and any(x.narrow.get_child_visible() for x in found)); picture(second, 'half.png'); picture(first, 'whole.png'); name = first.get_titlebar().get_title_widget().title; x = name.compute_bounds(first)[1]; p3 = [q for q in found3(first)][-1].compute_bounds(first)[1]; left = first.get_titlebar().get_title_widget().get_first_child().compute_bounds(first)[1].get_x(); ok(f'it begins at the edge: {left:.0f}', left < 20); ok(f'the title keeps out of the buttons: {x.get_x() + x.get_width():.0f} {p3.get_x():.0f}', x.get_x() + x.get_width() <= p3.get_x())
# all run at the same time
first.start(), second.start(); ok('two run at once', spin(40, lambda: all(x.run and x.run.app and getattr(x.run.app, 'texture', None) for x in (first, second)))); first.stop(); spin(1.5); ok('one stops, the other goes on', first.run is None and second.run and second.run.app); second.stop(); spin(1.5)
# on the phone it is one at a time
S.Far.way = lambda tell=print: ['true']; S.Far.push = lambda *a: None; began = []
def agent(ssh, project, *words, **how): began.append((project.name, [x.project.name for x in S.Shared.windows() if x.run and x.run.p and x.run.p.poll() is None])); return subprocess.Popen([sys.executable, '-uc', 'import sys, time; print("o2-running"); sys.stdin.read(); time.sleep(.6)'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
S.Far.agent = agent; first.where.set_selected(1), second.where.set_selected(1); first.launch(None); spin(3, lambda: first.run and first.run.running); second.launch(None); ok('the second one runs there', spin(6, lambda: second.run and second.run.running)); spin(.3); ok(f'after the first one is gone: {began}', first.run is None and began[-1] == ('second', [])); second.stop(); spin(1.2)
# the phone asks in one window only
S.Shared.phone_asks('Tap Allow if the number there is 1234.'); spin(.3); ok('it asks once', sum(x.asked_on_phone is not None for x in S.Shared.windows()) == 1); S.Shared.phone_asks(None); spin(.2); ok('and no more', not any(x.asked_on_phone for x in S.Shared.windows()))
# closing
third.close(); spin(.4); ok(f'one closes, the rest stay: {names()} {last()}', names() == ['fourth', 'real', 'second'] and 'third' not in last() and len(last()) == 3)
first.present(); spin(.3); was = last(); key(Gdk.KEY_q, C); spin(.6); ok(f'Ctrl+Q: all go, all are remembered {last()}', not S.Shared.windows() and sorted(last()) == ['fourth', 'real', 'second'])
app.activate(); spin(1.5); ok(f'the next start brings all back: {names()}', names() == ['fourth', 'real', 'second']); all_ = S.Shared.windows()
for x in all_: x.close(); spin(.3)
ok(f'closed one by one, the last one comes back: {last()}', len(last()) == 1)
print(n, 'checks,', bad, 'failed', flush=True); os._exit(bad > 0)

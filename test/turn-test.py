"""Portrait and landscape: two layouts for one form, in the designer, the file and the running app. On the hidden desktop."""
import os, re, shutil, sys, time
from pathlib import Path
T = Path(__file__).resolve().parent / 'tmp-turn'; shutil.rmtree(T, ignore_errors=True); (T / 'config').mkdir(parents=True)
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
app = S.App(); app.register(None); app.activate(); w = app.window; spin(.4); p = P.Project.new(T / 'apps/wifi', 'wifi'); f = p.forms['form1']
for k, a in (('label', (55, 340, 970, 46)), ('list', (55, 410, 970, 700)), ('textbox', (55, 1140, 970, 110)), ('button', (55, 1290, 470, 132)), ('button', (555, 1290, 470, 132)), ('switch', (55, 1460, 970, 110)), ('slider', (55, 1600, 970, 100))): f.add(k, *a)
f.controls[3]['events']['click'] = 'hit'; f.add('timer'); p.save(); p.code_path('form1').write_text('#include "form1.h"\nvoid hit(Control *sender) { printf("hit %d %d\\n", sender->x, sender->form->w); }\n')
upright = f.text(); ok('nothing about landscape yet', 'wide' not in upright and 'landscape' not in upright)
w.load(P.Project(p.folder)); spin(.8); c = w.canvases['form1']; f = c.form; s0 = c.s
c.ways['wide'].set_active(True); spin(.6); ok('sideways', c.way == 'wide' and c.size == P.LAND and c.viewer.texture.get_width() == P.LAND[0]); ok('arranged by itself, nothing over another', apart(f)); ok('looking changes nothing', f.text() == upright and not w.unsaved); ok('fits', c.size[0] * c.s < 960); shot(w, 'landscape.png')
def drag(name, dx, dy):
    a, b, wd, h = c.on_screen(f.control(name)); c.press(a + wd / 2, b + h / 2); c.motion(a + wd / 2 + dx * c.s, b + h / 2 + dy * c.s, 8); c.release(); spin(.1)
was = list(f.control('button1')['at']); x, y = f.control('button1')['wide'][:2]; ok('found under the mouse', c.hit(*[v + 5 for v in c.on_screen(f.control('button1'))[:2]])['name'] == 'button1')
drag('button1', 0, 140); ok('moved sideways only', f.land and f.control('button1')['wide'][:2] == [x, y + 140] and f.control('button1')['at'] == was and w.unsaved)
c.step(True); spin(.1); ok('undo: arranges itself again', not f.land and f.text() == upright and f.control('button1')['wide'][:2] == [x, y]); c.step(False); ok('redo', f.land and f.control('button1')['wide'][1] == y + 140)
ok('grid says so', w.edits['Size'].get_text() == '%d × %d' % P.LAND if not c.sel else w.edits['Y'].get_text() == str(y + 140) if spin(.2) else False)
c.choose(['slider1']); w.set_prop(c, 'only', 'portrait'); spin(.2); ok('gone from landscape', c.hit(*[v + 5 for v in c.on_screen(f.control('slider1'))[:2]]) is not f.control('slider1') and f.control('slider1') not in c.here())
c.ways['at'].set_active(True); spin(.4); ok('upright again', c.way == 'at' and abs(c.s - s0) < .001 and f.control('slider1') in c.here())
drag('button2', 0, 300); ok('moved upright only', f.control('button2')['at'][1] == 1590 and f.control('button2')['wide'] == P.Form.read(f.text()).control('button2')['wide'])
nw = c.place('button'); ok('a new one has a place both ways', 'wide' in nw and not any(nw['wide'][0] < b[0] + b[2] and b[0] < nw['wide'][0] + nw['wide'][2] and nw['wide'][1] < b[1] + b[3] and b[1] < nw['wide'][1] + nw['wide'][3] for q in f.shown('wide') if q is not nw for b in [q['wide']]))
c.copy(); c.paste(); ok('pasted both ways', 'wide' in f.controls[-1]); c.remove()
g = P.Form.read(f.text()); ok('saved and read back', g.land and g.text() == f.text()); shot(w, 'portrait.png')
c.ways['wide'].set_active(True); spin(.2); c.choose([]); c.key('a', 4); ok('select all: ' + str(len(c.sel)), len(c.sel) == len(c.here())); c.choose(['button1']); c.key('Right'); ok('arrow keys', f.control('button1')['wide'][0] == x + 8)
c.arrange(); ok('arrange for me', not f.land and apart(f)); c.step(True); ok('and back', f.land)
q = P.Form('q'); [q.add('list', 55, 330 + 540 * i, 970, 520) for i in range(3)]; q.add('button', 55, 2160 - 132); q.arrange_wide(); ok('squeezed when it is much', apart(q))
f.control('button1')['wide'] = [1314, 900, 470, 132]; c.changed()
w.start(); ok('runs', spin(15, lambda: w.run and w.run.app and w.run.app.texture)); r = w.run
def tap(x, y): bx, by, s = r.screen.box(); r.screen.touch('down', bx + x * s, by + y * s); r.screen.touch('up', bx + x * s, by + y * s); spin(.3)
out = lambda: w.out.get_buffer().get_text(w.out.get_buffer().get_start_iter(), w.out.get_buffer().get_end_iter(), True)
b = f.control('button1'); tap(b['at'][0] + 50, b['at'][1] + 50); ok('upright tap ' + repr(out()), f"hit {b['at'][0]} 1080\n" in out())
for k in range(3): r.turn(); spin(.3)
tap(b['wide'][0] + 50, b['wide'][1] + 50); ok('sideways tap ' + repr(out()), f"hit {b['wide'][0]} {P.LAND[0]}\n" in out()); shot(r.screen, 'run.png'); 
g2 = w.project.add_form(); g2.title = 'second'; g2.add('list', 55, 340, 970, 900)['rows'] = [f'row {i}' for i in range(20)]; code = w.project.code_path('form1'); w.stop(); spin(1.5)
q = P.Project.new(T / 'apps/pages', 'pages'); q.forms['form1'].add('button', 55, 380)['events']['click'] = 'go'; [q.forms['form1'].add('switch', 55, 600 + 150 * i) for i in range(8)]; h = q.add_form(); h.title = 'second'; h.add('list', 55, 340, 970, 1700)['rows'] = [f'row {i}' for i in range(20)]; q.save(); q.code_path('form1').write_text('#include "form1.h"\n#include "form2.h"\nvoid go(Control *sender) { show_form(form2); }\n')
w.load(P.Project(q.folder)); spin(.6); w.start(); ok('pages run', spin(15, lambda: w.run and w.run.app and w.run.app.texture)); r = w.run; spin(.4); ap = r.app; pics = []; was = ap.changed; ap.changed = lambda: (pics.append((time.time(), ap.texture)), was())
bx, by, s = r.screen.box(); r.screen.touch('down', bx + 200 * s, by + 440 * s); spin(.05); pics.clear(); t0 = time.time(); r.screen.touch('up', bx + 200 * s, by + 440 * s); spin(1.2); print('turn: %d pictures in %.2f s' % (len(pics), pics[-1][0] - pics[0][0])); ok('turns', len(pics) > 14 and .6 < pics[-1][0] - t0 < .9)
end = pics[-1][1]; [min(pics, key=lambda v: abs(v[0] - t0 - x))[1].save_to_png(str(T / f'move{i}.png')) for i, x in enumerate((.1, .18, .24, .34, .42, .5))]; end.save_to_png(str(T / 'end.png')); k = len(pics); spin(.5); ok('then rests', len(pics) == k)
pics.clear(); t0 = time.time(); ap.send('back'); spin(1.2); print('back: %d pictures, %.2f to %.2f s' % (len(pics), pics[0][0] - t0, pics[-1][0] - t0)); ok('back turns too', len(pics) > 14 and pics[-1][0] - t0 > .6); min(pics, key=lambda v: abs(v[0] - t0 - .2))[1].save_to_png(str(T / 'back.png')); ap.send('down 200 440'); ap.send('up 200 440'); spin(1); ap.send('back'); spin(.2); ap.send('down 200 440'); ap.send('up 200 440'); spin(.1); ap.send('back'); spin(1.2); ok('changed its mind halfway, still alive', w.run and ap.texture.get_width() == 1080); r.turn(); ap.send('down 200 440'); ap.send('up 200 440'); r.turn(); spin(1); ok('turned while turning', w.run is r); w.stop(); spin(1.5)
w.close(); spin(.5); print(n, 'checks,', bad, 'failed'); sys.stdout.flush(); os._exit(bad > 0)

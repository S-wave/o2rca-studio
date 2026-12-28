"""The Studio window itself, on the hidden desktop: designs an app, wires it, runs it, breaks it."""
import os, shutil, sys, time
from pathlib import Path
T = Path(__file__).resolve().parent / 'tmp-window'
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

app = S.App(); app.register(None); app.activate(); spin(.6); w = app.window; shot(w, '0-welcome.png')
w.new_app(); spin(.2); dlg, e, go = w.asking; e.set_text('a/b'); go(); ok('a bad name is refused', w.project is None); e.set_text('counter'); w.picked = 1; go(); spin(.8)
ok('a new app opens in the designer', w.project and w.current() == ('design', 'form1')); c = w.canvases['form1']; ok('the phone is drawn', spin(2, lambda: c.viewer.texture is not None))
ok('no tool is lit', w.tools.get_selected_row() is None); ok('fits', .2 < c.s < .6)
w.tool_clicked('button', 1); mouse(c, (60, 383), (400, 520)); b = c.form.control('button1'); ok(f"drawn where the mouse went {b and b['at']}", b and abs(b['at'][0] - 60) < 5 and abs(b['at'][2] - 340) < 8); ok('the tool is put down', w.tool is None and c.sel == ['button1'])
mouse(c, (200, 450), (120, 480), (195, 452)); ok(f"snaps to the margin {b['at']}", b['at'][0] == 55); at = list(b['at']); mouse(c, (55 + at[2], at[1] + at[3]), (500, 560)); ok(f"resizes {b['at']}", b['at'][:2] == at[:2] and abs(b['at'][2] - 445) < 8)
w.tool_clicked('label', 2); spin(.1); w.tool_clicked('slider', 2); w.tool_clicked('switch', 2); w.tool_clicked('list', 2); w.tool_clicked('timer', 2); c.dropped(None, 'tile', c.M + 800 * c.s, c.M + 1800 * c.s); spin(.2)
ok('all there: ' + ' '.join(k['name'] for k in c.form.controls), len(c.form.controls) == 7 and c.tray.get_visible())
size = len(c.form.controls); c.choose(['tile1']); c.key('Delete'); ok('delete', len(c.form.controls) == size - 1); c.key('z', Gdk.ModifierType.CONTROL_MASK); ok('undo', len(c.form.controls) == size); c.key('y', Gdk.ModifierType.CONTROL_MASK); ok('redo', len(c.form.controls) == size - 1); c.key('z', Gdk.ModifierType.CONTROL_MASK)
b = c.form.control('button1'); c.choose(['button1']); c.key('c', Gdk.ModifierType.CONTROL_MASK); c.key('v', Gdk.ModifierType.CONTROL_MASK); ok('paste', c.sel == ['button2']); c.key('Delete')
mouse(c, (900, 370), (60, 900)); ok(f'a band chooses {c.sel}', {'button1', 'label1', 'slider1'} <= set(c.sel)); mouse(c, (1000, 360)); ok('a click beside clears', c.sel == [])
mouse(c, (200, 450)); ok('a click chooses', c.sel == ['button1']); grid(w, 'Text', 'count up'); ok('text property', b['text'] == 'count up'); grid(w, 'X', '55'); grid(w, 'Height', 'x'); ok('no nonsense numbers', b['at'][3] > 20); w.edits['Filled'].set_active(True); spin(.1); ok('a tick property', b['filled'] == 1)
mouse(c, (200, 450), n=2); ok('double click writes the event', w.current() == ('code', 'form1') and 'void button1_click(Control *sender)' in w.text('form1') and b['events'] == {'click': 'button1_click'})
buf = w.buffer('form1'); ok('the cursor is inside', buf.get_iter_at_mark(buf.get_insert()).get_line() == w.text('form1').split('\n').index('void button1_click(Control *sender)') + 2)
body(w, 'form1', 'set_text(label1, "%d taps", ++taps); printf("tap %d\\n", taps); list_add(list1, "tap %d", taps);'); buf.insert(buf.get_iter_at_line(1)[1], 'static int taps;\n')
w.go('design'); spin(.1); c.choose(['timer1']); w.wire(c.form, c.form.control('timer1'), None); body(w, 'form1', 'slider1->value = (slider1->value + 5) % 100;'); w.go('design'); spin(.2)
c.choose(['label1']); spin(.1); grid(w, '(Name)', 'counted'); ok('a rename reaches the code', 'set_text(counted' in w.text('form1') and c.form.control('counted')); grid(w, '(Name)', 'int'); ok('not to a C word', c.form.control('counted'))
c.choose(['tile1']); spin(.1); w.set_prop(c, 'icon', 'heart'); grid(w, 'Text', 'next form'); w.add_form(); spin(.6); c2 = w.canvases['form2']; w.tool_clicked('button', 2); spin(.1); ok('second form', w.current() == ('design', 'form2') and c2.form.control('button1'))
w.show_tab('design', 'form1'); c.choose(['tile1']); w.wire(c.form, c.form.control('tile1'), None); body(w, 'form1', 'show_form(form2);'); buf.insert(buf.get_iter_at_line(1)[1], '#include "form2.h"\n'); spin(1.2)
tagged = lambda t: any(buf.get_iter_at_offset(i).has_tag(buf.get_tag_table().lookup(t)) for i in range(buf.get_char_count())); ok('no red lines in good code', not tagged('error'))
shot(w, '2-code.png'); w.go('design'); c.choose(['button1']); shot(w, '1-design.png')
w.start(); ok('F5 runs it', spin(15, lambda: w.run and w.run.screen.app and w.run.screen.app.texture is not None)); print(w.status.get_text()); r = w.run
def tap(x, y):
    bx, by, s = r.screen.box(); r.screen.touch('down', bx + x * s, by + y * s); r.screen.touch('up', bx + x * s, by + y * s); spin(.25)
tap(200, 450); tap(200, 450); tap(200, 450); spin(1.2); shot(r.screen, '3-run.png'); out = w.out.get_buffer(); said = lambda: out.get_text(out.get_start_iter(), out.get_end_iter(), True); ok('taps reach the code: ' + repr(said()), said().endswith('tap 1\ntap 2\ntap 3\n'))
t = c.form.control('tile1')['at']; tap(t[0] + 50, t[1] + 50); shot(r.screen, '4-second.png'); w.stop(); ok('stops', spin(2, lambda: w.run is None)); ok('and says so ' + w.status.get_text(), 'has ended' in w.status.get_text())
i = w.text('form1').index('show_form(form2);'); a = buf.get_iter_at_offset(i); buf.insert(a, 'int *p = sender->tag; *p = 1; '); w.start(); spin(15, lambda: w.run and w.run.screen.app and w.run.screen.app.texture is not None); r = w.run; tap(t[0] + 50, t[1] + 50); ok('a crash ends it', spin(3, lambda: w.run is None)); spin(.3); ok('and shows the line: ' + w.status.get_text(), 'pointer that points nowhere (form1.c' in w.status.get_text() and w.current()[0] == 'code'); shot(w, '5-crash.png')
buf.insert(buf.get_iter_at_offset(w.text('form1').index('int *p')), 'oops '); spin(1.3); ok('red line while typing', tagged('error')); w.start(); spin(10, lambda: not w.busy); spin(.2); ok('an error does not run', w.run is None and w.errors.get_first_child() is not None and 'not built' in w.status.get_text()); shot(w, '6-error.png')
w.start_with('form2'); ok('start form', w.project.start == 'form2'); w.drop_form('form2'); ok('a form leaves', list(w.project.forms) == ['form1'] and w.project.start == 'form1'); ok('its files stay', (w.project.folder / 'form2.c').exists())
f = w.project.folder; before = c.form.text(); w.load(f); spin(.5); ok('opens again the same', w.canvases['form1'].form.text() == before and 'oops' in w.text('form1'))
went = []; real = Gtk.FileLauncher.launch; Gtk.FileLauncher.launch = lambda self, *a: went.append(self.get_file().get_path()); w.lookup_action('folder').activate(None); spin(.2); Gtk.FileLauncher.launch = real; ok(f'the folder opens: {went}', went == [str(w.project.folder)]); shot(w, 'folder.png')
pids = [x.viewer.p for x in w.canvases.values()]; w.close(); spin(1.2); ok('nothing left running', all(p.poll() is not None for p in pids)); print(n, 'checks,', bad, 'failed'); sys.stdout.flush(); os._exit(bad > 0)

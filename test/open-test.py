"""In the window: an example becomes an app of its own, a picture and a Python helper are added, everything can be dropped."""
import os, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent)); home = Path(tempfile.mkdtemp()); os.environ['XDG_CONFIG_HOME'] = str(home / 'config'); (home / 'config').mkdir()
import studio as S, project as P
from gi.repository import GLib, Gtk
S.APPS = home / 'apps'; S.LAST = home / 'last'; bad = n = 0
def ok(what, yes):
    global bad, n
    n += 1
    if not yes: bad += 1; print('FAIL', what)
def wait(s):
    end = [False]; GLib.timeout_add(int(s * 1000), lambda: end.__setitem__(0, True)); c = GLib.MainContext.default()
    while not end[0]: c.iteration(True)
def go(app):
    try:
        w = S.Studio(app); w.present(); wait(.5)
        for e in ('music', 'map', 'chat'):
            w.open_example(P.HERE / 'examples' / e); wait(.4); w = next(x for x in S.Shared.windows() if x.project.name == e); ok(e + ' opens', w.project.name == e and w.project.folder == S.APPS / e); ok(e + ' has an id of its own', w.project.id != P.Project(P.HERE / 'examples' / e).id)
        w.open_example(P.HERE / 'examples/map'); wait(.4); w = next(x for x in S.Shared.windows() if x.project.name == 'map 2'); ok(f'each in its own window: {len(S.Shared.windows())}', len(S.Shared.windows()) == 4); ok('twice is two apps', w.project.name == 'map 2'); prog, problems, said = w.project.build(); ok('the copy builds', prog and not problems)
        w.add_python(); wait(.4); ok('a helper with its tab', w.current() == ('code', 'files/helper.py') and 'sys.stdin' in w.text('files/helper.py')); b = w.buffer('files/helper.py'); b.insert(b.get_end_iter(), '# mine\n'); wait(.7); w.save(); ok('it is saved', '# mine' in (w.project.folder / 'files/helper.py').read_text())
        w.show_tab('design', 'form1'); wait(.3); c = w.canvases['form1']
        for k in P.KINDS: x = c.form.add(k, 55, 300); c.choose([x['name']]); w.fill_grid(); wait(.03); ok(k + ' has properties', w.grid.get_first_child() is not None)
        ok('all are read back', P.Form.read(c.form.text()).text() == c.form.text())
    except Exception: import traceback; traceback.print_exc(); ok('no mistake', False)
    print(n, 'checks,', bad, 'failed', flush=True); os._exit(bad > 0)
a = Gtk.Application(application_id='org.o2rca.opentest'); a.connect('activate', go); a.run([])

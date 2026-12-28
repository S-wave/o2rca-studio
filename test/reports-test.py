"""Crash reports: an app that falls over in all the ways, and one that gets stuck, here and on the phone (there against a stand-in for the shell, so nothing shows up on it)."""
import os, shutil, subprocess, sys, time
from pathlib import Path
T = Path(__file__).resolve().parent / 'tmp-reports'
shutil.rmtree(T, ignore_errors=True); (T / 'config').mkdir(parents=True); (T / 'home').mkdir()
os.environ['O2RCA_APPS'], os.environ['XDG_CONFIG_HOME'], os.environ['HOME'] = str(T / 'apps'), str(T / 'config'), str(T / 'home')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import studio as S, phone as Far
from gi.repository import Gdk, GLib, Graphene, Gtk
bad = n = 0
def ok(what, yes):
    global bad, n
    n += 1
    if not yes: bad += 1; print('FAIL', what)
def spin(t=.25, until=None):
    end = time.time() + t
    while time.time() < end and not (until and until()):
        if not GLib.MainContext.default().iteration(False): time.sleep(.002)
    return until() if until else True
def shot(w, name):
    spin(.6); p = Gtk.WidgetPaintable.new(w); s = Gtk.Snapshot(); p.snapshot(s, w.get_width(), w.get_height()); w.get_native().get_renderer().render_texture(s.to_node(), Graphene.Rect().init(0, 0, w.get_width(), w.get_height())).save_to_png(str(T / name))
CODE = '''#include "form1.h"

static int numbers[4] = {1, 2, 3, 4};
int zero, *nowhere;

static int deeper(int n) { volatile char room[2000]; room[n % 2000] = n; return deeper(n + 1) + room[5]; }

__attribute__((noipa)) static int read_it(int *where)
{
	return *where;                              /* HERE1 */
}

__attribute__((noipa)) static void count_slowly(void)
{
	double until = seconds() + 7;
	while (seconds() < until) zero = zero * 0;  /* HERE2 */
}

void drawlist1_paint(Control *sender)
{
	draw_words(0, 40, 6, grey(255), "%d", numbers[sender->row]);   /* HERE3 */
}

void timer1_tick(Control *sender)
{
	timer1->enabled = 0;
	printf("about to do WHICH\\n");
	if (WHICH == 1) toast("%d", read_it(nowhere));
	if (WHICH == 2) { count_slowly(); printf("went on\\n"); }
	if (WHICH == 3) set_count(drawlist1, 6);
	if (WHICH == 4) toast("%d", 7 / zero);      /* HERE4 */
	if (WHICH == 5) toast("%d", deeper(1));
	if (WHICH == 6) { nowhere = malloc(20); free(nowhere); free(nowhere); }   /* HERE6 */
	if (WHICH == 7) *(char *)0x10 = 1;
}
'''
app = S.App(); app.register(None); app.activate(); spin(.5); w = app.window; pr = S.P.Project.new(T / 'apps/faller', 'faller'); (pr.folder / 'form1.form').write_text('form form1\n  title "faller"\n\ndrawlist drawlist1\n  at 55 400 970 900\n  interval 130\n  paint drawlist1_paint\n\ntimer timer1\n  interval 200\n  tick timer1_tick\n'); (pr.folder / 'form1.c').write_text(CODE.replace('WHICH', '0')); w.load(pr.folder); spin(1); R = w.reports
def line(mark): return next(i for i, l in enumerate(CODE.split('\n'), 1) if f'/* {mark} */' in l)
def go(which, wait=20):
    w.buffer('form1').set_text(CODE.replace('WHICH', str(which))); spin(.2); had = len([r for r in R.all if not r.far]); w.start(); good = spin(wait, lambda: len([r for r in R.all if not r.far]) > had); ok(f'{which}: a report comes, {w.status.get_text()} | {w.run and w.run.log}', good); spin(.4); return next((r for r in R.all if not r.far), None)
r = go(1)
if not r: print(w.status.get_text(), '|', repr(w.run and w.run.log), w.out.get_buffer().get_text(*w.out.get_buffer().get_bounds(), True)[-900:], [c.where for c in [w.errors.get_first_child()] if c]); os._exit(1)
ok(f'1: {r.what()} {r.steps}', 'points nowhere' in r.what() and r.steps[0] == ('read_it', 'form1.c', line('HERE1')) and [s[0] for s in r.steps] == ['read_it', 'timer1_tick']); ok('1: busy with timer1: ' + r.about(), 'busy with timer1' in r.about() and 'form1' in r.about()); ok('1: printed: ' + r.printed, r.printed == 'about to do 1'); ok('the tab is open', w.bottom.get_nth_page(w.bottom.get_current_page()) is R); ok('counted: ' + R.label.get_text(), R.label.get_text() == 'Crash reports (1)'); ok('not changed', not r.changed()); shot(w, 'one.png')
time.sleep(1.1); r = go(2); ok('2: it is seen while it still hangs', w.run is not None); ok(f'2: {r.what()} {r.steps}', r.kind == 'late' and r.steps[0][0] == 'count_slowly' and abs(r.steps[0][2] - line('HERE2')) <= 1); spin(5, lambda: 'went on' in w.run.log if w.run else True); spin(.3); w.stop(); spin(3, lambda: not w.run); R.look(); spin(1); r = next(x for x in R.all if x.name == r.name); ok(f'2: it went on: {r.what()}', 6 <= r.again <= 9)
for k, words, mark in ((3, 'past the end', 'HERE3'), (4, 'by zero', 'HERE4'), (5, 'without end', None), (6, 'its own memory', 'HERE6'), (7, 'points nowhere', None)):
    time.sleep(1.1); r = go(k); ok(f'{k}: {r.what()} {r.steps[:3]}', words in r.what() and r.steps and (not mark or r.steps[0][2] == line(mark)))
    if k == 3 and r.kind == 'fell': ok('3: which row: ' + r.about(), 'drawlist1, row 4' in r.about())
w.buffer('form1').set_text('/* new */\n' + CODE.replace('WHICH', '0')); w.save(); ok('it says that the code has changed', R.all[0].changed()); print(R.all[-1].text())
try: way = Far.way()
except Far.Away: way = None; print('the phone is away: that part is left out')
if way:
    for k in (1, 2):
        w.buffer('form1').set_text(CODE.replace('WHICH', str(k))); w.save(); w.project.build(); Far.push(way, w.project); there = f'{Far.ROOM}/{w.project.id}'; b = subprocess.run([*way, f'cd {there} && python3 agent.py build 2>&1 | tail -3; cat > stand-in.py; O2_ID={w.project.id} timeout 40 python3 stand-in.py ./app 9'], input=(S.P.HERE / 'test/stand-in.py').read_bytes(), capture_output=True); out = b.stdout.decode(); ok(f'phone {k}: written: {out[-300:]} {b.stderr.decode()[-200:]}', 'o2-report ' in out)
    R.look(); spin(6, lambda: sum(r.far for r in R.all) == 2); far = [r for r in R.all if r.far]; ok(f'phone, for each: {[len(r.steps) for r in far]}', all(r.steps for r in far)); ok(f'phone: {[(r.what(), r.steps[:1]) for r in far]}', len(far) == 2 and far[0].kind == 'late' and far[0].steps[0][0] == 'count_slowly' and far[0].again > 6 and far[1].steps[0][0] == 'read_it' and abs(far[1].steps[0][2] - line('HERE1')) < 2); shot(w, 'phone.png')
    R.forget(); spin(3); R.look(); spin(3); ok('all deleted, the phone\'s too', not R.all); subprocess.run([*way, f'rm -r {Far.ROOM}/{w.project.id}'], capture_output=True)
print(n, 'checks,', bad, 'failed'); sys.stdout.flush(); os._exit(bad > 0)

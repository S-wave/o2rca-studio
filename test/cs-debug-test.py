"""Breakpoints in C#: also what a => shares with its method, and inside a method that waits. On the hidden desktop."""
from pathlib import Path
src = (Path(__file__).resolve().parent / 'debugger-test.py').read_text().split("p = P.Project.new(")[0].replace("'tmp-debug'", "'tmp-cs-debug'")
exec(compile(src, 'debugger-test.py', 'exec'))
CODE = '''class Song { public string Title = "Fin"; public int Seconds = 125; }
async void button1_click(Control sender)
{
	int shared = 4;
	int plain = 7;
	Song song = new Song();
	Action more = () => { shared++; };
	more();
	await Task.Delay(50);
	plain += shared;
	Console.WriteLine(song.Title + plain);
	throw new Exception("on purpose");
}
'''
import functools; print = functools.partial(print, flush=True)
p = P.Project.new(T / 'apps/hello', 'Hello', True); f = p.forms['form1']; b = f.add('button', 55, 380); b['events']['click'] = 'button1_click'; p.save()
p.code_path('form1').write_text(CODE); w.load(P.Project(p.folder)); spin(.5); w.show_tab('code', 'form1'); spin(.4)
d = lambda: w.debug.d
def names():
    out, r = {}, w.debug.vars.get_first_child()
    while r: out[getattr(r, 'name', '')] = r.text.get_text() if hasattr(r, 'text') else ''; r = r.get_next_sibling()
    return out
w.toggle_break('form1', 11); w.lookup_action('run').activate(None); ok('it runs: ' + w.status.get_text(), spin(30, lambda: d() and d().free and d().breaks)); spin(1.2)
w.run.app.send('down 200 400'); spin(.12); w.run.app.send('up 200 400')
ok('stops after the await', spin(8, lambda: d().stopped and w.debug.stack)); spin(.6); v = names(); print(v)
ok('shared: 5', '5' in v.get('shared', '')); ok('plain: 12', '12' in v.get('plain', '')); ok('song is there', 'song' in v); ok('nothing of Studio\'s own', not [k for k in v if k.startswith('cs_') or k.endswith('__box')])
got = []; d().look('shared + 1', lambda *a: got.append(a)); spin(1, lambda: got); ok(f'asked for: {got}', got and '6' in str(got[0][2])); shot(w, 'stopped.png')
w.lookup_action('go').activate(None) if w.lookup_action('go') else w.lookup_action('run').activate(None); spin(4, lambda: d() is None or d().stopped); text = lambda: w.out.get_buffer().get_text(w.out.get_buffer().get_start_iter(), w.out.get_buffer().get_end_iter(), True)
spin(1); print(text()[-300:]); ok('says what was thrown', 'on purpose' in text())
w.stop(); spin(.4); print(n, 'checks,', bad, 'failed', flush=True); os._exit(bad > 0)

"""The bigger things in C#: exceptions, inheritance, generics, LINQ, events, await, your own C, two forms. No window."""
import re, os, shutil, sys
from pathlib import Path
sys.argv = sys.argv[:1]; HERE = Path(__file__).resolve().parent
src = (HERE / 'app-test.py').read_text().split("pr = P.Project.new(")[0].replace("/ 'tmp'", "/ 'tmp-cs-more'")
exec(compile(src, 'app-test.py', 'exec'))
def app(name, code, **others):
    pr = P.Project.new(T / name, name, True); f = pr.forms['form1']; pr.save()
    for k, y in (('orcinus', 20), ('button', 500), ('label', 700)): f.add(k, 55, y)
    f.controls[1]['events'] = {'click': 'button1_click'}; f.events['load'] = 'form1_load'
    if 'form2' in others: pr.add_form(True)
    pr.save(); (pr.folder / 'form1.cs').write_text(code)
    for n, (end, t) in others.items(): (pr.folder / f'{n}.{end}').write_text(t)
    return pr
def run(pr, code):
    prog, errs, out = pr.build(); ok(f'builds: {errs} {out[:900]}', prog and not [e for e in errs if e[3] == 'error'])
    if not prog: return []
    a = App(prog); a.listen(1.0); a.tap(200, 560); a.listen(2.2); out = a.end(); said = [l for l in out.splitlines() if not l.startswith(('frame ', 'feel', 'title', 'bar', 'can_'))]
    want = [l.split('// ', 1)[1].strip() for l in code.splitlines() if re.search(r'Console\.WriteLine.*// ', l)]
    for i, x in enumerate(want): ok(f'line {i}: wanted {x!r}, got {said[i] if i < len(said) else None!r}', i < len(said) and said[i] == x)
    return said[len(want):]
more = (HERE / 'more.cs').read_text(); helper = (HERE / 'more-helper.c').read_text(); later = (HERE / 'later.cs').read_text()
END = ['start', 'second', 'third button1', 'caught late', 'slow 2', 'slow 1', '1+2', 'hi there', 'command failed', '14', 'row 29999 done']
pr = app('more', more, helper=('c', helper)); said = run(pr, more); ok(f'after the tap: {said}', said == END)
os.environ['O2_CS_CLEAN'] = '1'   # the memory is cleaned after every single event: what is still needed has to stay
said = run(pr, more); ok(f'the same, cleaned all the time: {said}', said == END)
two = app('two', later, form2=('cs', (HERE / 'later-form2.cs').read_text())); said = run(two, later)
ok(f'two forms, methods that wait, and one nobody caught: {said}', said[:12] == ['hello from 1 7', '2', '17', '20<kept t193|kept t194>p', 'later20', 'later20', 'later2xTrue', 'started', 'deep bottom', 'now it falls', 'form1.cs, line 37: ArgumentException nobody caught: nobody wants me', said[11] if len(said) > 11 else ''])
at = P.crash_line('\n'.join(said), two.folder); ok(f'where: {at}', at and at[:2] == ('form1.cs', 37)); del os.environ['O2_CS_CLEAN']
# what does not go says so, at its line
def wrong(code, words, line=2):
    p = pr.check('form1', 'async void f() {\n\t' + code + '\n}\n'); ok(f'{code!r}: {p}', p and p[0][1] == line and words in p[0][4])
for code, words in (('throw 5;', ''), ('var s = new Stack<int>(); s.Push("a");', 'here belongs an int'), ('add_up(1, 2);', ''), ('odd_one(null);', ''), ('hidden(1);', 'no method hidden'), ('object o = 5; int n = o;', ''), ('Task.Run(() => { });', 'await Task.Yield()'), ('var l = new List<int>(); l.Wher(x => x > 1);', 'no method Wher'), ('var l = new List<int>(); l.Where(x => x + 1);', ''), ('IShape s = new Node<int>(1);', ''), ('goto end;', '')): wrong(code, words)
code = 'interface I { void A(); }\nclass C : I { }\nabstract class D { }\nclass E { public E(int n) { } }\nclass F : E { }\nvoid f() { new D(); }\n'
p = pr.check('form1', code); ok(f'classes that lack something: {p}', {q[1] for q in p} >= {2, 5, 6})
print(n, 'checks,', bad, 'failed') if 'n' in globals() else None; sys.exit(bool(bad))

"""C# in an app: what it computes, what it says about mistakes, both languages in one app. No window."""
import re, shutil, subprocess, sys, time
from pathlib import Path
sys.argv = sys.argv[:1]
src = (Path(__file__).resolve().parent / 'app-test.py').read_text().split("pr = P.Project.new(")[0].replace("/ 'tmp'", "/ 'tmp-cs'")
exec(compile(src, 'app-test.py', 'exec'))
pr = P.Project.new(T / 'sharp', 'sharp', True); f = pr.forms['form1']; pr.save()
for k, y in (('orcinus', 20), ('button', 500), ('label', 700), ('list', 800), ('switch', 1500), ('slider', 1650)): f.add(k, 55, y)
f.controls[0]['name'] = 'orcinus'; f.controls[0]['events'] = {'click': 'orcinus_click', 'changed': 'orcinus_changed'}; f.controls[1]['events'] = {'click': 'button1_click'}; f.events['load'] = 'form1_load'
g = pr.add_form(); g.add('label', 55, 400); g.add('button', 55, 600); g.controls[1]['events'] = {'click': 'button1_click'}; pr.save()
ok('a form in each language', pr.code_path('form1').name == 'form1.cs' and pr.code_path('form2').name == 'form2.c')
(pr.folder / 'form1.cs').write_text((Path(__file__).parent / 'sharp.cs').read_text())
(pr.folder / 'songs.cs').write_text('class Song {\n\tpublic string Title; public int Seconds { get; set; }\n\tpublic static int Made;\n\tpublic Song(string title, int seconds = 60) { Title = title; Seconds = seconds; Made++; }\n\tpublic string Long => $"{Seconds / 60}:{Seconds % 60:00}";\n\tpublic override string ToString() { return Title + " " + Long; }\n}\n')
(pr.folder / 'form2.c').write_text('#include "form2.h"\nvoid button1_click(Control *sender) { set_text(label1, "from C"); close_form(); (void)sender; }\n')
t = time.time(); prog, errs, out = pr.build(); print('built in %.1f s' % (time.time() - t)); ok(f'builds: {errs} {out[:1500]}', prog and not errs)
if not prog: sys.exit(1)
made = (pr.folder / 'form1.c').read_text(); ok('form1.c is there', made.startswith('/* Written by O²RCA Studio from form1.cs') and pr.made('form1.c') and not pr.made('form2.c') and 'form1.c' in pr.others())
a = App(prog); a.listen(1.2); a.tap(300, 300); a.listen(2.2); a.picture('smug.png'); a.tap(200, 560); a.listen(.6); a.tap(200, 660); a.listen(.5); a.picture('back.png'); out = a.end()
want = [l.split('// ', 1)[1].strip() for l in (pr.folder / 'form1.cs').read_text().splitlines() if re.search(r'Console\.WriteLine.*// ', l)]
said = [l for l in out.splitlines() if not l.startswith(('frame ', 'feel'))]
for i, x in enumerate(want): ok(f'line {i}: wanted {x!r}, got {said[i] if i < len(said) else None!r}', i < len(said) and said[i] == x)
rest = '\n'.join(said[len(want):]); print(rest)
ok('your example', 'mood smug' in rest and 'said I like fish, smug' in rest); ok('one form shows and changes the other', 'back from C: from C#' in rest or 'form2 shown' in rest)
# moving things from the code: they stay there, also after another form was on top
kept = (pr.folder / 'form1.cs').read_text(); (pr.folder / 'form1.cs').write_text('void form1_load(Form f) { }\nvoid orcinus_changed(Control c) { }\nvoid orcinus_click(Control c)\n{\n\torcinus.X += 20; orcinus.Y -= 5; orcinus.Width -= 100; label1.Left = 300;\n\tConsole.WriteLine($"at {orcinus.X} {orcinus.Y} {orcinus.Width} {label1.X}");\n}\nvoid button1_click(Control c) { form2.Show(); }\n')
prog, errs, o = pr.build(); ok(f'{errs}', prog); a = App(prog); a.listen(.6); a.tap(300, 300); a.listen(.3); a.tap(200, 560); a.listen(.4); a.tap(200, 660); a.listen(.4); a.tap(300, 300); a.listen(.4); a.tap(300, 300); a.listen(.4); out = a.end()
ok(f'moved, and it stays: {out[-200:]!r}', re.findall('at .*', out) == ['at 75 15 870 300', 'at 95 10 770 300', 'at 115 5 670 300']); (pr.folder / 'form1.cs').write_text(kept)
# mistakes, each at its place
def wrong(code, line, words):
    p = pr.check('form1', code); ok(f'{code!r}: {p}', p and p[0][1] == line and words in p[0][4])
S = 'void orcinus_click(Control sender) {\n'
for code, words in (('int n = 1.5;', 'may get lost'), ('int n = "a";', 'int.Parse'), ('string s = 5;', '.ToString()'), ('label1.Txt = "a";', 'has no Txt'), ('orcinus.SetMood("hungry");', 'no mood "hungry"'), ('if (switch1.Checked = 1) { }', ''), ('int n = 3', '; is missing'), ('if (3) { }', 'true or false'), ('foo();', 'no method foo'), ('Song s = new Song();', 'takes 2'), ('Song s = new Song("a"); s.title = "b";', 'Do you mean Title?'), ('var x = null;', 'no type'), ('try { }', 'comes catch or finally'), ('int n = 1; int n = 2;', 'already'.replace('already', 'there already')), ('undefined = 3;', 'there is no undefined'), ('string s = "abc', 'no closing "'), ('break;', 'inside a loop'), ('slider1.Value = "3";', 'here belongs an int'), ('List<int> l = new List<int>(); l.Add("a");', 'here belongs an int')):
    wrong(S + '\t' + code + '\n}\n', 2, words)
wrong('int f() {\n}\n' , 2, 'has to return'); p = pr.check('form1', S + '\tint a = "x";\n\tint b = "y";\n\ta = b;\n}\n'); ok(f'two mistakes, two words: {p}', [q[1] for q in p] == [2, 3])
# where it falls over
for code, words in (('int[] a = new int[3]; int i = 3; a[i] = 1;', 'row 3 does not exist'), ('Song s = null; s.Title = "x";', 'null')):
    (pr.folder / 'form1.cs').write_text('void orcinus_click(Control sender)\n{\n\t' + code.replace('; ', ';\n\t') + '\n}\nvoid orcinus_changed(Control c) { }\nvoid button1_click(Control c) { }\nvoid form1_load(Form f) { }\n')
    prog, errs, o = pr.build(); a = App(prog); a.listen(.5); a.tap(300, 300); a.listen(.5); out = a.end(); at = P.crash_line(out, pr.folder); ok(f'falls: {out[-300:]!r} {at}', words in out and at and at[0] == 'form1.cs' and at[1] == 3 + code.count('; '))
# memory: a million texts, and what is still needed stays
(pr.folder / 'form1.cs').write_text('List<string> keep = new List<string>();\nint n;\nvoid form1_load(Form f) { timer1.Enabled = true; }\nvoid timer1_tick(Control c)\n{\n\tfor (int i = 0; i < 20000; i++) { string s = "text " + i; if (i % 5000 == 0) keep.Add(s); }\n\tif (++n == 60) Console.WriteLine("kept " + keep.Count + " " + keep[0] + keep[239]);\n}\n')
f.controls.clear(); f.add('timer', 0, 0); f.controls[0]['interval'] = 5; f.controls[0]['events'] = {'tick': 'timer1_tick'}
prog, errs, o = pr.build(); ok(f'{errs}', prog); a = App(prog); a.listen(2.5); mb = int(re.search(r'VmRSS:\s+(\d+)', Path(f'/proc/{a.p.pid}/status').read_text())[1]) // 1024; out = a.end(); ok(f'nothing needed is thrown away: {out[-200:]!r}', 'kept 240 text 0text 15000' in out); ok(f'memory stays small: {mb} MB', mb < 90); print(mb, 'MB')
(pr.folder / 'form2.cs').write_text(''); p = pr.build()[1]; ok(f'a .c of yours is never written over: {p}', p and 'of your own' in p[0][4] and 'from C' in (pr.folder / 'form2.c').read_text())
print(n if isinstance(n, int) else '', 'checks,', bad, 'failed'); sys.exit(bad > 0)

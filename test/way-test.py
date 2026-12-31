"""Orientation and Autorotate: what the app tells the shell, in C and in C#; the .form file; the PC's window."""
import re, sys
from pathlib import Path
sys.argv = sys.argv[:1]
src = (Path(__file__).resolve().parent / 'app-test.py').read_text().split("pr = P.Project.new(")[0].replace("/ 'tmp'", "/ 'tmp-way'")
exec(compile(src, 'app-test.py', 'exec'))
def tap(y): a.send(f'down 200 {y}', f'up 200 {y}'); a.listen(.2)
def last(): w = re.findall(r'way (\d \d)', str(a.heard)); return w[-1] if w else None
for sharp in (0, 1):
    lang = 'C#: ' if sharp else 'C: '
    pr = P.Project.new(T / f'way{sharp}', f'way{sharp}', sharp=bool(sharp)); f = pr.forms['form1']; f.title = 'way'; f.events['load'] = 'form1_load'
    for i, h in enumerate(('lr', 'still', 'loose', 'other')): f.add('button', 55, 400 + i * 150, 400, 120)['events']['click'] = h
    pr.add_form() if hasattr(pr, 'add_form') else None
    if sharp:
        pr.code_path('form1').write_text('void form1_load(object sender, EventArgs e)\n{\n\tthis.Orientation = Orientation.l;\n}\nvoid lr(object sender, EventArgs e)\n{\n\tthis.Orientation = Orientation.LR;\n\tthis.Autorotate = false;\n}\nvoid still(object sender, EventArgs e)\n{\n\tOrientation = Orientation.Auto;\n\tAutoRotate = false;\n}\nvoid loose(object sender, EventArgs e)\n{\n\tif (!this.Autorotate && Orientation == Orientation.Auto) this.Autorotate = true;\n}\nvoid other(object sender, EventArgs e)\n{\n\tOrientation way = Orientation.PortraitReversed;\n\tform1.Orientation = way;\n\tConsole.WriteLine($"it is {this.Orientation}");\n}\n')
    else:
        pr.code_path('form1').write_text('#include "form1.h"\nvoid form1_load(Form *form) { form->orientation = LANDSCAPE; }\nvoid lr(Control *c) { c->form->orientation = LANDSCAPE_REVERSED; c->form->autorotate = 0; }\nvoid still(Control *c) { c->form->orientation = 0; }\nvoid loose(Control *c) { c->form->autorotate = 1; }\nvoid other(Control *c) { c->form->orientation = PORTRAIT_REVERSED; }\n')
        f.controls[2]['events']['click'] = 'loose'
    prog, problems, said = pr.build(); ok(lang + 'it builds', bool(prog) and not problems)
    if not prog or problems: print(problems, said[:1200]); continue
    a = App(prog); a.listen(.4); ok(lang + 'sideways from the start', last() == '2 1')
    tap(460); ok(lang + 'exactly the other way', last() == '4 0'); tap(610); ok(lang + 'as it is now', last() == '0 0'); tap(760); ok(lang + 'free again', last() == '0 1'); tap(910); ok(lang + 'upside down', last() == '3 1')
    if sharp: a.listen(.2); ok(lang + 'its name', b'it is PortraitReversed' in os.read(a.p.stdout.fileno(), 9999))
    a.end()
    f.orientation, f.autorotate, f.events = 'landscape-reversed', 0, {}; t = f.text(); g = P.Form.read(t); ok(lang + 'the .form keeps it', '  orientation landscape-reversed\n  autorotate 0\n' in t and g.text() == t and P.Form.read(t.replace('landscape-reversed', 'askew')).orientation == '')
    prog, problems, said = pr.build(); a = App(prog); a.listen(.4); ok(lang + 'and the app reads it', last() == '4 0'); a.end()
print('way: done')

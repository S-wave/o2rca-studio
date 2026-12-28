"""The help: every page can be read, every control, property, event and function is in it, and every demo is right C."""
import re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
src = (Path(__file__).resolve().parent / 'app-test.py').read_text().split("pr = P.Project.new(")[0].replace("/ 'tmp'", "/ 'tmp-help'")
exec(compile(src, 'app-test.py', 'exec'))
import helptext as H
pages = H.read(); ix = H.index(pages)
ok('a page for each control', sorted(p.kind for p in pages if p.kind) == sorted(P.KINDS)); ok('a demo for each control', all(any(b[0] == 'code' for b in p.blocks) for p in pages if p.kind))
miss = [f for f in H.functions() if f not in ix]; ok(f'every function has a page: {miss}', not miss and len(H.functions()) > 60)
api = (P.RUNTIME / 'o2app.h').read_text(); code = '\n'.join(b[1] for p in pages for b in p.blocks if b[0] == 'code' and b[2] == 'c')
miss = [f for f in H.functions() if not re.search(rf'\b{f}\(', '\n'.join(p.text() for p in pages if p.title != 'Everything there is' and not p.title.startswith('Every ')))]; ok(f'every function is shown somewhere: {miss}', not miss)
table = ' '.join(p.text() for p in pages if p.title.startswith('Every ')); miss = [f for f in H.functions() if f'`{f}(' not in table]; ok(f'every function is explained: {miss}', not miss)
fields = re.sub(r'/\*.*?\*/', '', api[api.index('struct Control {'):api.index('/* the rest is')], flags=re.S); miss = [w for w in re.findall(r'\*?(\w+)(?=[,;])', fields) if f'`{w}`' not in table]; ok(f'every field is explained: {miss}', not miss)
ok('F1 words', all(ix.get(w) for w in ('fetch', 'button', 'textbox', 'listbox', 'pinch', 'wifi', 'notify', 'form', 'icons')))
ok('search', H.search(pages, 'python')[0].title.startswith('Python') and H.search(pages, 'slider')[0].kind == 'slider' and H.search(pages, 'gps')[0].title.startswith('Where') and not H.search(pages, 'qqqq'))
pr = P.Project.new(T / 'all', 'all'); f = pr.forms['form1']; pr.add_form()
for k in P.KINDS:
    for _ in range(2): f.add(k, 0, 0)
f.land = False; pr.save(); names = {c['name']: c['kind'] for c in f.controls}
def tried(job):
    title, text = job
    whole = H.whole(text); code = '#include "form1.h"\nstatic void got(int ok, const char *text);\n' if 'got)' in text and 'got(int' not in text else '#include "form1.h"\n'
    found = pr.check('form1', code + (text if whole else 'void demo_(void)\n{\n' + text + '\n}') + '\n')
    return title, text, [q for q in found if 'defined but not used' not in str(q) and 'used but never defined' not in str(q)]
jobs = [(p.title, p.use.split('\n\n')[-1]) for p in pages if p.use] + [(p.title, b[1]) for p in pages for b in p.blocks if b[0] == 'code' and b[2] == 'c']
with ThreadPoolExecutor(4) as ex:
    for title, text, found in ex.map(tried, jobs): ok(f'{title}: {found}\n{text}', not found)
for p in pages:   # what a demo's function is called is what Studio would call it
    for b in p.blocks:
        if b[0] == 'code' and b[2] == 'c':
            for who, e in re.findall(r'^void (\w+)_(\w+)\((?:Control|Form) ', b[1], re.M): ok(f'{p.title}: {who} has no {e}', (who == 'form1' and e in P.FORM_EVENTS) or (who in names and e in P.KINDS[names[who]][3]))
functions, fields = H.tables(pages); miss = [f for f in H.functions() if f not in functions]; ok(f'an example for every function: {miss}', not miss)
miss = [w for w in re.findall(r'\*?(\w+)(?=[,;])', re.sub(r'/\*.*?\*/', '', api[api.index('struct Control {'):api.index('/* the rest is')], flags=re.S)) if w not in fields]; ok(f'and for every field: {miss}', not miss)
import hints as I
known = I.Known(pr); HEAD = 'static void done(int ok, const char *text) { (void)ok; (void)text; }\nstatic void over(int ok) { (void)ok; }\nstatic void answered(int b) { (void)b; }\nstatic void heard(Link *l, const char *t) { (void)l; (void)t; }\nstatic void ended(Link *l) { (void)l; }\nstatic void moved(const Place *p) { (void)p; }\nstatic void opened(const char *t) { (void)t; }\n'
def line(job):
    name, code, args = job
    found = pr.check('form1', '#include "form1.h"\n#include "form2.h"\n' + HEAD + f'void demo_({args})\n{{\n\t{{ {code} }}\n}}\n')
    return name, code, [q for q in found if not re.search('defined but not used|unused variable|set but not used', str(q))]
usual = 'Control *sender, const char *text, Link *helper, char *mine, char *line_, double zoom, double left, double top, int n, const Place *p, Form *form'
lines = [(n, l if n != 'snprintf' else 'char line[80]; ' + l, usual) for n, (a, s, l) in functions.items()] + [(n, l, usual) for n, (s, l) in fields.items()] + [(n, l, usual) for d in (I.FORM, I.PLACE) for n, (s, l) in d.items()] + [(n, l, usual + ', int x') for n, (s, l) in I.WORDS.items() if n not in ('return', 'break', 'continue', 'else', 'static', 'void', 'struct', 'Control')] + [(c, known.control(c, k, 'form1').example, usual) for c, k in names.items()]
with ThreadPoolExecutor(4) as ex:
    for name, code, found in ex.map(line, lines): ok(f'the line for {name}: {code} {found}', not found)
def first(before, after=''): n, h = known.at(before, after); return (n, h[0].shown if h else '')
F = '#include "form1.h"\nvoid slider1_changed(Control *sender)\n{\n\t'
for before, want in ((F + 'set_te', (6, 'set_text(c, ...)')), (F + 'toa', (3, 'toast(...)')), (F + 'slid', (4, 'slider1')), (F + 'slider1->', (0, 'value')), (F + 'sender->v', (1, 'value')), (F + 'form2->ti', (2, 'title')), (F + 'button1->tex', (3, 'text')), ('#include "fo', (2, 'form1.h')), (F + 'draw_icon("hea', (3, 'heart')), (F + 'toast("set_te', (0, '')), (F + '// set_te', (0, '')), (F + 'x', (0, '')), (F + '12', (0, '')), ('static int twice(int n) { return n * 2; }\n' + F + 'twi', (3, 'twice(int n)')), ('static void moved(const Place *p)\n{\n\tp->l', (1, 'lat')), (F + 'text', (4, 'textbox1')), (F + 'musi', (0, ''))):
    got = first(before); ok(f'{before[-24:]!r} offers {got}, not {want}', got == want or want[1] == '' and got[1] == '')
ok('a later part of the name', 'set_text' in [h.name for h in known.at(F + 'text')[1]])
for before, want in ((F + 'set_text(', ('set_text', 0)), (F + 'set_text(label1, "a, (b", ', ('set_text', 2)), (F + 'toast("%s", format_text(', ('format_text', 0)), (F + 'draw_box(0, abs(3), ', ('draw_box', 2)), (F + 'toast("x");', None), (F + 'if (', None)):
    got = known.call(before); ok(f'arguments of {before[-20:]!r}: {got and (got[0].name, got[1])}', (got and (got[0].name, got[1])) == want)
for p in pages:
    if p.kind: ns = H.names(p, functions, fields); ok(f'{p.kind} in the code: {ns}', ns and all(len(a) < 48 and b for a, b in ns) and (not P.KINDS[p.kind][3] or ns[0][0] == f'{p.kind}1_{P.KINDS[p.kind][3][0]}'))
tips = [H.tip(p) for p in pages if p.kind]; ok('short tips', all(5 < len(a) < 240 and b.count('\n') < 9 for a, b in tips) or print([(a, b) for a, b in tips if len(a) >= 240 or b.count('\n') > 8]))
ok('names C has already', P.name_problem('log2') and not P.name_problem('clock_label') and {'log1', 'log3'} <= set(names))
web = H.web(); ok('the web page', web.count('<section') == len(pages) and '```' not in web and '**' not in re.sub(r'<pre>.*?</pre>', '', web, flags=re.S))
print(len(pages), 'pages,', len(jobs), 'demos'); print(n, 'checks,', bad, 'failed')

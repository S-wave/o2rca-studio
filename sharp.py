"""The help's examples, which are written in C, said in C#. in_sharp() gives None when it cannot: nothing is shown that the translator would not take."""
import functools, re
import cs, project as P

FIELD = {'size': 'FontSize', 'shade': 'Brightness', 'min': 'Minimum', 'max': 'Maximum', 'sub': 'SmallText', 'w': 'Width', 'h': 'Height'}


def pascal(n):
    return ''.join(w[:1].upper() + w[1:] for w in n.split('_'))


def parts(s):
    """What stands between the commas."""
    out, deep, q, one = [], 0, '', ''
    for i, c in enumerate(s):
        if q:
            q = '' if c == q and s[i - 1] != '\\' else q
        elif c in '"\'':
            q = c
        deep += 0 if q else (c in '([{') - (c in ')]}')
        if c == ',' and not deep and not q:
            out.append(one.strip())
            one = ''
        else:
            one += c
    return out + ([one.strip()] if one.strip() else [])


def said(args):
    """printf's text and values as one C# text."""
    if len(args) == 1 and args[0][:1] != '"':
        return args[0]
    if not args or not re.fullmatch(r'"(?:[^"\\]|\\.)*"', args[0]):
        raise ValueError
    fmt, vals = args[0][1:-1], args[1:]
    if not vals:
        return '"' + fmt.replace('%%', '%') + '"'
    if fmt == '%s':
        return vals[0]
    def one(m):
        if m[0] == '%%':
            return '%'
        v = vals.pop(0)
        if '"' in v or '?' in v or ':' in v:
            v = f'({v})'
        look = f':F{m[2][1:]}' if m[2] and m[3] == 'f' else ':' + '0' * int(m[1][1:]) if m[1][:1] == '0' else ''
        return '{' + v + look + '}'
    s = re.sub(r'%(0?\d*)(\.\d)?(?:l|ll)?([dfsc%])', one, fmt.replace('{', '{{').replace('}', '}}'))
    if vals:
        raise ValueError
    return f'$"{s}"'


def calls(code):
    """Every call, the inner ones first."""
    i = 0
    while m := re.compile(r'"(?:[^"\\]|\\.)*"|//[^\n]*|\b([a-z][a-z0-9_]*)\(').search(code, i):
        if not m[1] or m[1] in ('if', 'for', 'while', 'switch', 'return', 'sizeof') or re.search(r'\b(?:void|int|double|string|bool)\s+$', code[:m.start()]):
            i = m.end()
            continue
        j, deep, q = m.end(), 1, ''
        while deep:
            c = code[j]
            q = ('' if c == q and code[j - 1] != '\\' else q) if q else c if c in '"\'' else ''
            deep += 0 if q else (c == '(') - (c == ')')
            j += 1
        new = call(m[1], parts(calls(code[m.end():j - 1])))
        code, i = code[:m.start()] + new + code[j:], m.start() + len(new)
    return code


def call(n, a):
    f = cs.functions().get(cs.low(n)) if n != 'printf' else None
    if f and f[3]:
        k = len(f[2]) - 1
        a = [*a[:k], said(a[k:])]
    if n == 'printf':
        t = said(a)
        return f'Console.WriteLine({t[:-3]}")' if t.endswith('\\n"') else f'Console.Write({t})'
    if n in ('set_text', 'set_sub', 'set_title', 'set_picture'):
        return f'{a[0]}.{ {"set_text": "Text", "set_sub": "SmallText", "set_title": "Title", "set_picture": "Picture"}[n]} = {a[1]}'
    if n == 'set_face':
        return f'{a[0]}.SetMood({a[1]})'
    if n == 'list_add':
        return f'{a[0]}.Items.Add({a[1]})'
    if n == 'list_clear':
        return f'{a[0]}.Items.Clear()'
    if n == 'list_text':
        return f'{a[0]}.Items[{a[1]}]'
    if n == 'show_form':
        return f'{a[0]}.Show()'
    if n == 'close_form':
        return 'Close()'
    if n in ('atoi', 'atof'):
        return f'{"int" if n == "atoi" else "double"}.Parse({a[0]})'
    if n == 'format_text':
        return said(a) if not a[0].startswith('$') else a[0]
    if n in cs.Unit.MATH.values() and n:
        return f'Math.{next(k for k, v in cs.Unit.MATH.items() if v == n)}({", ".join(a)})'
    if f and f[2][:1] == ['Control'] and a:
        m = n
        for w in ('list_', 'chart_', 'bar_', 'chat_', 'log_'):
            m = m.removeprefix(w)
        return f'{a[0]}.{pascal(m)}({", ".join(a[1:])})'
    if f:
        yes = [i for i, t in enumerate(f[2]) if t == 'string']
        return f'{pascal(n)}({", ".join("null" if x == "NULL" and i in yes else x for i, x in enumerate(a))})'
    return f'{n}({", ".join(a)})'


@functools.lru_cache(None)
def hand():
    """help/by-hand.cs: the few that are said quite differently in C#. Between two //// lines: how the one in C begins, up to its first {."""
    p = (P.HERE / 'help/by-hand.cs').read_text().split('////\n')[1:]
    return {a.strip(): b.strip() for a, b in zip(p[::2], p[1::2])}


@functools.lru_cache(None)
def in_sharp(code):
    if (by_hand := hand().get(code.strip().split('\n{')[0])) and takes(by_hand):
        shown_as[by_hand] = code
        return by_hand
    try:
        s = re.sub(r'^#include .*\n+', '', code, flags=re.M)
        s = re.sub(r'[ \t]*/\*\s*(.*?)\s*\*/[ \t]*(?=\n|$)', lambda m: ('   ' if m.start() and s[m.start() - 1] != '\n' else '') + '// ' + m[1], s)
        s = re.sub(r'\bconst char \*\s*', 'string ', s)
        s = re.sub(r'\b(Control|Form|Link) \*\s*', r'\1 ', s).replace('const Place *', 'Place ').replace('NULL', 'null')
        s = re.sub(r'\bstatic (?=\w)', '', s)
        s = re.sub(r'\bColour\b', 'int', s)
        s = re.sub(r'\bint ok\b', 'bool ok', s)
        s = re.sub(r'\b(int|double) (\w+)\[\] = ', r'\1[] \2 = ', s)
        s = re.sub(r'\brand\(\) % (\w+)', r'new Random().Next(\1)', s)
        s = re.sub(r'for \(int i = 0; i < form->count; i\+\+\)\n(\t+)form->controls\[i\]->', r'foreach (Control c in Controls)\n\1c->', s)
        s = re.sub(r'!\*(\w+(?:->\w+)?)', r'\1 == ""', s)
        s = re.sub(r'\*(\w+->text)\b(?=\)| &&| \|\|)', r'\1 != ""', s)
        s = calls(s)
        for n in re.findall(r'^Link (\w+)', s, re.M):
            s = re.sub(rf'\bif \((!?){n}\)', lambda m: f'if ({n} {"==" if m[1] else "!="} null)', s)
        for n in re.findall(r'^double (\w+);', s, re.M):
            s = s.replace(f'if ({n})', f'if ({n} != 0)')
        yes = '|'.join(cs.YES_FIELDS)
        s = re.sub(rf'->({yes}) = ([01]);', lambda m: f'->{m[1]} = {"true" if m[2] == "1" else "false"};', s)
        s = re.sub(r'->(\w+)', lambda m: '.' + FIELD.get(m[1], pascal(m[1])), s)
        s = re.sub(r'\b(int|double) (\w+)\[([\w ]+)\];', r'\1[] \2 = new \1[\3];', s)
        if takes(s):
            shown_as[s] = code
            return s
        return None
    except (ValueError, IndexError, StopIteration):
        return None


def in_c(code):
    """The help's own C for what its window shows in C#."""
    if code in shown_as:
        return shown_as[code]
    return None if re.search(r'\.[A-Z]\w+|\$"|\b(?:string|bool|class) |\((?:Control|Form) \w', code) else code


shown_as = {}   # C# -> the C it was made from


class Everything:
    """A project with one of each control, never on the disk."""
    def __init__(self):
        self.forms = {n: P.Form(n) for n in ('form1', 'form2')}
        for k in P.KINDS:
            for f in self.forms.values():
                f.controls += [{'kind': k, 'name': f'{k}{i}', 'at': [0, 0, 1, 1], 'events': {e: f'{k}{i}_{e}' for e in P.KINDS[k][3]}} for i in (1, 2, 3) if not P.name_problem(f'{k}{i}')]
        self.forms['form1'].events = {'load': 'form1_load', 'close': 'form1_close'}


def takes(code):
    global one_of_each
    if 'one_of_each' not in globals():
        one_of_each = Everything()
    if not re.search(r'^(?!return|else)\w[\w<>\[\] ]* \w+\([^;]*\)\s*(\{.*|//.*)?$', code, re.M):
        code = 'void demo_()\n{\n' + code + '\n}\n'
    if not re.search(r'\bgot\(', code):
        code += '\nvoid got(bool ok, string text) { }\n'
    w = cs.World(one_of_each, {'form1': code})
    if not w.problems:
        w.units['form1'].c()
    takes.why = w.problems
    return not w.problems

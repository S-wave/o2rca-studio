"""The names in a project's code: where each is made, where it is used, what is only a comment or a text. No window in here.
It reads the code by its brackets, not by its grammar, so it also works in the middle of typing."""
import functools, re

WORDS = set('if else for foreach while do switch case default return break continue goto new throw try catch finally using lock in is as out ref await async yield static const public private protected internal readonly sealed abstract virtual override partial extern inline volatile unsigned signed void int long short char bool float double decimal byte sbyte uint ulong ushort object string var dynamic class struct interface enum union record namespace typedef sizeof typeof nameof this base null true false delegate event operator import def and or not None True False pass self lambda with elif except raise global'.split())
NOT_BEFORE = set('return new goto case else throw await is as break continue using import yield typeof sizeof select where orderby by on equals and or not when do'.split())
BEGINS = {'c': r'//|/\*|"|\'', 'cs': r'//|/\*|\$*"""|[$@]{0,2}"|\'', 'py': r'#|[A-Za-z]{0,2}(?:"""|\'\'\'|"|\')'}


def kind_of(name, sharp=False):
    return 'py' if name.endswith('.py') else 'cs' if name.endswith('.cs') or sharp else 'c'


def skip(text, i, begin, kind):
    """The comment or text that begins at i: where it ends, and the pieces of code inside of it, as in $"{here}"."""
    j, n = i + len(begin), len(text)
    line = lambda: (lambda e: n if e < 0 else e)(text.find('\n', j))
    if begin in ('//', '#'):
        return line(), []
    if begin == '/*':
        e = text.find('*/', j)
        return (n if e < 0 else e + 2), []
    q = begin.lstrip('$@') if kind == 'cs' else begin.lstrip('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ')
    long, filled, plain, holes = len(q) == 3, '$' in begin or kind == 'py' and 'f' in begin.lower()[:-len(q)], '@' in begin or kind == 'cs' and len(q) == 3, []
    while j < n:
        c = text[j]
        if text.startswith(q, j):
            if plain and not long and text.startswith('""', j):
                j += 2
                continue
            return j + len(q), holes
        if c == '\n' and not long and not plain:
            return j, holes
        if c == '\\' and not plain:
            j += 2
        elif c == '{' and filled and not text.startswith('{{', j):
            deep, k, shown = 0, j + 1, None
            while k < n and not (text[k] == '}' and not deep):
                if text[k] == '\n' and not long:
                    break
                if m := re.compile(BEGINS[kind]).match(text, k):
                    k = skip(text, k, m[0], kind)[0]
                    continue
                deep += (text[k] in '([{') - (text[k] in ')]}')
                if text[k] == ':' and not deep and shown is None and text[k + 1:k + 2] != ':':   # {price:F2}
                    shown = k
                k += 1
            holes.append((j + 1, shown or k))
            j = k + 1
        else:
            j += 2 if text.startswith('{{', j) else 1
    return n, holes


@functools.lru_cache(64)
def blanks(text, kind):
    """Every stretch that is a comment or a text, without the code inside."""
    out, i, find = [], 0, re.compile(BEGINS[kind])
    while m := find.search(text, i):
        e, holes = skip(text, m.start(), m[0], kind)
        at = m.start()
        for a, z in holes:
            out.append((at, a))
            out += [(a + x, a + y) for x, y in blanks(text[a:z], kind)]
            at = z
        out.append((at, e))
        i = max(e, m.end())
    return tuple(out)


@functools.lru_cache(64)
def mask(text, kind):
    """The same text, as long as before, with comments and texts blank."""
    out, at = [], 0
    for a, z in blanks(text, kind):
        out += [text[at:a], re.sub(r'[^\n]', ' ', text[a:z])]
        at = z
    return ''.join(out) + text[at:]


def used(text, name, kind):
    """Where a name stands as a name, not inside a comment or a text."""
    return [m.start() for m in re.finditer(rf'(?<!\w){re.escape(name)}(?!\w)', mask(text, kind))]


def word_at(text, i):
    a = z = i
    while a and (text[a - 1].isalnum() or text[a - 1] == '_'):
        a -= 1
    while z < len(text) and (text[z].isalnum() or text[z] == '_'):
        z += 1
    return (text[a:z], a) if a < z and not text[a].isdigit() else ('', i)


class Made:
    """Something with a name of its own: what it is, where the name stands, from where to where it goes, and which class it is in."""
    def __init__(self, name, what, at, start, end, inside=None, only_said=False):
        self.name, self.what, self.at, self.start, self.end, self.inside, self.only_said = name, what, at, start, end, inside, only_said

    def __repr__(self):
        return f'{self.what} {self.inside + "." if self.inside else ""}{self.name}'


@functools.lru_cache(64)
def made(text, kind):
    """All that is made outside of functions: functions, classes and what is in them, variables, #defines."""
    m, out = mask(text, kind), []
    if kind == 'py':
        rows = [(d.end(1) - d.start(1), d) for d in re.finditer(r'^([ \t]*)(?:async )?(def|class)\s+(\w+)|^(\w+)\s*(?::[^=\n]+)?=(?!=)', m, re.M) if d[3] or d[4]]
        for n, (deep, d) in enumerate(rows):
            nxt = next((e.start() for k, e in rows[n + 1:] if k <= deep), len(text))
            inside = next((o.name for o in reversed(out) if o.what == 'class' and o.start < d.start() < o.end), None) if deep else None
            out.append(Made(d[3] or d[4], {'def': 'function', 'class': 'class'}.get(d[2], 'variable'), d.start(3) if d[3] else d.start(4), d.start(), nxt if d[3] else d.end(), inside))
        return out

    def hidden(x):
        if d := re.match(r'\s*#\s*define\s+(\w+)', x[0]):
            out.append(Made(d[1], '#define', x.start() + d.start(1), x.start(), x.end()))
        return re.sub(r'[^\n]', ' ', x[0])
    m = re.sub(r'^[ \t]*#(?:\\\n|[^\n])*', hidden, m, flags=re.M)

    def add(name, what, at, start, inside, only_said=False):
        out.append(Made(name, what, at, start, len(text), inside, only_said))
        return out[-1]

    def head(start, end, how, inside, more):
        """What stands before a { ; = or => and is not inside of a function."""
        h = m[start:end]
        while a := re.match(r'(\s*)(\[[^\]]*\])', h):   # [DllImport(...)]
            h = a[1] + ' ' * len(a[2]) + h[a.end():]
        first = re.match(r'\s*(\w*)', h)[1]
        if not h.strip() or first in ('using', 'return', 'goto', 'import', 'if', 'for', 'while', 'switch', 'do', 'else'):
            return None
        if how == '{' and (t := re.search(r'\b(class|struct|interface|enum|union|record|namespace)\s+([A-Za-z_][\w.]*)[^()=]*$', h)):
            return add(t[2], t[1], start + t.start(2), start, inside)
        if how == '{' and re.search(r'\b(struct|enum|union|typedef|extern)\b[^()=]*$', h):
            return add('', first, start, start, inside)
        if (f := re.search(r'\(\s*\*\s*(\w+)\s*(?:\[[^\]]*\]\s*)?\)\s*\(', h)) and '(' not in h[:f.start()]:   # void (*done)(int)
            return add(f[1], 'type' if first == 'typedef' else 'variable', start + f.start(1), start, inside)
        if (f := re.search(r'(\w+)\s*(?:<[\w\s,]*>)?\s*\((.*)\)[^()]*(?::\s*(?:base|this)\s*\(.*\)\s*)?$', h, re.S)) and how in ('{', '=>', ';') and f[1] not in WORDS:
            typed = h[:f.start(1)].strip()
            if how == ';' and not typed:
                return None
            return add(f[1], 'method' if kind == 'cs' else 'function', start + f.start(1), start, inside, how == ';')
        if how in ('{', '=>'):
            p = re.search(r'[\w>\]?]\s+(\w+)\s*$', h) if kind == 'cs' else None
            return add(p[1], 'property', start + p.start(1), start, inside) if p and p[1] not in WORDS else None
        v = re.search(r'(?:^|[\s*&>\]?])(\w+)\s*(?:\[[^\]]*\]\s*)*(?::\s*\d+\s*)?$', h)
        if v and v[1] not in WORDS and not v[1].isdigit() and (more or h[:v.start(1)].strip()):
            return add(v[1], 'type' if first == 'typedef' or more == 'typedef' else 'variable', start + v.start(1), start, inside)

    stack, at, value, more, last = [], 0, False, '', None
    for t in re.finditer(r'=>|==|<=|>=|!=|[{}();=,\[\]]', m):
        s, i = t[0], t.start()
        free = not stack or stack[-1][0] == 'type'   # where things are made; else inside of a function or of ( )
        inside = next((d.name for w, d in reversed(stack) if w == 'type' and d and d.what != 'namespace' and d.name), None)
        if s in ('(', '['):
            stack.append(('(', None))
        elif s in (')', ']'):
            if stack and stack[-1][0] == '(':
                stack.pop()
        elif s == '{':
            d = head(at, i, '{', inside, more) if free and not value else None
            stack.append(('type' if free and not value and (d and d.what in ('class', 'struct', 'interface', 'union', 'record', 'namespace', 'typedef', 'extern') or not d and not m[at:i].strip()) else 'enum' if d and d.what == 'enum' else 'code', d))
            if stack[-1][0] == 'type':
                at, more = t.end(), ''
        elif s == '}':
            while stack and stack[-1][0] == '(':
                stack.pop()
            w, d = stack.pop() if stack else ('', None)
            if d:
                d.end = t.end()
                if w == 'enum':
                    b = m.index('{', d.at if d.name else d.start) + 1
                    for e in re.finditer(r'(?:^|,)\s*([A-Za-z_]\w*)', m[b:i]):
                        out.append(Made(e[1], 'value', b + e.start(1), b + e.start(1), b + e.end(1), d.name or None))
            if (not stack or stack[-1][0] == 'type') and not value:
                at, more = t.end(), (re.match(r'\s*(\w*)', m[d.start:])[1] or 'x') if d and w in ('type', 'enum') and kind == 'c' else ''
        elif free:
            if s == ';':
                if not value:
                    head(at, i, ';', inside, more)
                if last:
                    last.end = t.end()
                at, value, more, last = t.end(), False, '', None
            elif s in ('=', '=>') and not value:
                last, value = head(at, i, s, inside, more), True
            elif s == ',' and (value or m.count('<', at, i) <= m.count('>', at, i)):
                if not value:
                    head(at, i, ',', inside, more)
                at, value, more = t.end(), False, more or 'x'
    for d in out:   # a comment above does not belong to it
        d.start += len(re.match(r'\s*', m[d.start:d.at])[0])
    return [d for d in out if d.name]


def around(text, kind, i):
    """The function that i is in, or None."""
    return next((d for d in reversed(made(text, kind)) if d.what in ('method', 'function', 'property') and not d.only_said and d.start <= i <= d.end and '{' in text[d.start:d.end] + '{'), None)


def local(text, kind, name, f, i):
    """Where a name is made inside of the function f: the last place before i, or -1."""
    m, best = mask(text, kind)[f.start:f.end], -1
    for x in re.finditer(rf'(?<![\w.]){re.escape(name)}(?!\w)', m):
        s, e = x.start(), x.end()
        before, after = m[max(0, s - 300):s], m[e:e + 200]
        if before.endswith('->') or s + f.start == f.at:
            continue
        word = re.search(r'(\w+)(?:<[^;(){}]*>)?(?:\[[\s,]*\])*\??[\s*&]+$', before)
        a_type = word and word[1] not in NOT_BEFORE and not word[1].isdigit() and (re.match(r'\s*(?:=(?!=)|[;,)\[:]|in\b|$)', after) or re.search(r'\b(?:is|out|case|not)\s+[\w.<>\[\]?]+\s+$', before))
        arrow = re.match(r'\s*=>', after) and not re.search(r'[\w)\]]\s*$', before) or re.match(r'[\w\s,]*\)\s*=>', after) and re.search(r'\([\w\s,]*$', before)
        taken = re.search(r'\bvar\s*\([\w\s,]*$', before)
        said = re.split(r'[;{}]', before)[-1]
        flat = re.sub(r'\([^()]*\)|\{[^{}]*\}', '', said)
        too = flat.rstrip().endswith(',') and flat.count('(') == flat.count(')') and re.match(r'\s*(?:const\s+|static\s+)*(?!return\b)[\w.]+(?:<.*?>)?(?:\[,*\])*\??[\s*]+\w+\s*[=,\[]', flat) and re.match(r'\s*[=;,\[]', after)
        python = kind == 'py' and (re.match(r'\s*=(?!=)', after) or re.search(r'\b(?:for|as)\s+$', before) or re.match(r'\s*[,):=]', after) and s < m.find(':'))
        if a_type or arrow or taken or too or python:
            if best < 0 or s + f.start <= i:
                best = s + f.start
            if s + f.start > i:
                break
    return best


def closed(text, kind, i):
    """The { that a } at i belongs to, or -1."""
    m, deep = mask(text, kind), 0
    for j in range(i - 1, -1, -1):
        if m[j] == '}':
            deep += 1
        elif m[j] == '{':
            if not deep:
                return j
            deep -= 1
    return -1


HEAD = re.compile(r'\s*(?:(?:\}\s*)?(?:else\s+)?(?:if|for|foreach|while|using|lock|switch|catch)\b.*\)|(?:\}\s*)?else|do|try|finally)\s*$')


def tidy(text, kind, first=0, last=10 ** 9):
    """Every line from first to last as far in as its brackets say. Only the space at both ends of a line changes."""
    m, spans, lines, out, stack, deeper, at, open_ = mask(text, kind), blanks(text, kind), text.split('\n'), [], [], 0, 0, False
    inside = {n for a, z in spans for n in range(text.count('\n', 0, a) + 1, text.count('\n', 0, z) + 1)}   # goes on from the line before: a long comment or text
    macro = False
    for n, l in enumerate(lines):
        code = m[at:at + len(l)]
        bare = code.strip()
        if n in inside or macro or bare.startswith('#'):
            out.append(l)
            macro = (macro or bare.startswith('#')) and l.endswith('\\')
        elif not l.strip():
            out.append('' if first <= n <= last else l)
        else:
            closers = len(re.match(r'[)\]}]*', re.sub(r'\s', '', bare) if bare[:1] in ')]}' else '')[0])
            left = stack[:len(stack) - closers] if closers else stack
            deep = sum(2 if x == 'switch' else 1 for x in left if x != '(')
            if left and left[-1] == 'switch' and re.match(r'(?:case\b|default\s*:)', bare) and not closers:
                deep -= 1
            if closers:
                deep = sum(2 if x == 'switch' else 1 for x in left if x != '(')
            elif bare[:1] == '{':
                deep += max(0, deeper - 1)
            elif left and left[-1] == '(':
                deep += 1
            else:
                deep += deeper or open_
            out.append('\t' * deep + l.strip() if first <= n <= last else l)
        for c in re.finditer(r'[(){}\[\]]', code if not bare.startswith('#') else ''):
            if c[0] in '([':
                stack.append('(')
            elif c[0] == '{':
                stack.append('switch' if re.search(r'\bswitch\s*\([^{}]*\)\s*$', m[max(0, at + c.start() - 400):at + c.start()]) else '{')
            elif stack:
                stack.pop()
        if bare and not bare.startswith('#'):
            top = not stack or stack[-1] != '('
            deeper = (deeper + 1 if HEAD.match(bare) else 0) if top else deeper
            open_ = bool(top and not deeper and not re.search(r'[;{}:,\]]$', bare) and not bare.endswith('=>'))
        at += len(l) + 1
    return '\n'.join(out)

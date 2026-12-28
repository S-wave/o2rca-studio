"""C# to plain C. form1.cs becomes form1.c, which is built like one written by hand. No .NET anywhere.
read() cuts the text into words and builds a tree, Unit writes the C and knows every type on the way. #line keeps the lines of the .cs,
so what gcc, the debugger and a crash report say points there. Names of controls' parts and of functions come from project.KINDS and o2app.h:
a new control or function there is known here without a word about it."""
import functools, re
import project as P

MARK = '/* Written by O²RCA Studio from '


class Bad(Exception):
    def __init__(self, at, text):
        self.at, self.text = at, text   # at: (line, column)


# ---- words
WORD = re.compile(r'''(?P<skip>\s+|//[^\n]*|/\*.*?\*/|\#[^\n]*)|(?P<str>@"(?:[^"]|"")*"|"(?:[^"\\\n]|\\.)*")|(?P<char>'(?:[^'\\\n]|\\u[0-9a-fA-F]{4}|\\.)')
|(?P<num>0[xX][0-9a-fA-F_]+[lL]?|(?:\d[\d_]*)?\.?\d[\d_]*(?:[eE][+-]?\d+)?[fFdDmMlL]?)|(?P<id>@?[^\W\d]\w*)|(?P<op>\?\?=|<<=|=>|\?\?|\?\.|&&|\|\||\+\+|--|[-+*/%&|^=!<>]=|<<|[-+*/%&|^~!<>=?:;,.(){}\[\]])''', re.S | re.X)
KEY = set('''if else while do for foreach in switch case default break continue return new null true false this class enum struct static public private protected internal readonly const
partial void var using namespace out ref try catch finally throw interface abstract virtual override async await delegate event base is as goto lock yield sealed extern params'''.split())
NOT_YET = {'goto': 'goto', 'lock': 'lock', 'yield': 'yield'}
WORDS = 'public private protected internal readonly partial sealed override virtual abstract static const async event extern new'.split()
BASIC = {'int': 'int', 'long': 'long', 'double': 'double', 'float': 'double', 'decimal': 'double', 'bool': 'bool', 'string': 'string', 'String': 'string', 'char': 'char', 'byte': 'byte', 'void': 'void', 'object': 'object', 'Object': 'object'}
SMALL = 'sbyte short ushort uint ulong'.split()
OWN = {'List', 'Dictionary', 'Func', 'Action', 'Predicate', 'Comparison', 'EventHandler', 'Task', 'IEnumerable', 'IList', 'ICollection', 'IReadOnlyList', 'IReadOnlyCollection', 'KeyValuePair', 'Nullable', 'DateTime', 'TimeSpan', 'Random', 'Mood', 'Control', 'Form', 'Link', 'Place'}


def dollar(text, i):
    """$"...{code:how}...": where it ends, and its parts: a text, or (code, how, where it is)."""
    start, raw, out, one = i, '@' in text[i:i + 2], [], ''
    i = text.index('"', i) + 1
    while i < len(text):
        c = text[i]
        if c == '"' and not (raw and text[i + 1:i + 2] == '"'):
            return i + 1, out + [one] * bool(one)
        if c == '\n' and not raw:
            return None
        if c == '\\' and not raw:
            one += unescape(text[i:i + 6]) [:1] if text[i + 1:i + 2] == 'u' else unescape(text[i:i + 2])
            i += 6 if text[i + 1:i + 2] == 'u' else 2
        elif text[i:i + 2] in ('{{', '}}', '""'):
            one += c
            i += 2
        elif c == '{':
            k, deep, asks, how = i + 1, 0, 0, None
            while k < len(text):
                c = text[k]
                if c in '"\'' or c == '$' and text[k + 1:k + 2] == '"':
                    m = dollar(text, k) if c == '$' else WORD.match(text, k)
                    if not m:
                        return None
                    k = m[0] if c == '$' else m.end()
                    continue
                if c == '}' and not deep or c == '\n' and not raw:
                    break
                deep += (c in '([{') - (c in ')]}')
                asks += (c == '?' and not deep and text[k + 1] not in '.?' and text[k - 1] != '?') - (c == ':' and not deep and asks > 0)
                if c == ':' and not deep and not asks and '?' not in re.sub(r'\?[.?]', '', re.sub(r'"[^"]*"|\([^()]*\)', '', text[i + 1:k])):
                    how = k
                    k = text.find('}', k)
                    break
                k += 1
            if k < 0 or text[k:k + 1] != '}':
                return None
            out += [one] * bool(one) + [(text[i + 1:how or k], text[how + 1:k] if how else '', i + 1 - start)]
            one, i = '', k + 1
        else:
            one += c
            i += 1


def split(text):
    out, i, line, start = [], 0, 1, 0
    while i < len(text):
        m = WORD.match(text, i)
        at = line, i - start + 1
        if text[i:i + 2] == '$"' or text[i:i + 3] in ('$@"', '@$"'):
            if not (d := dollar(text, i)):
                raise Bad(at, 'this text has no closing "')
            out.append(('dstr', d[1], at))
            if n := text[i:d[0]].count('\n'):
                line, start = line + n, text.rindex('\n', 0, d[0]) + 1
            i = d[0]
            continue
        if not m:
            raise Bad(at, 'this text has no closing "' if text[i] in '"$@' else "a letter in '...' is exactly one" if text[i] == "'" else f'{text[i]} means nothing here')
        if m.lastgroup != 'skip':
            k, v = m.lastgroup, m[0]
            out.append((('key' if v in KEY else 'id') if k == 'id' else k, v.lstrip('@') if k == 'id' else v, at))
        if n := m[0].count('\n'):
            line, start = line + n, i + m[0].rfind('\n') + 1
        i = m.end()
    out.append(('end', '', (line, i - start + 1)))
    return out


ESC = {'n': '\n', 't': '\t', 'r': '\r', '0': '\0', '"': '"', "'": "'", '\\': '\\', 'a': '\a', 'b': '\b'}


def unescape(s):
    return re.sub(r'\\(u[0-9a-fA-F]{4}|.)', lambda m: chr(int(m[1][1:], 16)) if len(m[1]) == 5 else ESC.get(m[1], m[1]), s, flags=re.S)


def c_text(s):
    return '"' + ''.join('\\' + c if c in '"\\' else '\\n' if c == '\n' else f'\\{ord(c):03o}' if ord(c) < 32 else c for c in s).replace('??', '?\\?') + '"'


DECLARES = r'\b(?:class|enum|struct|interface)\s+(\w+)|\bdelegate\s+[^;(]*?(\w+)\s*(?:<[^>]*>)?\('


# ---- the tree: ('what', (line, column), ...)
class Reader:
    def __init__(self, text, classes=()):
        self.t, self.i, self.known = split(text), 0, set(classes) | OWN | {m[1] for m in re.finditer(DECLARES, text)}

    kind = property(lambda s: s.t[s.i][0])
    v = property(lambda s: s.t[s.i][1])
    at = property(lambda s: s.t[s.i][2])

    def peek(self, n=1):
        return self.t[min(self.i + n, len(self.t) - 1)]

    def is_(self, *vs):
        return self.v in vs and self.kind in ('op', 'key')

    def take(self, *vs):
        if self.is_(*vs):
            self.i += 1
            return self.t[self.i - 1][1]

    def need(self, v):
        if not self.take(v):
            before = self.t[self.i - 1] if self.i else self.t[0]
            at = (before[2][0], before[2][1] + len(before[1])) if v in ';)]' else self.at
            raise Bad(at, f'{v} is missing' + (f' before {self.v}' if self.kind != 'end' else ' at the end'))

    def name(self):
        if self.kind != 'id':
            raise Bad(self.at, f'a name belongs here, not {self.v or "the end"}')
        self.i += 1
        return self.t[self.i - 1][1]

    def type(self, asked=False):
        """asked: after "is", where a ? is a question and not a part of the type."""
        at = self.at
        if self.kind == 'key' and self.v in ('void', 'var'):
            self.i += 1
            return self.t[self.i - 1][1]
        if self.is_('('):
            raise Bad(at, 'values in pairs, (int, string): not in Studio\'s C# yet. A small class does it')
        n = self.name()
        while self.is_('.') and self.peek()[0] == 'id':   # System.Random, Orcinus.Mood
            self.i += 1
            n = self.name()
        if n in SMALL:
            raise Bad(at, f'{n} is not there: use int, long, byte or double')
        t = BASIC.get(n, n)
        if self.is_('<'):
            self.i += 1
            args = [self.type()]
            while self.take(','):
                args.append(self.type())
            self.need('>')
            t = ('list', args[0]) if n == 'List' and len(args) == 1 else ('dict', *args) if n == 'Dictionary' and len(args) == 2 else ('gen', n, *args)
        if self.is_('*') and n.lower() == 'control':   # Control *sender, as in C
            self.i += 1
        while True:
            if not asked and self.take('?'):
                t = 'opt', t
            elif self.is_('[') and self.peek()[1] == ']':
                self.i += 2
                t = 'arr', t
            elif self.is_('[') and self.peek()[1] == ',' and self.peek(2)[1] == ']':
                self.i += 3
                t = 'grid', t
            else:
                return t

    def more_types(self):
        """<T, K> behind the name of something being made."""
        out = []
        if self.take('<'):
            while True:
                out.append(self.name())
                if not self.take(','):
                    break
            self.need('>')
            self.known |= set(out)
        return out

    def where(self):
        while self.kind == 'id' and self.v == 'where':   # what T can do is seen when it is used
            while not self.is_('{', '=>', ';') and self.kind != 'end':
                self.i += 1

    def declares(self):
        """Whether 'Type name' stands here."""
        i = self.i
        try:
            if self.kind != 'id' and not self.is_('var', 'void'):
                return False
            self.type()
            return self.kind == 'id' and self.peek()[1] in ('=', ';', ',', 'in', ')', '(')
        except Bad:
            return False
        finally:
            self.i = i

    def file(self):
        out = []
        while self.take('using'):
            while not self.take(';'):
                self.i += 1
                if self.kind == 'end':
                    raise Bad(self.at, '; is missing')
        while self.kind != 'end':
            if self.take('namespace'):
                self.type()
                if not self.take(';'):
                    self.need('{')
                    while not self.take('}'):
                        out.append(self.member())
            else:
                out.append(self.member())
        return out

    def member(self, inside='', face=False):
        while self.is_('['):   # [DllImport("...")] and the like
            while not self.take(']'):
                self.i += 1
                if self.kind == 'end':
                    raise Bad(self.at, '] is missing')
        words = set()
        while self.is_(*WORDS):
            words.add(self.v)
            self.i += 1
        at, static = self.at, bool(words & {'static', 'const'})
        if face:
            words.add('abstract')
        if self.kind == 'key' and self.v in NOT_YET:
            raise Bad(at, f'{NOT_YET[self.v]}: not in Studio\'s C# yet')
        if self.take('enum'):
            n, vs, last = self.name(), [], -1
            self.need('{')
            while not self.take('}'):
                k = self.name()
                if self.take('='):
                    minus = self.take('-')
                    last = int(self.v, 0) * (-1 if minus else 1)
                    self.i += 1
                else:
                    last += 1
                vs.append((k, last))
                if not self.is_('}'):
                    self.need(',')
            self.take(';')
            return 'enum', at, n, vs
        if self.take('delegate'):
            t, n, tps = self.type(), self.name(), self.more_types()
            p = self.params()
            self.need(';')
            return 'delegate', at, n, t, p, tps
        if kind := self.take('class', 'struct', 'interface'):
            n, tps, over = self.name(), self.more_types(), []
            if self.take(':'):
                over.append(self.type())
                while self.take(','):
                    over.append(self.type())
            self.where()
            self.need('{')
            ms = []
            while not self.take('}'):
                if self.kind == 'end':
                    raise Bad(at, f'{kind} {n} has no closing }}')
                ms.append(self.member(n, kind == 'interface'))
            self.take(';')
            return 'class', at, n, over, ms, words | {kind}, tps
        if inside and self.v == inside and self.peek()[1] == '(':
            self.i += 1
            p, first = self.params(), None
            if self.take(':'):
                who = self.take('base', 'this')
                if not who:
                    raise Bad(self.at, 'here belongs base(...) or this(...)')
                first = who, self.args(), at
            return 'func', at, inside, 'void', p, self.body(), False, words | {'makes'}, [], first
        t = self.type()
        n = self.name()
        tps = self.more_types()
        if self.is_('('):
            p = self.params()
            self.where()
            if words & {'abstract', 'extern'} and self.take(';'):
                return 'func', at, n, t, p, None, static, words, tps, None
            b = self.body()
            if 'async' in words:
                b = 'block', at, [('go', at, b)], b[3]
            return 'func', at, n, t, p, b, static, words, tps, None
        if self.take('=>'):
            e = self.expr()
            self.need(';')
            return 'prop', at, n, t, ('block', at, [('return', at, e)], self.at), None, static, words, None
        if self.take('{'):
            parts, auto = {}, True
            while not self.take('}'):
                while self.take(*WORDS):
                    pass
                which = next((w for w in ('get', 'set', 'init') if self.take_id(w)), None)
                if not which:
                    raise Bad(self.at, 'here belongs { get; set; }')
                if self.take(';'):
                    parts['set' if which == 'init' else which] = True
                elif self.take('=>'):
                    b_at, e, auto = self.at, self.expr(), False
                    self.need(';')
                    parts['set' if which == 'init' else which] = 'block', b_at, [('return' if which == 'get' else 'do_', b_at, e)], b_at
                else:
                    parts['set' if which == 'init' else which], auto = self.block(), False
            init = None
            if auto and self.take('='):
                init = self.expr_or_array()
                self.need(';')
            if auto and not words & {'virtual', 'override', 'abstract'}:
                return 'field', at, t, [(n, init)], static, words | {'auto'}
            if not auto and True in parts.values():
                raise Bad(at, f'{n}: either both, get and set, have their own {{ }}, or none')
            return 'prop', at, n, t, parts.get('get'), parts.get('set'), static, words, init
        more, first = [], self.expr_or_array() if self.take('=') else None
        while self.take(','):
            more.append((self.name(), self.expr_or_array() if self.take('=') else None))
        self.need(';')
        return 'field', at, t, [(n, first), *more], static, words

    def take_id(self, n):
        if self.kind == 'id' and self.v == n:
            self.i += 1
            return True

    def params(self):
        out = []
        self.need('(')
        while not self.take(')'):
            if out:
                self.need(',')
            how = self.take('out', 'ref', 'this', 'params') or ''
            at, t = self.at, self.type()
            out.append((self.name(), t, self.expr() if self.take('=') else None, at, how))
        return out

    def body(self):
        at = self.at
        if self.take('=>'):
            e = self.expr()
            self.need(';')
            return 'block', at, [('short', at, e)], at
        return self.block()

    def block(self):
        at, out = self.at, []
        self.need('{')
        while not self.is_('}'):
            if self.kind == 'end':
                raise Bad(at, 'this { has no closing }')
            out.append(self.statement())
        end = self.at
        self.i += 1
        return 'block', at, out, end

    def statement(self):
        at = self.at
        if self.kind == 'key' and self.v in NOT_YET:
            raise Bad(at, f'{NOT_YET[self.v]}: not in Studio\'s C# yet')
        if self.is_('{'):
            return self.block()
        if self.take(';'):
            return 'block', at, [], at
        if self.take('if', 'while'):
            word = self.t[self.i - 1][1]
            self.need('(')
            e = self.expr()
            self.need(')')
            a = self.statement()
            return (word, at, e, a) if word == 'while' else (word, at, e, a, self.statement() if self.take('else') else None)
        if self.take('do'):
            a = self.statement()
            self.need('while'), self.need('(')
            e = self.expr()
            self.need(')'), self.need(';')
            return 'do', at, e, a
        if self.take('for'):
            self.need('(')
            a = None if self.is_(';') else self.local() if self.declares() else self.several()
            self.need(';')
            e = None if self.is_(';') else self.expr()
            self.need(';')
            s = None if self.is_(')') else self.several()
            self.need(')')
            return 'for', at, a, e, s, self.statement()
        if self.take('foreach'):
            self.need('(')
            t, n = self.type(), self.name()
            self.need('in')
            e = self.expr()
            self.need(')')
            return 'foreach', at, t, n, e, self.statement()
        if self.take('switch'):
            self.need('(')
            e = self.expr()
            self.need(')'), self.need('{')
            parts = []
            while not self.take('}'):
                labels = []
                while self.is_('case', 'default'):
                    labels.append(None if self.take('default') else (self.take('case'), self.expr())[1])
                    self.need(':')
                if not labels:
                    raise Bad(self.at, 'case or default belongs here')
                b = []
                while not self.is_('case', 'default', '}'):
                    b.append(self.statement())
                if not b or b[-1][0] not in ('break', 'return', 'continue', 'throws') and not (b[-1][0] == 'block' and b[-1][2] and b[-1][2][-1][0] in ('break', 'return', 'continue', 'throws')):
                    raise Bad(self.at, 'break; is missing before this')
                parts.append((labels, b))
            return 'switch', at, e, parts
        if self.take('break', 'continue'):
            self.need(';')
            return self.t[self.i - 2][1], at
        if self.take('return'):
            e = None if self.is_(';') else self.expr()
            self.need(';')
            return 'return', at, e
        if self.take('try'):
            b, takes, last = self.block(), [], None
            while self.take('catch'):
                c_at, t, n, when = self.at, None, None, None
                if self.take('('):
                    t = self.type()
                    n = self.name() if self.kind == 'id' else None
                    self.need(')')
                if self.kind == 'id' and self.v == 'when':
                    self.i += 1
                    self.need('(')
                    when = self.expr()
                    self.need(')')
                takes.append((t, n, when, self.block(), c_at))
            if self.take('finally'):
                last = self.block()
            if not takes and not last:
                raise Bad(at, 'after try { } comes catch or finally')
            return 'try', at, b, takes, last
        if self.is_('using'):
            raise Bad(at, 'using inside a method: not in Studio\'s C# yet. try { } finally { } does the same')
        self.take('const')
        run = self.take('async') if self.is_('async') and self.peek()[0] in ('id', 'key') and self.peek()[1] != 'delegate' else None
        if self.declares():   # a method inside a method
            i, t, n = self.i, self.type(), self.name()
            tps = self.more_types() if self.is_('<') else []
            if self.is_('('):
                p = self.params()
                b = self.body()
                return 'inside', at, n, t, p, ('block', at, [('go', at, b)], b[3]) if run else b
            self.i = i
        s = self.local() if self.declares() else ('do_', at, self.expr())
        if s[0] == 'do_' and s[2][0] == 'throw':
            s = 'throws', at, s[2]
        self.need(';')
        return s

    def several(self):
        at, out = self.at, [self.expr()]
        while self.take(','):
            out.append(self.expr())
        return 'several', at, out

    def local(self):
        at, t, out = self.at, self.type(), []
        while True:
            a, n = self.at, self.name()
            out.append((n, self.expr_or_array() if self.take('=') else None, a))
            if not self.take(','):
                return 'local', at, t, out

    def expr_or_array(self):
        return ('newlist', self.at, None, self.braces()) if self.is_('{') else self.expr()

    def braces(self):
        out = []
        self.need('{')
        while not self.take('}'):
            out.append(self.expr_or_array())
            if not self.is_('}'):
                self.need(',')
        return out

    ORDER = [('??',), ('||',), ('&&',), ('|',), ('^',), ('&',), ('==', '!='), ('<', '>', '<=', '>='), ('<<', '>>'), ('+', '-'), ('*', '/', '%')]

    def expr(self):
        at = self.at
        run = self.is_('async')
        if run:
            self.i += 1
        if self.kind == 'id' and self.peek()[1] == '=>':
            n = self.name()
            self.i += 1
            return self.arrow(at, [n], [None], run)
        if self.is_('('):   # (a, b) => ..., (int a, int b) => ...
            j, deep = self.i, 0
            while self.t[j][0] != 'end':
                deep += (self.t[j][1] == '(') - (self.t[j][1] == ')')
                if not deep:
                    break
                j += 1
            if self.t[min(j + 1, len(self.t) - 1)][1] == '=>':
                names, types = [], []
                self.i += 1
                while not self.take(')'):
                    if names:
                        self.need(',')
                    types.append(None if self.peek()[1] in (',', ')') else self.type())
                    names.append(self.name())
                self.need('=>')
                return self.arrow(at, names, types, run)
        if run:
            raise Bad(at, 'async goes before a method or before (...) =>')
        if self.take('throw'):
            return 'throw', at, None if self.is_(';') else self.expr()
        a = self.binary(0)
        if self.take('?'):
            b = self.expr()
            self.need(':')
            return 'if?', at, a, b, self.expr()
        if self.kind == 'op' and self.v in ('=', '+=', '-=', '*=', '/=', '%=', '&=', '|=', '^=', '<<=', '??='):
            at, op = self.at, self.v
            self.i += 1
            return 'set', at, op[:-1], a, self.expr_or_array()
        return a

    def arrow(self, at, names, types, run):
        b = self.block() if self.is_('{') else ('block', at, [('short', at, self.expr())], at)
        return 'arrow', at, names, ('block', at, [('go', at, b)], b[3]) if run else b, types

    def binary(self, level):
        if level == len(self.ORDER):
            return self.unary()
        a = self.binary(level + 1)
        while True:
            op, at = self.v, self.at
            if self.kind == 'key' and op in ('is', 'as') and '<' in self.ORDER[level]:
                self.i += 1
                a = ('is', at, a, self.pattern()) if op == 'is' else ('as', at, a, self.type(True))
                continue
            if self.kind != 'op':
                break
            if op == '>' and self.peek()[1] == '>' and self.peek()[2] == (at[0], at[1] + 1):
                op = '>>'
            if op not in self.ORDER[level]:
                break
            self.i += 1 + (op == '>>')
            b = self.expr() if op == '??' and self.is_('throw') else self.binary(level if op == '??' else level + 1)
            a = 'two', at, op, a, b
        return a

    def pattern(self):
        """What stands behind is, and before => in a switch: null, 5, > 5, Song, Song s, not ..., ... or ..."""
        def one():
            at = self.at
            if self.take_id('not'):
                return 'not', at, one()
            if self.take_id('_'):
                return 'any', at
            if op := self.take('<', '>', '<=', '>='):
                return 'than', at, op, self.binary(8)
            if self.take('('):
                p = self.pattern()
                self.need(')')
                return p
            if self.take('var'):
                return 'type', at, None, self.name()
            if self.kind == 'id' and (self.v in BASIC or self.v in self.known or self.peek()[0] == 'id' and self.peek()[1] not in ('and', 'or', 'when')) and self.peek()[1] != '.':
                t = self.type(True)
                return 'type', at, t, self.name() if self.kind == 'id' and self.v not in ('and', 'or', 'when') else None
            return 'fixed', at, self.binary(8)
        p = one()
        while self.kind == 'id' and self.v in ('and', 'or'):
            w, at = self.v, self.at
            self.i += 1
            p = w, at, p, one()
        return p

    def unary(self):
        at = self.at
        if op := self.take('-', '+', '!', '~', '++', '--'):
            return ('step', at, op, self.unary(), True) if op in ('++', '--') else ('one', at, op, self.unary())
        if self.take('await'):
            return 'await', at, self.unary()
        if self.is_('(') and self.peek()[0] == 'id' and (self.peek()[1] in BASIC or self.peek()[1] in self.known or self.peek()[1] in SMALL):
            i = self.i
            self.i += 1
            try:
                t = self.type()
                if self.take(')') and (self.kind in ('id', 'num', 'str', 'char', 'dstr') or self.is_('(', 'this', 'new', 'true', 'false', 'null') or t in ('int', 'long', 'double', 'char', 'byte') and self.is_('-', '!', '~')):
                    return 'cast', at, t, self.unary()
            except Bad:
                if self.peek(0)[1] in SMALL:
                    raise
            self.i = i
        return self.after(self.simple())

    def after(self, a):
        while True:
            at = self.at
            if self.take('.'):
                a = 'dot', self.at, a, self.name()
            elif self.take('?.'):   # what follows is only done when there is something
                return 'maybe', at, a, self.after(('dot', self.at, ('hole', at), self.name()))
            elif self.take('['):
                i = [self.expr()]
                while self.take(','):
                    i.append(self.expr())
                a = 'at', at, a, i[0], *i[1:]
                self.need(']')
            elif self.is_('('):
                a = 'call', a[1], a, self.args(), []
            elif self.is_('<') and a[0] in ('name', 'dot') and (ts := self.of_types()):
                a = 'call', a[1], a, self.args(), ts
            elif self.is_('++', '--'):
                a = 'step', at, self.v, a, False
                self.i += 1
            elif self.is_('switch') and self.peek()[1] == '{':
                self.i += 2
                ways = []
                while not self.take('}'):
                    p, when = self.pattern(), None
                    if self.kind == 'id' and self.v == 'when':
                        self.i += 1
                        when = self.binary(0)
                    self.need('=>')
                    ways.append((p, when, self.expr()))
                    if not self.is_('}'):
                        self.need(',')
                a = 'choose', at, a, ways
            else:
                return a

    def of_types(self):
        """<int, string> right before ( : the types a method is called with."""
        i = self.i
        try:
            self.i += 1
            out = [self.type()]
            while self.take(','):
                out.append(self.type())
            self.need('>')
            if self.is_('('):
                return out
        except Bad:
            pass
        self.i = i

    def args(self):
        out = []
        self.need('(')
        while not self.take(')'):
            if out:
                self.need(',')
            if self.take('out'):
                at, t = self.at, None
                if self.declares():
                    t = self.type()
                out.append(('out', at, t, self.name()))
            elif self.take('ref'):
                out.append(('ref', self.at, self.expr()))
            elif self.kind == 'id' and self.peek()[1] == ':':
                at, n = self.at, self.name()
                self.i += 1
                out.append(('named', at, n, self.expr()))
            else:
                out.append(self.expr())
        return out

    def simple(self):
        k, v, at = self.t[self.i]
        if k == 'num':
            self.i += 1
            n = v.replace('_', '')
            if n[:2].lower() == '0x':
                return 'num', at, 'long' if n[-1] in 'lL' or int(n.rstrip('lL'), 16) > 0x7fffffff else 'int', n.rstrip('lL')
            if re.search(r'[.eEfFdDmM]', n):
                n = n.rstrip('fFdDmM')
                return 'num', at, 'double', n if re.search('[.eE]', n) else n + '.0'
            return 'num', at, 'long' if n[-1] in 'lL' or int(n) > 0x7fffffff else 'int', str(int(n.rstrip('lL')))
        if k == 'str':
            self.i += 1
            return 'str', at, v[2:-1].replace('""', '"') if v[0] == '@' else unescape(v[1:-1])
        if k == 'char':
            self.i += 1
            return 'char', at, ord(unescape(v[1:-1]))
        if k == 'dstr':
            self.i += 1
            parts = []
            for p in v:
                if isinstance(p, str):
                    parts.append(('str', at, p))
                    continue
                r = Reader(p[0], self.known)
                r.t = [(a, b, (at[0], at[1] + p[2] + c[1] - 1)) for a, b, c in r.t]
                e = r.expr()
                if r.kind != 'end':
                    raise Bad(at, f'{{{p[0]}}} is not one value')
                parts.append(('shown', at, e, p[1]))
            return 'joined', at, parts
        if k == 'id':
            self.i += 1
            return 'name', at, v
        if self.take('true', 'false'):
            return 'bool', at, int(v == 'true')
        if self.take('null'):
            return 'null', at
        if self.take('this'):
            return 'this', at
        if self.take('base'):
            return 'base', at
        if self.take('default'):
            t = None
            if self.take('('):
                t = self.type()
                self.need(')')
            return 'default', at, t
        if self.take('('):
            e = self.expr()
            self.need(')')
            return e
        if self.take('new'):
            if self.take('['):
                self.need(']')
                return 'newlist', at, None, self.braces()
            t = None if self.is_('(') else self.type()
            if self.is_('['):
                self.i += 1
                n = self.expr()
                if self.take(','):
                    m = self.expr()
                    self.need(']')
                    return 'newgrid', at, t, n, m
                self.need(']')
                while self.is_('[') and self.peek()[1] == ']':
                    self.i += 2
                    t = 'arr', t
                return ('newlist', at, ('arr', t), self.braces()) if self.is_('{') else ('newarr', at, t, n)
            if t and self.is_('{') and t[0] in ('arr', 'list'):
                return 'newlist', at, t, self.braces()
            args = self.args() if self.is_('(') else []
            sets = None
            if self.is_('{'):
                if t and t[0] in ('list', 'gen') and self.peek()[1] != '}' and self.peek(2)[1] != '=':
                    return 'newlist', at, t, self.braces()
                self.i += 1
                sets = []
                while not self.take('}'):
                    if self.take('['):
                        key = self.expr()
                        self.need(']')
                    else:
                        key = self.name()
                    self.need('=')
                    sets.append((key, self.expr_or_array()))
                    if not self.is_('}'):
                        self.need(',')
            return 'new', at, t, args, sets
        if k == 'key' and v in NOT_YET:
            raise Bad(at, f'{NOT_YET[v]}: not in Studio\'s C# yet')
        raise Bad(at, f'a value is missing before {v}' if v else 'a value is missing at the end')


# ---- what Studio's own controls and functions are called
def low(s):
    return s.replace('_', '').lower()


SAYS_YES = {'draw_picture', 'mark_of', 'app_visible', 'write_file', 'link_open', 'sound_playing'}
YES_FIELDS = {'visible', 'enabled', 'checked', 'filled', 'multiline', 'held', 'touch_down', 'touch2_down'}
PREFIX = {'bars': 'bar', 'chart': 'chart', 'wave': 'chart', 'chat': 'chat', 'log': 'log'}
BY_NAME = {low(v[0]): k for k, v in P.KINDS.items()}


@functools.lru_cache(None)
def functions():
    """Every function of o2app.h: low name -> (its C name, what it gives, [what it takes], ends in a text with printf's places)."""
    text = re.sub(r'/\*.*?\*/', '', (P.RUNTIME / 'o2app.h').read_text(), flags=re.S).replace('typedef void (*Answer)(int ok, const char *text);', '').replace('Answer done', 'void (*done)(int ok, const char *text)')
    out = {}
    for gives, n, takes in re.findall(r'^(?:static inline )?((?:const )?\w+ \*?)(\w+)\(((?:[^()]|\([^()]*\))*)\)', re.sub(r'(; )(?=void |int |double )', ';\n', text), re.M):
        args, deep, one = [], 0, ''
        for c in takes + ',':
            deep += (c == '(') - (c == ')')
            if c == ',' and not deep:
                args.append(one.strip())
                one = ''
            else:
                one += c
        many = args[-1] == '...'
        args = args[:-1] if many else args
        out[low(n)] = n, c_type(gives), [] if args == ['void'] else [c_type(a) if '(*' not in a else ('back', [c_type(x) for x in re.findall(r'\)\((.*)\)', a)[0].split(', ')]) for a in args], many
    return out


def c_type(s):
    return 'bool' if s.strip() == 'int ok' else 'string' if 'char *' in s else 'Control' if 'Control *' in s else 'Form' if 'Form *' in s else 'Link' if 'Link *' in s else 'Place' if 'Place *' in s else 'int' if 'Colour' in s or s.startswith('int') else 'double' if s.startswith('double') else 'void'


@functools.lru_cache(None)
def fields():
    text = (P.RUNTIME / 'o2app.h').read_text()
    text = re.sub(r'/\*.*?\*/', '', text[text.index('struct Control {'):text.index('/* the rest is')], flags=re.S)
    out = {}
    for t, names in re.findall(r'^\s*(const char|\w+) (.*?);', text.replace('; ', ';\n'), re.M):
        for n in names.split(','):
            f = n.strip().lstrip('*')
            if t in ('int', 'double', 'char', 'const char') and not (t == 'double' and '*' in n):
                out[low(f)] = f, 'string' if 'char' in t else 'bool' if f in YES_FIELDS else t
    return out | {'width': ('w', 'int'), 'height': ('h', 'int'), 'left': ('x', 'int'), 'top': ('y', 'int'), 'maximum': ('max', 'int'), 'minimum': ('min', 'int'), 'brightness': ('shade', 'int'), 'fontsize': ('size', 'int'), 'smalltext': ('sub', 'string'), 'rowheight': ('row_h', 'int')}


def property_of(kind, name):
    """A control's property by the name the designer gives it: (C field or None, type, the function that sets it or None). None: there is no such."""
    n = low(name)
    if n in ('mood', 'face') and kind in ('orcinus', None):
        return 'face', 'Mood', 'set_face'
    for key, label, typ, _ in P.KINDS[kind][2] if kind else [q for k in P.KINDS.values() for q in k[2]]:
        if n in (low(label), key):
            setter = {'text': 'set_text', 'sub': 'set_sub', 'picture': 'set_picture'}.get(key)
            if setter:
                return key, 'string', setter
            f = {'fontsize': 'size', 'shade': 'shade'}.get(key, key)
            if f in fields():
                return *fields()[f], None
            if kind:
                return None, label, None
    if n in fields():
        f, t = fields()[n]
        return f, t, {'text': 'set_text', 'sub': 'set_sub'}.get(f)
    return None


def shown(t):
    """A type the way C# writes it."""
    if isinstance(t, str) or t is None:
        return t or 'nothing'
    k = t[0]
    if k == 'fn':
        return ('Func<' + ', '.join(map(shown, [*t[1], t[2]])) + '>') if t[2] != 'void' else 'Action' + (f'<{", ".join(map(shown, t[1]))}>' if t[1] else '')
    if k == 'ctl':
        return P.KINDS[t[1]][0] if t[1] else 'Control'
    if k == 'task':
        return 'Task' + (f'<{shown(t[1])}>' if t[1] != 'void' else '')
    return {'arr': '{}[]', 'grid': '{}[,]', 'opt': '{}?', 'list': 'List<{}>', 'seq': 'IEnumerable<{}>', 'dict': 'Dictionary<{}, {}>', 'pair': 'KeyValuePair<{}, {}>', 'items': 'Items', 'ptr': 'ref {}'}.get(k, '{}').format(*map(shown, t[1:]))


def mangled(t):
    return re.sub(r'\W+', '_', shown(t).replace('[]', '_arr').replace('[,]', '_grid').replace('?', '_opt')).strip('_')


def value(t):
    return t in VALUES if isinstance(t, str) else t[0] in ('enum', 'pair')


NUMBERS = {'char': 0, 'byte': 0, 'int': 1, 'long': 2, 'double': 3}
C_OF = {'int': 'int', 'long': 'long long', 'double': 'double', 'bool': 'int', 'string': 'Str', 'char': 'int', 'void': 'void', 'Mood': 'Str', 'Form': 'Form *', 'Link': 'Link *', 'Place': 'Place *', 'DateTime': 'long long', 'Random': 'int', 'object': 'void *', 'null': 'void *', 'byte': 'unsigned char', 'TimeSpan': 'double', 'never': 'int'}
VALUES = {'char', 'byte', 'int', 'long', 'double', 'bool', 'DateTime', 'TimeSpan', 'Random'}   # what can never be null


def c_of(t):
    if isinstance(t, str):
        return C_OF[t]
    if t[0] in ('opt', 'ptr'):
        return f'{c_of(t[1])} *'
    return {'arr': 'CsList *', 'list': 'CsList *', 'seq': 'CsList *', 'grid': 'CsList *', 'dict': 'CsDict *', 'pair': 'CsPair', 'ctl': 'Control *', 'enum': 'int', 'fn': 'CsFn *', 'task': 'CsTask *'}.get(t[0]) or f'struct cs_{mangled(t[1])} *'


def none_of(t):
    return '"calm"' if t == 'Mood' else f'({c_of(t)}){{0}}' if t[0] == 'pair' else '0'


C_TYPES = {'int': 'int', 'bool': 'bool', '_Bool': 'bool', 'double': 'double', 'long': 'long', 'long long': 'long', 'int64_t': 'long', 'unsigned char': 'byte', 'uint8_t': 'byte', 'const char *': 'string', 'void': 'void',
           'int *': ('arr', 'int'), 'const int *': ('arr', 'int'), 'double *': ('arr', 'double'), 'const double *': ('arr', 'double'), 'unsigned char *': ('arr', 'byte'), 'const unsigned char *': ('arr', 'byte'), 'uint8_t *': ('arr', 'byte'), 'const uint8_t *': ('arr', 'byte'), 'Control *': 'Control', 'Form *': 'Form', 'Link *': 'Link'}


def c_functions(texts):
    """What the .c files of a project have that C# can call: name -> (C name, gives, takes, False, its line in C), or a text that says why not."""
    out = {}
    for text in texts:
        text = re.sub(r'/\*.*?\*/|//[^\n]*|"(?:[^"\\\n]|\\.)*"', ' ', text, flags=re.S)
        for gives, n, takes in re.findall(r'^((?!static\b|typedef\b|return\b|else\b|struct\s+\w+\s*\{)[A-Za-z_][\w ]*?[ *]+)(\w+)\(([^(){};]*(?:\([^()]*\)[^(){};]*)*)\)\s*\{', text, re.M):
            clean = lambda x: re.sub(r'\s*\*\s*', ' *', ' '.join(x.split())).strip()
            back, args, bad = clean(gives), [], None
            g = 'string' if back == 'char *' else C_TYPES.get(back)
            if not g or g[0] == 'arr':
                bad = f'it gives a {back}'
            for a in ([] if takes.strip() in ('', 'void') else re.split(r',(?![^()]*\))', takes)):
                a = clean(a)
                if m := re.fullmatch(r'void \( ?\*\w+\)\((.*)\)', a):
                    inner = [C_TYPES.get(clean(re.sub(r'\w+$', '', clean(x))) or clean(x)) or C_TYPES.get(clean(x)) for x in m[1].split(',')] if m[1].strip() not in ('', 'void') else []
                    args.append(('back', inner))
                    t = None not in inner
                else:
                    t = C_TYPES.get(clean(re.sub(r'\w+$', '', re.sub(r'(\w+)\[\d*\]$', r'*\1', a))))
                    args.append(t)
                if not t:
                    bad = bad or f'it takes {a}'
            if args not in (['Control'], ['Form']):
                out[n] = f'{n}() in your C cannot be called from C#: {bad}. There are: int, double, long, bool, const char *, and arrays as int *, double *, unsigned char *' if bad else (n, g, args, False, f'{clean(gives)} {n}({takes.strip() or "void"});')
    return out


def reserved(n):
    return n in P.C_WORDS or n in P.API - {'sender', 'form'} or n in P.c_library() or n.startswith('cs_') or n in ('Str', 'HERE', 'OK', 'M_PI', 'linux', 'unix', 'stdin', 'stdout', 'stderr', 'errno', 'NAN', 'INFINITY', 'EOF')


def cn(n):
    n = ''.join(c if c.isascii() else f'u{ord(c):x}' for c in n)
    return n + '_' if reserved(n) else n


class V:
    """A value: its C, its type; busy: it does something, so its turn matters; kind of place it can be stored in."""
    def __init__(self, c, t, busy=False, store=None, plain=None):
        self.c, self.t, self.busy, self.store, self.plain = c, t, busy, store, plain   # store: None, 'lv' (a C place) or a function (V) -> C; plain: the text of a "..."


class Info:
    """A class or an interface. One with a <T> has one of these for every T it is used with."""
    def __init__(self, unit, m, key, env):
        self.u, self.m, self.n, self.key, self.env, self.c = unit, m, m[2], key, env, 'cs_' + mangled(key)
        self.face, self.abstract = 'interface' in m[5], 'abstract' in m[5]
        self.fields, self.funcs, self.up, self.faces, self.slots, self.looked, self.wanted = {}, {}, None, [], [], False, False


@functools.lru_cache(None)
def own():
    """What Studio's C# has written in C# itself: exceptions, LINQ, Stack, Queue."""
    return Reader((P.RUNTIME / 'own.cs').read_text()).file()


ERRORS = {5: 'IndexOutOfRangeException', 7: 'Exception', 8: 'DivideByZeroException', 11: 'NullReferenceException', 12: 'InvalidCastException', 13: 'KeyNotFoundException', 14: 'FormatException'}


class World:
    """All C# of a project: the classes and enums every file may use, and the .form files' controls."""
    def __init__(self, project, texts):
        self.project, self.trees, self.problems, self.classes, self.enums, self.delegates = project, {}, [], {}, {}, {}
        self.inst, self.infos, self.jobs, self.done, self.boxes, self.sigs, self.events, self.ext, self.made, self.origin, self.tries = {}, {}, [], False, {}, {}, set(), {}, {}, None, False
        names = {m[1] or m[2] for t in texts.values() for m in re.finditer(DECLARES, t)} | {m[2] for m in own() if m[0] == 'class'}
        for f, text in texts.items():
            try:
                tree, out = Reader(text, names).file(), []
                for m in tree:   # class Form1 : Form { ... } is the form itself
                    out += m[4] if m[0] == 'class' and (m[2].lower() == f.lower() or 'Form' in m[3]) else [m]
                self.trees[f] = out
            except Bad as e:
                self.problems.append((f, *e.at, 'error', e.text))
        self.units = {f: Unit(self, f, tree) for f, tree in self.trees.items()}
        self.own = Unit(self, 'own', own())
        self.names(self.own, self.own.tree)
        for u in self.units.values():
            self.names(u, u.tree)
        self.c_functions = c_functions(project.c_texts()) if hasattr(project, 'c_texts') else {}
        for u in self.units.values():
            u.look()

    def names(self, u, tree):
        for m in tree:
            there = m[2] in self.classes and self.classes[m[2]][0] is not self.own or m[2] in self.enums or m[2] in self.delegates if m[0] in ('enum', 'class', 'delegate') else False
            if there:
                self.problems.append((u.name, *m[1], 'error', f'there are two things called {m[2]}'))
            elif m[0] == 'enum':
                self.enums[m[2]] = dict(m[3])
            elif m[0] == 'delegate':
                self.delegates[m[2]] = m
            elif m[0] == 'class':
                self.classes[m[2]] = u, m
                self.names(u, [k for k in m[4] if k[0] in ('enum', 'class', 'delegate')])
                for k in m[4]:
                    if k[0] == 'func' and k[4] and k[4][0][4] == 'this':
                        self.ext.setdefault(k[2], []).append((m[2], k))

    def info(self, key):
        i = self.infos.get(key)
        if not i:
            u, m = self.classes[key]
            i = self.infos[key] = Info(u, m, key, {})
        if not i.looked:
            i.looked = True
            i.u.look_class(i)
        return i

    def of(self, name, args):
        """Stack<int>: made the first time it is asked for."""
        u, m = self.classes[name]
        key = f'{name}<{", ".join(map(shown, args))}>'
        if key not in self.infos:
            self.infos[key] = Info(u, m, key, dict(zip(m[6], args)))
        return key

    def want(self, i):
        """This class goes into the program."""
        if not i.wanted:
            i.wanted = True
            if i.up:
                self.want(self.info(i.up))
            for f in i.faces:
                self.want(self.info(f))
            self.jobs.append(lambda: i.u.emit_class(i))

    def chain(self, key):
        while key:
            i = self.info(key)
            yield i
            key = i.up

    def field(self, key, n):
        return next(((i, i.fields[n]) for i in self.chain(key) if n in i.fields), None)

    def funcs(self, key, n):
        for i in self.chain(key):
            if n in i.funcs:
                more = [f for f in (self.funcs(i.up, n) if i.up and n != i.n else []) if not any([t for _, t, _ in f['takes']] == [t for _, t, _ in g['takes']] for g in i.funcs[n])]
                return i.funcs[n] + more
            for f in i.faces if i.face else []:
                if r := self.funcs(f, n):
                    return r
        return []

    def faces(self, key):
        """Every interface a class has, the ones of its bases and of the interfaces themselves too."""
        out = []
        for i in self.chain(key):
            for f in i.faces:
                out += [x for x in [f, *self.faces(f)] if x not in out]
        return out

    def isa(self, a, b):
        return any(i.key == b for i in self.chain(a)) or b in self.faces(a)

    def slots(self, i):
        """The virtual methods, base's first: what stands in its table."""
        if not hasattr(i, 'table'):
            i.table = list(self.slots(self.info(i.up))) if i.up else []
            for fs in i.funcs.values():
                for f in fs:
                    w = f['m'][7]
                    if f['static'] or 'makes' in w:
                        continue
                    if 'override' in w:
                        k = next((k for k, g in enumerate(i.table) if g['n'] == f['n'] and [t for _, t, _ in g['takes']] == [t for _, t, _ in f['takes']]), None)
                        if k is not None:
                            i.table[k] = f
                            f['slot'] = k
                        elif f['n'] not in ('ToString', 'Equals', 'GetHashCode'):
                            i.u.bad(f['m'][1], f'there is no virtual {f["n"].removeprefix("get_").removeprefix("set_")} like this in what {i.n} extends')
                    elif w & {'virtual', 'abstract'} or i.face:
                        f['slot'] = len(i.table)
                        i.table.append(f)
        return i.table

    def box(self, t):
        t = ('ctl', None) if t[0] == 'ctl' else t
        if mangled(t) not in self.boxes:
            self.boxes[mangled(t)] = None
            def make():
                u = self.own
                u.fresh()
                self.boxes[mangled(t)] = t, u.text(V(f'(*({c_of(t)} *)((CsBox *)o)->v)', t), (1, 1)).c
            self.jobs.append(make)
        return f'cs_is_{mangled(t)}'

    def finish(self):
        if self.done:
            return
        self.done = True
        for u in self.units.values():
            u.work()
        while True:
            if self.jobs:
                self.jobs.pop(0)()
            elif self.tries and not self.made:   # what the runtime itself throws
                for n in {*ERRORS.values()}:
                    self.own.fresh({'cs_said': ('string', 'cs_said')})
                    self.made[n] = self.own.x(('new', (1, 1), n, [('name', (1, 1), 'cs_said')], None)).c
            else:
                break

    def header(self):
        self.finish()
        used = [i for i in self.infos.values() if i.wanted]
        out = [MARK + 'your .cs files. */', '#pragma once', '#include "cs.h"', *[f'struct {i.c};' for i in self.infos.values()]]
        for i in used:
            if not (i.m[5] & {'static'}):
                fs = [(k, t) for c in reversed(list(self.chain(i.key))) for k, (t, st, _, _) in c.fields.items() if not st]
                out.append(f'struct {i.c} {{ const CsType *is; ' + ' '.join(f'{c_of(t)} {cn(k)};' for k, t in fs) + ' };')
        for i in used:
            out += [f'extern const CsType {i.c}_is;'] if not i.m[5] & {'static'} else []
            out += [f'extern {c_of(t)} {i.c}_{k};' for k, (t, st, _, _) in i.fields.items() if st]
            out += [f'struct {i.c} *{i.c}__new(void); void {i.c}__init(struct {i.c} *cs_this);'] if not i.face and not i.m[5] & {'static'} else []
        out += [f'extern const CsType cs_is_{n};' for n in self.boxes]
        out += [h + ';' for u in [*self.units.values(), self.own] for h in u.heads]
        out += [f'void *cs_lend_{s}(CsFn *f, const char *key, int once);' for s in self.sigs] + ['void cs_told(void **e, int ok, Str text); void cs_told_int(void **e, int n);']
        return '\n'.join(out) + '\n'

    def main(self):
        """The one file with cs.h's own code in it, what every .cs starts with, and what is written in C# itself."""
        self.finish()
        fs, out = list(self.units), []
        for n, b in self.boxes.items():
            t, c = b
            out.append(f'static Str cs_text_{n}(void *o) {{ return {c}; }}\nconst CsType cs_is_{n} = {{{c_text(shown(t))}, 0, 0, 0, cs_text_{n}, {int(value(t))}}};')
        for s, takes in self.sigs.items():
            raw = ', '.join(f'{RAW.get(t, c_of(t))} cs_r{i}' for i, t in enumerate(takes))
            names = ', '.join(f'cs_r{i}' for i in range(len(takes)))
            out += [f'static void cs_go_{s}(int cs_i{", " + raw if raw else ""}) {{ cs_in(); CsFn *f = lent_to(cs_i); if (f) ((void (*)({", ".join(["void *", *map(c_of, takes)])}))f->code)({", ".join(["f->me", *(from_c(t, i) for i, t in enumerate(takes))])}); cs_out(); }}',
                    '\n'.join(f'static void cs_go_{s}_{k}({raw or "void"}) {{ cs_go_{s}({", ".join([str(k)] + [names] * bool(names))}); }}' for k in range(128)),
                    f'static void *const cs_all_{s}[] = {{{", ".join(f"cs_go_{s}_{k}" for k in range(128))}}};\nvoid *cs_lend_{s}(CsFn *f, const char *key, int once) {{ return f ? cs_all_{s}[lend(f, key, once)] : NULL; }}']
        ev = sorted(self.events)
        out += [f'static void cs_ev_{e}(Control *c) {{ fire(c, offsetof(Control, on_{e})); }}' for e in ev]
        out.append('const struct CsEvent cs_events[] = {' + ''.join(f'{{offsetof(Control, on_{e}), cs_ev_{e}}}, ' for e in ev) + '{0, 0}};')
        if self.made:
            out.append('static void *cs_made(int kind, Str cs_said) { switch (kind) { ' + ' '.join(f'case {k}: return {self.made[n]};' for k, n in ERRORS.items() if k != 7) + f' default: return {self.made["Exception"]}; }} }}')
        out.append('void *(*const cs_make)(int, Str) = ' + ('cs_made;' if self.made else 'NULL;'))
        mine = self.own.c()
        return '\n'.join([MARK + 'your .cs files. */', '#define _GNU_SOURCE', '#define CS_MAIN', '#include "cs.h"', '#include "cs_types.h"', *[f'extern Form *{f};' for f in self.project.forms], *[f'void {cn(f)}_cs_start(void);' for f in fs], 'void own_cs_start(void);',
                          'Form **const cs_forms[] = {' + ''.join(f'&{f}, ' for f in self.project.forms) + '0};', 'void (*const cs_starts[])(void) = {own_cs_start, ' + ''.join(f'{cn(f)}_cs_start, ' for f in fs) + '0};', *out, '#undef HERE', '#define HERE cs_file, cs_line', mine, ''])


RAW = {'string': 'const char *', 'Place': 'const Place *'}


def from_c(t, i):
    return f'cs_str(cs_r{i})' if t == 'string' else f'memcpy(cs_new(sizeof(Place), 1), cs_r{i}, sizeof(Place))' if t == 'Place' else f'cs_r{i}'


class Frame:
    """The method or => around a =>. What that one uses of it lives in boxes: caps are the boxes it takes along."""
    def __init__(self, scopes, up):
        self.scopes, self.up, self.caps, self.seen = scopes, up, [], {}

    def find(self, n):
        if n in self.seen:
            return self.seen[n]
        l = next((s[n] for s in reversed(self.scopes) if n in s), None) or (self.up.find(n) if self.up else None)
        if l and l[0]:
            if len(l) < 3 or not l[2]:
                raise Bad(None, f'a => cannot use {n}: it belongs to whoever called this method')
            self.caps.append(l[2])
            l = l[0], f'(*({c_of(l[0])} *)cs_e[{len(self.caps)}])', f'cs_e[{len(self.caps)}]'
            self.seen[n] = l
        return l


class Unit:
    """One .cs file on its way to C."""
    def __init__(self, world, name, tree):
        self.w, self.name, self.tree, self.form = world, name, tree, world.project.forms.get(name)
        self.fields, self.funcs, self.lifted, self.n, self.heads, self.body, self.tops, self.starts, self.exports, self.calls, self.thunks = {}, {}, [], 0, [], [], [], [], {}, {}, {}
        self.scopes, self.gives, self.me, self.static, self.early, self.env = [], 'void', None, True, [], {}
        self.controls = {c['name']: c['kind'] for c in self.form.controls} if self.form else {}
        self.handlers = {h: who for h, who, e in self.form.handlers()} if self.form else {}
        self.fresh()

    def fresh(self, scope=None):
        """Nothing around: before a method, or a value of a field."""
        self.scopes, self.frame, self.static, self.caught, self.guards, self.catching, self.holes = [scope or {}], None, True, set(), [], [], []
        self.ends = self.back = ''
        self.into_task = self.runs = self.slow = False

    def bad(self, at, text):
        p = (self.name, *at, 'error', text)
        if self is self.w.own and self.w.origin:   # what is wrong is the call that brought us here
            p = (self.w.origin[0], *self.w.origin[1], 'error', text)
        if p not in self.w.problems:
            self.w.problems.append(p)

    # ---- types
    def type(self, t, at):
        if isinstance(t, tuple):
            k, of = t[0], [self.type(x, at) for x in t[1:]] if t[0] != 'gen' else [self.type(x, at) for x in t[2:]]
            if k == 'opt':
                return of[0] if not value(of[0]) else ('opt', of[0])
            if k != 'gen':
                if k == 'dict' and of[0] not in ('string', 'int', 'long', 'char', 'byte') and of[0][0] != 'enum':
                    raise Bad(at, 'the key of a Dictionary is a string, a number or an enum')
                return k, *of
            n = t[1]
            if n in self.w.classes or n in self.w.delegates:
                tps = (self.w.classes[n][1] if n in self.w.classes else self.w.delegates[n])[6 if n in self.w.classes else 5]
                if len(tps) != len(of):
                    raise Bad(at, f'{n} takes {len(tps) or "no"} types in < >, not {len(of)}')
                return ('class', self.w.of(n, of)) if n in self.w.classes else self.delegate(n, of, at)
            if n == 'Func':
                return 'fn', tuple(of[:-1]), of[-1]
            if n in ('Action', 'Predicate', 'Comparison', 'EventHandler'):
                return 'fn', {'Comparison': (of[0], of[0]), 'EventHandler': ('object', of[0])}.get(n, tuple(of)), {'Predicate': 'bool', 'Comparison': 'int'}.get(n, 'void')
            if len(of) == 1 and (k := {'IEnumerable': 'seq', 'IReadOnlyList': 'seq', 'IReadOnlyCollection': 'seq', 'IList': 'list', 'ICollection': 'list', 'Task': 'task'}.get(n)):
                return k, of[0]
            if n == 'Nullable':
                return self.type(('opt', t[2]), at)
            if n == 'KeyValuePair' and len(of) == 2:
                return 'pair', *of
            raise Bad(at, f'{n}<...> is not in Studio\'s C#. There are List, Dictionary, Stack, Queue, HashSet, and classes of your own')
        if t in self.env:
            return self.env[t]
        if t in C_OF and t not in ('null', 'never'):
            return t
        if t in self.w.classes:
            if self.w.classes[t][1][6]:
                raise Bad(at, f'{t} needs its type: {t}<{", ".join(self.w.classes[t][1][6])}>')
            if t not in self.w.infos:
                self.w.infos[t] = Info(*self.w.classes[t], t, {})
            return 'class', t
        if t in self.w.enums:
            return 'enum', t
        if t in self.w.delegates:
            return self.delegate(t, [], at)
        if t == 'Action':
            return 'fn', (), 'void'
        if t == 'Task':
            return 'task', 'void'
        if t == 'EventHandler':
            return 'fn', ('object', ('class', 'EventArgs')), 'void'
        if low(t) == 'control':
            return 'ctl', None
        if low(t) == 'mood':
            return 'Mood'
        if low(t) in BY_NAME:
            return 'ctl', BY_NAME[low(t)]
        if t == 'Color':
            return 'int'
        near = next((n for n in [*C_OF, *self.w.classes, *self.w.enums, *BASIC] if n.lower() == t.lower()), None)
        raise Bad(at, f'there is no type {t}' + (f'. Do you mean {near}?' if near else ''))

    def delegate(self, n, of, at):
        m = self.w.delegates[n]
        keep, self.env = self.env, dict(zip(m[5], of))
        try:
            return 'fn', tuple(self.type(p[1], p[3]) for p in m[4]), self.type(m[3], m[1])
        finally:
            self.env = keep

    def look(self):
        """What is there, before any of it is translated."""
        for m in self.tree:
            try:
                if m[0] == 'field':
                    for n, e in m[3]:
                        self.new_name(n, m[1], self.fields, self.funcs)
                        self.fields[n] = self.type(m[2], m[1]) if m[2] != 'var' else self.no_var(m[1]), True, e, m[1]
                elif m[0] in ('func', 'prop'):
                    self.add(m, None, self.fields, self.funcs)
            except Bad as e:
                self.bad(e.at or m[1], e.text)

    def look_class(self, i):
        keep = self.env, self.me
        self.env, self.me = i.env, i.key
        if i.face:
            i.m[5].add('interface')
        for t in i.m[3]:
            try:
                t = self.type(t, i.m[1])
                if t[0] != 'class':
                    raise Bad(i.m[1], f'{i.n} cannot extend {self.a(t)}')
                o = self.w.classes[t[1].split('<')[0]][1]
                if 'interface' in o[5]:
                    i.faces.append(t[1])
                elif i.up or i.face:
                    raise Bad(i.m[1], f'{i.n} can extend one class, and any number of interfaces')
                elif t[1] == i.key or i.key in [c.key for c in self.w.chain(t[1])]:
                    raise Bad(i.m[1], f'{i.n} extends itself')
                else:
                    i.up = t[1]
            except Bad as e:
                self.bad(e.at, e.text)
        for k in i.m[4]:
            try:
                if k[0] == 'field':
                    for n, e in k[3]:
                        self.new_name(n, k[1], i.fields, i.funcs)
                        if self.w.field(i.up, n):
                            raise Bad(k[1], f'{n} is there already, in {i.up}')
                        i.fields[n] = self.type(k[2], k[1]) if k[2] != 'var' else self.no_var(k[1]), k[4], e, k[1]
                elif k[0] in ('func', 'prop'):
                    self.add(k, i, i.fields, i.funcs)
            except Bad as e:
                self.bad(e.at or k[1], e.text)
        self.env, self.me = keep
        self.w.slots(i)

    def add(self, m, i, fields, funcs):
        if m[0] == 'prop':   # as methods: get_Name and set_Name
            _, at, n, t, get, put, static, words, init = m
            self.new_name(n, at, fields)
            if get is True and 'abstract' not in words:   # { get; set; } that can be overridden needs a place of its own
                fields[f'{n}__own'] = self.type(t, at), static, init, at
                me = 'name', at, f'{n}__own'
                get, put = ('block', at, [('return', at, me)], at), put and ('block', at, [('do_', at, ('set', at, '', me, ('name', at, 'value')))], at)
            if get:
                funcs[f'get_{n}'] = [self.head(('func', at, f'get_{n}', t, [], None if get is True else get, static, words, [], None), i)]
            if put:
                funcs[f'set_{n}'] = [self.head(('func', at, f'set_{n}', 'void', [('value', t, None, at, '')], None if put is True else put, static, words, [], None), i)]
            return
        n = m[2]
        if n in fields or f'get_{n}' in funcs:
            raise Bad(m[1], f'there are two things called {n}')
        f = self.head(m, i, len(funcs.get(n, [])))
        if any([t for _, t, _ in f['takes']] == [t for _, t, _ in g['takes']] for g in funcs.get(n, [])):
            raise Bad(m[1], f'there are two methods {n} that take the same')
        if n in funcs and not i and (f['event'] or funcs[n][0]['event']):
            raise Bad(m[1], f'there are two things called {n}')
        funcs.setdefault(n, []).append(f)

    def no_var(self, at):
        raise Bad(at, 'var works inside a method. Here the type has to be said: int, string, ...')

    def new_name(self, n, at, *where):
        if any(n in w or f'get_{n}' in w for w in where):
            raise Bad(at, f'there are two things called {n}')

    def head(self, m, owner, nth=0, env=None):
        _, at, n, gives, ps, body, static, words, tps, first = m
        if not owner and n in self.handlers:   # (Control sender), or as in WinForms (object sender, EventArgs e)
            whose = self.handlers[n]
            t = 'Form' if whose == self.name else ('ctl', self.controls.get(whose))
            takes = [(p[0], t if k == 0 else None, None) for k, p in enumerate(ps)] or [(None, t, None)]
            return {'n': n, 'c': n, 'gives': 'void', 'takes': takes, 'how': [''] * len(takes), 'm': m, 'owner': None, 'static': True, 'event': True, 'u': self, 'env': {}, 'open': False}
        open_, makes = bool(tps) and env is None, 'makes' in words
        f = {'n': n, 'm': m, 'owner': owner, 'static': static, 'event': False, 'u': self, 'env': {**(owner.env if owner else {}), **(env or {})}, 'open': open_, 'nth': nth, 'how': [p[4] for p in ps], 'first': first}
        tail = (f'_{nth + 1}' if nth else '') + ''.join('_' + mangled(t) for t in (env or {}).values())
        f['c'] = n if 'extern' in words else (f'{owner.c}__make' if makes else f'{owner.c}_{n}' if owner else cn(n)) + tail
        if open_:
            f['takes'], f['gives'] = [(p[0], p[1], p[2]) for p in ps], gives
            return f
        keep, self.env = self.env, f['env']
        try:
            f['takes'], f['gives'] = [(p[0], self.type(p[1], p[3]), p[2]) for p in ps], self.type(gives, at)
        finally:
            self.env = keep
        if body and body[2] and body[2][0][0] == 'go' and f['gives'] != 'void' and f['gives'][0] != 'task':
            raise Bad(at, f'an async method gives void, Task or Task<...>, not {shown(f["gives"])}')
        return f

    def c_head(self, f):
        if f['event']:
            return f'void {f["c"]}({"Form" if f["takes"][0][1] == "Form" else "Control"} *{cn(f["takes"][0][0] or "sender")})'
        ps = [f'struct {f["owner"].c} *cs_this'] if f['owner'] and not f['static'] else []
        return f'{c_of(f["gives"])} {f["c"]}(' + (', '.join(ps + [f'{c_of(t)} {"*" * (h in ("out", "ref"))}{cn(n)}' for (n, t, _), h in zip(f['takes'], f['how'])]) or 'void') + ')'

    # ---- the whole file
    def work(self):
        for n, (t, _, e, at) in self.fields.items():
            self.tops.append(f'#line {at[0]} "{self.name}.cs"\nstatic __attribute__((unused)) {c_of(t)} {cn(n)};')
            self.begin(cn(n), t, e, at)
        for fs in self.funcs.values():
            for f in fs:
                if not f['open']:
                    self.func(f)
        for n, (u, m) in self.w.classes.items():
            if u is self and not m[6]:
                self.w.want(self.w.info(n))

    def c(self):
        self.w.finish()
        h = f'#include "{self.name}.h"\n' if self.form else ''
        out = [f'{MARK}{self.name}.cs, new at every build. Change that one. */', '#define _GNU_SOURCE', '#include "cs.h"', h + ''.join(f'#include "{f}.h"\n' for f in self.w.project.forms if f != self.name) + '#include "cs_types.h"', ''] if self is not self.w.own else []
        for n, (c, takes) in self.exports.items():
            self.lifted.append(c)
        text = '\n'.join([*out, *self.tops, *self.calls.values(), '', *[l.split('\n{')[0].split('\n')[-1].replace('__attribute__((optimize("O0"))) ', '') + ';' for l in self.lifted], '', *self.body, *self.lifted, '',
                          f'void {cn(self.name)}_cs_start(void)\n{{', *self.starts, '}', ''])
        # what is only there for the C belongs to no line of the .cs, or a breakpoint would stop in it
        return re.sub(r'^\}\n(?!\n*#line)', '}\n#line 1 "cs.gen.c"\n', text, flags=re.M)

    def begin(self, c, t, e, at):
        if not value(t):
            self.starts.append(f'\tcs_root(&{c});')
        if e:
            self.fresh()
            try:
                self.starts.append(f'#line {at[0]} "{self.name}.cs"\n\t{c} = {self.to(self.x(e, t), t, at).c};')
            except Bad as b:
                self.bad(b.at or at, b.text)
        elif t == 'Mood':
            self.starts.append(f'\t{c} = "calm";')

    def emit_class(self, i):
        keep = self.env, self.me
        self.env, self.me = i.env, i.key
        for n, (t, st, e, at) in i.fields.items():
            if st:
                self.tops.append(f'{c_of(t)} {i.c}_{n};')
                self.begin(f'{i.c}_{n}', t, e, at)
        if not i.face and 'static' not in i.m[5]:
            up, out = self.w.info(i.up) if i.up else None, []
            for n, (t, st, e, at) in i.fields.items():
                if not st and (e or t == 'Mood'):
                    self.fresh()
                    try:
                        out += [f'#line {at[0]} "{self.name}.cs"', f'\tcs_this->{cn(n)} = {self.to(self.x(e, t), t, at).c if e else none_of(t)};']
                    except Bad as b:
                        self.bad(b.at or at, b.text)
            self.body += [f'void {i.c}__init(struct {i.c} *cs_this)', '{', '\t(void)cs_this;'] + ([f'\t{up.c}__init((struct {up.c} *)cs_this);'] if up else []) + out + ['}',
                          f'struct {i.c} *{i.c}__new(void)', '{', f'\tstruct {i.c} *cs_this = cs_new(sizeof *cs_this, 0);', f'\tcs_this->is = &{i.c}_is;', f'\t{i.c}__init(cs_this);', '\treturn cs_this;', '}', '']
            if up and not i.funcs.get(i.n) and (b := next((b for b in self.w.chain(i.up) if b.funcs.get(b.n)), None)) and all(any(d is None for _, _, d in f['takes']) and f['how'][-1:] != ['params'] for f in b.funcs[b.n]):
                self.bad(i.m[1], f'{b.n} takes something when it is made, so {i.n} needs a constructor: public {i.n}() : base(...) {{ }}')
            self.tables(i)
        elif i.face:
            self.body.append(f'const CsType {i.c}_is = {{{c_text(i.key)}, 0, 0, 0, 0, 0}};')
        for fs in i.funcs.values():
            for f in fs:
                if not f['open'] and f['m'][5]:
                    if self is not self.w.own or 'static' not in i.m[5]:   # of what is written in C# itself only what is used
                        self.func(f)
        self.env, self.me = keep

    def tables(self, i):
        """The class as the runtime sees it: its name, its base, its virtual methods, its interfaces."""
        vt = self.w.slots(i)
        for f in vt:
            if f['m'][5] is None and not i.abstract:
                self.bad(i.m[1], f'{i.n} has to have {f["n"].removeprefix("get_").removeprefix("set_")}, because {f["owner"].n} says so')
        faces = []
        for k in self.w.faces(i.key):
            o, row = self.w.info(k), []
            for f in self.w.slots(o):
                mine = next((g for g in self.w.funcs(i.key, f['n']) if [t for _, t, _ in g['takes']] == [t for _, t, _ in f['takes']] and g['gives'] == f['gives'] and not g['static']), None)
                n = f['n'][4:]
                has = self.w.field(i.key, n) if f['n'][:4] in ('get_', 'set_') else None
                if mine:
                    row.append(mine['c'] if mine['m'][5] else '0')
                elif has and has[1][0] == (f['gives'] if f['n'][0] == 'g' else f['takes'][0][1]):
                    self.n += 1
                    t, c = c_of(has[1][0]), f'cs_part{self.n}_{cn(n)}'
                    self.body.append(f'static {t} {c}(struct {i.c} *o) {{ return o->{cn(n)}; }}' if f['n'][0] == 'g' else f'static void {c}(struct {i.c} *o, {t} v) {{ o->{cn(n)} = v; }}')
                    row.append(c)
                else:
                    self.bad(i.m[1], f'{i.n} has to have {shown(f["gives"])} {n if f["n"][:4] in ("get_", "set_") else f["n"]}{"" if f["n"][:4] in ("get_", "set_") else "(" + ", ".join(shown(t) for _, t, _ in f["takes"]) + ")"}, because {o.n} says so')
            self.body.append(f'static void *const {i.c}__{o.c}[] = {{{", ".join(row + ["0"])}}};')
            faces.append(f'{{&{o.c}_is, {i.c}__{o.c}}}')
        if faces:
            self.body.append(f'static const CsFace {i.c}__faces[] = {{{", ".join(faces)}, {{0, 0}}}};')
        self.body.append(f'static void *const {i.c}__vt[] = {{{", ".join([f["c"] if f["m"][5] else "0" for f in vt] + ["0"])}}};')
        text = next((f for f in self.w.funcs(i.key, 'ToString') if not f['takes'] and f['gives'] == 'string'), None)
        self.body.append(f'const CsType {i.c}_is = {{{c_text(i.key)}, {f"&{self.w.info(i.up).c}_is" if i.up else 0}, {i.c + "__faces" if faces else 0}, {i.c}__vt, {f"(Str (*)(void *)){text["c"]}" if text else 0}, 0}};\n')

    def need(self, f, at=None):
        """A method that is only made when somebody calls it."""
        if not f.get('needed'):
            f['needed'], origin = True, self.w.origin or (at and (self.name, at))
            def make():
                self.w.origin = origin
                u = f['u']
                keep = u.env, u.me
                u.env, u.me = f['env'], f['owner'].key if f['owner'] else None
                u.func(f)
                u.env, u.me = keep
                self.w.origin = None
            self.w.jobs.append(make)

    def func(self, f):
        m = f['m']
        if m[5] is None or f.get('there'):
            return
        f['there'] = True
        self.fresh()
        self.gives, self.static = f['gives'], f['static']
        keep, self.env = self.env, f['env']
        makes, own_ = 'makes' in m[7], 'static ' if not f['owner'] and not f['event'] else ''
        self.caught = self.used_later(m[5])
        head, out = own_ + self.c_head(f), ['{']
        if own_:
            self.tops.append(f'static __attribute__((unused)) {self.c_head(f)};')
        elif f['owner']:
            self.heads.append(self.c_head(f))
        if f['event']:
            out.append('\tcs_in();')
            self.ends = '\tcs_out();'
        for (n, t, _), how in zip(f['takes'], f['how']):
            if n and t:
                if how in ('out', 'ref'):
                    self.scopes[0][n] = t, f'(*{cn(n)})'
                elif n in self.caught:
                    out.append(f'\t{c_of(t)} *{cn(n)}__box = cs_new(sizeof({c_of(t)}), 0); *{cn(n)}__box = {cn(n)};')
                    self.scopes[0][n] = t, f'(*{cn(n)}__box)', f'{cn(n)}__box'
                else:
                    self.scopes[0][n] = t, cn(n)
        if makes:
            self.makes_first(f, out)
        self.scopes.append({})
        b = m[5]
        self.lines(b[2], out, 1)
        if self.gives != 'void' and not self.leaves(b):
            self.bad(b[3], f'{m[2].removeprefix("get_")} has to return a value here: {shown(self.gives)}')
        out += [f'#line {b[3][0]} "{self.name}.cs"'] + ([self.ends] if self.ends else []) + ['}', '']
        self.body += [f'#line {m[1][0]} "{self.name}.cs"', ('__attribute__((optimize("O0"))) ' if self.slow else '') + head, *out]
        self.env = keep

    def makes_first(self, f, out):
        """A constructor starts with the one of its base: : base(...)."""
        i, first = f['owner'], f['first']
        try:
            if first and first[0] == 'this':
                v = self.call(i.funcs[i.n], first[1], first[2], V('cs_this', ('class', i.key)), True)
            elif i.up:
                v = self.make_up(i.up, first[1] if first else [], first[2] if first else f['m'][1], 'cs_this')
            elif first:
                raise Bad(first[2], f'{i.n} extends nothing, so there is no base')
            else:
                return
            if v:
                out.append(f'\t{v.c};')
        except Bad as e:
            self.bad(e.at or f['m'][1], e.text)

    def make_up(self, key, args, at, c):
        """Calls the constructor a class has, or the next base has when it has none."""
        for i in self.w.chain(key):
            if fs := i.funcs.get(i.n):
                return self.call(fs, args, at, V(f'CS_THIS(struct {i.c}, {c})', ('class', i.key)), True)
        if args:
            raise Bad(at, f'{self.w.info(key).n} has no constructor that takes something. Write one: public {self.w.info(key).n}(...) {{ }}')

    def used_later(self, e):
        """The names a => (or a method inside this one) uses."""
        out = set()
        if isinstance(e, (tuple, list)):
            for x in e:
                out |= self.used_later(x)
            if isinstance(e, tuple) and e and e[0] in ('arrow', 'go', 'inside'):
                out |= set(self.names_in(e))
        return out

    def leaves(self, s):
        """Whether it surely ends with a return."""
        if s is None:
            return False
        k = s[0]
        if k in ('return', 'short', 'throws', 'go'):
            return True
        if k == 'block':
            return any(self.leaves(x) for x in s[2])
        if k == 'if':
            return self.leaves(s[3]) and self.leaves(s[4])
        if k == 'switch':
            return any(None in l for l, _ in s[3]) and all(any(self.leaves(x) for x in b) for _, b in s[3])
        if k == 'try':
            return self.leaves(s[4]) or self.leaves(s[2]) and all(self.leaves(c[3]) for c in s[3])
        return k == 'while' and s[2][0] == 'bool' and s[2][2] == 1 or k == 'for' and s[3] is None

    # ---- statements
    def lines(self, ss, out, deep):
        for s in ss:
            before, self.early, i = self.early, [], len(out)
            try:
                self.s(s, out, deep)
                out[i:i] = ['\t' * deep + d for d in self.early]   # out int n: it is there before the line that fills it
            except Bad as e:
                self.bad(e.at or s[1], e.text)
                if s[0] == 'local':   # so that only this line is wrong, not everything after it
                    try:
                        t = None if s[2] == 'var' else self.type(s[2], s[1])
                    except Bad:
                        t = None
                    for n, *_ in s[3]:
                        self.scopes[-1].setdefault(n, (t, cn(n), 'NULL'))
            self.early = before

    def inner(self, s, out, deep):
        self.scopes.append({})
        self.lines(s[2] if s[0] == 'block' else [s], out, deep)
        self.scopes.pop()

    def new_local(self, n, t, at):
        if any(n in s for s in self.scopes):
            raise Bad(at, f'{n} is there already in this method')
        c = cn(n)
        if n in self.controls or n in self.fields or n in self.funcs:
            c = n + '_'
        self.scopes[-1][n] = t, c
        return c

    def declare(self, n, t, at, c=None):
        """A new variable. One that a => uses lives in a box, so that it is still there when the => runs."""
        name = self.new_local(n, t, at)
        if n not in self.caught:
            return f'{c_of(t)} {name} = {c or none_of(t)};'
        self.scopes[-1][n] = t, f'(*{name}__box)', f'{name}__box'
        return f'{c_of(t)} *{name}__box = cs_new(sizeof({c_of(t)}), 0); *{name}__box = {c or none_of(t)};'

    def yes(self, e):
        v = self.x(e)
        if v.t != 'bool':
            raise Bad(e[1], f'this has to be true or false, but it is {self.a(v.t)}' + ('. Do you mean == ?' if e[0] == 'set' and not e[2] else '. Compare it, as in != 0' if v.t in NUMBERS else '. Compare it, as in == true' if v.t == ('opt', 'bool') else '. Compare it, as in != null' if v.t != 'void' else ''))
        return v

    def a(self, t):
        return 'nothing' if t == 'void' else 'null' if t == 'null' else f'a {shown(t)}' if shown(t)[0].lower() not in 'aeiou' else f'an {shown(t)}'

    def leave(self, out, deep, upto):
        """The way out of try { }: what finally says is done before a return, a break or a continue."""
        guards = self.guards
        for i in range(len(guards) - 1, -1, -1):
            g = guards[i]
            if g[0] in upto:
                break
            if g[0] in ('try', 'last'):
                out.append('\t' * deep + f'cs_trying = {g[1]}.up;')
            if g[0] == 'last':
                self.guards = guards[:i]
                self.inner(g[2], out, deep)
        self.guards = guards

    def s(self, s, out, deep):
        k, at, tab = s[0], s[1], '\t' * deep
        put = lambda c: out.append(tab + c)
        out.append(f'#line {at[0]} "{self.name}.cs"')
        if k == 'block':
            put('{'), self.inner(s, out, deep + 1), put('}')
        elif k == 'local':
            for n, e, a in s[3]:
                if s[2] == 'var':
                    if not e:
                        raise Bad(a, f'var {n} needs a value, so that its type is known')
                    v = self.x(e)
                    if v.t in ('null', 'void', 'never'):
                        raise Bad(e[1], f'var {n}: from {self.a(v.t)} no type can be seen')
                    t = v.t
                else:
                    t = self.type(s[2], at)
                    if t == 'void':
                        raise Bad(at, 'a variable cannot be void')
                    v = self.to(self.x(e, t), t, e[1]) if e else V(None, t)
                put(self.declare(n, t, a, v.c) + ('' if e else ' (void)' + self.scopes[-1][n][1] + ';'))
        elif k == 'inside':   # int Twice(int n) { ... } in a method: a => with a name
            t = 'fn', tuple(self.type(p[1], p[3]) for p in s[4]), self.type(s[3], at)
            put(self.declare(s[2], t, at, None))
            put(f'{self.scopes[-1][s[2]][1]} = {self.closure(("arrow", at, [p[0] for p in s[4]], s[5], [None] * len(s[4])), t[1], t[2]).c}; (void){self.scopes[-1][s[2]][1]};')
        elif k == 'go':   # the body of an async method: it runs on a stack of its own
            gives = self.gives
            v = self.closure(('arrow', at, [], s[2], []), (), gives, task=True)
            if gives is None:
                self.gives = 'task', v.t[2]
            put(f'cs_go({v.c}, 1);' if gives == 'void' else f'return cs_go({v.c}, 0);')
        elif k in ('do_', 'throws'):
            e = s[2]
            if e[0] not in ('call', 'set', 'step', 'new', 'await', 'maybe', 'throw'):
                raise Bad(at, 'this does nothing: it is neither a call nor something being set')
            c = self.x(e, unused=True).c
            put(('' if e[0] in ('set', 'throw') else '(void)') + c + ';')
        elif k == 'several':
            put(', '.join(f'(void)({self.x(e, unused=True).c})' for e in s[2]) + ';')
        elif k == 'if':
            put(f'if ({self.yes(s[2]).c}) {{'), self.inner(s[3], out, deep + 1)
            if s[4]:
                put('} else {'), self.inner(s[4], out, deep + 1)
            put('}')
        elif k == 'while':
            put(f'while ({self.yes(s[2]).c}) {{'), self.loop(s[3], out, deep), put('}')
        elif k == 'do':
            put('do {'), self.loop(s[3], out, deep), put(f'}} while ({self.yes(s[2]).c});')
        elif k == 'for':
            self.scopes.append({})
            put('{')
            if s[2]:
                self.s(s[2], out, deep)
            e = self.yes(s[3]).c if s[3] else ''
            st = ', '.join(f'(void)({self.x(x, unused=True).c})' for x in s[4][2]) if s[4] else ''
            out.append(f'#line {at[0]} "{self.name}.cs"')
            put(f'for (; {e}; {st}) {{'), self.loop(s[5], out, deep), put('}}')
            self.scopes.pop()
        elif k == 'foreach':
            self.each(s, out, deep, put)
        elif k == 'switch':
            v = self.x(s[2])
            words, seen = v.t in ('string', 'Mood'), []
            if not words and v.t not in ('int', 'long', 'char', 'byte') and v.t[0] != 'enum':
                raise Bad(s[2][1], f'switch goes by a string, a whole number or an enum, not by {self.a(v.t)}')
            i = len(out)
            put('')
            for labels, body in s[3]:
                for l in labels:
                    if l is None:
                        put('default:')
                        continue
                    c = self.to(self.x(l, v.t), v.t, l[1])
                    if words and c.plain is None or not words and l[0] not in ('num', 'char', 'dot', 'one'):
                        raise Bad(l[1], 'after case belongs a fixed value')
                    if c.c in seen:
                        raise Bad(l[1], 'this case is there twice')
                    seen.append(c.c)
                    put(f'case {len(seen) - 1}:' if words else f'case {c.c}:')
                self.guards.append(('switch',))
                put('{'), self.scopes.append({}), self.lines(body, out, deep + 1), self.scopes.pop(), put('}')
                self.guards.pop()
            self.n += 1
            out[i] = tab + (f'{{ const char *cs_w{self.n} = {v.c}; switch (' + ' : '.join(f'cs_same(cs_w{self.n}, {c}) ? {j}' for j, c in enumerate(seen)) + (' : ' if seen else '') + '-1) {' if words else f'switch ({v.c}) {{')
            put('}}' if words else '}')
        elif k in ('break', 'continue'):
            to = ('loop', 'switch') if k == 'break' else ('loop',)
            if not any(g[0] in to for g in self.guards):
                raise Bad(at, f'{k} only goes inside a loop' + (' or switch' if k == 'break' else ''))
            self.leave(out, deep, to)
            put(k + ';')
        elif k == 'short':   # => something
            if self.gives == 'void':
                self.s(('do_', at, s[2]) if s[2][0] in ('call', 'set', 'step', 'new', 'await', 'maybe', 'throw') else s, out, deep)
            elif s[2][0] == 'throw':
                self.s(('throws', at, s[2]), out, deep)
            else:
                self.s(('return', at, s[2]), out, deep)
        elif k == 'return':
            if s[2] is None:
                if self.gives is None:
                    self.gives = 'void'
                if self.gives != 'void':
                    raise Bad(at, f'return needs a value here: {shown(self.gives)}')
                put('{'), self.leave(out, deep + 1, ()), put(self.ends + ' return; }')
                return
            if self.gives == 'void':
                raise Bad(s[2][1], 'this method is void, so it returns nothing')
            v = self.x(s[2], self.gives)
            if self.gives is None:   # a => whose type is only seen now
                self.gives = v.t
                if v.t == 'void':
                    return put(v.c + ';')
            t = self.gives
            if t == 'null':
                raise Bad(s[2][1], 'from null no type can be seen')
            v = self.to(v, t, s[2][1])
            if not self.into_task and not any(g[0] in ('try', 'last') for g in self.guards):
                return put(f'return {v.c};')
            self.n += 1
            r = f'cs_r{self.n}'
            put(f'{{ {c_of(t)} {r} = {v.c};'), self.leave(out, deep + 1, ())
            put(f'*({c_of(t)} *)cs_mine->v = {r}; return; }}' if self.into_task else f'return {r}; }}')
        elif k == 'try':
            self.w.tries = self.slow = True
            self.n += 1
            n, last = self.n, s[4]
            if last:
                put(f'{{ CsTry cs_f{n}; cs_try(&cs_f{n}, NULL, 0); if (!_setjmp(cs_f{n}.j)) {{')
                self.guards.append(('last', f'cs_f{n}', last))
            if s[3]:
                kinds = []
                for t, _, _, _, a in s[3]:
                    t = self.type(t or 'Exception', a)
                    if t[0] != 'class' or not self.w.isa(t[1], 'Exception'):
                        raise Bad(a, f'only exceptions can be caught: {shown(t)} does not extend Exception')
                    self.w.want(self.w.info(t[1]))
                    kinds.append(self.w.info(t[1]))
                put(f'{{ static const CsType *const cs_k{n}[] = {{{", ".join(f"&{i.c}_is" for i in kinds)}, 0}}; CsTry cs_t{n}; cs_try(&cs_t{n}, cs_k{n}, {int(any(i.key == "Exception" for i in kinds))}); if (!_setjmp(cs_t{n}.j)) {{')
                self.guards.append(('try', f'cs_t{n}'))
                self.inner(s[2], out, deep + 1)
                self.guards.pop()
                put(f'cs_trying = cs_t{n}.up; }} else {{ void *cs_x{n} = cs_t{n}.caught; int cs_y{n} = 0;')
                self.catching.append(f'cs_x{n}')
                for (t, name, when, body, a), i in zip(s[3], kinds):
                    self.scopes.append({})
                    out.append(f'#line {a[0]} "{self.name}.cs"')
                    put(f'if (!cs_y{n} && cs_isa(cs_x{n}, &{i.c}_is)) {{ ' + (self.declare(name, ('class', i.key), a, f'cs_x{n}') + f' (void){self.scopes[-1][name][1]};' if name else ''))
                    put((f'if ({self.yes(when).c}) ' if when else '') + f'{{ cs_y{n} = 1;')
                    self.lines(body[2], out, deep + 1), put('} }')
                    self.scopes.pop()
                self.catching.pop()
                put(f'if (!cs_y{n}) cs_again(cs_x{n}); }} }}')
            else:
                self.inner(s[2], out, deep + 1)
            if last:
                self.guards.pop()
                put(f'cs_trying = cs_f{n}.up;'), self.inner(last, out, deep + 1)
                put(f'}} else {{ void *cs_x{n} = cs_f{n}.caught;'), self.inner(last, out, deep + 1), put(f'cs_again(cs_x{n}); }} }}')

    def loop(self, s, out, deep):
        self.guards.append(('loop',))
        self.inner(s, out, deep + 1)
        self.guards.pop()

    def rows(self, v, at):
        """What foreach and LINQ go through, as a list. None: it is not a row of anything."""
        k = v.t[0]
        if k in ('arr', 'list', 'seq', 'grid'):
            return v
        if v.t in ('string', 'Mood'):
            return V(f'cs_letters({v.c})', ('seq', 'char'), True)
        if k == 'dict':
            return V(f'cs_pairs(OK(CsDict, {v.c}))', ('seq', ('pair', *v.t[1:])), True)
        if k == 'class' and (f := self.w.field(v.t[1], 'Items')) and f[0].u is self.w.own:   # Stack, Queue, HashSet, a group
            return V(f'OK(struct {self.w.info(v.t[1]).c}, {v.c})->Items', ('seq', f[1][0][1]), v.busy)

    def each(self, s, out, deep, put):
        _, at, t, n, e, body = s
        v = self.x(e)
        self.n += 1
        l, i = f'cs_l{self.n}', f'cs_i{self.n}'
        if v.t == 'string':
            of, head, get, many = 'char', f'Str {l} = {v.c};', lambda c: f'cs_letter({l}, {i}, HERE)', f'cs_length({l})'
        elif v.t[0] == 'dict':
            of, head, get, many = ('pair', *v.t[1:]), f'CsDict *{l} = OK(CsDict, {v.c});', lambda c: f'(CsPair){{{l}, {i}}}', f'{l}->keys->n'
        elif r := self.rows(v, at):
            of, head, get = r.t[1], f'CsList *{l} = {r.c};', lambda c: f'*({c} *)cs_at({l}, {i}, sizeof({c}), HERE)'
            many = f'cs_len({l}, HERE)'
        else:
            raise Bad(e[1], f'foreach goes through a list, an array, a Dictionary or a string, not {self.a(v.t)}')
        want = of if t == 'var' else self.type(t, at)
        self.scopes.append({})
        x = self.to(V(get(c_of(of)), of), want, at)
        put(f'{{ {head} for (int {i} = 0; {i} < {many}; {i}++) {{ {self.declare(n, want, at, x.c)} (void){self.scopes[-1][n][1]};')
        self.loop(body, out, deep), put('}}')
        self.scopes.pop()

    # ---- turning one type into another
    def to(self, v, t, at):
        a = v.t
        if a is None or t is None:
            raise Bad(at, 'the line that makes this has an error')
        if a == t or t[0] == 'ctl' and a[0] == 'ctl' and (t[1] is None or a[1] in (t[1], None)):
            return v
        if a == 'never':
            return V(f'({{ {v.c}; ({c_of(t)}){{0}}; }})', t, True)
        if a in NUMBERS and t in NUMBERS and (NUMBERS[a] < NUMBERS[t] or t == 'byte' and re.fullmatch(r'\d+', v.c) and int(v.c) < 256):
            return V(f'(({c_of(t)}){v.c})', t, v.busy)
        if a == 'null' and not value(t) and t != 'Mood':
            return V('NULL', t)
        if t[0] == 'opt':
            v = self.to(v, t[1], at)
            return V(f'({c_of(t)})cs_some(&({c_of(t[1])}){{{v.c}}}, sizeof({c_of(t[1])}))', t, True)
        if t == 'object' and a not in ('void', 'null'):
            if a[0] == 'class':
                return V(f'(void *){v.c}', t, v.busy)
            if a[0] == 'opt':
                raise Bad(at, f'{self.a(a)} as an object: not in Studio\'s C#. Use .Value')
            return V(f'cs_box(&{self.w.box(a)}, &({c_of(a)}){{{v.c}}}, sizeof({c_of(a)}))', t, True)
        if a[0] == t[0] == 'class' and self.w.isa(a[1], t[1]):
            self.w.want(self.w.info(t[1]))
            return V(f'CS_THIS(struct {self.w.info(t[1]).c}, {v.c})', t, v.busy)
        if t[0] == 'seq' and (r := self.rows(v, at)):
            if r.t[1] == t[1] or r.t[1][0] == t[1][0] == 'class' and self.w.isa(r.t[1][1], t[1][1]):
                return V(r.c, t, r.busy)
        if a[0] == t[0] == 'fn' and len(a[1]) == len(t[1]) and all(c_of(x) == c_of(y) for x, y in zip([*a[1], a[2]], [*t[1], t[2]])):
            return V(v.c, t, v.busy)
        if a[0] == 'task' and t == ('task', 'void'):
            return V(v.c, t, v.busy)
        if {a, t} == {'Mood', 'string'}:
            if t == 'Mood' and v.plain is not None and v.plain not in P.FACES:
                raise Bad(at, f'there is no mood "{v.plain}". There are: ' + ', '.join(P.FACES))
            return V(v.c, t, v.busy, plain=v.plain)
        if a in NUMBERS and t in NUMBERS:
            raise Bad(at, f'{self.a(a)} does not simply go into {self.a(t)}: something may get lost. Write ({t}) before it')
        if a[0] == 'task':
            raise Bad(at, f'here belongs {self.a(t)}, not {self.a(a)}. Write await before it')
        extra = '. Write .ToString() behind it' if t == 'string' and a != 'void' else f'. {t}.Parse(...) makes one of it' if a == 'string' and t in NUMBERS else '. A bool is true or false' if t == 'bool' else '. Write .Value behind it, or ?? and what it is when there is nothing' if a == ('opt', t) else '. Write .ToList() behind it' if t[0] == 'list' and a[0] in ('seq', 'arr') and a[1] == t[1] else '. Write .ToArray() behind it' if t[0] == 'arr' and a[0] in ('seq', 'list') and a[1] == t[1] else f'. Write ({shown(t)}) before it' if a == 'object' or a[0] == t[0] == 'class' and self.w.isa(t[1], a[1]) else ''
        raise Bad(at, f'here belongs {self.a(t)}, not {self.a(a)}' + extra)

    def text(self, v, at, how=''):
        t = v.t
        if how:
            if t[0] == 'opt':
                self.n += 1
                p = f'cs_v{self.n}'
                return V(f'({{ {c_of(t)}{p} = {v.c}; {p} ? {self.text(V(f"(*{p})", t[1]), at, how).c} : ""; }})', 'string', True)
            if t in ('int', 'long', 'byte'):
                return V(f'cs_fmt_int({v.c}, {c_text(how)})', 'string', v.busy)
            if t == 'double':
                return V(f'cs_fmt({v.c}, {c_text(how)})', 'string', v.busy)
            if t == 'DateTime':
                return V(f'cs_date({v.c}, {c_text(how)})', 'string', v.busy)
            raise Bad(at, f'{self.a(t)} knows no way to look like "{how}"')
        if t in ('string', 'Mood'):
            return V(v.c, 'string', v.busy, plain=v.plain)
        if t == 'null':
            return V('""', 'string', plain='')
        if t[0] == 'opt':
            self.n += 1
            p = f'cs_v{self.n}'
            return V(f'({{ {c_of(t)}{p} = {v.c}; {p} ? {self.text(V(f"(*{p})", t[1]), at).c} : ""; }})', 'string', True)
        if t == 'object':
            return V(f'cs_text({v.c})', 'string', v.busy)
        if t == 'TimeSpan':
            return V(f'cs_span({v.c})', 'string', v.busy)
        if t in ('int', 'long', 'double', 'char', 'byte'):
            return V(f'cs_{ {"int": "int", "byte": "int", "long": "int", "double": "num", "char": "char"}[t]}({v.c})', 'string', v.busy)
        if t == 'bool':
            return V(f'({v.c} ? "True" : "False")', 'string', v.busy)
        if t == 'DateTime':
            return V(f'cs_date({v.c}, "dd.MM.yyyy HH:mm:ss")', 'string', v.busy)
        if t[0] == 'enum':
            return V(f'cs_enum({v.c}, {c_text("".join(f"{n}={k}" + chr(10) for k, n in self.w.enums[t[1]].items()))})', 'string', v.busy)
        if t[0] == 'ctl':
            return V(f'cs_str(OK(Control, {v.c})->name)', 'string', v.busy)
        if t[0] == 'class':
            return V(f'cs_text({v.c})', 'string', True)
        if t[0] == 'task':
            raise Bad(at, 'await is missing before this')
        if t == 'void':
            raise Bad(at, 'this gives nothing back, so there is no text of it')
        return V(c_text(shown(t)), 'string')

    # ---- values
    def order(self, vs, make):
        """make([C]) -> C, with the values worked out from left to right, as C# does it; C itself promises no order."""
        if sum(v.busy for v in vs) < 1 or len(vs) < 2 or all(v.plain is not None or re.fullmatch(r'-?\d[\w.]*', v.c) for v in vs if not v.busy) and sum(v.busy for v in vs) < 2:
            return make([v.c for v in vs])
        names, head = [], ''
        for v in vs:
            if v.plain is not None:
                names.append(v.c)
                continue
            self.n += 1
            names.append(f'cs_v{self.n}')
            head += f'{c_of(v.t)} cs_v{self.n} = {v.c}; '
        return f'({{ {head}{make(names)}; }})'

    def dot(self, key, v, n, at):
        """A field or a property of a class, of one (v) or of the class itself (None)."""
        i, f = self.w.field(key, n) or (None, None)
        if f:
            if f[1] and v:
                raise Bad(at, f'{n} is static: write {i.n}.{n}')
            if not f[1] and not v:
                raise Bad(at, f'{n} belongs to one {i.n}, not to all of them')
            self.w.want(i)
            if f[1]:
                return V(f'{i.c}_{n}', f[0], store='lv')
            return V(f'cs_this->{cn(n)}' if v.c == 'cs_this' else f'OK(struct {self.w.info(v.t[1]).c}, {v.c})->{cn(n)}', f[0], v.busy, 'lv')
        get, put = self.w.funcs(key, f'get_{n}'), self.w.funcs(key, f'set_{n}')
        if get or put:
            f = (get or put)[0]
            if f['static'] == bool(v):
                raise Bad(at, f'{n} is static: write {f["owner"].n}.{n}' if v else f'{n} belongs to one {f["owner"].n}, not to all of them')
            r = self.run(get[0], [], at, v) if get else V(None, put[0]['takes'][0][1])
            if put:
                r.store = lambda c: self.run(put[0], [V(c, r.t)], at, v).c
            return r

    def members(self, key):
        return [n.removeprefix('get_') for i in self.w.chain(key) for n in [*i.fields, *i.funcs] if n != i.n and not n.startswith('set_')]

    def local(self, n):
        for s in reversed(self.scopes):
            if n in s:
                return s[n]
        return self.frame.find(n) if self.frame else None

    def x(self, e, want=None, unused=False):
        k, at = e[0], e[1]
        if want and want[0] == 'fn' and k in ('name', 'dot'):
            return self.fn_value(e, want[1], want[2])
        if k in ('set', 'step'):
            return getattr(self, 'x_' + k)(e, at, unused)
        if k in ('maybe', 'await'):
            return getattr(self, 'x_' + k)(e, at, want, unused)
        return getattr(self, 'x_' + {'if?': 'pick'}.get(k, k))(e, at, want)

    def x_num(self, e, at, want):
        if want == 'double' and e[2] == 'int':
            return V(e[3] + '.0' if e[3][:2].lower() != '0x' else f'(double){e[3]}', 'double')
        return V(e[3] + ('ll' if e[2] == 'long' else ''), e[2])

    def x_str(self, e, at, want):
        return V(c_text(e[2]), 'string', plain=e[2])

    def x_char(self, e, at, want):
        return V(str(e[2]), 'char')

    def x_bool(self, e, at, want):
        return V(str(e[2]), 'bool')

    def x_null(self, e, at, want):
        return V('NULL', 'null')

    def x_this(self, e, at, want):
        if self.me:
            if self.static:
                raise Bad(at, 'a static method has no this')
            return V('cs_this', ('class', self.me))
        if self.form:
            return V(self.name, 'Form')
        raise Bad(at, 'there is no this here')

    def x_base(self, e, at, want):
        i = self.me and not self.static and self.w.info(self.me)
        if not i or not i.up:
            raise Bad(at, 'there is no base here')
        return V(f'CS_THIS(struct {self.w.info(i.up).c}, cs_this)', ('class', i.up), plain='base')

    def x_hole(self, e, at, want):
        return self.holes[-1]

    def x_maybe(self, e, at, want, unused=False):
        """a?.b: only when there is an a."""
        v = self.x(e[2])
        if value(v.t) or v.t in ('void', 'Mood'):
            raise Bad(at, f'{self.a(v.t)} is never null: write . and not ?.')
        self.n += 1
        p = f'cs_v{self.n}'
        self.holes.append(V(f'(*{p})', v.t[1]) if v.t[0] == 'opt' else V(p, v.t))
        r = self.x(e[3], unused=True) if unused else self.x(e[3])
        self.holes.pop()
        if r.t == 'void' or unused:
            return V(f'({{ {c_of(v.t)} {p} = {v.c}; if ({p}) {{ (void){r.c}; }} }})', 'void', True)
        t = ('opt', r.t) if value(r.t) else r.t
        return V(f'({{ {c_of(v.t)} {p} = {v.c}; {p} ? {self.to(r, t, at).c} : NULL; }})', t, True)

    def x_default(self, e, at, want):
        t = self.type(e[2], at) if e[2] else want
        if not t:
            raise Bad(at, 'default of what? Write default(int)')
        return V(f'({c_of(t)}){{0}}' if t != 'Mood' else '"calm"', t)

    def x_throw(self, e, at, want):
        if not e[2]:
            if not self.catching:
                raise Bad(at, 'throw; alone passes on what was caught, so it only goes inside catch { }')
            return V(f'cs_again({self.catching[-1]})', 'never', True)
        v = self.x(e[2])
        if v.t[0] != 'class' or not self.w.isa(v.t[1], 'Exception'):
            raise Bad(e[2][1], f'only exceptions can be thrown, as in throw new Exception("..."), not {self.a(v.t)}')
        return V(f'cs_throw({v.c}, HERE)', 'never', True)

    def x_await(self, e, at, want, unused=False):
        v = self.x(e[2])
        if not self.runs:
            raise Bad(at, 'await only goes inside an async method: write async before it, as in async void button1_click(...)')
        if v.t is None or v.t[0] != 'task':
            raise Bad(e[2][1], f'await waits for a Task, not for {self.a(v.t)}')
        c = f'cs_await({v.c}, HERE)'
        return V(c, 'void', True) if v.t[1] == 'void' or unused else V(f'(*({c_of(v.t[1])} *){c})', v.t[1], True)

    def x_is(self, e, at, want):
        v = self.x(e[2])
        self.n += 1
        p = f'cs_v{self.n}'
        return V(f'({{ {c_of(v.t)} {p} __attribute__((unused)) = {v.c}; {self.fits(V(p, v.t), e[3])}; }})', 'bool', True)

    def fits(self, v, p):
        """Whether a value is what a pattern says, as C."""
        k, at = p[0], p[1]
        if k == 'any':
            return '1'
        if k == 'not':
            return f'!({self.fits(v, p[2])})'
        if k in ('and', 'or'):
            return f'({self.fits(v, p[2])} {"&&" if k == "and" else "||"} {self.fits(v, p[3])})'
        self.holes.append(v)
        try:
            if k == 'fixed':
                x = self.x_two(('two', at, '==', ('hole', at), p[2]), at, None)
                return x.c
            if k == 'than':
                return self.x_two(('two', at, p[2], ('hole', at), p[3]), at, None).c
        finally:
            self.holes.pop()
        t = v.t if p[2] is None else self.type(p[2], at)   # ('type', at, type, name)
        c, got = self.test(v, t, at)
        if p[3]:
            self.early.append(self.declare(p[3], t, at))
            l = self.scopes[-1][p[3]][1]
            return f'({c} && ({l} = {got}, 1))'
        return c

    def test(self, v, t, at):
        """Whether v is a t, and v as a t."""
        if v.t == t:
            return ('1' if value(t) else f'{v.c} != NULL'), v.c
        if v.t == ('opt', t):
            return f'{v.c} != NULL', f'*{v.c}'
        if v.t == 'object' or v.t[0] == t[0] == 'class':
            if t[0] == 'class':
                i = self.w.info(t[1])
                self.w.want(i)
                if v.t != 'object' and not i.face and not self.w.info(v.t[1]).face and not self.w.isa(t[1], v.t[1]) and not self.w.isa(v.t[1], t[1]):
                    raise Bad(at, f'{self.a(v.t)} is never {self.a(t)}')
                return f'cs_isa({v.c}, &{i.c}_is)', f'({c_of(t)}){v.c}'
            return f'cs_isa({v.c}, &{self.w.box(t)})', f'*({c_of(t)} *)((CsBox *){v.c})->v'
        if v.t[0] == t[0] == 'ctl':
            return f'({v.c} && {v.c}->kind == K_{t[1].upper()})', v.c
        raise Bad(at, f'{self.a(v.t)} is never {self.a(t)}')

    def x_as(self, e, at, want):
        v, t = self.x(e[2]), self.type(e[3], at)
        if value(t):
            raise Bad(at, f'as gives null when it is something else, and {self.a(t)} is never null. Use is')
        self.n += 1
        p = f'cs_v{self.n}'
        c, got = self.test(V(p, v.t), t, at)
        return V(f'({{ {c_of(v.t)} {p} = {v.c}; {c} ? {got} : NULL; }})', t, True)

    def x_choose(self, e, at, want):
        """x switch { 1 => "one", _ => "many" }"""
        v = self.x(e[2])
        self.n += 1
        p, t, ways = f'cs_v{self.n}', want, []
        for pat, when, x in e[3]:
            self.scopes.append({})
            c = self.fits(V(p, v.t), pat) + (f' && {self.yes(when).c}' if when else '')
            r = self.x(x, want)
            self.scopes[-2].update(self.scopes.pop())
            ways.append((c, r, x[1]))
            if r.t not in ('never', 'null') and (not t or t in NUMBERS and r.t in NUMBERS and NUMBERS[r.t] > NUMBERS[t]) and want is None:
                t = r.t
        if not t:
            raise Bad(at, 'from this no type can be seen')
        self.w.tries |= False
        out = f'({{ cs_die(5, HERE, "none of the cases fits"); ({c_of(t)}){{0}}; }})' if ways[-1][0] != '1' else None
        for c, r, a in reversed(ways):
            r = self.to(r, t, a).c
            out = r if out is None else f'{c} ? {r} : {out}'
        return V(f'({{ {c_of(v.t)} {p} __attribute__((unused)) = {v.c}; {out}; }})', t, True)

    def x_newgrid(self, e, at, want):
        t = self.type(e[2], at)
        a, b = (self.to(self.x(x), 'int', x[1]) for x in e[3:])
        return V(self.order([a, b], lambda c: f'cs_grid({c[0]}, {c[1]}, sizeof({c_of(t)}), HERE)'), ('grid', t), True)

    def x_ref(self, e, at, want):
        raise Bad(at, 'ref goes with a method that takes ref')

    def x_named(self, e, at, want):
        raise Bad(at, f'this has no {e[2]}: to say it by name')

    def x_shown(self, e, at, want):
        return self.text(self.x(e[2]), e[2][1], e[3])

    def join(self, vs):
        vs = [v for v in vs if v.plain != ''] or [V('""', 'string', plain='')]
        if len(vs) == 1:
            return V(vs[0].c, 'string', vs[0].busy, plain=vs[0].plain)
        return V(self.order(vs, lambda c: f'cs_cat({len(vs)}, ' + ', '.join(c) + ')'), 'string', any(v.busy for v in vs))

    def x_joined(self, e, at, want):
        return self.join([self.x(p) for p in e[2]])

    def x_name(self, e, at, want):
        n = e[2]
        if l := self.local(n):
            if l[0] is None:
                raise Bad(at, f'the line that makes {n} has an error')
            return V(l[1], l[0], store='lv')
        if self.me:
            f, get = self.w.field(self.me, n), self.w.funcs(self.me, f'get_{n}') or self.w.funcs(self.me, f'set_{n}')
            if f or get:
                still = f[1][1] if f else get[0]['static']
                if not still and self.static:
                    raise Bad(at, f'{n} belongs to one {self.me}, and a static method has none')
                return self.dot(self.me, None if still else V('cs_this', ('class', self.me)), n, at)
        if v := self.mine(n, at):
            return v
        if n in self.controls:
            return V(n, ('ctl', self.controls[n]))
        if n in self.w.project.forms:
            return V(n, 'Form')
        if n.lower() == 'orcinus' and (o := next((c for c, k in self.controls.items() if k == 'orcinus'), None)):
            return V(o, ('ctl', 'orcinus'))
        if n == 'Controls' and self.form:
            return V(f'cs_controls({self.name})', ('list', ('ctl', None)), True)
        if fs := self.w.funcs(self.me, n) if self.me else [] or self.funcs.get(n):
            if want and want[0] == 'fn':
                return self.fn_value(e, want[1], want[2])
            raise Bad(at, f'{n} is a method: call it with {n}()')
        every = [*self.fields, *self.funcs, *self.controls, *self.w.project.forms, *[x for s in self.scopes for x in s], *(self.members(self.me) if self.me else [])]
        near = next((x for x in every if x.lower() == n.lower()), None)
        if near:
            raise Bad(at, f'there is no {n}. Do you mean {near}?')
        raise Bad(at, f'there is no {n} here' + (': Orcinus is not on this form' if n.lower() == 'orcinus' else ''))

    def mine(self, n, at):
        """A field or a property of this file, outside of the classes."""
        if n in self.fields:
            return V(cn(n), self.fields[n][0], store='lv')
        get, put = self.funcs.get(f'get_{n}'), self.funcs.get(f'set_{n}')
        if get or put:
            r = self.run(get[0], [], at) if get else V(None, put[0]['takes'][0][1])
            if put:
                r.store = lambda c: self.run(put[0], [V(c, r.t)], at).c
            return r

    def other(self, form, n, at):
        """What another form has in its code: its field, or its methods."""
        u = self.w.units.get(form)
        if u and n in u.fields:
            t, c = u.fields[n][0], f'cs_{form}__{n}'
            if n not in u.exports:
                u.exports[n] = f'{c_of(t)} *{c}(void)\n{{\n\treturn &{cn(n)};\n}}\n', None
                u.heads.append(f'{c_of(t)} *{c}(void)')
            return V(f'(*{c}())', t, store='lv')
        out = []
        for f in (u.funcs.get(n, []) if u else []):
            if not f['event'] and not f['open']:
                c = f'cs_{form}__{f["c"]}'
                if c not in u.exports:
                    h = u.c_head(f).replace(f['c'] + '(', c + '(', 1)
                    u.exports[c] = f'{h}\n{{\n\t{"" if f["gives"] == "void" else "return "}{f["c"]}({", ".join(cn(p) for p, _, _ in f["takes"])});\n}}\n', None
                    u.heads.append(h)
                out.append({**f, 'c': c})
        return out

    def static_of(self, e):
        """The type a name stands for: Math, Song, Color..., or None when it is a value."""
        if e[0] == 'dot':   # Orcinus.Mood
            return e[3] if self.static_of(e[2]) and low(e[3]) == 'mood' else None
        if e[0] != 'name' or self.local(e[2]):
            return None
        n = e[2]
        if (self.me and (self.w.field(self.me, n) or self.w.funcs(self.me, f'get_{n}'))) and n not in self.w.enums and n not in self.w.classes:
            return None
        if n in self.w.classes or n in self.w.enums:
            return n
        if n in self.fields or n in self.controls or self.me and self.w.field(self.me, n):
            return None
        return n if n in ('Task', 'TimeSpan', 'Comparer', 'Math', 'Console', 'Array', 'MessageBox', 'DateTime', 'Random', 'Convert', 'Color', 'File', *BASIC) or low(n) == 'mood' or low(n) in BY_NAME and n[0].isupper() else None

    def x_dot(self, e, at, want):
        n = e[3]
        if s := self.static_of(e[2]):
            if s in self.w.enums:
                if n not in self.w.enums[s]:
                    raise Bad(at, f'{s} has no {n}. It has ' + ', '.join(self.w.enums[s]))
                return V(str(self.w.enums[s][n]), ('enum', s))
            if s in self.w.classes and not self.w.classes[s][1][6]:
                if v := self.dot(s, None, n, at):
                    return v
                if want and want[0] == 'fn' and self.w.funcs(s, n):
                    return self.fn_value(e, want[1], want[2])
                raise Bad(at, f'{s} has no static {n}')
            if low(s) == 'mood':
                if n.lower() not in P.FACES:
                    raise Bad(at, f'there is no mood {n}. There are: ' + ', '.join(f.title() for f in P.FACES))
                return V(c_text(n.lower()), 'Mood', plain=n.lower())
            fixed = {('Math', 'PI'): ('M_PI', 'double'), ('Math', 'E'): ('M_E', 'double'), ('int', 'MaxValue'): ('INT_MAX', 'int'), ('int', 'MinValue'): ('INT_MIN', 'int'), ('long', 'MaxValue'): ('LLONG_MAX', 'long'), ('double', 'MaxValue'): ('1.7976931348623157e308', 'double'), ('DateTime', 'Today'): ('cs_today()', 'DateTime'), ('TimeSpan', 'Zero'): ('0', 'TimeSpan'), ('byte', 'MaxValue'): ('255', 'int'), ('double', 'NaN'): ('NAN', 'double'), ('double', 'PositiveInfinity'): ('INFINITY', 'double'), ('long', 'MinValue'): ('LLONG_MIN', 'long'), ('double', 'MinValue'): ('-1.7976931348623157e308', 'double'), ('Task', 'CompletedTask'): ('cs_delay(0)', ('task', 'void')), ('DateTime', 'Now'): ('(long long)time(NULL)', 'DateTime'), ('string', 'Empty'): ('""', 'string'),
                     ('Color', 'White'): ('(int)rgb(255, 255, 255)', 'int'), ('Color', 'Black'): ('(int)rgb(0, 0, 0)', 'int'), ('Color', 'Gray'): ('(int)rgb(128, 128, 128)', 'int'), ('Color', 'Red'): ('(int)rgb(229, 20, 0)', 'int'), ('Color', 'Green'): ('(int)rgb(96, 169, 23)', 'int'), ('Color', 'Blue'): ('(int)rgb(27, 161, 226)', 'int')}
            if v := fixed.get((s, n)):
                return V(*v)
            raise Bad(at, f'{s} has no {n}' + (' without (...)' if self.has_call(s, n) else ''))
        v = self.x(e[2])
        t = v.t
        if t == 'Form':
            if n in self.w.project.forms:
                return V(n, 'Form')
            form = self.w.project.forms.get(v.c)
            c = next((c for c in form.controls if c['name'] == n), None) if form else None
            if c:
                return V(f'{v.c}_{n}', ('ctl', c['kind']))
            if low(n) in ('text', 'title'):
                return V(f'cs_str({v.c}->title)', 'string', store=lambda x: f'set_title({v.c}, "%s", {x})')
            if n.lower() == 'controls':
                return V(f'cs_controls({v.c})', ('list', ('ctl', None)), True)
            if low(n) in ('w', 'h', 'width', 'height'):
                return V(f'{v.c}->{low(n)[0]}', 'int')
            if v.c == self.name and (r := self.mine(n, at)):
                return r
            if v.c == self.name and n in self.funcs and want and want[0] == 'fn':
                return self.fn_value(('name', at, n), want[1], want[2])
            if v.c in self.w.units and v.c != self.name and isinstance(r := self.other(v.c, n, at), V):
                return r
            raise Bad(at, f'{v.c} has no {n}')
        if t[0] == 'ctl':
            return self.part(v, n, at)
        if t[0] == 'class':
            if r := self.dot(t[1], v, n, at):
                return r
            if self.w.funcs(t[1], n):
                if want and want[0] == 'fn':
                    return self.fn_value(e, want[1], want[2])
                raise Bad(at, f'{n} is a method: call it with {n}()')
            near = next((x for x in self.members(t[1]) if x.lower() == n.lower()), None)
            raise Bad(at, f'{t[1]} has no {n}' + (f'. Do you mean {near}?' if near else ''))
        if t[0] == 'opt' and n in ('Value', 'HasValue'):
            return V(f'(*OK({c_of(t[1])}, {v.c}))', t[1], v.busy) if n == 'Value' else V(f'({v.c} != NULL)', 'bool', v.busy)
        if t[0] == 'grid' and n == 'Length':
            return V(f'cs_len({v.c}, HERE)', 'int', v.busy)
        if t == 'TimeSpan' and (by := {'TotalSeconds': 1, 'TotalMinutes': 60, 'TotalHours': 3600, 'TotalDays': 86400, 'TotalMilliseconds': .001}.get(n)):
            return V(f'({v.c} / {float(by)})', 'double', v.busy)
        if t == 'TimeSpan' and (by := {'Seconds': (1, 60), 'Minutes': (60, 60), 'Hours': (3600, 24), 'Days': (86400, 1 << 30)}.get(n)):
            return V(f'((int)fmod({v.c} / {by[0]}, {by[1]}))', 'int', v.busy)
        if t == 'DateTime' and n in ('DayOfWeek', 'DayOfYear', 'Date'):
            return V(f'cs_date_part({v.c}, {6 if n == "DayOfWeek" else 7})', ('enum', 'DayOfWeek') if n == 'DayOfWeek' else 'int', v.busy) if n != 'Date' else V(f'cs_day({v.c})', 'DateTime', v.busy)
        if t[0] == 'task':
            raise Bad(at, f'{n} of a Task: write await before it, then it is there')
        l = n.lower()
        if t in ('string', 'Mood') and l == 'length':
            return V(f'cs_length({v.c})', 'int', v.busy)
        if t[0] in ('arr', 'list') and l == ('length' if t[0] == 'arr' else 'count'):
            return V(f'cs_len({v.c}, HERE)', 'int', v.busy)
        if t[0] == 'items' and l == 'count':
            return V(f'OK(Control, {v.c})->count', 'int', v.busy)
        if t[0] == 'dict' and l == 'count':
            return V(f'OK(CsDict, {v.c})->keys->n', 'int', v.busy)
        if t[0] == 'dict' and l == 'values':
            return V(f'OK(CsDict, {v.c})->vals', ('list', t[2]), v.busy)
        if t[0] == 'dict' and l == 'keys':
            if t[1] not in ('string', 'long'):
                raise Bad(at, 'Keys: go through the Dictionary itself: foreach (var p in it) ... p.Key')
            return V(f'OK(CsDict, {v.c})->keys', ('list', t[1]), v.busy)
        if t[0] == 'pair' and l in ('key', 'value'):
            c = f'({v.c})'
            return V(f'({c_of(t[1])})(({"Str" if t[1] == "string" else "long long"} *){c}.d->keys->v)[{c}.i]', t[1]) if l == 'key' else V(f'(({c_of(t[2])} *){c}.d->vals->v)[{c}.i]', t[2])
        if t == 'DateTime' and l in (parts := ['year', 'month', 'day', 'hour', 'minute', 'second']):
            return V(f'cs_date_part({v.c}, {parts.index(l)})', 'int', v.busy)
        if t == 'Place' and (m := {'lat': 'lat', 'lon': 'lon', 'height': 'height', 'accuracy': 'accuracy', 'speed': 'speed', 'course': 'course', 'sure': 'sure', 'refused': 'refused', 'satellites': 'satellites'}.get(l)):
            return V(f'OK(Place, {v.c})->{m}', 'bool' if m in ('sure', 'refused') else 'int' if m == 'satellites' else 'double', v.busy)
        raise Bad(at, f'{shown(t)} has no {n}' if t != 'null' else 'null has nothing in it')

    def part(self, v, n, at):
        kind, l = v.t[1], low(n)
        c = f'OK(Control, {v.c})' if v.c not in self.controls else v.c
        if l == 'tag':
            return V(f'{c}->tag', 'object', v.busy, 'lv')
        if l == 'form':
            return V(f'{c}->form', 'Form', v.busy)
        if l == 'items':
            return V(v.c, ('items', kind), v.busy)
        p = property_of(kind, n)
        if not p:
            names = [q[1] for q in P.KINDS[kind][2]] if kind else []
            raise Bad(at, f'{shown(v.t)} has no {n}' + (f'. It has {", ".join(names)}' if names else ''))
        f, t, setter = p
        if f is None:
            raise Bad(at, f'{t} can only be set in the designer')
        if t == 'Mood':
            return V(f'cs_moods[{c}->face]', 'Mood', v.busy, lambda x: f'set_face({v.c}, {x})')
        if t == 'string':
            return V(f'cs_str({c}->{f})', 'string', v.busy, (lambda x: f'{setter}({v.c}, ' + ('' if setter == 'set_picture' else '"%s", ') + f'cs_cat(1, {x}))') if setter else None)
        return V(f'{c}->{f}', t, v.busy, 'lv')

    def x_at(self, e, at, want):
        v = self.x(e[2])
        t = v.t
        if len(e) == 5 or t and t[0] == 'grid':
            if len(e) != 5 or t[0] != 'grid':
                raise Bad(at, f'{shown(t)} takes {"[y, x]" if t[0] == "grid" else "one number in [ ]"}')
            i = [self.to(self.x(x, 'int'), 'int', x[1]) for x in e[3:]]
            return V(f'(*({c_of(t[1])} *)' + self.order([v, *i], lambda c: f'cs_cell({", ".join(c)}, sizeof({c_of(t[1])}), HERE)') + ')', t[1], v.busy or any(x.busy for x in i), 'lv')
        if t[0] == 'class' and (r := self.rows(v, at)):
            v, t = r, r.t
        if t[0] == 'dict':
            i = self.to(self.x(e[3], t[1]), t[1], e[3][1])
            c = lambda add: self.order([v, i], lambda c: f'({c_of(t[2])} *)cs_val({c[0]}, {self.key(t, c[1])}, sizeof({c_of(t[2])}), {add}, HERE)')
            r = V(f'(*{c(0)})', t[2], v.busy or i.busy, 'lv')
            r.adds = f'(*{c(1)})'
            return r
        i = self.to(self.x(e[3], 'int'), 'int', e[3][1])
        if t[0] in ('arr', 'list', 'seq'):
            return V(f'(*({c_of(t[1])} *)' + self.order([v, i], lambda c: f'cs_at({c[0]}, {c[1]}, sizeof({c_of(t[1])}), HERE)') + ')', t[1], v.busy or i.busy, 'lv')
        if t in ('string', 'Mood'):
            return V(self.order([v, i], lambda c: f'cs_letter({c[0]}, {c[1]}, HERE)'), 'char', v.busy or i.busy)
        if t[0] == 'items':
            return V(self.order([V(v.c, ('ctl', t[1]), v.busy), i], lambda c: f'cs_str(list_text({c[0]}, {c[1]}))'), 'string', v.busy or i.busy)
        raise Bad(at, f'{self.a(t)} has no rows, so no [ ]')

    def key(self, t, c):
        return f'{c}, 0' if t[1] == 'string' else f'NULL, {c}'

    def x_one(self, e, at, want):
        op, v = e[2], self.x(e[3], want)
        if op == '!':
            if v.t != 'bool':
                raise Bad(at, f'! goes before true or false, not before {self.a(v.t)}')
            return V(f'!({v.c})', 'bool', v.busy)
        if v.t not in NUMBERS or op == '~' and v.t == 'double':
            raise Bad(at, f'{op} goes before a number, not before {self.a(v.t)}')
        return V(f'({op}{v.c})' if v.c[0] not in '+-' else f'({op}({v.c}))', 'int' if v.t in ('char', 'byte') else v.t, v.busy)

    def x_two(self, e, at, want):
        op = e[2]
        a = self.x(e[3], want if op in '+-*/' and want == 'double' and e[3][0] == 'num' and e[4][0] == 'num' and op != '/' else None)
        b = self.x(e[4])
        busy = a.busy or b.busy
        for v, x in ((a, e[3]), (b, e[4])):
            if v.t is None:
                raise Bad(x[1], 'the line that makes this has an error')
            if v.t == 'void':
                raise Bad(x[1], 'this gives nothing back')
            if v.t[0] == 'task':
                raise Bad(x[1], 'await is missing before this')
        two = lambda x, y, make: self.order([x, y], make)
        if op in ('&&', '||'):
            for v, x in ((a, e[3]), (b, e[4])):
                if v.t != 'bool':
                    raise Bad(x[1], f'{op} needs true or false on both sides, not {self.a(v.t)}')
            return V(f'({a.c} {op} {b.c})', 'bool', busy)
        if op == '??':
            t = b.t if a.t == 'null' else a.t
            if value(t) or t in ('void', 'Mood'):
                raise Bad(at, f'{self.a(t)} is never null, so ?? has nothing to do here')
            if t[0] == 'opt' and b.t not in ('null', t):
                b = self.to(b, t[1], e[4][1])
                self.n += 1
                return V(f'({{ {c_of(t)} cs_v{self.n} = {a.c}; cs_v{self.n} ? *cs_v{self.n} : {b.c}; }})', t[1], busy)
            b = self.to(b, t, e[4][1])
            self.n += 1
            return V(f'({{ {c_of(t)} cs_v{self.n} = {a.c}; cs_v{self.n} ? cs_v{self.n} : {b.c}; }})', t, busy)
        if op == '+' and 'string' in (a.t, b.t) or op == '+' and 'Mood' in (a.t, b.t):
            parts = []
            for v, x in ((a, e[3]), (b, e[4])):
                parts += v.parts if hasattr(v, 'parts') else [self.text(v, x[1])]
            r = self.join(parts)
            r.parts = parts
            return r
        if 'opt' in (a.t[0], b.t[0]) and 'null' not in (a.t, b.t):   # int? with int: false when there is nothing
            self.n += 2
            n, names, there = self.n, [], []
            for v, k in ((a, n - 1), (b, n)):
                names.append(V(f'(*cs_v{k})' if v.t[0] == 'opt' else f'cs_v{k}', v.t[1] if v.t[0] == 'opt' else v.t))
                there += [f'cs_v{k}'] if v.t[0] == 'opt' else []
            self.holes += names[::-1]
            h1, h2 = names
            r = self.pair(at, op, h1, h2)
            del self.holes[-2:]
            head = f'({{ {c_of(a.t)} cs_v{n - 1} = {a.c}; {c_of(b.t)} cs_v{n} = {b.c}; '
            if r.t == 'bool':
                both = f'({" && ".join(there)} && {r.c})' + (f' || (!{there[0]} && !{there[1]})' if op == '==' and len(there) == 2 else '')
                return V(head + (f'!({" && ".join(there)} && {self.pair(at, "==", h1, h2).c}' + (f' || (!{there[0]} && !{there[1]})' if len(there) == 2 else '') + '); })' if op == '!=' else both + '; })'), 'bool', True)
            return V(head + f'{" && ".join(there)} ? {self.to(r, ("opt", r.t), at).c} : NULL; }})', ('opt', r.t), True)
        if op in ('==', '!='):
            if {a.t, b.t} <= {'string', 'Mood', 'null'} and a.t != b.t or a.t == b.t and a.t in ('string', 'Mood'):
                for v, o in ((a, b), (b, a)):
                    if v.t == 'Mood' and o.plain is not None:
                        self.to(V(o.c, 'string', plain=o.plain), 'Mood', at)
                return V(two(a, b, lambda c: ('' if op == '==' else '!') + f'cs_same({c[0]}, {c[1]})'), 'bool', busy)
            if not (a.t in NUMBERS and b.t in NUMBERS):
                if a.t != b.t and not (a.t[0] == b.t[0] == 'ctl') and not (a.t[0] == b.t[0] == 'class' and (self.w.isa(a.t[1], b.t[1]) or self.w.isa(b.t[1], a.t[1]) or self.w.info(a.t[1]).face or self.w.info(b.t[1]).face)):
                    for x, y in ((a, b), (b, a)):
                        if x.t == 'null':
                            self.to(x, y.t, at)
                            break
                    else:
                        raise Bad(at, f'{self.a(a.t)} cannot be compared with {self.a(b.t)}')
            if 'pair' in (a.t[0], b.t[0]):
                raise Bad(at, 'compare their Key or their Value')
            return V('(' + two(a, b, lambda c: f'{c[0]} {op} (void *){c[1]}' if a.t[0] == b.t[0] == 'class' and a.t != b.t else f'{c[0]} {op} {c[1]}') + ')', 'bool', busy)
        if op in ('&', '|', '^') and a.t == b.t == 'bool':
            return V('(' + two(a, b, lambda c: f'{c[0]} {op} {c[1]}') + ')', 'bool', busy)
        if op in ('<', '>', '<=', '>=') and a.t == b.t and (a.t in ('DateTime', 'TimeSpan') or a.t[0] == 'enum'):
            return V('(' + two(a, b, lambda c: f'{c[0]} {op} {c[1]}') + ')', 'bool', busy)
        if op == '-' and a.t == b.t == 'DateTime':
            return V('(double)(' + two(a, b, lambda c: f'{c[0]} - {c[1]}') + ')', 'TimeSpan', busy)
        if op in '+-' and b.t == 'TimeSpan' and a.t in ('DateTime', 'TimeSpan'):
            return V(f'({c_of(a.t)})(' + two(a, b, lambda c: f'{c[0]} {op} {c[1]}') + ')', a.t, busy)
        if op in ('|', '&') and a.t == b.t and a.t[0] == 'enum':
            return V('(' + two(a, b, lambda c: f'{c[0]} {op} {c[1]}') + ')', a.t, busy)
        if a.t not in NUMBERS or b.t not in NUMBERS:
            raise Bad(at, f'{op} does not go with {self.a(a.t)} and {self.a(b.t)}')
        if op in ('<', '>', '<=', '>='):
            return V('(' + two(a, b, lambda c: f'{c[0]} {op} {c[1]}') + ')', 'bool', busy)
        t = max(a.t, b.t, 'int', key=NUMBERS.get)
        if op in ('&', '|', '^', '<<', '>>') and t == 'double':
            raise Bad(at, f'{op} is for whole numbers')
        if op in ('<<', '>>'):
            t = 'int' if a.t in ('char', 'byte') else a.t
        if op == '/' and t != 'double' and re.fullmatch(r'0(ll)?', b.c) or op == '%' and re.fullmatch(r'0(ll)?', b.c):
            raise Bad(at, 'nothing can be divided by 0')
        if op == '%' and t == 'double':
            return V(two(a, b, lambda c: f'fmod({c[0]}, {c[1]})'), t, busy)
        if op in '/%' and t != 'double' and not re.fullmatch(r'\d+(ll)?', b.c):   # on the phone dividing by 0 would silently be 0
            b = V(f'({c_of(b.t)})cs_nz({b.c}, HERE)', b.t, True)
        a, b = (self.to(v, t, at) if v.t in NUMBERS and NUMBERS[v.t] < NUMBERS[t] and t != 'int' else v for v in (a, b))
        return V('(' + two(a, b, lambda c: f'{c[0]} {op} {c[1]}') + ')', t, busy)

    def pair(self, at, op, a, b):
        self.holes += [a, b]
        hole = self.x_hole
        left = [a, b]
        self.x_hole = lambda *w: left.pop(0) if left else b
        try:
            return self.x_two(('two', at, op, ('hole', at), ('hole', at)), at, None)
        finally:
            self.x_hole = hole
            del self.holes[-2:]

    def x_pick(self, e, at, want):
        q, a, b = self.yes(e[2]), self.x(e[3], want), self.x(e[4], want)
        if a.t in NUMBERS and b.t in NUMBERS:
            t = max(a.t, b.t, key=NUMBERS.get)
        else:
            t = want if want and want not in ('void', 'object') else b.t if a.t in ('null', 'never') else a.t
            if t and value(t) and 'null' in (a.t, b.t):
                t = 'opt', t
            if a.t and b.t and b.t[0] == a.t[0] == 'class' and not want and self.w.isa(a.t[1], b.t[1]):
                t = b.t
        a, b = self.to(a, t, e[3][1]), self.to(b, t, e[4][1])
        return V(f'({q.c} ? {a.c} : {b.c})', t, q.busy or a.busy or b.busy)

    def x_cast(self, e, at, want):
        t = self.type(e[2], at)
        v = self.x(e[3], t if t[0] in ('fn', 'opt') else None)
        if t[0] == 'opt' and v.t in NUMBERS and t[1] in NUMBERS:
            return self.to(V(f'(({c_of(t[1])})({v.c}))', t[1], v.busy), t, at)
        if v.t and v.t[0] == 'opt' and t in NUMBERS:
            v = V(f'(*OK({c_of(v.t[1])}, {v.c}))', v.t[1], v.busy)
        if v.t in NUMBERS and t in NUMBERS or v.t and (v.t in NUMBERS or v.t[0] == 'enum') and (t in NUMBERS or t[0] == 'enum'):
            return V(f'(({c_of(t)})({v.c}))', t, v.busy)
        if t[0] == 'class' and (v.t == 'object' or v.t[0] == 'class' and not self.w.isa(v.t[1], t[1])):
            i = self.w.info(t[1])
            self.w.want(i)
            return V(f'(({c_of(t)})cs_cast({v.c}, &{i.c}_is, HERE))', t, True)
        if v.t == 'object' and t != 'object':   # what came out of a Tag
            return V(f'(*({c_of(t)} *)cs_unbox({v.c}, &{self.w.box(t)}, HERE))', t, True)
        if v.t and v.t[0] == t[0] == 'ctl':
            return V(v.c, t, v.busy)
        if t == 'string' and v.t in NUMBERS:
            raise Bad(at, 'a text of it: .ToString()')
        return self.to(v, t, at)

    def x_arrow(self, e, at, want):
        if want and want[0] == 'fn':
            return self.closure(e, want[1], want[2])
        if len(e) > 4 and all(e[4]):
            return self.closure(e, tuple(self.type(t, at) for t in e[4]), None)
        raise Bad(at, 'what goes into this => ? Say it: Func<int, int> f = x => x * 2, or (int x) => x * 2' if not want else f'here belongs {self.a(want)}, not a =>')

    def closure(self, e, takes, gives, task=False):
        """A => becomes a function of its own. cs_e are the boxes of what it uses from around it."""
        _, at, names, body, types = e
        if len(names) == 2 and len(takes) == 1 and takes[0][0] == 'ctl':   # (sender, args) =>
            names = names[:1]
        if len(names) > len(takes) or len(names) < len(takes) and names:
            raise Bad(at, f'this => is called with {len(takes) or "nothing"}, not with {len(names) or "nothing"}')
        self.n += 1
        n, me = self.n, self.me and not self.static
        keep = self.scopes, self.frame, self.gives, self.guards, self.ends, self.caught, self.catching, self.slow, self.into_task, self.runs, self.holes, self.early
        frame = self.frame = Frame(self.scopes, self.frame)
        self.scopes, self.guards, self.ends, self.caught, self.catching, self.slow, self.early = [{}], [], '', self.used_later(body), [], False, []
        self.gives = gives
        self.runs, self.into_task = task, False
        if task:
            self.gives = gives[1] if gives and gives != 'void' else gives
            self.into_task = self.gives != 'void'
        out, args = [], []
        for i, t in enumerate(takes):
            x = names[i] if i < len(names) else None
            if x and types and types[i:] and types[i] and self.type(types[i], at) != t:
                raise Bad(at, f'{x} is {self.a(t)} here')
            c = cn(x) if x else f'cs_u{i}'
            args.append(f'{c_of(t)} {c} __attribute__((unused))')
            if x and x in self.scopes[0]:
                raise Bad(at, f'{x} is there twice')
            if x and x in self.caught:
                out.append(f'\t{c_of(t)} *{c}__box = cs_new(sizeof({c_of(t)}), 0); *{c}__box = {c};')
                self.scopes[0][x] = t, f'(*{c}__box)', f'{c}__box'
            elif x:
                self.scopes[0][x] = t, c
        self.scopes.append({})
        try:
            self.lines(body[2], out, 1)
            r = self.gives if self.gives is not None else 'void'
            if r != 'void' and not self.leaves(body) and body[2]:
                raise Bad(body[3], f'this => has to return a value here: {shown(r)}')
            slow = self.slow
        finally:
            self.scopes, self.frame, self.gives, self.guards, self.ends, self.caught, self.catching, self.slow, self.into_task, self.runs, self.holes, self.early = keep
        text = '\n'.join(out)
        head = '' if not task or r == 'void' else '\tCsTask *cs_mine = cs_self();\n'
        if me and 'cs_this' in text:
            c = self.w.info(self.me).c
            head += f'\tstruct {c} *cs_this = cs_e[0];\n'
        uses = bool(frame.caps) or 'cs_this = cs_e[0]' in head
        self.lifted.append((('__attribute__((optimize("O0"))) ' if slow else '') + f'static {"void" if task else c_of(r)} cs_fn{n}({", ".join(["void **cs_e __attribute__((unused))", *args])})\n{{\n{head}{text}\n}}\n'))
        v = V(f'cs_fn(cs_fn{n}, ' + (', '.join([str(1 + len(frame.caps)), '(void *)' + ('cs_this' if 'cs_this = cs_e[0]' in head else '0'), *(f'(void *){c}' for c in frame.caps)]) if uses else '0') + ')', ('fn', tuple(takes), r), True)
        v.bare = None if uses else f'cs_fn{n}'
        return v

    def thunk(self, f, on, takes, gives, at):
        """A method as a value: a small function that calls it."""
        gives = f['gives'] if gives is None else gives
        if f['event']:
            v = V(f'cs_bind(cs_plain, (void *){f["c"]})', ('fn', tuple(takes), gives), True)
            v.bare = None
            return v
        if any(f['how']) and f['how'][0] != 'this':
            raise Bad(at, f'{f["n"]} takes out, ref or params: call it from a =>')
        if on and self.me and on.c == 'cs_this':
            self.w.want(f['owner'])
        key = f['c'], tuple(takes), gives, bool(on)
        if key not in self.thunks:
            self.n += 1
            n, vs = self.n, []
            for i, (_, t, d) in enumerate(f['takes']):
                if i < len(takes):
                    vs.append(self.to(V(f'cs_a{i}', takes[i]), t, at))
                elif t == ('class', 'EventArgs'):
                    vs.append(V('NULL', t))
                elif d is None:
                    raise Bad(at, f'{f["n"]} is called with {len(takes) or "nothing"} here, but it takes {len(f["takes"])}')
            c = self.run(f, vs, at, V(f'CS_THIS(struct {f["owner"].c}, cs_o)', ('class', f['owner'].key)) if on else None)
            r = c.c if gives == 'void' else self.to(c, gives, at).c
            self.lifted.append(f'static {c_of(gives)} cs_fn{n}({", ".join(["void *cs_o __attribute__((unused))", *(f"{c_of(t)} cs_a{i} __attribute__((unused))" for i, t in enumerate(takes))])})\n{{\n\t{"(void)" if gives == "void" else "return "}{r};\n}}\n')
            self.thunks[key] = f'cs_fn{n}'
        v = V(f'cs_bind({self.thunks[key]}, {on.c if on else 0})', ('fn', tuple(takes), gives), True)
        v.bare = None if on else self.thunks[key]
        return v

    def fn_value(self, e, takes, gives):
        """What can be called later: a =>, a method's name, or a variable that holds one."""
        at = e[1]
        if e[0] == 'arrow':
            return self.closure(e, takes, gives)
        fs, on = [], None
        if e[0] == 'name' and not self.local(e[2]):
            n = e[2]
            if self.me and not self.w.field(self.me, n) and (fs := self.w.funcs(self.me, n)):
                on = None if fs[0]['static'] else V('cs_this', ('class', self.me))
            elif n not in self.fields:
                fs = self.funcs.get(n, [])
                if not fs and (g := functions().get(low(n))) and not self.mine(n, at):   # one of Studio's: Toast
                    names = [f'cs_p{i}' for i in range(len(takes))]
                    return self.closure(('arrow', at, names, ('block', at, [('short', at, ('call', at, e, [('name', at, x) for x in names], []))], at), []), takes, gives)
        elif e[0] == 'dot':
            if s := self.static_of(e[2]):
                fs = self.w.funcs(s, e[3]) if s in self.w.classes and not self.w.classes[s][1][6] else []
                if not fs and s in ('Console', 'Math', 'Convert', 'int', 'double', 'string'):
                    names = [f'cs_p{i}' for i in range(len(takes))]
                    return self.closure(('arrow', at, names, ('block', at, [('short', at, ('call', at, e, [('name', at, x) for x in names], []))], at), []), takes, gives)
            else:
                v = self.x(e[2])
                if v.t == 'Form' and v.c == self.name:
                    fs = self.funcs.get(e[3], [])
                elif v.t and v.t[0] == 'class' and not self.w.field(v.t[1], e[3]):
                    fs, on = self.w.funcs(v.t[1], e[3]), v
        if fs:
            if len(fs) > 1:
                fs = [f for f in fs if len(f['takes']) == len(takes) and all(t == x for (_, t, _), x in zip(f['takes'], takes))] or [f for f in fs if len(f['takes']) == len(takes)] or fs
            f = fs[0]
            if f['open']:
                f = self.closed(f, [V('', t) for t in takes], at)[0]
            return self.thunk(f, on, takes, gives, at)
        want = 'fn', tuple(takes), gives or 'void'
        v = self.x(e, None if e[0] in ('name', 'dot') else want)
        if v.t == 'null' or gives is None and v.t and v.t[0] == 'fn':
            return v
        return self.to(v, want, at)

    def x_call_fn(self, v, args, at):
        """Calls what a variable of a type like Func<int, int> holds; with += there can be several."""
        if len(args) != len(v.t[1]):
            raise Bad(at, f'this takes {len(v.t[1]) or "nothing"}, not {len(args)}')
        self.n += 1
        n, head, names = self.n, '', []
        for i, (a, t) in enumerate(zip(args, v.t[1])):
            head += f'{c_of(t)} cs_g{n}_{i} = {self.to(self.x(a, t), t, a[1]).c}; '
            names.append(f'cs_g{n}_{i}')
        call = lambda r: f'(({r} (*)({", ".join(["void *", *map(c_of, v.t[1])])}))cs_g{n}->code)({", ".join([f"cs_g{n}->me", *names])})'
        return V(f'({{ CsFn *cs_g{n} = OK(CsFn, {v.c}); {head}for (; cs_g{n}->next; cs_g{n} = cs_g{n}->next) {call(c_of(v.t[2]))}; {call(c_of(v.t[2]))}; }})', v.t[2], True)

    def x_out(self, e, at, want):
        raise Bad(at, 'out goes with TryParse and TryGetValue')

    def x_newarr(self, e, at, want):
        t, n = self.type(e[2], at), self.to(self.x(e[3]), 'int', e[3][1])
        return V(f'cs_list({n.c}, sizeof({c_of(t)}), HERE)', ('arr', t), n.busy)

    def x_newlist(self, e, at, want):
        t = self.type(e[2], at) if e[2] else want if want and want[0] in ('arr', 'list', 'seq') else None
        if e[2] and t[0] == 'class' and self.w.funcs(t[1], 'Add'):   # new HashSet<int> { 1, 2 }
            self.n += 1
            n = self.n
            self.scopes.append({f'cs_v{n}': (t, f'cs_v{n}')})
            c = f'({{ {c_of(t)} cs_v{n} = {self.x(("new", at, e[2], [], None)).c}; ' + ''.join(f'(void){self.x(("call", at, ("dot", at, ("name", at, f"cs_v{n}"), "Add"), [x], [])).c}; ' for x in e[3]) + f'cs_v{n}; }})'
            self.scopes.pop()
            return V(c, t, True)
        if e[2] and t[0] == 'dict':
            raise Bad(at, 'a Dictionary is filled like this: { ["one"] = 1, ["two"] = 2 }')
        if t and t[0] not in ('arr', 'list', 'seq'):
            raise Bad(at, f'{shown(t)} is not filled with {{ }}')
        vs = [i if isinstance(i, V) else self.x(i, t[1] if t else None) for i in e[3]]
        if not t:
            if not vs:
                raise Bad(at, 'an empty { }: of what? Say the type, as in new int[] { }')
            t = 'arr', max((v.t for v in vs), key=lambda x: NUMBERS.get(x, 0) if isinstance(x, str) else 0)
        self.n += 1
        l, c = f'cs_v{self.n}', c_of(t[1])
        return V(f'({{ CsList *{l} = cs_list({len(vs)}, sizeof({c}), HERE); ' + ''.join(f'(({c} *){l}->v)[{i}] = {self.to(v, t[1], at if isinstance(x, V) else x[1]).c}; ' for i, (v, x) in enumerate(zip(vs, e[3]))) + f'{l}; }})', t, any(v.busy for v in vs))

    def x_new(self, e, at, want):
        t = self.type(e[2], at) if e[2] else want
        if not t:
            raise Bad(at, 'new of what? Say the type')
        if t == 'string' and len(e[3]) == 2:
            a, b = self.to(self.x(e[3][0]), 'char', at), self.to(self.x(e[3][1]), 'int', at)
            return V(self.order([a, b], lambda c: f'cs_times({c[0]}, {c[1]})'), t, True)
        if t in ('Mood', 'Random'):
            if e[3] and t == 'Mood':
                return self.to(self.x(e[3][0]), 'Mood', e[3][0][1])
            return V('"calm"', 'Mood', plain='calm') if t == 'Mood' else V('0', 'Random')
        if t[0] == 'list':
            if e[3]:
                a = self.x(e[3][0])
                if r := a.t not in NUMBERS and self.to(a, ('seq', t[1]), e[3][0][1]):   # a copy
                    return V(f'({{ CsList *cs_a = OK(CsList, {r.c}), *cs_b = cs_list(cs_a->n, sizeof({c_of(t[1])}), HERE); if (cs_a->n) memcpy(cs_b->v, cs_a->v, (size_t)cs_a->n * sizeof({c_of(t[1])})); cs_b; }})', t, True)
            return V(f'cs_list(0, sizeof({c_of(t[1])}), HERE)', t)
        if t[0] == 'dict':
            self.n += 1
            d = f'cs_v{self.n}'
            if not e[4]:
                return V(f'cs_dict({int(t[1] == "string")})', t)
            sets = ''
            for key, x in e[4]:
                if isinstance(key, str):
                    raise Bad(at, 'a Dictionary is filled like this: { ["one"] = 1, ["two"] = 2 }')
                kc = self.to(self.x(key, t[1]), t[1], key[1])
                sets += f'*({c_of(t[2])} *)cs_val({d}, {self.key(t, kc.c)}, sizeof({c_of(t[2])}), 1, HERE) = {self.to(self.x(x, t[2]), t[2], x[1]).c}; '
            return V(f'({{ CsDict *{d} = cs_dict({int(t[1] == "string")}); {sets}{d}; }})', t, True)
        if t == 'TimeSpan':
            vs = [self.to(self.x(a), 'int', a[1]).c for a in e[3]]
            if len(vs) in (3, 4):
                return V('(double)(' + ' + '.join(f'(double){c} * {k}' for c, k in zip(vs, (3600, 60, 1) if len(vs) == 3 else (86400, 3600, 60, 1))) + ')', t, True)
        if t == 'DateTime' and len(e[3]) in (3, 6):
            vs = [self.to(self.x(a), 'int', a[1]) for a in e[3]]
            return V(self.order(vs, lambda c: f'cs_time({", ".join(c + ["0"] * (6 - len(c)))})'), t, True)
        if t[0] == 'fn' and len(e[3]) == 1:   # new EventHandler(x)
            return self.fn_value(e[3][0], t[1], t[2])
        if t[0] != 'class':
            raise Bad(at, f'{"A control is put on the form in the designer, not made with new" if t[0] == "ctl" or t == "Form" else "new does not go with " + shown(t)}')
        i = self.w.info(t[1])
        if i.face or i.abstract or 'static' in i.m[5]:
            raise Bad(at, f'{i.n} is {"an interface" if i.face else "abstract" if i.abstract else "static"}, so there is never a new one' + ('' if 'static' in i.m[5] else ' of it. Make one of a class that extends it'))
        self.w.want(i)
        self.n += 1
        o = f'cs_v{self.n}'
        made = self.make_up(t[1], e[3], at, o)
        sets = f'{made.c}; ' if made else ''
        for key, x in e[4] or []:
            r = isinstance(key, str) and self.dot(t[1], V(o, t), key, x[1])
            if not r or not r.store:
                raise Bad(x[1], f'{i.n} has no {key if isinstance(key, str) else "[ ]"}')
            c = self.to(self.x(x, r.t), r.t, x[1]).c
            sets += f'{r.c} = {c}; ' if r.store == 'lv' else f'{r.store(c)}; '
        return V(f'({{ {c_of(t)}{o} = {i.c}__new(); {sets}{o}; }})' if sets else f'{i.c}__new()', t, True)

    # ---- setting
    EVENTS = {low(v): k for k, v in P.EVENTS.items() if k not in ('load', 'close')}

    def x_set(self, e, at, unused):
        op, where = e[2], e[3]
        if op in ('+', '-', '') and where[0] == 'dot' and low(where[3]) in self.EVENTS and not self.static_of(where[2]):
            v = self.x(where[2])
            if v.t[0] == 'ctl':
                if v.t[1] and self.EVENTS[low(where[3])] not in P.KINDS[v.t[1]][3]:
                    raise Bad(at, f'{shown(v.t)} has no event {where[3]}')
                which = self.EVENTS[low(where[3])]
                self.w.events.add(which)
                return V(f'cs_on(OK(Control, {v.c}), offsetof(Control, on_{which}), {self.fn_value(e[4], (v.t,), "void").c}, {({"+": 1, "-": -1, "": 0})[op]})', 'void', True)
        a = self.x(where)
        if a.store is None:
            raise Bad(at, 'this can only be read, not set')
        if where[0] == 'at' and hasattr(a, 'adds') and not op:
            a.c = a.adds
        if op == '':
            v = self.to(self.x(e[4], a.t), a.t, e[4][1])
            if a.t == 'bool' and a.store == 'lv' and '->' in a.c:
                v.c = f'!!({v.c})'
        elif op == '??':
            v = self.to(self.x(e[4], a.t), a.t, e[4][1])
            if a.store != 'lv':
                raise Bad(at, '??= does not go with this')
            self.n += 1
            return V(f'({{ {c_of(a.t)} *cs_p{self.n} = &{a.c}; if (!*cs_p{self.n}) *cs_p{self.n} = {v.c}; *cs_p{self.n}; }})', a.t, True)
        else:
            self.n += 1
            p = f'cs_p{self.n}'
            old = V(f'*{p}' if a.store == 'lv' else a.c, a.t)
            b = self.x(e[4], a.t if a.t and a.t[0] == 'fn' else None)
            if op in ('/', '%') and a.t in NUMBERS and b.t in NUMBERS and 'double' not in (a.t, b.t) and not re.fullmatch(r'\d+(ll)?', b.c):
                b = V(f'({c_of(b.t)})cs_nz({b.c}, HERE)', b.t, True)
            if a.t in NUMBERS and b.t in NUMBERS:   # n += 0.5 with an int n is an error in C# too
                t = max(a.t, b.t, 'int', key=NUMBERS.get)
                if NUMBERS[t] > max(NUMBERS[a.t], 1):
                    self.to(V('', t), a.t, e[4][1])
                r = V(f'fmod({old.c}, {b.c})' if op == '%' and t == 'double' else f'({old.c} {op} {b.c})', a.t)
                if op in '/%' and re.fullmatch(r'0(ll)?', b.c):
                    raise Bad(at, 'nothing can be divided by 0')
            elif op == '+' and a.t == 'string':
                r = self.join([V(old.c, 'string'), self.text(b, e[4][1])])
            elif a.t and a.t[0] == 'fn' and op in '+-':
                r = V(f'cs_{"plus" if op == "+" else "minus"}({old.c}, {self.to(b, a.t, e[4][1]).c})', a.t)
            elif a.t in ('DateTime', 'TimeSpan') and b.t == 'TimeSpan' and op in '+-':
                r = V(f'({old.c} {op} {b.c})', a.t)
            elif a.t == b.t == 'bool' and op in '&|^':
                r = V(f'({old.c} {op} {b.c})', 'bool')
            else:
                raise Bad(at, f'{op}= does not go with {self.a(a.t)} and {self.a(b.t)}')
            if a.store == 'lv':
                return V(f'({{ {c_of(a.t)} *{p} = &{a.c}; *{p} = {r.c}; }})', a.t, True)
            v = r
        return V(f'{a.c} = {v.c}' if a.store == 'lv' and unused else f'({a.c} = {v.c})' if a.store == 'lv' else a.store(v.c), a.t if a.store == 'lv' else 'void', True)

    def x_step(self, e, at, unused):
        v = self.x(e[3])
        if not v.store or v.t not in NUMBERS:
            raise Bad(at, f'{e[2]} goes with a number that can be changed')
        if v.store != 'lv':
            self.n += 1
            o = f'cs_v{self.n}'
            return V(f'({{ {c_of(v.t)} {o} = {v.c}; {v.store(f"({c_of(v.t)})({o} {e[2][0]} 1)")}; {f"{o} {e[2][0]} 1" if e[4] else o}; }})', v.t, True)
        return V(f'({e[2]}{v.c})' if e[4] else f'({v.c}{e[2]})', v.t, True)

    # ---- calling
    def pick(self, fs, args, at):
        """Which of the methods with this name is meant, and its arguments, of which some are translated by now."""
        fits = [f for f in fs if sum(d is None for (_, _, d), h in zip(f['takes'], f['how']) if h != 'params') <= len(args) and (len(args) <= len(f['takes']) or f['how'][-1:] == ['params'])]
        if len(fits) < 2:
            return (fits or fs)[0], args
        args = [a if isinstance(a, V) or a[0] in ('arrow', 'out', 'ref', 'named', 'null', 'newlist', 'default') or self.names_method(a) else self.x(a) for a in args]
        best = None
        for f in fits:
            score = 0
            for a, (_, t, _), h in zip(args, f['takes'], f['how']):
                if not isinstance(a, V):
                    if a[0] == 'arrow' and not f['open'] and not (t[0] == 'fn' and len(t[1]) == len(a[2])) or (a[0] in ('out', 'ref')) != (h in ('out', 'ref')) or a[0] == 'null' and value(t):
                        score = -99
                    continue
                if f['open'] or h == 'params':
                    continue
                try:
                    score += 3 if a.t == t else 0 if self.to(a, t, at) and t == 'object' else 2 if a.t in NUMBERS and t in NUMBERS and NUMBERS[t] - NUMBERS[a.t] == 1 else 1
                except Bad:
                    score = -99
            if f['open']:   # what its T is has to be seen from what is given
                env = dict(f['env'])
                for k, a in enumerate(args):
                    p = f['m'][4][min(k, len(f['takes']) - 1)]
                    if isinstance(a, V):
                        p = p[1][1] if p[4] == 'params' and a.t and a.t[0] not in ('arr', 'list', 'seq') else ('gen', 'IEnumerable', p[1][1]) if p[4] == 'params' else p[1]
                        self.learn(p, a.t, f['m'][8], env)
                        t = self.sub(p, env)
                        try:
                            score += .5 if t and self.to(a, t, at) else -50
                        except Bad:
                            score -= 99
            if best is None or score > best[0]:
                best = score, f
        if best[0] < 0:
            raise Bad(at, f'none of the {len(fs)} methods {best[1]["n"]} takes this: ' + ' / '.join('(' + ', '.join(shown(t) + ' ' + n for n, t, _ in f['takes']) + ')' for f in fits if not f['open']))
        return best[1], args

    def names_method(self, a):
        """Whether this is a method's name, and not a value."""
        if a[0] == 'name' and not self.local(a[2]):
            return bool(self.me and self.w.funcs(self.me, a[2]) or a[2] in self.funcs)
        return a[0] == 'dot' and a[2][0] == 'name' and self.static_of(a[2]) in self.w.classes and bool(self.w.funcs(a[2][2], a[3])) if a[0] == 'dot' and self.static_of(a[2]) and not self.w.classes.get(a[2][2] if a[2][0] == 'name' else '', (0, [0] * 7))[1][6] else False

    def call(self, fs, args, at, on=None, direct=False, types=()):
        f, args = self.pick(fs, args, at)
        if f['open']:
            f, args = self.closed(f, args, at, types)
        elif types:
            raise Bad(at, f'{f["n"]} takes no types in < >')
        return self.run(f, args, at, on, direct)

    def sub(self, p, env):
        """A type with the T known so far put in, or None."""
        keep, self.env = self.env, env
        try:
            return self.type(p, (1, 1))
        except Bad:
            return None
        finally:
            self.env = keep

    def learn(self, p, t, tps, env):
        """What T is, seen from what is given for it."""
        if t in (None, 'null', 'void', 'never'):
            return
        if isinstance(p, str):
            if p in tps and (p not in env or env[p] in NUMBERS and t in NUMBERS and NUMBERS[t] > NUMBERS[env[p]]):
                env[p] = t
            return
        k = p[0]
        if k == 'gen':
            n, ps = p[1], p[2:]
            if n in ('IEnumerable', 'IReadOnlyList', 'IReadOnlyCollection'):
                if r := self.rows(V('', t), None):
                    self.learn(ps[0], r.t[1], tps, env)
            elif n == 'Task' and t[0] == 'task' or n in ('IList', 'ICollection') and t[0] == 'list':
                self.learn(ps[0], t[1], tps, env)
            elif n == 'KeyValuePair' and t[0] == 'pair':
                self.learn(ps[0], t[1], tps, env), self.learn(ps[1], t[2], tps, env)
            elif t[0] == 'fn':
                for x, y in zip(ps, [*t[1], t[2]]):
                    self.learn(x, y, tps, env)
            elif t[0] == 'class':
                for i in [*self.w.chain(t[1]), *map(self.w.info, self.w.faces(t[1]))]:
                    if i.n == n:
                        for x, tp in zip(ps, i.m[6]):
                            self.learn(x, i.env[tp], tps, env)
        elif k == t[0]:
            for x, y in zip(p[1:], t[1:]):
                self.learn(x, y, tps, env)
        elif k == 'opt':
            self.learn(p[1], t, tps, env)

    def closed(self, f, args, at, types=()):
        """First<T>(...) with its T: seen from the arguments, first the plain ones, then the =>."""
        m, tps, args = f['m'], f['m'][8], list(args)
        env = dict(f['env'])
        if types:
            if len(types) != len(tps):
                raise Bad(at, f'{f["n"]} takes {len(tps)} types in < >, not {len(types)}')
            env.update(zip(tps, (self.type(t, at) for t in types)))
        ps = [p[1] for p in m[4]]
        if m[4] and m[4][-1][4] == 'params':   # the rest is one array
            n = len(ps) - 1
            if len(args) != n + 1 or not (isinstance(args[n], V) and args[n].t[0] == 'arr'):
                rest = args[n:]
                if len(rest) == 1 and not isinstance(rest[0], V) and rest[0][0] != 'arrow':
                    rest[0] = self.x(rest[0])
                args[n:] = [V(rest[0].c, ('arr', rest[0].t[1]), rest[0].busy)] if len(rest) == 1 and isinstance(rest[0], V) and rest[0].t and rest[0].t[0] in ('arr', 'list', 'seq') else [('newlist', at, None, rest)]
        if len(args) > len(ps):
            raise Bad(at, f'{f["n"]} takes {len(ps) or "nothing"}, not {len(args)}')
        for late in (False, True):
            for i, a in enumerate(args):
                is_v = isinstance(a, V)
                if not is_v and not late and (a[0] == 'ref' or a[0] == 'out' and a[2] not in (None, 'var')):
                    self.learn(ps[i], self.x(a[2]).t if a[0] == 'ref' else self.type(a[2], a[1]), tps, env)
                if not is_v and a[0] in ('out', 'ref', 'named', 'null') or late != (not is_v and (a[0] == 'arrow' or self.names_method(a))):
                    continue
                p = ps[i]
                if not late:
                    args[i] = v = a if is_v else self.x(a, self.sub(p, env))
                    self.learn(p, v.t, tps, env)
                    continue
                parts = p[2:] if p[0] == 'gen' and p[1] in ('Func', 'Action', 'Predicate', 'Comparison') else None
                if parts is None:
                    w = self.sub(p, env)
                    takes, gives, back = (w[1], w[2], None) if w and w[0] == 'fn' else (None, None, None)
                else:
                    back = {'Func': parts[-1], 'Predicate': 'bool', 'Comparison': 'int'}.get(p[1], 'void')
                    takes = [self.sub(x, env) for x in (parts[:-1] if p[1] == 'Func' else parts * 2 if p[1] == 'Comparison' else parts)]
                    gives = self.sub(back, env)
                if takes is None or None in takes:
                    if a[0] == 'arrow' and all(a[4]) and a[4]:
                        takes = [self.type(t, at) for t in a[4]]
                    else:
                        raise Bad(a[1], f'what goes into this cannot be seen. Say the types: {f["n"]}<...>(...)')
                args[i] = v = self.fn_value(a, tuple(takes), gives)
                self.learn(p, v.t, tps, env)
        if missing := [t for t in tps if t not in env]:
            raise Bad(at, f'{f["n"]}: what {missing[0]} is cannot be seen from this. Say it: {f["n"]}<int>(...)')
        key = id(m), f['owner'] and f['owner'].key, tuple(env[t] for t in tps)
        if key not in self.w.inst:
            g = self.w.inst[key] = f['u'].head(m, f['owner'], f['nth'], {t: env[t] for t in tps})
            f['u'].need(g, at) if f['u'] is not self else self.need(g, at)
        return self.w.inst[key], args

    def given(self, a, t, at):
        return self.to(a, t, getattr(a, 'at', at)) if isinstance(a, V) else self.to(self.x(a, t), t, a[1])

    def place(self, a, t, how, at):
        """out n, out int n, ref n: where it is."""
        if isinstance(a, V) or a[0] != how:
            raise Bad(at if isinstance(a, V) else a[1], f'{how} belongs before this')
        if how == 'out' and a[2]:
            if a[2] != 'var' and self.type(a[2], a[1]) != t:
                raise Bad(a[1], f'here belongs out {shown(t)}')
            self.early.append(self.declare(a[3], t, a[1]))
            c = self.scopes[-1][a[3]][1]
        else:
            v = self.x_name(('name', a[1], a[3]), a[1], None) if how == 'out' else self.x(a[2])
            if v.t != t or v.store != 'lv':
                raise Bad(a[1], f'here belongs a variable that is {self.a(t)}')
            c = v.c
        return V(f'&{c}', ('ptr', t))

    def run(self, f, args, at, on=None, direct=False):
        m, takes, how, i = f['m'], f['takes'], f['how'], f['owner']
        if 'extern' in m[7]:
            raw = lambda t: c_of(t[1]) + ' *' if t[0] == 'arr' else c_of(t)
            self.calls[f['c']] = f'extern {raw(f["gives"])} {f["c"]}({", ".join(raw(t) for _, t, _ in takes) or "void"});'
            return self.known_call((f['c'], f['gives'], [t for _, t, _ in takes], False), None, args, at)
        name = 'new ' + f['n'] if 'makes' in m[7] else f['n'].removeprefix('get_').removeprefix('set_')
        if f['event']:
            raise Bad(at, f'{name} is called by its event. Put what both need into a method of its own') if not args else Bad(at, f'{name} is an event: it cannot be called with something. Put what both need into a method of its own')
        args = list(args)
        if how[-1:] == ['params']:
            n = len(takes) - 1
            rest = args[n:]
            if len(rest) == 1 and not isinstance(rest[0], V) and rest[0][0] not in ('arrow', 'null'):
                rest[0] = self.x(rest[0], takes[n][1][1])
            if len(rest) == 1 and isinstance(rest[0], V) and rest[0].t and rest[0].t[0] in ('arr', 'list', 'seq'):
                args[n:] = [V(rest[0].c, ('arr', rest[0].t[1]), rest[0].busy)]
            elif not (len(rest) == 1 and not isinstance(rest[0], V) and rest[0][0] == 'null'):
                args[n:] = [('newlist', at, None, rest)]
        if any(not isinstance(a, V) and a[0] == 'named' for a in args):
            put = [None] * len(takes)
            for k, a in enumerate(args):
                if isinstance(a, V) or a[0] != 'named':
                    put[k] = a
                    continue
                k = next((k for k, t in enumerate(takes) if t[0] == a[2]), None)
                if k is None or put[k]:
                    raise Bad(a[1], f'{name} has no {a[2]}' if k is None else f'{a[2]} is there twice')
                put[k] = a[3]
            for k, (n, t, d) in enumerate(takes):
                if not put[k] and d is None:
                    raise Bad(at, f'{name}: {n} is missing')
            args = [a or d for a, (_, _, d) in zip(put, takes)]
        least = sum(d is None for _, _, d in takes)
        if not least <= len(args) <= len(takes):
            raise Bad(at, f'{name} takes {len(takes) or "nothing"}' + (f' ({", ".join(shown(t) + " " + n for n, t, _ in takes)})' if takes else '') + f', not {len(args)}')
        vs = [self.place(a, t, h, at) if h in ('out', 'ref') else self.given(a, t, at) for a, (n, t, _), h in zip(args, takes, how)] + [self.to(self.x(d, t), t, at) for n, t, d in takes[len(args):]]
        if f['u'] is self.w.own and f['static']:
            self.need(f, at)
        c = f['c']
        if i:
            if i.u is not self.w.own or not f['static']:
                self.w.want(i)
        if on:
            slot = f.get('slot') if not direct and on.plain != 'base' else None
            if slot is None and m[5] is None:
                raise Bad(at, f'{name} is abstract: there is nothing to call in {i.n}')
            o = on.c if on.t[1] == i.key else f'CS_THIS(struct {i.c}, {on.c})'
            if on.c != 'cs_this' and not on.c.startswith('CS_THIS(') and not direct:
                o = f'OK(struct {i.c}, {on.c})'
            vs.insert(0, V(o, ('class', i.key), on.busy))
            if slot is not None:
                self.n += 1
                p = f'cs_o{self.n}'
                table = f'cs_face({p}, &{i.c}_is, HERE)' if i.face else f'{p}->is->vt'
                sig = f'{c_of(f["gives"])} (*)({", ".join([f"struct {i.c} *", *(c_of(t) + "*" * (h in ("out", "ref")) for (_, t, _), h in zip(takes, how))])})'
                return V(self.order(vs, lambda c: f'({{ struct {i.c} *{p} = {c[0]}; (({sig}){table}[{slot}])({", ".join([p, *c[1:]])}); }})'), f['gives'], True)
        here = 'cs_from(HERE), ' if f['u'] is self.w.own and self is not self.w.own else ''
        return V(self.order(vs, lambda a: (f'({here}' if here else '') + f'{c}({", ".join(a)})' + (')' if here else '')), f['gives'], True)

    def callback(self, e, takes, at, name, once):
        """What C can call: a function without boxes as it is, one with boxes through one of the runtime's 128 places."""
        if e[0] == 'null':
            return 'NULL'
        takes = tuple(('ctl', None) if t == 'Control' else t for t in takes)
        if e[0] == 'name' and e[2] in self.funcs and self.funcs[e[2]][0]['event'] and takes == (('ctl', None),):
            return e[2]
        v = self.fn_value(e, takes, 'void')
        if bare := getattr(v, 'bare', None):
            self.n += 1
            raw = ', '.join(f'{RAW.get(t, c_of(t))} cs_r{i} __attribute__((unused))' for i, t in enumerate(takes))
            self.lifted.append(f'static void cs_back{self.n}({raw or "void"})\n{{\n\tcs_in();\n\t{bare}({", ".join(["NULL", *(from_c(t, i) for i, t in enumerate(takes))])});\n\tcs_out();\n}}\n')
            return f'cs_back{self.n}'
        return f'{self.lend(takes)}({v.c}, {c_text(name) if name in ("gps_start", "on_notification", "on_sound_end") else 0}, {int(once)})'

    def lend(self, takes):
        n = '_'.join(map(mangled, takes)) or 'nothing'
        self.w.sigs[n] = takes
        return f'cs_lend_{n}'

    def names_in(self, e):
        if isinstance(e, tuple) and len(e) == 3 and e[0] == 'name' and isinstance(e[1], tuple):
            yield e[2]
        elif isinstance(e, (tuple, list)):
            for x in e:
                yield from self.names_in(x)

    def known_call(self, f, first, args, at):
        """One of o2app.h's functions, or one of your own in C. first: the control it is called on."""
        c, gives, takes, many = f[:4]
        if len(f) > 4:
            self.calls[c] = 'extern ' + f[4]
        takes = takes[1:] if first else takes
        backs, task = [i for i, t in enumerate(takes) if t[0] == 'back'], None
        once = len(backs) == 1 and list(takes[backs[0]][1]) in (['bool', 'string'], ['int']) and c != 'on_sound_end' and len(f) == 4
        if once and len(args) == len(takes) - 1:   # without the => it gives a Task, for await
            task = 'string' if len(takes[backs[0]][1]) == 2 else 'int'
            args = [*args[:backs[0]], None, *args[backs[0]:]]
        if len(args) != len(takes):
            raise Bad(at, f'{c} takes {len(takes) or "nothing"}, not {len(args)}')
        vs = [V(first.c, first.t, first.busy)] if first else []
        for i, (a, t) in enumerate(zip(args, takes)):
            if a is None:
                self.n += 1
                n, sig = self.n, takes[i][1]
                vs.append(V(f'{self.lend(tuple(sig))}(cs_fn({"cs_told" if task == "string" else "cs_told_int"}, 2, NULL, (void *)cs_t{n}), 0, 1)', 'int', plain=''))
                continue
            if t[0] == 'back':
                vs.append(V(self.callback(a, t[1], a[1], c, once), 'int', plain=''))
                continue
            t = ('ctl', None) if t == 'Control' else t
            v = self.x(a, t)
            if t == 'int' and v.t == 'bool':
                vs.append(V(v.c, 'int', v.busy))
            elif t[0] == 'arr':
                v = self.to(v, t, a[1])
                vs.append(V(f'({c_of(t[1])} *)cs_raw({v.c})', ('ptr', t[1]), v.busy))
            elif t == 'string' and many and i == len(takes) - 1:
                v = self.text(v, a[1])
                vs.append(V(f'cs_cat(1, {v.c})' if v.plain is None else v.c, 'string', v.busy, plain=v.plain))
            else:
                vs.append(self.to(v, t, a[1]))
        def make(cs):
            if many:
                cs = [*cs[:-1], '"%s"', cs[-1]]
            return f'{c}({", ".join(cs)})'
        code = self.order(vs, make)
        if task:
            return V(f'({{ CsTask *cs_t{n} = cs_task(); {code}; cs_t{n}; }})', ('task', task), True)
        return V(f'cs_str({code})' if gives == 'string' else f'(int){code}' if gives == 'int' else code, 'bool' if c in SAYS_YES else gives, True)

    def has_call(self, s, n):
        return s == 'Math' and n in self.MATH

    MATH = {'Sqrt': 'sqrt', 'Sin': 'sin', 'Cos': 'cos', 'Tan': 'tan', 'Asin': 'asin', 'Acos': 'acos', 'Atan': 'atan', 'Exp': 'exp', 'Log': 'log', 'Log10': 'log10', 'Floor': 'floor', 'Ceiling': 'ceil', 'Truncate': 'trunc', 'Round': 'rint', 'Pow': 'pow', 'Atan2': 'atan2', 'Abs': '', 'Min': '', 'Max': '', 'Sign': '', 'Clamp': ''}

    def x_call(self, e, at, want):
        f, args, types = e[2], e[3], e[4] if len(e) > 4 else []
        if f[0] == 'name':
            n = f[2]
            if (l := self.local(n)) or n in self.fields or self.me and self.w.field(self.me, n):
                v = self.x_name(f, f[1], None)
                if v.t and v.t[0] == 'fn':
                    return self.x_call_fn(v, args, at)
                if l:
                    raise Bad(at, f'{n} is {self.a(v.t)}, not a method')
            if self.me and n != self.w.info(self.me).n and (fs := self.w.funcs(self.me, n)):
                f, args = self.pick(fs, args, at)
                if not f['static'] and self.static:
                    raise Bad(at, f'{n} belongs to one {self.me}, and a static method has none')
                return self.call([f], args, at, None if f['static'] else V('cs_this', ('class', self.me)), False, types)
            if n in self.funcs:
                return self.call(self.funcs[n], args, at, types=types)
            if n == 'nameof' and len(args) == 1 and args[0][0] in ('name', 'dot'):
                return V(c_text(args[0][-1]), 'string', plain=args[0][-1])
            if n == 'Close' and self.form and not args:
                return V('close_form()', 'void', True)
            if g := functions().get(low(n)) or n.endswith('Async') and functions().get(low(n[:-5])):
                return self.known_call(g, None, args, at)
            if g := self.w.c_functions.get(n):
                if isinstance(g, str):
                    raise Bad(at, g)
                return self.known_call(g, None, args, at)
            near = next((x for x in self.funcs if x.lower() == n.lower()), None)
            raise Bad(at, f'there is no method {n}' + (f'. Do you mean {near}?' if near else ''))
        if f[0] != 'dot':
            v = self.x(f)
            if v.t and v.t[0] == 'fn':
                return self.x_call_fn(v, args, at)
            raise Bad(at, 'this cannot be called')
        n, at = f[3], f[1]
        if n in ('ThenBy', 'ThenByDescending'):   # sorting by the last one first, and by the first one last, comes to the same
            by, o = [], e
            while o[0] == 'call' and o[2][0] == 'dot' and o[2][3] in ('ThenBy', 'ThenByDescending', 'OrderBy', 'OrderByDescending'):
                by.append((o[2][3].replace('Then', 'Order'), o[3], o[2][1]))
                o = o[2][2]
            for name, a, where in by:
                o = 'call', where, ('dot', where, o, name), a, []
            return self.x(o)
        if s := self.static_of(f[2]):
            return self.static_call(s, n, args, at, types)
        v = self.x(f[2])
        t, l = v.t, n.lower()
        if t is None:
            raise Bad(at, 'the line that makes this has an error')
        if t[0] == 'fn' and n in ('Invoke', 'DynamicInvoke'):
            return self.x_call_fn(v, args, at)
        if t[0] == 'class' and (fs := self.w.funcs(t[1], n)) and n != self.w.info(t[1]).n:
            f, args = self.pick(fs, args, at)
            if f['static']:
                raise Bad(at, f'{n} is static: write {t[1]}.{n}()')
            return self.call([f], args, at, v, types=types)
        if t[0] == 'class' and self.w.field(t[1], n):
            g = self.dot(t[1], v, n, at)
            if g.t[0] == 'fn':
                return self.x_call_fn(g, args, at)
        if l == 'tostring':
            how = self.x(args[0]).plain if args else ''
            if how is None:
                raise Bad(args[0][1], 'the look belongs here as a fixed text, as in ToString("F1")')
            return self.text(V(f'OK(void, {v.c})', t, v.busy) if t[0] == 'class' and v.c != 'cs_this' and v.plain != 'base' else v, at, how)
        if l == 'equals' and len(args) == 1 and t[0] != 'class':
            return self.x_two(('two', at, '==', f[2], args[0]), at, None)
        if l == 'compareto' and len(args) == 1:
            return self.compare(v, self.given(args[0], t, at), at)
        if l == 'gettype' or l == 'gethashcode':
            raise Bad(at, f'{n} is not in Studio\'s C#. is asks what something is')
        if t == 'Form':
            if l in ('show', 'showdialog', 'close', 'hide') and not args:
                return V('close_form()' if l in ('close', 'hide') else f'show_form({v.c})', 'void', True)
            if v.c == self.name and n in self.funcs:
                return self.call(self.funcs[n], args, at, types=types)
            if v.c in self.w.units and v.c != self.name and (fs := self.other(v.c, n, at)):
                return self.x_call_fn(fs, args, at) if isinstance(fs, V) else self.call(fs, args, at)
            raise Bad(at, f'{v.c} has no method {n}')
        if t[0] in ('ctl', 'items'):
            return self.control_call(v, n, args, at)
        if t == 'Link':
            for k in (l, l + 'link', 'link' + l):
                if (g := functions().get(k)) and g[2][:1] == ['Link']:
                    return self.known_call(g, v, args, at)
        if t == 'Random':
            vs = [self.to(self.x(a), 'int', a[1]) for a in args]
            if l == 'next' and len(vs) < 3:
                return V(self.order(vs, lambda c: f'cs_random({", ".join(["0"] * (len(c) < 2) + c + ["INT_MAX"] * (not c))})'), 'int', True)
            if l == 'nextdouble' and not vs:
                return V('(cs_random(0, INT_MAX) / (double)INT_MAX)', 'double', True)
        if t == 'DateTime' and len(args) == 1 and (by := {'addseconds': 1, 'addminutes': 60, 'addhours': 3600, 'adddays': 86400}.get(l)):
            x = self.to(self.x(args[0]), 'double', args[0][1])
            return V(self.order([v, x], lambda c: f'(long long)({c[0]} + {c[1]} * {by})'), t, v.busy or x.busy)
        if t[0] == 'grid' and l == 'getlength' and len(args) == 1:
            return V(f'(({self.to(self.x(args[0]), "int", args[0][1]).c}) ? OK(CsList, {v.c})->wide : cs_len({v.c}, HERE) / (OK(CsList, {v.c})->wide ? {v.c}->wide : 1))', 'int', True)
        if t[0] == 'opt' and l == 'getvalueordefault':
            self.n += 1
            d = self.given(args[0], t[1], at).c if args else none_of(t[1])
            return V(f'({{ {c_of(t)}cs_v{self.n} = {v.c}; cs_v{self.n} ? *cs_v{self.n} : {d}; }})', t[1], True)
        if t[0] == 'task' and l in ('wait', 'getawaiter', 'continuewith'):
            raise Bad(at, f'{n} would hold up the whole window: write await before the Task')
        arrows = any(not isinstance(a, V) and (a[0] == 'arrow' or self.names_method(a)) for a in args)
        r = None
        if t in ('string', 'Mood') and not arrows:
            r = self.string_call(v, l, n, args, at)
        elif t[0] in ('arr', 'list', 'seq') and (not arrows or t[1][0] == 'fn' and n in ('Add', 'Insert', 'Remove', 'Contains')):
            r = self.list_call(v, l, n, args, at)
        elif t[0] == 'dict' and (not arrows or t[2][0] == 'fn' and n == 'Add'):
            r = self.dict_call(v, l, n, args, at)
        r = r or self.added(v, n, args, at, types)
        if r:
            return r
        if t[0] == 'class':
            near = next((x for x in self.members(t[1]) if x.lower() == l), None)
            raise Bad(at, f'{t[1]} has no method {n}' + (f'. Do you mean {near}?' if near else ''))
        raise Bad(at, f'{shown(t)} has no method {n}' + (f' that takes {len(args) or "nothing"}' if n in self.w.ext or t in ('string', 'Mood') or t[0] in ('arr', 'list', 'seq', 'dict') else ''))

    def added(self, v, n, args, at, types):
        """What was written for this type elsewhere, with (this ... x): all of LINQ, and your own."""
        out = []
        for cls, m in self.w.ext.get(n, []):
            for f in self.w.info(cls).funcs.get(n, []):
                if f['m'] is not m or not sum(d is None for _, _, d in f['takes']) <= len(args) + 1 <= len(f['takes']):
                    continue
                if any(not isinstance(a, V) and a[0] == 'arrow' and p[1][0] == 'gen' and p[1][1] == 'Func' and len(p[1]) - 3 != len(a[2]) for a, p in zip(args, m[4][1:])):
                    continue
                t = f['takes'][0][1]
                if f['open']:
                    env = dict(f['env'])
                    self.learn(m[4][0][1], v.t, m[8], env)
                    t = self.sub(m[4][0][1], env)
                try:
                    if t and self.to(v, t, at):
                        out.append(f)
                except Bad:
                    pass
        if out:
            return self.call(out if len(out) > 1 and not any(f['open'] for f in out) else out[:1], [v, *args], at, types=types)

    def compare(self, a, b, at):
        """-1, 0 or 1."""
        t = a.t
        if t[0] == 'class' and (fs := self.w.funcs(t[1], 'CompareTo')):
            return self.call(fs, [b], at, a)
        if t in ('string', 'Mood'):
            return V(self.order([a, b], lambda c: f'cs_order({c[0]}, {c[1]})'), 'int', True)
        if not value(t) or t in ('Random',) or t[0] == 'pair':
            raise Bad(at, f'which {shown(t)} comes first? Say by what, as in OrderBy(x => x.Name), or give it a CompareTo')
        self.n += 1
        x, y = f'cs_a{self.n}', f'cs_b{self.n}'
        return V(f'({{ {c_of(t)} {x} = {a.c}, {y} = {b.c}; ({x} > {y}) - ({x} < {y}); }})', 'int', True)

    def filled(self, args, at):
        """("{0} of {1}", a, b): the values put into the text."""
        f = args[0]
        if isinstance(f, tuple) and f[0] == 'str':
            parts, k = [], 0
            for m in re.finditer(r'\{(\d+)(?::([^}]*))?\}|((?:[^{}]|\{\{|\}\})+)', f[2]):
                if m[3]:
                    parts.append(V(c_text(t := m[3].replace('{{', '{').replace('}}', '}')), 'string', plain=t))
                elif int(m[1]) + 1 < len(args):
                    x = args[int(m[1]) + 1]
                    parts.append(self.text(self.x(x), x[1], m[2] or ''))
                else:
                    raise Bad(f[1], f'there is no value for {{{m[1]}}}')
            return self.join(parts)
        raise Bad(at, 'the text with the {0} belongs here as it is, not in a variable. $"..." is easier')

    def control_call(self, v, n, args, at):
        kind, l = v.t[1], low(n)
        c = V(v.c if v.c in self.controls else f'OK(Control, {v.c})', ('ctl', kind), v.busy)
        if kind in ('orcinus', None) and v.t[0] == 'ctl':
            if l == 'say' and len(args) == 1:
                x = self.text(self.x(args[0]), args[0][1])
                return V(self.order([c, x], lambda a: f'set_text({a[0]}, "%s", cs_cat(1, {a[1]}))'), 'void', True)
            if l in ('setmood', 'setface') and len(args) == 1:
                x = self.to(self.x(args[0]), 'Mood', args[0][1])
                return V(self.order([c, x], lambda a: f'set_face({a[0]}, {a[1]})'), 'void', True)
        prefix = PREFIX.get(kind, 'list')
        for k in (l, prefix + l, l + prefix, 'set' + l, 'draw' + l, *(['chart' + l] if kind == 'bars' else []), 'list' + l):
            g = functions().get(k)
            if g and g[2][:1] == ['Control']:
                return self.known_call(g, c, args, at)
        raise Bad(at, f'{shown(v.t) if v.t[0] == "ctl" else "Items"} has no method {n}')

    def static_call(self, s, n, args, at, types=()):
        if s in self.w.classes and not (s == 'Task' and n in ('Delay', 'Yield', 'Run')):
            if fs := self.w.funcs(s, n):
                f, args = self.pick(fs, args, at)
                if not f['static']:
                    raise Bad(at, f'{n} belongs to one {s}: call it on one of them')
                return self.call([f], args, at, types=types)
            if self.w.field(s, n) and (v := self.dot(s, None, n, at)).t[0] == 'fn':
                return self.x_call_fn(v, args, at)
            raise Bad(at, f'{s} has no static method {n}')
        if s == 'Task':
            if n == 'Delay' and len(args) == 1:
                v = self.x(args[0])
                return V(f'cs_delay({v.c} * 1000)' if v.t == 'TimeSpan' else f'cs_delay({self.to(v, "double", args[0][1]).c})', ('task', 'void'), True)
            if n == 'Yield' and not args:
                return V('cs_delay(0)', ('task', 'void'), True)
            if n == 'Run':
                raise Bad(at, 'Task.Run is not in Studio\'s C#: everything runs beside the window, not behind it. In something long, write await Task.Yield(); now and then')
            if fs := self.w.funcs('Tasks', n):
                return self.call(fs, args, at, types=types)
        if s == 'TimeSpan' and len(args) == 1 and (by := {'FromSeconds': 1, 'FromMinutes': 60, 'FromHours': 3600, 'FromDays': 86400, 'FromMilliseconds': .001}.get(n)):
            x = self.to(self.x(args[0]), 'double', args[0][1])
            return V(f'({x.c} * {float(by)})', 'TimeSpan', x.busy)
        if s == 'Comparer' and n == 'Compare' and len(args) == 2:
            a = self.x(args[0])
            return self.compare(a, self.given(args[1], a.t, at), at)
        if s == 'Array' and args and n in ('Sort', 'Reverse', 'IndexOf'):
            v = self.x(args[0])
            if v.t[0] == 'arr' and (r := self.list_call(V(v.c, ('list', v.t[1]), v.busy), n.lower(), n, args[1:], at) if len(args) == 1 + (n == 'IndexOf') else self.added(v, n, args[1:], at, types)):
                return r
        if s == 'Console' and n in ('Write', 'WriteLine') and len(args) > 1:
            return V(f'cs_print({self.filled(args, at).c}, {int(n == "WriteLine")})', 'void', True)
        if s == 'string' and n == 'Format' and args:
            return self.filled(args, at)
        if s == 'string' and n == 'Concat' and args:
            return self.join([self.text(self.x(a), a[1]) for a in args])
        if s == 'string' and n == 'Compare' and len(args) == 2:
            return self.compare(self.to(self.x(args[0]), s, at), self.to(self.x(args[1]), s, at), at)
        if s == 'char' and n in ('ToUpper', 'ToLower') and len(args) == 1:
            return V(f'cs_letter(cs_case(cs_char({self.to(self.x(args[0]), s, at).c}), {int(n == "ToUpper")}), 0, HERE)', 'char', True)
        if s in self.w.enums:
            raise Bad(at, f'{s}.{n}: not in Studio\'s C# yet')
        if s == 'Console' and n in ('Write', 'WriteLine') and len(args) < 2:
            x = self.text(self.x(args[0]), args[0][1]) if args else V('""', 'string')
            return V(f'cs_print({x.c}, {int(n == "WriteLine")})', 'void', True)
        if s == 'MessageBox' and n == 'Show' and args:
            return self.known_call(functions()['messagebox'], None, args[:1], at)
        if s == 'File' and n in ('ReadAllText', 'WriteAllText', 'Exists'):
            if n == 'Exists':
                return V(f'(read_file({self.to(self.x(args[0]), "string", at).c}) != NULL)', 'bool', True)
            return self.known_call(functions()['readfile' if n == 'ReadAllText' else 'writefile'], None, args, at)
        if s == 'Color' and n == 'FromArgb' and len(args) == 3:
            return self.known_call(('rgb', 'int', ['int'] * 3, False), None, args, at)
        if s == 'string':
            if n == 'IsNullOrEmpty' and len(args) == 1:
                return V(f'!cs_length({self.to(self.x(args[0]), "string", args[0][1]).c})', 'bool', True)
            if n == 'IsNullOrWhiteSpace' and len(args) == 1:
                return V(f'!cs_length(cs_trim({self.to(self.x(args[0]), "string", args[0][1]).c}, 3))', 'bool', True)
            if n == 'Join' and len(args) == 2:
                by, l = self.text(self.x(args[0]), at), self.x(args[1])
                l = self.rows(l, at) or l
                if l.t[0] not in ('arr', 'list', 'seq'):
                    raise Bad(args[1][1], f'Join puts the rows of a list together, not {self.a(l.t)}')
                if l.t[1] != 'string':
                    self.n += 1
                    a, c, i = f'cs_a{self.n}', c_of(l.t[1]), f'cs_i{self.n}'
                    l = V(f'({{ CsList *{a} = {l.c}, *cs_b{self.n} = cs_list(0, sizeof(Str), HERE); for (int {i} = 0; {i} < cs_len({a}, HERE); {i}++) *(Str *)cs_push(cs_b{self.n}, sizeof(Str)) = ' + self.text(V(f'(({c} *){a}->v)[{i}]', l.t[1]), at).c + f'; cs_b{self.n}; }})', ('list', 'string'), True)
                return V(self.order([by, l], lambda c: f'cs_join({c[0]}, {c[1]})'), 'string', True)
        if n == 'TryParse' and s in ('int', 'long', 'double', 'float') and len(args) == 2 and args[1][0] == 'out':
            t = BASIC[s]
            x = self.to(self.x(args[0]), 'string', args[0][1])
            return self.out_to(args[1], t, lambda p: f'({{ double cs_d; int cs_y = cs_parse({x.c}, &cs_d, {["double", "int", "long"].index(t)}); *{p} = ({c_of(t)})cs_d; cs_y; }})')
        if (n == 'Parse' and s in ('int', 'long', 'double', 'float') or s == 'Convert' and n in ('ToInt32', 'ToDouble')) and len(args) == 1:
            t, x = {'ToInt32': 'int', 'ToDouble': 'double'}.get(n) or BASIC[s], self.x(args[0])
            if x.t in NUMBERS and s == 'Convert':
                return V(f'(({c_of(t)}){"rint" if t == "int" else ""}({x.c}))', t, x.busy)
            return V(f'(({c_of(t)})cs_parsed({self.to(x, "string", args[0][1]).c}, {["double", "int", "long"].index(t)}, HERE))', t, True)
        if s == 'Convert' and n == 'ToString' and len(args) == 1:
            return self.text(self.x(args[0]), at)
        if s == 'char' and len(args) == 1 and (c := {'IsDigit': '({0} >= 48 && {0} <= 57)', 'IsLetter': '(({0} | 32) >= 97 && ({0} | 32) <= 122 || {0} > 0xbf)', 'IsWhiteSpace': '({0} == 32 || ({0} >= 9 && {0} <= 13))'}.get(n)):
            x = self.to(self.x(args[0]), 'char', args[0][1])
            return V(f'({{ int cs_c = {x.c}; {c.format("cs_c")}; }})', 'bool', True)
        if s == 'Math' and n in self.MATH:
            many = {'Pow': 2, 'Atan2': 2, 'Min': 2, 'Max': 2, 'Clamp': 3}.get(n, 1)
            if n == 'Round' and len(args) == 2:
                a, b = self.to(self.x(args[0]), 'double', args[0][1]), self.to(self.x(args[1]), 'int', args[1][1])
                return V(f'({{ double cs_t = pow(10, {b.c}); rint({a.c} * cs_t) / cs_t; }})', 'double', True)
            if len(args) != many:
                raise Bad(at, f'Math.{n} takes {many}, not {len(args)}')
            vs = [self.x(a) for a in args]
            for v, a in zip(vs, args):
                if v.t not in NUMBERS:
                    raise Bad(a[1], f'Math.{n} takes numbers, not {self.a(v.t)}')
            if self.MATH[n]:
                vs = [self.to(v, 'double', at) for v in vs]
                return V(self.order(vs, lambda c: f'{self.MATH[n]}({", ".join(c)})'), 'double', any(v.busy for v in vs))
            t = max([v.t for v in vs] + ['int'], key=NUMBERS.get)
            self.n += 1
            a, b, d = (f'cs_{x}{self.n}' for x in 'abd')
            head = ''.join(f'{c_of(t)} {x} = {v.c}; ' for x, v in zip((a, b, d), vs))
            body = {'Abs': f'{a} < 0 ? -{a} : {a}', 'Min': f'{a} < {b} ? {a} : {b}', 'Max': f'{a} > {b} ? {a} : {b}', 'Sign': f'({a} > 0) - ({a} < 0)', 'Clamp': f'{a} < {b} ? {b} : {a} > {d} ? {d} : {a}'}[n]
            return V(f'({{ {head}{body}; }})', 'int' if n == 'Sign' else t, True)
        raise Bad(at, f'{s}.{n} is not in Studio\'s C# yet')

    def out_to(self, o, t, make):
        """out n, or out int n: the place it goes to."""
        return V(make(self.place(o, t, 'out', o[1]).c), 'bool', True)

    def string_call(self, v, l, n, args, at):
        vs = [self.x(a) for a in args]
        words = lambda i=0: self.text(vs[i], args[i][1]) if vs[i].t in ('string', 'char', 'Mood') else self.to(vs[i], 'string', args[i][1])
        k = len(vs)
        def out(t, make, *more):
            return V(self.order([v, *more], make), t, v.busy or any(m.busy for m in more))
        if l in ('toupper', 'tolower') and not k:
            return out('string', lambda c: f'cs_case({c[0]}, {int(l == "toupper")})')
        if l in ('trim', 'trimstart', 'trimend') and not k:
            return out('string', lambda c: f'cs_trim({c[0]}, {({"trim": 3, "trimstart": 1, "trimend": 2})[l]})')
        if l in ('contains', 'indexof', 'startswith', 'lastindexof') and k == 1:
            how = {'contains': ('bool', '(cs_find({0}, {1}, 0) >= 0)'), 'indexof': ('int', 'cs_find({0}, {1}, 0)'), 'lastindexof': ('int', 'cs_find({0}, {1}, 1)'), 'startswith': ('bool', '(cs_find({0}, {1}, 0) == 0)')}[l]
            return out(how[0], lambda c: how[1].format(*c), words())
        if l == 'endswith' and k == 1:
            return out('bool', lambda c: f'cs_ends({c[0]}, {c[1]})', words())
        if l == 'replace' and k == 2:
            return out('string', lambda c: f'cs_replace({", ".join(c)})', words(0), words(1))
        if l == 'split' and k == 1:
            return out(('arr', 'string'), lambda c: f'cs_split({c[0]}, {c[1]})', words())
        if l == 'substring' and k in (1, 2):
            return out('string', lambda c: f'cs_sub({", ".join(c + ["INT_MIN"] * (k == 1))}, HERE)', *[self.to(x, 'int', a[1]) for x, a in zip(vs, args)])
        if l == 'equals' and k == 1:
            return out('bool', lambda c: f'cs_same({c[0]}, {c[1]})', words())
        if l in ('padleft', 'padright') and k in (1, 2):
            fill = f'cs_char({self.to(vs[1], "char", args[1][1]).c})' if k == 2 else '" "'
            self.n += 1
            s, w = f'cs_a{self.n}', f'cs_b{self.n}'
            return V(f'({{ Str {s} = {v.c}; for (int {w} = {self.to(vs[0], "int", args[0][1]).c} - cs_length({s}); {w} > 0; {w}--) {s} = cs_cat(2, ' + (f'{fill}, {s}' if l == 'padleft' else f'{s}, {fill}') + f'); {s}; }})', 'string', True)
        return None

    def list_call(self, v, l, n, args, at):
        t, k = v.t[1], len(args)
        c, size = c_of(t), f'sizeof({c_of(t)})'
        lst = v.t[0] == 'list'
        self.n += 1
        u = self.n   # what is inside counts on
        a = f'cs_a{u}'
        one = lambda i=0: self.to(self.x(args[i], t), t, args[i][1])
        words = int(t in ('string', 'Mood'))
        if lst and l == 'add' and k == 1:
            return V(f'({{ CsList *{a} = OK(CsList, {v.c}); {c} cs_b{u} = {one().c}; *({c} *)cs_push({a}, {size}) = cs_b{u}; }})', 'void', True)
        if lst and l == 'addrange' and k == 1:
            o = self.to(self.x(args[0]), ('seq', t), args[0][1])
            return V(f'({{ CsList *{a} = OK(CsList, {v.c}), *cs_b{u} = OK(CsList, {o.c}); for (int cs_i = 0, cs_n = cs_b{u}->n; cs_i < cs_n; cs_i++) {{ {c} cs_o = (({c} *)cs_b{u}->v)[cs_i]; *({c} *)cs_push({a}, {size}) = cs_o; }} }})', 'void', True)
        if lst and l == 'clear' and not k:
            return V(f'({{ CsList *{a} = OK(CsList, {v.c}); {a}->n = {a}->cap = 0; {a}->v = NULL; }})', 'void', True)
        if lst and l == 'insert' and k == 2:
            i = self.to(self.x(args[0]), 'int', args[0][1])
            return V(f'({{ CsList *{a} = {v.c}; int cs_i{u} = {i.c}; {c} cs_b{u} = {one(1).c}; *({c} *)cs_insert({a}, cs_i{u}, {size}, HERE) = cs_b{u}; }})', 'void', True)
        if lst and l == 'removeat' and k == 1:
            return V(self.order([v, self.to(self.x(args[0]), 'int', args[0][1])], lambda x: f'cs_drop({x[0]}, {x[1]}, {size}, HERE)'), 'void', True)
        if l in ('contains', 'indexof', 'remove') and k == 1 and (lst or l != 'remove'):
            find = f'CsList *{a} = OK(CsList, {v.c}); {c} cs_b{u} = {one().c}; int cs_i{u} = cs_where({a}, &cs_b{u}, {size}, {words}); '
            end = f'cs_i{u}' if l == 'indexof' else f'cs_i{u} >= 0'
            return V(f'({{ {find}' + (f'if (cs_i{u} >= 0) cs_drop({a}, cs_i{u}, {size}, HERE); ' if l == 'remove' else '') + f'{end}; }})', 'int' if l == 'indexof' else 'bool', True)
        if l == 'reverse' and lst and not k:
            return V(f'cs_reverse({v.c}, {size})', 'void', True)
        if l == 'sort' and lst and not k and not (t[0] == 'class' and self.w.funcs(t[1], 'CompareTo')):
            if t not in ('int', 'long', 'double', 'string', 'char', 'Mood', 'DateTime', 'TimeSpan') and t[0] != 'enum':
                raise Bad(at, f'Sort() knows numbers and strings, not {self.a(t)}')
            return V(f'cs_sort({v.c}, {size}, {({"long": 1, "DateTime": 1, "TimeSpan": 2, "double": 2, "string": 3, "Mood": 3}).get(t, 0) if isinstance(t, str) else 0})', 'void', True)
        if l in ('toarray', 'tolist') and not k:
            return V(f'({{ CsList *{a} = OK(CsList, {v.c}), *cs_b{u} = cs_list({a}->n, {size}, HERE); if ({a}->n) memcpy(cs_b{u}->v, {a}->v, (size_t){a}->n * {size}); cs_b{u}; }})', ('arr' if l == 'toarray' else 'list', t), True)
        return None

    def dict_call(self, v, l, n, args, at):
        t, k = v.t, len(args)
        c = c_of(t[2])
        key = lambda: self.to(self.x(args[0], t[1]), t[1], args[0][1])
        if l == 'containskey' and k == 1:
            return V(self.order([v, key()], lambda x: f'(cs_key(OK(CsDict, {x[0]}), {self.key(t, x[1])}) >= 0)'), 'bool', True)
        if l == 'remove' and k == 1:
            return V(self.order([v, key()], lambda x: f'cs_undict(OK(CsDict, {x[0]}), {self.key(t, x[1])}, sizeof({c}))'), 'bool', True)
        if l == 'add' and k == 2:
            return V(self.order([v, key(), self.to(self.x(args[1], t[2]), t[2], args[1][1])], lambda x: f'(*({c} *)cs_val({x[0]}, {self.key(t, x[1])}, sizeof({c}), 2, HERE) = {x[2]})'), 'void', True)
        if l == 'clear' and not k:
            return V(f'cs_dict_clear(OK(CsDict, {v.c}))', 'void', True)
        if l == 'trygetvalue' and k == 2 and args[1][0] == 'out':
            self.n += 1
            d, i, q = f'cs_a{self.n}', f'cs_i{self.n}', key()
            zero = f'({c}){{0}}' if t[2][0] == 'pair' else '0'
            return self.out_to(args[1], t[2], lambda p: f'({{ CsDict *{d} = OK(CsDict, {v.c}); int {i} = cs_key({d}, {self.key(t, q.c)}); *{p} = {i} >= 0 ? (({c} *){d}->vals->v)[{i}] : {zero}; {i} >= 0; }})')
        return None

"""What the code editor offers while you type: functions with their arguments, what they do and a line that uses them, controls, fields, your own functions.
Tab puts the chosen one in. Everything it knows comes from the tables "Every ..." in help/5-book.md, so a new function needs its line there and nothing here."""
import re
import gi
gi.require_version('Gdk', '4.0'), gi.require_version('Gtk', '4.0'), gi.require_version('GtkSource', '5')
import helptext as H, project as P
from gi.repository import Gdk, GLib, Gtk, GtkSource, Pango

FORM = {'name': ('what the form is called', 'toast("%s", form->name);'), 'title': ('its heading; change it with `set_title()`', 'toast("%s", form->title);'), 'w': ('1080', 'int wide = form->w;'), 'h': ('how high the form is', 'int high = form->h;'),
        'tag': ('yours', 'form->tag = "red";'), 'controls': ('everything on it, one after another', 'form->controls[0]->visible = 0;'), 'count': ('how many controls there are', 'for (int i = 0; i < form->count; i++) form->controls[i]->shade = 200;')}
PLACE = {'lat': ('latitude, in degrees', 'double lat = p->lat;'), 'lon': ('longitude, in degrees', 'double lon = p->lon;'), 'height': ('metres above the sea', 'toast("%.0f m", p->height);'), 'accuracy': ('how sure, in metres', 'if (p->accuracy < 20) toast("good");'),
         'speed': ('metres a second; times 3.6 is km/h', 'toast("%.0f km/h", p->speed * 3.6);'), 'course': ('where to, in degrees; -1 not known', 'toast("%.0f", p->course);'), 'sure': ('0: no position yet', 'if (!p->sure) return;'),
         'satellites': ('how many it hears', 'toast("%d", p->satellites);'), 'refused': ('1: the user said no', 'if (p->refused) toast("no GPS");')}
WORDS = {'if': ('only when it is so', 'if (n > 3) toast("many");'), 'else': ('otherwise', 'else toast("few");'), 'for': ('again and again, counting', 'for (int i = 0; i < 10; i++) list_add(list1, "%d", i);'), 'while': ('as long as it is so', 'while (n < 10) n++;'),
         'return': ('ends the function, with its answer', 'return n * 2;'), 'switch': ('one of many cases', 'switch (n) { case 1: toast("one"); break; }'), 'break': ('out of the loop or switch', 'if (n > 100) break;'), 'continue': ('on to the next round', 'if (n == 3) continue;'),
         'int': ('a whole number', 'int n = 0;'), 'double': ('a number with a point', 'double d = 0.5;'), 'char': ('a letter; `char *` is a text', 'const char *s = "hello";'), 'const': ('is only read', 'const char *s = "hello";'), 'static': ('of this file only; in a function: keeps its value', 'static int n = 0;'),
         'void': ('gives nothing back', 'static void again(void) { }'), 'struct': ('several values together', 'struct Song { char *name; int seconds; };'), 'sizeof': ('how many bytes it takes', 'char line[80]; snprintf(line, sizeof line, "hi");'), 'NULL': ('no address: nothing there', 'if (p == NULL) return;'), 'Control': ('a thing on a form', 'static void again(Control *sender) { }')}


class Hint:
    def __init__(self, name, says='', example='', args=None):
        self.name, self.says, self.example, self.args = name, says, example, args   # args: "c, ..." for a function, else None

    @property
    def shown(self):
        return self.name if self.args is None else f'{self.name}({self.args})'


class Known:
    """What can be offered at a place in a project's code. No window in here."""
    def __init__(self, project):
        self.project = project
        if not hasattr(Known, 'functions'):
            functions, fields = H.tables()
            Known.functions, Known.fields = {n: Hint(n, says, line, args) for n, (args, says, line) in functions.items()}, {n: Hint(n, *w) for n, w in fields.items()}
            Known.pages = {p.kind: p for p in H.read() if p.kind}

    def controls(self):
        return {c['name']: (c['kind'], f.name) for f in self.project.forms.values() for c in f.controls} if self.project else {}

    def control(self, name, kind, form):
        """A control's name in the code: what it is, and the first line of its demo that has it."""
        lines = [l.strip() for l in H.tip(self.pages[kind])[1].splitlines()]
        line = next((l for l in lines if re.search(rf'\b{kind}1\b(?!_)', l)), None) or next((l.replace('sender', kind + '1') for l in lines if 'sender' in l and '*sender' not in l), None) or f'{kind}1->visible = 0;'
        return Hint(name, f'{P.KINDS[kind][0]} on {form}', re.sub(rf'\b{kind}1\b', name, line))

    def of_kind(self, name, kind):
        """The fields of a control: the ones that mean something for its kind first."""
        first = {}
        for key, *_ in P.KINDS[kind][2] if kind else []:
            says, code = H.MEANS_HERE.get((kind, key), H.MEANS[key])
            field = key if key in ('text', 'sub') else code
            if field in self.fields:
                first[field] = says
        used = H.used(self.pages[kind]) if kind else []   # what its page in the help shows comes first
        rank = lambda f: used.index(f) if f in used else 50 if f in first and f not in ('visible', 'enabled') else 60 if f in first else 70
        out = [Hint(f, first.get(f, h.says), h.example) for f, h in sorted(self.fields.items(), key=lambda x: rank(x[0]))]
        return [Hint(h.name, h.says, re.sub(rf'\b\w+(?=->{h.name}\b)', name, h.example)) for h in out]

    def own(self, text):
        """The functions of this file."""
        return {m[2]: Hint(m[2], 'yours', '', '' if m[3].strip() == 'void' else m[3].strip()) for m in re.finditer(r'^(\w[\w \*]*?[ \*])(\w+)\(([^()]*)\)\s*(?=\{|;|$)', text, re.M) if m[1].split()[0] not in ('return', 'else')}

    @staticmethod
    def inside(line):
        """The text the cursor stands in: '"', a comment '/', or ''."""
        q, i = '', 0
        while i < len(line):
            c = line[i]
            if q:
                i += c == '\\'
                q = '' if c == q else q
            elif c in '"\'':
                q = c
            elif line.startswith('//', i) or line.startswith('/*', i) and '*/' not in line[i:]:
                return '/'
            i += 1
        return q

    def at(self, before, after='', all=False):
        """(how many letters are typed already, the hints) for a cursor between these two texts; all: also with nothing typed."""
        line = before[before.rfind('\n') + 1:]
        if m := re.search(r'#include "(\w*)$', line):
            return len(m[1]), self.best(m[1], [Hint(f + '.h', 'its controls and itself: for `show_form()`', f'#include "{f}.h"') for f in (self.project.forms if self.project else [])], True)
        if m := re.search(r'\bdraw_icon\("([\w-]*)$', line):
            return len(m[1]), self.best(m[1], [Hint(i, 'an icon', f'draw_icon("{i}", 200, 200, 50, grey(255));') for i in P.ICONS], True)
        if self.inside(line) or before.rfind('/*') > before.rfind('*/'):
            return 0, []
        if m := re.search(r'(\w+)(?:\[[^]]*\])?\s*->(\w*)$', line):
            who, word = m[1], m[2]
            cs = self.controls()
            f = re.findall(r'^void (\w+?)_\w+\((Control|Form) \*(\w+)\)', before, re.M)
            if who in cs or f and f[-1][1] == 'Control' and f[-1][2] == who:
                of = self.of_kind(who, cs[who][0] if who in cs else cs.get(f[-1][0], (None,))[0])
            elif self.project and who in self.project.forms or who == 'form' or f and f[-1][2] == who:
                of = [Hint(n, s, re.sub(r'\bform(?=->)', who, e)) for n, (s, e) in FORM.items()]
            elif re.search(rf'\bPlace \*{who}\b', before):
                of = [Hint(n, s, re.sub(r'\bp(?=->)', who, e)) for n, (s, e) in PLACE.items()]
            elif re.search(rf'\bControl \*{who}\b', before) or who == 'controls':
                of = self.of_kind(who, None)
            else:
                of = []
            return len(word), self.best(word, of, True)
        word = re.search(r'\w*$', line)[0]
        if word[:1].isdigit() or len(word) < 2 and not all:
            return 0, []
        text = before[:len(before) - len(word)] + ' ' + after
        every = {n: self.control(n, k, f) for n, (k, f) in self.controls().items()}
        every |= {f: Hint(f, 'a form', f'show_form({f});') for f in (self.project.forms if self.project else [])}
        every |= {n: h for n, h in self.own(text).items() if n not in every} | self.functions | {n: Hint(n, *w) for n, w in WORDS.items()}
        if len(word) > 2:
            for w in re.findall(r'\b[A-Za-z_]\w{3,}', re.sub(r'"(?:\\.|[^"\\\n])*"|/\*.*?\*/|//[^\n]*', ' ', text, flags=re.S)):
                every.setdefault(w, Hint(w))
        return len(word), self.best(word, list(every.values()), all)

    @staticmethod
    def best(word, hints, all=False):
        """What begins with the word, then what has it as a later part: "text" finds set_text."""
        w, out = word.lower(), []
        for n, h in enumerate(hints):
            name = h.name.lower()
            k = 0 if h.name.startswith(word) else 1 if name.startswith(w) else 2 if len(w) > 2 and re.search(r'(^|_)' + re.escape(w), name) else 3 if len(w) > 2 and w in name else 9
            if k < 9 and (h.name != word or h.example):
                out.append((k, h.name != word, not (h.says or h.example), n if all else 0, len(h.name), h.name, h))
        out = [o[-1] for o in sorted(out, key=lambda o: o[:-1])]
        return [] if [h.name for h in out] == [word] and out[0].args is None else out

    def call(self, before):
        """The function whose brackets the cursor stands in, and which argument it is at: (Hint, 0) or None."""
        i, depth, n, start = len(before) - 1, 0, 0, max(before.rfind(';'), before.rfind('{'), before.rfind('}'), 0)
        text = re.sub(r'"(?:\\.|[^"\\\n])*("|$)|\'(?:\\.|[^\'\\])\'', lambda m: '_' * len(m[0]), before[before.rfind('\n') + 1:])
        for i in range(len(text) - 1, -1, -1):
            if text[i] == ')':
                depth += 1
            elif text[i] == '(':
                if depth:
                    depth -= 1
                elif m := re.search(r'(\w+)\s*$', text[:i]):
                    h = self.functions.get(m[1]) or (self.own(before).get(m[1]) if not re.match(r'\w[\w ]*[ \*]\w+\s*$', text[:i]) else None)
                    return (h, n) if h and h.args else None
                else:
                    n = 0
            elif text[i] == ',' and not depth:
                n += 1
            elif text[i] in ';{}':
                return None
        return None


class Offers:
    """The list under the cursor of one code view, and the arguments above it while they are written."""
    ROWS = 8

    def __init__(self, studio, view, known):
        self.studio, self.view, self.b, self.known = studio, view, view.get_buffer(), known
        self.pop, self.hints, self.typed, self.at, self.moved, self.quiet, self.ends = None, [], 0, 0, False, False, []
        keys = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        keys.connect('key-pressed', self.key)
        view.add_controller(keys)
        away = Gtk.EventControllerFocus()
        away.connect('leave', lambda c: self.close())
        view.add_controller(away)
        click = Gtk.GestureClick(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        click.connect('pressed', lambda *a: self.close())
        view.add_controller(click)
        view.connect('unrealize', lambda v: self.close())
        self.b.connect_after('insert-text', lambda b, i, s, n: self.wrote(s))
        self.b.connect_after('delete-range', lambda b, x, y: self.pop and self.later())

    def around(self):
        b, i = self.b, self.b.get_iter_at_mark(self.b.get_insert())
        return b.get_text(b.get_start_iter(), i, True), b.get_text(i, b.get_end_iter(), True)

    def wrote(self, s):
        if self.quiet or not self.view.has_focus():
            return
        if len(s) == 1 and (s.isalnum() or s in '_>"(,-.' or self.pop and s != '\n'):
            self.later()
        else:
            self.close()

    def later(self):
        if not getattr(self, 'due', 0):
            self.due = GLib.idle_add(self.now)

    def now(self, all=False):
        self.due = 0
        if not self.view.get_mapped():
            return False
        before, after = self.around()
        self.typed, self.hints = self.known.at(before, after, all) if not re.match(r'\w', after) else (0, [])
        self.at, self.moved = 0, False
        if self.hints:
            self.show_list()
        elif call := self.known.call(before):
            self.show_call(*call)
        else:
            self.close()
        return False

    # what is seen
    def label(self, markup, *css, **k):
        l = Gtk.Label(xalign=0, css_classes=list(css), **k)
        l.set_markup(markup)
        return l

    def says(self, s):
        return H.marks(s, '<span font_family="monospace" foreground="#fff">%s</span>', '<b>%s</b>')

    def code(self, line):
        b = GtkSource.Buffer(language=GtkSource.LanguageManager.get_default().get_language('c'), style_scheme=self.studio.scheme(), highlight_matching_brackets=False)
        b.set_text(line)
        b.ensure_highlight(*b.get_bounds())
        return self.label(b.get_markup(*b.get_bounds()), 'code', wrap=True, max_width_chars=64, wrap_mode=Pango.WrapMode.WORD_CHAR)

    def show(self, box, side):
        i = self.b.get_iter_at_mark(self.b.get_insert())
        i.backward_chars(self.typed)
        r = self.view.get_iter_location(i)
        r.x, r.y = self.view.buffer_to_window_coords(Gtk.TextWindowType.WIDGET, r.x, r.y)
        r.width = 1
        if not self.pop:
            self.pop = Gtk.Popover(autohide=False, has_arrow=False, can_focus=False, halign=Gtk.Align.START)
            self.pop.set_parent(self.view)
        self.pop.set_child(box)
        self.pop.set_position(side), self.pop.set_pointing_to(r), self.pop.popup()

    def show_list(self):
        box, top = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=['offers']), min(max(0, self.at - self.ROWS + 1), max(0, len(self.hints) - self.ROWS)) if self.at >= self.ROWS else 0
        word = self.around()[0][-self.typed:].lower() if self.typed else ''
        grid = Gtk.Grid(css_classes=['rows'])
        for n, h in enumerate(self.hints[top:top + self.ROWS]):
            on, e = ['on'] if n + top == self.at else [], GLib.markup_escape_text
            k = h.name.lower().find(word) if word else -1
            name = e(h.name) if k < 0 else e(h.name[:k]) + '<b>' + e(h.name[k:k + len(word)]) + '</b>' + e(h.name[k + len(word):])
            if h.args is not None:
                name += f'<span foreground="#999">({e(h.args)})</span>'
            for col, l in enumerate((self.label(name, 'what', *on), self.label(self.says(h.says), 'says', *on, ellipsize=Pango.EllipsizeMode.END, max_width_chars=46, hexpand=True))):
                g = Gtk.GestureClick()
                g.connect('pressed', lambda g, t, x, y, n=n + top: self.take(n))
                l.add_controller(g)
                grid.attach(l, col, n, 1, 1)
        box.append(grid)
        h = self.hints[self.at]
        if len(h.says) > 46:
            box.append(self.label(self.says(h.says), 'more', wrap=True, max_width_chars=64))
        if h.example:
            box.append(self.code(h.example))
        box.append(self.label('Tab puts it in' + ('' if len(self.hints) < 2 else f'    ↑↓ another, {self.at + 1} of {len(self.hints)}'), 'dim'))
        self.show(box, Gtk.PositionType.BOTTOM)

    def show_call(self, h, n):
        args = h.args.split(', ')
        n = min(n, len(args) - 1)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=['offers'])
        box.append(self.label(GLib.markup_escape_text(h.name) + '(' + ', '.join(f'<b>{a}</b>' if i == n else f'<span foreground="#999">{a}</span>' for i, a in enumerate(map(GLib.markup_escape_text, args))) + ')', 'what'))
        if h.says != 'yours':
            box.append(self.label(self.says(h.says), 'more', wrap=True, max_width_chars=64))
        if h.example:
            box.append(self.code(h.example))
        self.typed = 0
        self.show(box, Gtk.PositionType.TOP)

    def close(self):
        if getattr(self, 'due', 0):
            GLib.source_remove(self.due)
        self.due, pop, self.pop, self.hints = 0, self.pop, None, []
        if pop:
            pop.popdown(), pop.unparent()

    # the keys
    def rest(self):
        """What is left of the brackets that were put in, right behind the cursor."""
        a = self.b.get_iter_at_mark(self.b.get_insert())
        while self.ends:
            z = self.b.get_iter_at_mark(self.ends[-1])
            if a.compare(z) < 0:
                s = self.b.get_text(a, z, True) if z.get_offset() - a.get_offset() < 3 else ''
                return s if s in (')', ');', ';') else ''
            self.b.delete_mark(self.ends.pop())   # behind it already
        return ''

    def key(self, c, v, code, state):
        mods = state & (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.ALT_MASK | Gdk.ModifierType.SHIFT_MASK)
        if v == Gdk.KEY_space and mods == Gdk.ModifierType.CONTROL_MASK:
            self.now(True)
            return True
        if mods & ~Gdk.ModifierType.SHIFT_MASK:
            return False
        if v == Gdk.KEY_Tab and not mods:
            if self.hints:
                self.take(self.at)
                return True
            if s := self.rest():
                return self.step(len(s))
        elif self.hints and v in (Gdk.KEY_Up, Gdk.KEY_Down) and not mods:
            self.at, self.moved = (self.at + (1 if v == Gdk.KEY_Down else -1)) % len(self.hints), True
            self.show_list()
            return True
        elif self.hints and self.moved and v in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            self.take(self.at)
            return True
        elif self.pop and v == Gdk.KEY_Escape:
            self.close()
            return True
        elif v in (Gdk.KEY_Left, Gdk.KEY_Right, Gdk.KEY_Up, Gdk.KEY_Down, Gdk.KEY_Home, Gdk.KEY_End, Gdk.KEY_Page_Up, Gdk.KEY_Page_Down):
            self.close()
        elif (ch := chr(Gdk.keyval_to_unicode(v))) in ');' and self.rest()[:1] == ch:   # it stands there already
            return self.step(1)
        return False

    def step(self, n):
        i = self.b.get_iter_at_mark(self.b.get_insert())
        i.forward_chars(n)
        self.b.place_cursor(i)
        self.close()
        return True

    def take(self, n):
        """Tab: the rest of the word, a function with its brackets and the cursor between them."""
        h, typed, b = self.hints[n], self.typed, self.b
        before, after = self.around()
        line, behind = before[before.rfind('\n') + 1:len(before) - typed], after.split('\n')[0]
        put, back = h.name, 0
        if h.args is not None and behind[:1] != '(':
            put += '()'
            back = 1 if h.args else 0
            if not line.strip() and not behind.strip():   # a line of its own
                put += ';'
                back += back > 0
        elif h.name.endswith('.h') and behind[:1] != '"':
            put += '"'
        self.close()
        self.quiet = True
        b.begin_user_action()
        a, z = b.get_iter_at_mark(b.get_insert()), b.get_iter_at_mark(b.get_insert())
        a.backward_chars(typed)
        b.delete(a, z)
        b.insert(b.get_iter_at_mark(b.get_insert()), put)
        b.end_user_action()
        self.quiet = False
        i = b.get_iter_at_mark(b.get_insert())
        if back:
            self.ends.append(b.create_mark(None, i, False))
        i.backward_chars(back)
        b.place_cursor(i)
        self.view.scroll_mark_onscreen(b.get_insert())
        if back:
            self.later()   # now its arguments

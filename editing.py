"""What the code editor can do besides taking letters: find and replace, going to where a name is made, renaming, lines, brackets, tidying.
Bar is the search over one file, Everywhere the tab for all files, Hands what happens while typing. Editing is a part of the Studio window: what its keys and its Edit menu call."""
import json, re
from pathlib import Path
import gi
gi.require_version('Gdk', '4.0'), gi.require_version('Gtk', '4.0'), gi.require_version('GtkSource', '5')
import hints, names as N, project as P
from gi.repository import Gdk, Gio, GLib, Gtk, GtkSource, Pango

CONFIG = Path(GLib.get_user_config_dir())
LETTERS, DESKS = CONFIG / 'o2rca-studio-letters', CONFIG / 'o2rca-studio-desks.json'   # how big the letters are; which tabs were open in which app
KEYS = (('find', ['<Ctrl>f']), ('replace', ['<Ctrl>h']), ('findall', ['<Ctrl><Shift>f']), ('next', ['F3']), ('previous', ['<Shift>F3']), ('anything', ['<Ctrl>p']), ('line', ['<Ctrl>g']), ('define', ['F12']), ('usages', ['<Shift>F12']), ('rename', ['F2']), ('back', ['<Alt>Left']), ('forth', ['<Alt>Right']),
        ('comment', ['<Ctrl>slash', '<Ctrl>KP_Divide']), ('double', ['<Ctrl>d']), ('dropline', ['<Ctrl><Shift>k']), ('tidy', ['<Shift><Alt>f']), ('bigger', ['<Ctrl>plus', '<Ctrl>equal', '<Ctrl>KP_Add']), ('smaller', ['<Ctrl>minus', '<Ctrl>KP_Subtract']), ('usual', ['<Ctrl>0', '<Ctrl>KP_0']),
        ('closetab', ['<Ctrl>w']), ('nexttab', ['<Ctrl>Tab', '<Ctrl>Page_Down']), ('lasttab', ['<Ctrl><Shift>Tab', '<Ctrl><Shift>ISO_Left_Tab', '<Ctrl>Page_Up']))
MENU = ((('Find', 'find'), ('Replace', 'replace'), ('Find in all files', 'findall')), (('Go to a file or function', 'anything'), ('Go to a line', 'line'), ('Go to where it is made', 'define'), ('Everywhere it is used', 'usages'), ('Back', 'back'), ('Forward', 'forth')),
        (('Rename', 'rename'), ('Comment, or not', 'comment'), ('Tidy', 'tidy'), ('Double the line', 'double'), ('Delete the line', 'dropline')), (('Bigger letters', 'bigger'), ('Smaller letters', 'smaller')))
SHIFT, CTRL, ALT = Gdk.ModifierType.SHIFT_MASK, Gdk.ModifierType.CONTROL_MASK, Gdk.ModifierType.ALT_MASK
ALSO = {'new': ['<Ctrl><Shift>n'], 'open': ['<Ctrl>o'], 'save': ['<Ctrl>s'], 'phonescreen': ['F8']}   # in the menus too, but the window's own
ENTER = (Gdk.KEY_Return, Gdk.KEY_KP_Enter)


def menu(parts):
    m = Gio.Menu()
    for part in parts:
        s = Gio.Menu()
        for label, action in part:
            i = Gio.MenuItem.new(label, 'win.' + action)
            if key := dict(KEYS).get(action) or ALSO.get(action):
                i.set_attribute_value('accel', GLib.Variant('s', key[0]))   # by itself GTK shows none where there are several
            s.append_item(i)
        m.append_section(None, s)
    return m


def on_key(widget, f, first=False):
    k = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE if first else Gtk.PropagationPhase.BUBBLE)
    k.connect('key-pressed', lambda c, v, code, state: bool(f(v, state & (SHIFT | CTRL | ALT))))
    widget.add_controller(k)


def known_names():
    """What lists, texts, controls and the rest have already: too many things to rename one of them safely."""
    out = {f for f in getattr(hints.Known, 'fields', {})} | {'x', 'y', 'w', 'h'}
    for a in vars(hints.Sharp).values():
        if isinstance(a, dict):
            out |= set(a)
    sharp = hints.Sharp(None)
    return out | {k for have, _ in hints.Sharp.ours().values() for k in have} | {h.name for k in P.KINDS for h in sharp.of_control(k)}


class Search:
    """The words and the three buttons that both searches have, and what was looked for last."""
    last = {'words': '', 'put': '', 'case': False, 'word': False, 'pattern': False}

    def fields(self, changed):
        self.words, self.put = Gtk.Entry(placeholder_text='Find', width_chars=10, max_width_chars=30), Gtk.Entry(placeholder_text='Replace with', width_chars=10, max_width_chars=30)
        self.ways = {k: Gtk.ToggleButton(label=l, tooltip_text=t, focus_on_click=False) for k, l, t in (('case', 'Aa', 'Capital letters count'), ('word', 'word', 'Only whole words'), ('pattern', '.*', 'A pattern (regular expression)'))}
        self.said = Gtk.Label(xalign=0, css_classes=['dim'])
        self.recall()
        self.words.connect('changed', lambda e: changed())
        for b in self.ways.values():
            b.connect('toggled', lambda b: changed())

    def recall(self):
        self.words.set_text(Search.last['words']), self.put.set_text(Search.last['put'])
        for k, b in self.ways.items():
            b.set_active(Search.last[k])

    def keep(self):
        Search.last = {'words': self.words.get_text(), 'put': self.put.get_text(), **{k: b.get_active() for k, b in self.ways.items()}}

    def pattern(self):
        """What is looked for, for Python's re. Throws when a pattern is not finished yet."""
        w = self.words.get_text()
        p = w if self.ways['pattern'].get_active() else re.escape(w)
        return re.compile(rf'(?<!\w)(?:{p})(?!\w)' if self.ways['word'].get_active() else p, re.M | (0 if self.ways['case'].get_active() else re.I))


class Bar(Gtk.Box, Search):
    """Ctrl+F and Ctrl+H: over the code of one file."""
    def __init__(self, studio, view, fixed):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4, css_classes=['finder', 'grid'], visible=False)
        self.studio, self.view, self.b, self.fixed, self.start = studio, view, view.get_buffer(), fixed, 0
        self.settings = GtkSource.SearchSettings(wrap_around=True)
        self.found = GtkSource.SearchContext(buffer=self.b, settings=self.settings, highlight=False)
        self.found.connect('notify::occurrences-count', lambda *a: self.count())
        self.now = self.b.create_mark(None, self.b.get_start_iter(), True), self.b.create_mark(None, self.b.get_start_iter(), False)   # the one it stands on: GTK forgets what is selected in the code once the words up here are
        if not self.b.get_tag_table().lookup('found'):
            self.b.create_tag('found', background='#fff', foreground='#000')
        self.fields(self.typed)
        button = lambda label, tip, f, **k: (lambda b: (b.connect('clicked', lambda b: f()), b)[1])(Gtk.Button(label=label, tooltip_text=tip, focus_on_click=False, **k))
        top, self.low = Gtk.Box(spacing=4), Gtk.Box(spacing=4)
        for x in (self.words, *self.ways.values(), button('↑', 'Shift+F3: the one before', lambda: self.go(-1)), button('↓', 'F3: the next one', lambda: self.go(1)), button('All files', 'Ctrl+Shift+F', lambda: studio.findall()), self.said, Gtk.Box(hexpand=True), button('✕', 'Esc', self.close)):
            top.append(x)
        for x in (self.put, button('Replace', 'Enter: this one, and on to the next', self.replace), button('Replace all', 'In this file. Ctrl+Z takes it back', self.replace_all)):
            self.low.append(x)
        self.append(top), self.append(self.low)
        on_key(self.words, lambda v, m: v in ENTER and (self.go(-1 if m & SHIFT else 1) or True), True)
        on_key(self.put, lambda v, m: v in ENTER and (self.replace() or True), True)
        on_key(self, lambda v, m: v == Gdk.KEY_Escape and (self.close() or True))

    def match(self):
        """The one it stands on, if the cursor still is there."""
        a, z = map(self.b.get_iter_at_mark, self.now)
        return (a, z) if a.compare(z) < 0 and a.equal(self.b.get_iter_at_mark(self.b.get_insert())) else None

    def light(self, on=None):
        self.b.remove_tag_by_name('found', *self.b.get_bounds())
        if on and self.get_visible():
            tag = self.b.get_tag_table().lookup('found')
            tag.set_priority(self.b.get_tag_table().get_size() - 1)   # over the colour that all of them have
            self.b.apply_tag(tag, *on)

    def open(self, replace=False):
        sel = self.b.get_selection_bounds()
        self.start = (sel[0] if sel else self.b.get_iter_at_mark(self.b.get_insert())).get_offset()
        if not self.get_visible():
            self.recall()
        self.low.set_visible(replace and not self.fixed), self.set_visible(True), self.found.set_highlight(True)
        if sel and '\n' not in (t := sel[0].get_text(sel[1])):
            self.ways['pattern'].set_active(False), self.words.set_text(t)
        self.typed()
        self.words.grab_focus(), self.words.select_region(0, -1)

    def close(self):
        self.keep()
        on = self.match()
        self.found.set_highlight(False), self.set_visible(False), self.light(), self.view.grab_focus()
        if on:
            self.b.select_range(*on)

    def set(self):
        self.settings.set_search_text(self.words.get_text() or None), self.settings.set_regex_enabled(self.ways['pattern'].get_active())
        self.settings.set_case_sensitive(self.ways['case'].get_active()), self.settings.set_at_word_boundaries(self.ways['word'].get_active())

    def typed(self):
        if not self.get_visible():
            return
        self.set()
        if not self.words.get_text() or not self.take(self.found.forward(self.b.get_iter_at_offset(self.start))):
            self.light(), self.b.move_mark(self.now[1], self.b.get_iter_at_mark(self.now[0]))
        self.count()

    def take(self, got):
        ok, a, z, *_ = got
        if ok:
            self.b.move_mark(self.now[0], a), self.b.move_mark(self.now[1], z)
            self.light((a, z)), self.b.place_cursor(a) if self.get_visible() else self.b.select_range(a, z)
            self.view.scroll_to_mark(self.b.get_insert(), .15, False, 0, 0)
        return ok

    def go(self, way):
        if not self.settings.get_search_text():   # F3 without the bar: the last thing looked for
            self.recall(), self.set()
        if not self.settings.get_search_text():
            return self.open()
        a, z = self.match() or self.b.get_selection_bounds() or (self.b.get_iter_at_mark(self.b.get_insert()),) * 2
        if not self.take(self.found.forward(z) if way > 0 else self.found.backward(a)):
            self.studio.say(f'"{self.settings.get_search_text()}" is not in here')
        self.start = self.b.get_iter_at_mark(self.b.get_insert()).get_offset()
        self.count()

    def count(self):
        n, sel = self.found.get_occurrences_count(), self.match()
        if self.found.get_regex_error():
            return self.said.set_text('not a whole pattern yet')
        at = self.found.get_occurrence_position(*sel) if sel else 0
        self.said.set_text('' if not self.words.get_text() or n < 0 else 'nothing' if not n else f'{at} of {n}' if at > 0 else f'{n}')

    def replace(self):
        sel = self.match()
        if sel and self.found.get_occurrence_position(*sel) > 0:
            try:
                self.found.replace(*sel, self.put.get_text(), -1)
            except GLib.Error as e:
                return self.said.set_text(e.message)
        self.go(1)

    def replace_all(self):
        if not self.words.get_text():
            return
        try:
            n = self.found.replace_all(self.put.get_text(), -1)
        except GLib.Error as e:
            return self.said.set_text(e.message)
        self.studio.say(f'{n} replaced. Ctrl+Z takes it back.')


class Everywhere(Gtk.Box, Search):
    """The tab "Find": every place in every file, a click goes there. Also where the uses of a name are listed."""
    MOST = 500

    def __init__(self, studio):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.studio, self.places, self.due, self.label = studio, [], 0, Gtk.Label(label='Find')
        self.fields(self.later)
        self.all = Gtk.Button(label='Replace all', tooltip_text='In all files. Ctrl+Z takes it back, in each of them', focus_on_click=False)
        self.all.connect('clicked', lambda b: self.replace_all())
        top = Gtk.Box(spacing=4, css_classes=['finder', 'grid'])
        for x in (self.words, *self.ways.values(), self.put, self.all, self.said):
            top.append(x)
        self.list = Gtk.ListBox(css_classes=['places'])
        self.list.connect('row-activated', lambda l, r: self.go(r))
        self.append(top), self.append(Gtk.ScrolledWindow(child=self.list, vexpand=True))
        on_key(self.words, lambda v, m: v in ENTER and (self.look() or self.places and self.go(self.list.get_row_at_index(0)) or True), True)
        on_key(self, lambda v, m: v == Gdk.KEY_Escape and studio.here() and (studio.here()[1].grab_focus() or True))

    def open(self, words=None):
        if words:
            self.ways['pattern'].set_active(False), self.words.set_text(words)
        self.studio.bottom.set_current_page(self.studio.bottom.page_num(self))
        self.look()
        self.words.grab_focus(), self.words.select_region(0, -1)

    def later(self):
        if self.due:
            GLib.source_remove(self.due)
        self.due = GLib.timeout_add(200, lambda: self.look() and False)

    def look(self):
        if self.due:
            GLib.source_remove(self.due)
        self.due = 0
        if not self.studio.project or not self.words.get_text():
            return self.show([], '')
        self.keep()
        try:
            p = self.pattern()
        except re.error:
            return self.show([], 'not a whole pattern yet')
        self.show([(n, m.start(), m.end()) for n, t in self.studio.texts() for m in p.finditer(t) if m.end() > m.start()])

    def show(self, places, said=None):
        self.places = places
        while r := self.list.get_first_child():
            self.list.remove(r)
        texts, e = dict(self.studio.texts()) if places else {}, GLib.markup_escape_text
        for n, a, z in places[:self.MOST]:
            t = texts[n]
            s, end = t.rfind('\n', 0, a) + 1, (t.find('\n', a) + len(t) + 1) % (len(t) + 1)
            z, from_ = min(z, end), max(s, a - 80)
            l = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END, css_classes=['what'])
            l.set_markup(f'<span foreground="#888">{e(self.studio.project.code_path(n).name)}  {t.count(chr(10), 0, a) + 1:>4}</span>   {e(t[from_:a].lstrip() if from_ == s else "…" + t[from_:a])}<b><span foreground="#fff" background="#444">{e(t[a:z])}</span></b>{e(t[z:end])}')
            r = Gtk.ListBoxRow(child=l)
            r.place = (n, a, z)
            self.list.append(r)
        files = len({n for n, *_ in places})
        self.said.set_text(said if said is not None else 'nothing' if not places else f'{len(places)} in {files} file{"s" * (files > 1)}' + (f', the first {self.MOST} are here' if len(places) > self.MOST else ''))
        self.label.set_text(f'Find ({len(places)})' if places else 'Find')
        self.all.set_sensitive(bool(places))

    def go(self, row):
        self.studio.show_place(*row.place)
        return True

    def replace_all(self):
        try:
            self.look()
            p, put = self.pattern(), self.put.get_text()
            by, files = {}, len({n for n, *_ in self.places})
            for n, t in self.studio.texts():
                if e := [(m.start(), m.end(), m.expand(put) if self.ways['pattern'].get_active() else put) for m in p.finditer(t) if m.end() > m.start()]:
                    by[n] = e
        except (re.error, IndexError) as e:
            return self.said.set_text(str(e))
        for n, e in by.items():
            self.studio.swap(n, e)
        self.look()
        self.studio.say(f'{sum(map(len, by.values()))} replaced in {files} file{"s" * (files != 1)}. Ctrl+Z takes it back, in each of them.')


class Hands:
    """While typing in one code view: brackets come in twos, a new line stands where it belongs, the same word lights up."""
    PAIRS = {'(': ')', '[': ']', '{': '}', '"': '"', "'": "'"}

    def __init__(self, studio, view, form, fixed):
        self.studio, self.view, self.b, self.form, self.mine, self.soon = studio, view, view.get_buffer(), form, [], 0
        self.kind = studio.kind(form)
        if not fixed:
            on_key(view, self.key, True)
        if not self.b.get_tag_table().lookup('same'):
            self.b.create_tag('same', background_rgba=Gdk.RGBA(1, 1, 1, .13))
        self.b.connect('notify::cursor-position', lambda *a: self.moved())
        click = Gtk.GestureClick(button=0, propagation_phase=Gtk.PropagationPhase.CAPTURE)
        click.connect('pressed', self.click)
        view.add_controller(click)
        wheel = Gtk.EventControllerScroll(flags=Gtk.EventControllerScrollFlags.VERTICAL, propagation_phase=Gtk.PropagationPhase.CAPTURE)
        wheel.connect('scroll', lambda c, x, y: bool(c.get_current_event_state() & CTRL and y and (studio.letters(-1 if y > 0 else 1) or True)))
        view.add_controller(wheel)
        view.set_extra_menu(menu((MENU[1][2:4], MENU[2][:2] + MENU[2][2:3])))

    def at(self):
        return self.b.get_iter_at_mark(self.b.get_insert())

    def click(self, g, n, x, y):
        """Ctrl and a click: to where it is made. The right button takes the cursor along, so that its menu is about this word."""
        button, ctrl = g.get_current_button(), g.get_current_event_state() & CTRL
        if button == 3 or button == 1 and ctrl and n == 1:
            ok, i = self.view.get_iter_at_location(*self.view.window_to_buffer_coords(Gtk.TextWindowType.WIDGET, int(x), int(y)))
            sel = self.b.get_selection_bounds()
            if ok and not (button == 3 and sel and sel[0].compare(i) <= 0 <= sel[1].compare(i)):
                self.b.place_cursor(i)
            if ok and button == 1:
                g.set_state(Gtk.EventSequenceState.CLAIMED)
                GLib.idle_add(lambda: self.studio.define() and False)

    def moved(self):
        self.studio.where_it_is()
        if not self.soon:
            self.soon = GLib.timeout_add(180, self.light)

    def light(self):
        """The word under the cursor, everywhere it stands."""
        self.soon = 0
        self.b.remove_tag_by_name('same', *self.b.get_bounds())
        if self.view.get_mapped() and not self.b.get_has_selection():
            t = self.studio.text(self.form)
            word, _ = N.word_at(t, self.at().get_offset())
            if len(word) > 1 and word not in N.WORDS and 1 < len(places := N.used(t, word, self.kind)) < 1000:
                for a in places:
                    self.b.apply_tag_by_name('same', self.b.get_iter_at_offset(a), self.b.get_iter_at_offset(a + len(word)))
        return False

    def line(self):
        """What stands before and behind the cursor in its line."""
        a = self.at()
        s, e = a.copy(), a.copy()
        s.set_line_offset(0)
        if not e.ends_line():
            e.forward_to_line_end()
        return s.get_text(a), a.get_text(e)

    def key(self, v, mods):
        offers = getattr(self.view, 'offers', None)
        if mods & ~SHIFT or not self.view.get_editable():
            return False
        ch = chr(Gdk.keyval_to_unicode(v))
        if v in ENTER:
            return not (offers and offers.hints and offers.moved) and self.enter(offers)
        if v == Gdk.KEY_BackSpace and not mods:
            return self.back()
        if ch in self.PAIRS.values() and self.over(ch, offers) or ch == '}' and self.out():
            return True
        return ch in self.PAIRS and self.pair(ch, offers)

    def over(self, ch, offers):
        """This bracket came by itself and stands right here: only step over it."""
        i = self.at()
        for m in reversed(self.mine):
            z = self.b.get_iter_at_mark(m)
            if z.equal(i) and i.get_char() == ch and not self.b.get_has_selection():
                pass
            elif not (ch == '}' and i.compare(z) < 0 and z.get_char() == ch and not i.get_text(z).strip() and not self.line()[0].strip()):   # or on the next line, with only empty space until there
                continue
            else:
                a, e = i.copy(), i.copy()
                a.set_line_offset(0), a.backward_char()
                if not e.ends_line():
                    e.forward_to_line_end()
                self.b.delete(a, e)
                z = self.b.get_iter_at_mark(m)
            self.b.delete_mark(m), self.mine.remove(m)
            z.forward_char()
            self.b.place_cursor(z)
            if offers:
                offers.close()
            return True
        return False

    def out(self):
        """A } alone in its line goes under the line that opened it."""
        before, _ = self.line()
        j = N.closed(self.studio.text(self.form), self.kind, self.at().get_offset()) if self.kind != 'py' and not before.strip() and not self.b.get_has_selection() else -1
        if j < 0:
            return False
        s, a = self.b.get_iter_at_offset(j), self.at()
        s.set_line_offset(0)
        e = s.copy()
        while e.get_char() in ('\t', ' ') and e.forward_char():
            pass
        pad = s.get_text(e)
        s = a.copy()
        s.set_line_offset(0)
        self.b.begin_user_action()
        self.b.delete(s, a), self.b.insert_at_cursor(pad + '}')
        self.b.end_user_action()
        return True

    def pair(self, ch, offers):
        before, after = self.line()
        b, sel, quote = self.b, self.b.get_selection_bounds(), ch in '"\''
        if sel:
            if ch == "'" or '\n' in (t := sel[0].get_text(sel[1])) and ch != '{':
                return False
            a = sel[0].get_offset()
            b.begin_user_action()
            b.delete(*sel), b.insert_at_cursor(ch + t + self.PAIRS[ch])
            b.end_user_action()
            b.select_range(b.get_iter_at_offset(a + 1), b.get_iter_at_offset(a + 1 + len(t)))
            return True
        inside = hints.Sharp.inside(before)
        if inside and not (ch == '{' and inside == '"' and re.search(r'\$@?"[^"]*$', before)) or after[:1] and after[0] not in ' \t)]};,':
            return False
        if quote and (re.search(r'[\w"\']$', before) or self.kind == 'py' and ch == '"' and before.endswith('""')):
            return False
        b.begin_user_action()
        b.insert_at_cursor(ch)
        if offers:
            offers.quiet = True
        b.insert_at_cursor(self.PAIRS[ch])
        if offers:
            offers.quiet = False
        b.end_user_action()
        i = self.at()
        if ch == '(' and offers:   # so that Tab goes behind it, too
            offers.ends.append(b.create_mark(None, i, False))
        i.backward_char()
        b.place_cursor(i)
        self.mine = [m for m in self.mine if b.get_iter_at_mark(m).get_char() in ')]}"\''][-40:] + [b.create_mark(None, i, False)]
        return True

    def back(self):
        """Backspace between two that came together takes both."""
        i = self.at()
        m = next((m for m in self.mine if self.b.get_iter_at_mark(m).equal(i)), None)
        a, z = i.copy(), i.copy()
        if not m or self.b.get_has_selection() or not a.backward_char() or self.PAIRS.get(a.get_char()) != i.get_char():
            return False
        z.forward_char()
        self.b.delete_mark(m), self.mine.remove(m)
        self.b.begin_user_action(), self.b.delete(a, z), self.b.end_user_action()
        return True

    def enter(self, offers):
        """A new line after { goes one in; between { and } the } moves to a line of its own."""
        before, after = self.line()
        if self.b.get_has_selection() or not before.strip():
            return False
        pad, one = re.match(r'\s*', before)[0], '    ' if self.kind == 'py' and not re.search(r'^\t', self.studio.text(self.form), re.M) else '\t'
        code = N.mask(before, self.kind).rstrip()
        put, stay = '\n' + pad, 0
        if code.endswith('{' if self.kind != 'py' else ':') or self.kind != 'py' and (re.match(r'\s*(?:case\b.*|default\s*):$', code) or N.HEAD.match(code) and not after.strip()):
            put += one
            if code.endswith('{') and after.lstrip()[:1] == '}':
                stay = len('\n' + pad)
                put += '\n' + pad
        elif self.kind != 'py' and code.endswith(';') and (last := self.above()) is not None and len(last) < len(pad):   # it was the one line of an if
            put = '\n' + last
        elif not pad:
            return False
        if offers:
            offers.close()
        self.b.begin_user_action()
        i, e = self.at(), self.at()
        while e.get_char() in (' ', '\t') and e.forward_char():
            pass
        self.b.delete(i, e), self.b.insert_at_cursor(put)
        self.b.end_user_action()
        i = self.at()
        i.backward_chars(stay)
        self.b.place_cursor(i)
        self.view.scroll_mark_onscreen(self.b.get_insert())
        return True

    def above(self):
        """How far in the if is that this line alone belongs to, or None."""
        lines = N.mask(self.studio.text(self.form), self.kind).split('\n')[:self.at().get_line()]
        got = None
        while lines and N.HEAD.match(lines[-1]):
            got = re.match(r'\s*', lines.pop())[0]
        return got


class Editing:
    """The part of the Studio window that all this belongs to."""
    sheet, bigness = None, 14

    def begin_editing(self, app):
        self.went, self.went_at = [], 0
        if not Editing.sheet:   # one for all windows
            Editing.bigness = int(LETTERS.read_text()) if LETTERS.exists() and LETTERS.read_text().strip().isdigit() else 14
            Editing.sheet = Gtk.CssProvider()
            Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), self.sheet, Gtk.STYLE_PROVIDER_PRIORITY_USER + 2)
        self.letters(0)
        for name, keys in KEYS:
            a = Gio.SimpleAction.new(name)
            a.connect('activate', lambda a, p, f=getattr(self, name + '_' if name in ('line', 'next', 'previous', 'back', 'forth', 'rename') else name): f() if self.project else None)
            self.add_action(a)
            app.set_accels_for_action('win.' + name, keys)

    # ---- where one is
    def kind(self, form):
        return N.kind_of(self.project.code_path(form).name)

    def texts(self):
        """All code of this app that one writes oneself: (its name, its text)."""
        mine = [*self.project.forms, *(n for n in self.project.others() if n.endswith(('.c', '.h', '.cs', '.py')) and not self.project.made(n))]
        return [(n, self.text(n) if n in self.code else self.project.code_path(n).read_text(errors='replace')) for n in mine]

    def here(self):
        """The code that is open: its name, its view, its buffer. None over a form."""
        what, form = self.current()
        return (form, self.view(form), self.buffer(form)) if what == 'code' else None

    def offset(self, b):
        return b.get_iter_at_mark(b.get_insert()).get_offset()

    def where_it_is(self):
        h = self.here()
        if h:
            i = h[2].get_iter_at_mark(h[2].get_insert())
            self.spot.set_text(f'line {i.get_line() + 1}, {i.get_line_offset() + 1}')
        else:
            self.spot.set_text('')

    def remember(self):
        """Before going somewhere: Alt+Left comes back here."""
        if h := self.here():
            now = h[0], self.offset(h[2])
            del self.went[self.went_at:]
            if not self.went or self.went[-1] != now:
                self.went.append(now)
            del self.went[:-60]
            self.went_at = len(self.went)

    def show_place(self, form, a, z=None, keep=True):
        if keep:
            self.remember()
        self.show_tab('code', form)
        b, v = self.buffer(form), self.view(form)
        n = b.get_char_count()
        b.select_range(b.get_iter_at_offset(min(a, n)), b.get_iter_at_offset(min(a if z is None else z, n)))
        GLib.timeout_add(60, lambda: v.scroll_to_mark(b.get_insert(), .1, True, 0, .4) and False)

    def back_(self):
        if self.went_at:
            if self.went_at == len(self.went):   # so that forward leads here again
                self.remember()
                self.went_at = max(0, len(self.went) - 1)
            self.travel(-1)

    def forth_(self):
        self.travel(1)

    def travel(self, way):
        i = self.went_at + way
        if 0 <= i < len(self.went):
            self.went_at = i
            form, a = self.went[i]
            if form in self.project.forms or self.project.code_path(form).exists():
                self.show_place(form, a, keep=False)

    # ---- find
    def bar(self):
        if not self.here():
            self.go('code')
        return self.pages['code', self.here()[0]].bar

    def find(self):
        self.bar().open()

    def replace(self):
        self.bar().open(True)

    def next_(self):
        self.bar().go(1)

    def previous_(self):
        self.bar().go(-1)

    def findall(self):
        h = self.here()
        sel = h and h[2].get_selection_bounds()
        self.everywhere.open(sel[0].get_text(sel[1]) if sel and sel[0].get_line() == sel[1].get_line() else h and h[0] and self.pages['code', h[0]].bar.get_visible() and self.pages['code', h[0]].bar.words.get_text() or None)

    def swap(self, form, edits):
        """Puts new text into several places of one file, as one step to take back."""
        b = self.buffer(form)
        b.begin_user_action()
        for a, z, new in sorted(edits, reverse=True):
            b.delete(b.get_iter_at_offset(a), b.get_iter_at_offset(z)), b.insert(b.get_iter_at_offset(a), new)
        b.end_user_action()

    # ---- names
    def origin(self, form, i):
        """The name at i, and where it is made: ('code', form, where, what it is, its function), ('control', form, the control), ('help',), or None."""
        t, k = self.text(form), self.kind(form)
        name, a = N.word_at(t, i)
        m = N.mask(t, k)
        if not name or m[a] != name[0] or name in N.WORDS:
            return '', a, None
        before, forms = m[:a].rstrip(), self.project.forms
        dot, owner = before.endswith(('.', '->')), re.search(r'(\w+)\s*(?:\.|->)$', before)
        owner = owner[1] if owner else ''
        f = N.around(t, k, a)
        if not dot and f and (x := N.local(t, k, name, f, a)) >= 0:
            return name, a, ('code', form, x, None, f)
        every = [(n, d) for n, s in self.texts() for d in N.made(s, self.kind(n)) if d.name == name and d.inside != name]   # a constructor is called like its class
        its = owner if dot and owner in forms else form
        if not dot or owner in forms:
            if its in forms and (c := next((c for c in forms[its].controls if c['name'] == name), None)):
                return name, a, ('control', its, c)
            part = name.split('_', 1)
            if part[0] in forms and len(part) > 1 and (c := next((c for c in forms[part[0]].controls if c['name'] == part[1]), None)):
                return name, a, ('control', part[0], c)
        if dot and owner in forms:
            every = [(n, d) for n, d in every if n == owner and not d.inside]
        cls = next((d.name for d in reversed(N.made(t, k)) if d.what in ('class', 'struct', 'interface') and d.start <= a <= d.end), None)
        if dot and owner not in (*forms, 'this', 'self', 'base'):
            every = [x for x in every if x[1].inside]
            every.sort(key=lambda x: (x[1].inside != owner, x[0] != form, x[1].only_said))
        else:
            every.sort(key=lambda x: (x[1].inside not in (None, cls), x[1].inside != cls, x[0] != form, x[1].only_said))
        if every:
            n, d = every[0]
            return name, a, ('code', n, d.at, d, None)
        return name, a, ('help',)

    def places(self, name, made):
        """Everywhere a name is used, what is made where being known: (form, from, to)."""
        what, out = made[0], []
        def add(n, i):
            out.append((n, i, i + len(name)))
        if what == 'code' and made[4]:   # of one function only
            n, f = made[1], made[4]
            m = N.mask(self.text(n), self.kind(n))
            for i in N.used(self.text(n), name, self.kind(n)):
                if f.start <= i < f.end and not m[:i].rstrip().endswith(('.', '->')):
                    add(n, i)
            return out
        d = made[3] if what == 'code' else None
        for n, t in self.texts():
            k = self.kind(n)
            uses = N.used(t, name, k)
            if not uses:
                continue
            m, every = N.mask(t, k), N.made(t, k)
            own = n != made[1] and any(x.name == name and not x.inside and not x.only_said for x in every)
            fs = [x for x in every if x.what in ('method', 'function', 'property') and not x.only_said]
            hides = [f for f in fs if any(f.start <= i <= f.end for i in uses) and N.local(t, k, name, f, f.end) >= 0]
            family = [x for x in every if x.what in ('class', 'struct', 'interface', 'type', 'union') and d and d.inside and (x.name == d.inside or re.search(rf'\b{re.escape(d.inside)}\b', m[x.start:m.find('{', x.start) + 1]))]
            for i in uses:
                before = m[max(0, i - 200):i].rstrip()
                dot, o = before.endswith(('.', '->')), re.search(r'(\w+)\s*(?:\.|->)$', before)
                o = o[1] if o else ''
                if d and d.inside:
                    j = N.closed(t, k, i) if not dot else -1
                    new = j >= 0 and re.search(r'\bnew\s+' + re.escape(d.inside) + r'\s*(?:\([^{}]*\))?\s*$', m[max(0, j - 200):j])
                    if dot and o not in self.project.forms or new or not dot and any(x.start <= i < x.end for x in family) and not any(f.start <= i < f.end for f in hides):
                        add(n, i)
                elif dot and o not in ('this', 'self'):
                    if o == made[1]:
                        add(n, i)
                elif not own and not any(f.start <= i < f.end for f in hides) and not (what == 'control' and n != made[1]):
                    add(n, i)
        return out

    def define(self):
        """F12: to where the name under the cursor is made. Already there: everywhere it is used."""
        h = self.here()
        if not h:
            return
        name, a, made = self.origin(h[0], self.offset(h[2]))
        if not name:
            return self.say('The cursor is not on a name')
        if made[0] == 'control':
            self.remember()
            self.show_tab('design', made[1])
            self.canvases[made[1]].choose([made[2]['name']])
            return
        if made[0] == 'help':
            return self.help(name)
        if (made[1], made[2]) == (h[0], a):
            return self.usages()
        self.show_place(made[1], made[2], made[2] + len(name))

    def usages(self):
        h = self.here()
        if not h:
            return
        name, a, made = self.origin(h[0], self.offset(h[2]))
        if not name:
            return self.say('The cursor is not on a name')
        got = [(n, i, i + len(name)) for n, t in self.texts() for i in N.used(t, name, self.kind(n))] if made[0] == 'help' else self.places(name, made)
        self.bottom.set_current_page(self.bottom.page_num(self.everywhere))
        self.everywhere.show(got, f'{name}: {len(got)} place{"s" * (len(got) != 1)}')
        self.everywhere.all.set_sensitive(False)   # these are not what the words above would find

    def rename_(self):
        """F2: the name under the cursor, or the chosen control, everywhere."""
        h = self.here()
        if not h:
            canvas = self.canvases.get(self.current()[1])
            one = canvas.chosen() if canvas else []
            return self.ask_name(one[0]['name'], lambda new: P.name_problem(new, canvas.form.names() - {one[0]['name']}) or self.rename(canvas, one[0], new)) if len(one) == 1 else self.say('Choose one control first')
        name, a, made = self.origin(h[0], self.offset(h[2]))
        if not name:
            return self.say('The cursor is not on a name')
        if made[0] == 'help':
            return self.say(f'"{name}" is not made in this app, so it keeps its name')
        if made[0] == 'control':
            def other(new):
                if bad := P.name_problem(new, self.project.forms[made[1]].names() - {made[2]['name']}):
                    return bad
                self.canvas_of(made[1])
                self.rename(self.canvases[made[1]], made[2], new)
                self.show_tab('code', h[0])
            return self.ask_name(made[2]['name'], other)
        got, d = self.places(name, made), made[3]
        if d and d.inside:
            same = {x.inside for n, t in self.texts() for x in N.made(t, self.kind(n)) if x.name == name and x.inside and x.inside != d.inside}
            if same or name in known_names():
                self.usages()
                return self.say(f'Not only {d.inside} has a {name}, ' + (f'{", ".join(sorted(same))} too' if same else 'other things have one too') + '. Here are all the places: change them one by one.')
        self.ask_name(name, lambda new: self.rename_places(name, new, made, got), len(got))

    def canvas_of(self, form):
        if form not in self.canvases:
            self.show_tab('design', form)

    def ask_name(self, old, done, n=0):
        def go(new):
            new = new.strip()
            if new and new != old:
                return done(new)   # what is wrong with it, and the question stays
        self.ask(f'Rename {old}', 'The new name' + (f', in {n} places' if n > 1 else ''), 'Rename', go, old)

    def rename_places(self, name, new, made, got):
        form, d, f = made[1], made[3], made[4]
        if not re.fullmatch(r'[A-Za-z_]\w*', new) or new in N.WORDS or new in P.C_WORDS:
            return f'"{new}" cannot be a name.'
        if f:
            taken = N.local(self.text(form), self.kind(form), new, f, f.end) >= 0
        else:
            taken = any(x.name == new and x.inside == d.inside for n, t in self.texts() if n == form or d.inside for x in N.made(t, self.kind(n))) or not d.inside and form in self.project.forms and (new in self.project.forms[form].names() or P.name_problem(new))
        if taken:
            return f'There is already something called "{new}".'
        by = {}
        for n, a, z in got:
            by.setdefault(n, []).append((a, z, new))
        for n, e in by.items():
            self.swap(n, e)
        if d and not d.inside and form in self.project.forms:   # what a control calls has the new name, too
            w = self.project.forms[form]
            for events in (w.events, *(c['events'] for c in w.controls)):
                for k in events:
                    if events[k] == name:
                        events[k] = new
            self.dirty(form), self.fill_grid()
        self.everywhere.show([], '')
        self.say(f'{name} is {new} now, in {len(got)} place{"s" * (len(got) != 1)}. Ctrl+Z takes it back' + (', in each file.' if len(by) > 1 else '.'))

    def tip_here(self, form, v, x, y, tip):
        """The mouse over the code: what is wrong there, or what a name is."""
        ok, i = v.get_iter_at_location(*v.window_to_buffer_coords(Gtk.TextWindowType.WIDGET, int(x), int(y)))
        if not ok:
            return False
        b = self.buffer(form)
        if any(t.get_property('name') in ('error', 'warning') for t in i.get_tags()):
            here = [w for w in getattr(b, 'wrong', []) if w[0] == i.get_line() + 1]
            if here:
                tip.set_text(min(here, key=lambda w: abs(w[1] - 1 - i.get_line_index()))[2])
                return True
        name, a, made = self.origin(form, i.get_offset())
        if not name:
            return False
        if made[0] == 'control':
            tip.set_text(f'{made[2]["name"]}: {P.KINDS[made[2]["kind"]][0]} on {made[1]}')
        elif made[0] == 'help':
            known = getattr(v, 'offers', None) and v.offers.known.functions.get(name)
            if not known:
                return False
            tip.set_markup(f'<b>{GLib.markup_escape_text(known.shown)}</b>\n' + re.sub(r'`([^`]*)`', r'<tt>\1</tt>', GLib.markup_escape_text(known.says)))
        else:
            t, at, d = self.text(made[1]), made[2], made[3]
            s = d.start if d else t.rfind('\n', 0, at) + 1
            m = N.mask(t, self.kind(made[1]))
            line = re.split(r'\{|;|=>' if d.what in ('method', 'function') else r'\{|;|=', m[at:at + 400])[0] if d else t[at:t.find('\n', at) % (len(t) + 1)]
            said = re.search(r'((?:[ \t]*//[^\n]*\n)+)\s*$', t[:s + len(re.match(r'\s*', t[s:])[0])]) if d else None
            tip.set_text((re.sub(r'(?m)^\s*//\s?', '', said[1]) if said else '') + re.sub(r'\s+', ' ', t[s:at] + t[at:at + len(line)]).strip()[:300])
        return True

    # ---- lines
    def lines(self):
        """The open code, and the first and last line of what is chosen in it. None where nothing can be written."""
        h = self.here()
        if not h or not h[1].get_editable() or not h[1].has_focus():
            return None
        sel = h[2].get_selection_bounds()
        a, z = sel or (h[2].get_iter_at_mark(h[2].get_insert()),) * 2
        return *h, a.get_line(), z.get_line() - (z.get_line() > a.get_line() and z.starts_line())

    def comment(self):
        if not (l := self.lines()):
            return
        form, v, b, first, last = l
        sign, rows = '#' if self.kind(form) == 'py' else '//', self.text(form).split('\n')
        full = [n for n in range(first, last + 1) if rows[n].strip()] or [first]
        away = all(rows[n].lstrip().startswith(sign) for n in full)
        col = min(len(re.match(r'[ \t]*', rows[n])[0]) for n in full)
        edits = []
        for n in full:
            s = b.get_iter_at_line(n)[1].get_offset()
            if away:
                p = s + rows[n].index(sign)
                edits.append((p, p + len(sign) + (rows[n][p - s + len(sign):][:1] == ' '), ''))
            else:
                edits.append((s + col, s + col, sign + ' '))
        self.swap(form, edits)

    def double(self):
        """Ctrl+D: the same line, or what is chosen, once more. In the designer the chosen controls."""
        if self.current()[0] == 'design' and (c := self.canvases.get(self.current()[1])) and c.has_focus() and c.sel:
            c.copy(), c.paste()
        if not (l := self.lines()):
            return
        form, v, b, first, last = l
        sel, at = b.get_selection_bounds(), self.offset(b)
        b.begin_user_action()
        if sel and sel[0].get_line() == sel[1].get_line():
            t, z = sel[0].get_text(sel[1]), sel[1].get_offset()
            b.insert(sel[1], t)
            b.select_range(b.get_iter_at_offset(z), b.get_iter_at_offset(z + len(t)))
        else:
            t = '\n' + '\n'.join(self.text(form).split('\n')[first:last + 1])
            e = b.get_iter_at_line(last)[1]
            if not e.ends_line():
                e.forward_to_line_end()
            b.insert(e, t)
            b.place_cursor(b.get_iter_at_offset(at + len(t)))
        b.end_user_action()

    def dropline(self):
        if not (l := self.lines()):
            return
        form, v, b, first, last = l
        a, (more, z) = b.get_iter_at_line(first)[1], b.get_iter_at_line(last + 1)
        if not more:   # the very last one goes with the break before it
            z = b.get_end_iter()
            a.backward_char()
        b.begin_user_action(), b.delete(a, z), b.end_user_action()

    def tidy(self):
        """Shift+Alt+F: every line as far in as its brackets say. What is chosen, or the whole file."""
        if not (l := self.lines()):
            return
        form, v, b, first, last = l
        if self.kind(form) == 'py':
            return self.say('In Python the space in front has a meaning, so it stays as you wrote it')
        t = self.text(form)
        new = N.tidy(t, self.kind(form), *((first, last) if b.get_has_selection() else ()))
        edits, at = [], 0
        for x, y in zip(t.split('\n'), new.split('\n')):   # only the space, so that breakpoints and the cursor stay
            if x != y:
                pad, was, bare = len(x) - len(x.lstrip()), len(y) - len(y.lstrip()), x.strip()
                if x[:pad] != y[:was]:
                    edits.append((at, at + pad, y[:was]))
                if bare and x != x.rstrip():
                    edits.append((at + len(x.rstrip()), at + len(x), ''))
            at += len(x) + 1
        if edits:
            self.swap(form, edits)
        self.say(f'{len({a for a, *_ in edits})} places tidied' if edits else 'It is tidy already')

    # ---- go to anything
    def anything(self):
        self.palette('')

    def line_(self):
        if not self.here():
            self.go('code')
        self.palette(':')

    def palette(self, start):
        """Ctrl+P: files, functions, classes and controls by their name; with : a line."""
        items = []
        for n in self.project.forms:
            items.append((f'{n} [Design]', 'the form', lambda n=n: self.show_tab('design', n)))
        for n in (*self.project.forms, *self.project.others()):
            items.append((self.project.code_path(n).name if '/' not in n else n, 'made by Studio' if self.project.made(n) else 'file', lambda n=n: self.show_tab('code', n)))
        for n, t in self.texts():
            items += [((d.inside + '.' if d.inside else '') + d.name, f'{d.what} in {self.project.code_path(n).name}', lambda n=n, d=d: self.show_place(n, d.at, d.at + len(d.name))) for d in N.made(t, self.kind(n)) if not d.only_said]
        for n, f in self.project.forms.items():
            items += [(c['name'], f'{P.KINDS[c["kind"]][0]} on {n}', lambda n=n, c=c: (self.show_tab('design', n), self.canvases[n].choose([c['name']]))) for c in f.controls]
        pop = Gtk.Popover(has_arrow=False, position=Gtk.PositionType.BOTTOM, css_classes=['palette'])
        box, entry, rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6), Gtk.Entry(placeholder_text='A file, a function, a control, or :12 for a line', width_request=620), Gtk.ListBox()
        self.pal = pop, entry, rows   # for the tests
        def rank(name, w):
            low, i = name.lower(), -1
            if low.startswith(w) or low.rpartition('.')[2].startswith(w):
                return 0, len(name)
            if w in low:
                return 1, len(name)
            return (2, len(name)) if all((i := low.find(c, i + 1)) >= 0 for c in w) else None
        def fill(*_):
            while r := rows.get_first_child():
                rows.remove(r)
            w = entry.get_text().strip().lower()
            got = [] if w.startswith(':') else [(rank(x[0], w), x) for x in items]
            got = [x for _, x in sorted((p for p in got if p[0]), key=lambda p: p[0] if w else (0, 0))][:12]
            for name, says, f in got:
                b = Gtk.Box(spacing=14)
                b.append(Gtk.Label(label=name, xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END)), b.append(Gtk.Label(label=says, xalign=1, css_classes=['dim']))
                r = Gtk.ListBoxRow(child=b)
                r.run = f
                rows.append(r)
            rows.select_row(rows.get_row_at_index(0))
        def run(r):
            pop.popdown()
            self.remember()
            w = entry.get_text().strip()
            if w.startswith(':') and w[1:].strip().isdigit() and (h := self.here()):
                b = h[2]
                i = b.get_iter_at_line(min(max(1, int(w[1:])), b.get_line_count()) - 1)[1]
                GLib.idle_add(lambda: self.show_place(h[0], i.get_offset(), keep=False) and False)
            elif r:
                GLib.idle_add(lambda: r.run() and False)
        def key(v, m):
            r = rows.get_selected_row()
            if v in ENTER:
                run(r)
            elif v in (Gdk.KEY_Up, Gdk.KEY_Down) and r:
                rows.select_row(rows.get_row_at_index(max(0, r.get_index() + (1 if v == Gdk.KEY_Down else -1))) or r)
            else:
                return False
            return True
        on_key(entry, key, True)
        entry.connect('changed', fill), rows.connect('row-activated', lambda l, r: run(r))
        box.append(entry), box.append(rows), pop.set_child(box), pop.set_parent(self.tabs)
        spot = Gdk.Rectangle()
        spot.x, spot.y, spot.width, spot.height = self.tabs.get_width() // 2, 34, 1, 1
        pop.set_pointing_to(spot)
        pop.connect('closed', lambda p: GLib.idle_add(lambda: p.unparent() and False))
        entry.set_text(start), fill(), pop.popup(), entry.grab_focus(), entry.set_position(-1)

    # ---- letters and tabs
    def letters(self, way):
        what, form = self.current() if self.project and way != 0 else (None, None)
        if what == 'design':   # over a form it is the form that grows
            c = self.canvases[form]
            if way is None:
                return c.whole()
            c.by_hand = True
            return c.zoom(c.s * 1.1 ** way, (c.view.get_width() / 2, c.view.get_height() / 2))
        Editing.bigness = min(40, max(8, self.bigness + way)) if way is not None else 14
        self.sheet.load_from_string(f'.studio textview.code {{ font-size: {self.bigness}px; }}')
        if way != 0:
            LETTERS.write_text(str(self.bigness))
            self.say(f'Letters: {self.bigness}')

    def bigger(self):
        self.letters(1)

    def smaller(self):
        self.letters(-1)

    def usual(self):
        self.letters(None)

    def closetab(self):
        what, form = self.current()
        if form:
            self.close_tab(self.pages[what, form])

    def close_tab(self, page):
        self.pages.pop(page.what, None)
        self.tabs.remove_page(self.tabs.page_num(page))

    def nexttab(self, way=1):
        if n := self.tabs.get_n_pages():
            self.show_tab(*self.tabs.get_nth_page((self.tabs.get_current_page() + way) % n).what)

    def lasttab(self):
        self.nexttab(-1)

    def keep_desk(self):
        """Which tabs are open, and where the cursor stands in each: for the next time this app is opened."""
        if not self.project:
            return
        try:
            all = json.loads(DESKS.read_text()) if DESKS.exists() else {}
        except ValueError:
            all = {}
        tabs = [self.tabs.get_nth_page(i).what for i in range(self.tabs.get_n_pages())]
        all.pop(str(self.project.folder), None)
        all[str(self.project.folder)] = {'now': self.tabs.get_current_page(), 'tabs': [[what, n, self.offset(self.buffer(n)) if what == 'code' else 0] for what, n in tabs]}
        DESKS.write_text(json.dumps(dict(list(all.items())[-40:])))

    def old_desk(self):
        """The tabs of the last time. False: there were none."""
        try:
            d = json.loads(DESKS.read_text())[str(self.project.folder)]
            tabs = [t for t in d['tabs'] if (t[1] in self.project.forms if t[0] == 'design' else self.project.code_path(t[1]).exists() and (t[1] in self.project.forms or t[1] in self.project.others()))]
            for what, n, at in tabs:
                if what == 'code':
                    self.show_place(n, at, keep=False)
                else:
                    self.show_tab(what, n)
            if 0 <= d['now'] < len(tabs) == len(d['tabs']):
                self.show_tab(*tabs[d['now']][:2])
            return bool(tabs)
        except (OSError, ValueError, KeyError, TypeError, IndexError):
            return False

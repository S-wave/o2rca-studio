"""The help window: stays open beside the work. F1 in Studio opens the page for what is chosen."""
from gi.repository import Gio, Gdk, GLib, Gtk, GtkSource, Pango
import helptext as H
import project as P
import sharp


class HelpWindow(Gtk.Window):
    def __init__(self, studio):
        super().__init__(title='Help - O²RCA Studio', default_width=1020, default_height=860, css_classes=['studio'], icon_name='o2rca-studio')
        self.studio, self.pages, self.page, self.past = studio, H.read(), None, []
        self.index = H.index(self.pages)
        bar = Gtk.HeaderBar()
        self.back = Gtk.Button(label='Back', tooltip_text='The page before (Alt+Left)', sensitive=False, focus_on_click=False)
        self.back.connect('clicked', lambda b: self.go_back())
        bar.pack_start(self.back)
        whole = Gtk.Button(label='Everything on one page', tooltip_text='The whole documentation, from the beginning, in the browser', focus_on_click=False)
        whole.connect('clicked', lambda b: self.whole())
        bar.pack_end(whole)
        self.set_titlebar(bar)
        self.find = Gtk.SearchEntry(placeholder_text='search', margin_start=10, margin_end=10, margin_top=10, margin_bottom=6)
        self.find.connect('changed', lambda e: self.fill()), self.find.connect('activate', lambda e: self.first())
        self.list = Gtk.ListBox()
        self.list.connect('row-activated', lambda l, r: self.show(r.page))
        self.list.set_header_func(self.header)
        left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=['side'], width_request=230)
        self.names = Gtk.ScrolledWindow(child=self.list, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
        left.append(self.find), left.append(self.names)
        self.scroll = Gtk.ScrolledWindow(hexpand=True, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.set_child(Gtk.Paned(start_child=left, end_child=self.scroll, position=230, resize_start_child=False, shrink_start_child=False, shrink_end_child=False))
        keys = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        keys.connect('key-pressed', self.key)
        self.add_controller(keys)
        self.connect('close-request', lambda w: w.set_visible(False) or True)
        self.fill()

    def whole(self):
        P.BUILD.mkdir(exist_ok=True)
        f = P.BUILD / 'o2rca-studio-documentation.html'
        f.write_text(H.web())
        Gtk.FileLauncher.new(Gio.File.new_for_path(str(f))).launch(self, None, None)

    def key(self, c, val, code, state):
        if val == Gdk.KEY_Escape:
            if self.find.get_text():
                self.find.set_text('')
            else:
                self.set_visible(False)
        elif val == Gdk.KEY_Left and state & Gdk.ModifierType.ALT_MASK:
            self.go_back()
        elif val == Gdk.KEY_f and state & Gdk.ModifierType.CONTROL_MASK or val == Gdk.KEY_F1:
            self.find.grab_focus()
        else:
            return False
        return True

    def header(self, r, was):
        words = '' if self.find.get_text().strip() else r.page.section
        r.set_header(Gtk.Label(label=words, xalign=0, margin_start=12, margin_top=12, margin_bottom=2, css_classes=['dim']) if words and (not was or was.page.section != words) else None)

    def fill(self):
        words = self.find.get_text().strip()
        self.list.remove_all()
        for p in H.search(self.pages, words) if words else self.pages:
            r = Gtk.ListBoxRow(child=Gtk.Label(label=p.title, xalign=0, ellipsize=Pango.EllipsizeMode.END))
            r.page = p
            self.list.append(r)
            if p is self.page:
                self.list.select_row(r)

    def first(self):
        if r := self.list.get_row_at_index(0):
            self.show(r.page)

    def go_back(self):
        if self.past:
            self.show(self.past.pop(), False)

    def about(self, word):
        """The page for a word of the code, a kind of control or nothing in particular. True: there is one."""
        p = self.index.get(word.lower()) if word else None
        if word and not p and word in H.functions():
            p = self.pages[-1]
        if self.find.get_text():
            self.find.set_text('')
        self.show(p or self.page or self.pages[0])
        self.present()
        return p is not None

    def show(self, page, keep=True):
        if page is self.page:
            return
        if keep and self.page:
            self.past.append(self.page)
        self.page = page
        self.back.set_sensitive(bool(self.past))
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin_start=28, margin_end=28, margin_top=20, margin_bottom=40, css_classes=['help'])
        box.append(Gtk.Label(label=page.title, xalign=0, wrap=True, css_classes=['title']))
        for b in page.blocks:
            box.append(self.code(b[1], b[2]) if b[0] == 'code' else self.table(b[1]) if b[0] == 'table' else self.words(b[1], b[0]))
        self.scroll.set_child(box)
        GLib.idle_add(lambda: self.scroll.get_vadjustment().set_value(0) and False)
        i = 0
        while r := self.list.get_row_at_index(i):
            i += 1
            if r.page is page:
                self.list.select_row(r)
                GLib.idle_add(lambda r=r: self.reveal(r) and False)

    def reveal(self, r):
        ok, at = r.compute_bounds(self.list) if r.get_parent() else (False, None)
        a = self.names.get_vadjustment()
        if ok and not a.get_value() <= at.get_y() <= a.get_value() + a.get_page_size() - 40:
            a.set_value(at.get_y() - 120)

    def words(self, text, kind):
        l = Gtk.Label(xalign=0, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, selectable=True, can_focus=False, css_classes=[kind])
        l.set_markup(H.marks(('•  ' if kind == 'li' and not text[0].isdigit() else '') + text, '<span font_family="monospace" foreground="#fff" background="#262626">%s</span>', '<b>%s</b>'))
        return l

    def table(self, rows):
        g = Gtk.Grid(column_spacing=24, row_spacing=7)
        for y, r in enumerate(rows):
            for x, c in enumerate(r):
                w = self.words(c, 'cell')
                w.set_valign(Gtk.Align.START), w.set_hexpand(x == len(r) - 1)
                w.set_width_chars(min(max(len(q[x]) for q in rows if len(q) > x), 34 if len(r) == 2 else 26))
                g.attach(w, x, y, 1, 1)
        return g

    def code(self, text, lang):
        """An example. One in C is shown in the language of the form that is open, and one click shows the other."""
        s, box = self.studio, Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        other = sharp.in_sharp(text) if lang == 'c' else None
        now = s.current()[1] if s.project else None
        def put(which):
            if c := box.get_first_child():
                box.remove(c)
            box.append(self.one(other if which else text, 'cs' if which else lang, other and (lambda: put(not which))))
        put(bool(other) and not (s.project and not s.sharp(now if now in s.project.forms else s.project.start)))
        return box

    def one(self, text, lang, turn=None):
        b = GtkSource.Buffer(language=GtkSource.LanguageManager.get_default().get_language({'c': 'c', 'h': 'c', 'cs': 'c-sharp', 'python': 'python3', 'json': 'json'}.get(lang, 'ini')), highlight_matching_brackets=False)
        b.set_style_scheme(self.studio.scheme()), b.set_text(text)
        v = GtkSource.View(buffer=b, editable=False, cursor_visible=False, monospace=True, tab_width=4, left_margin=12, right_margin=12, top_margin=10, bottom_margin=10, wrap_mode=Gtk.WrapMode.WORD_CHAR, css_classes=['code'])
        box, row = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=['demo']), Gtk.Box(spacing=8, halign=Gtk.Align.END)
        copy = Gtk.Button(label='Copy', focus_on_click=False)
        copy.connect('clicked', lambda w: (self.get_clipboard().set(text), w.set_label('Copied'), GLib.timeout_add(1200, lambda: w.set_label('Copy') and False)))
        row.append(copy)
        if turn:
            t = Gtk.Button(label='Show it in C' if lang == 'cs' else 'Show it in C#', focus_on_click=False)
            t.connect('clicked', lambda w: turn())
            row.append(t)
        if lang in ('c', 'cs'):
            put = Gtk.Button(label='Insert', focus_on_click=False, tooltip_text='Puts it into the code of the form that is open in Studio')
            put.connect('clicked', lambda w: (w.set_label(self.studio.insert_demo(text)), GLib.timeout_add(2500, lambda: w.set_label('Insert') and False)))
            row.append(put)
        box.append(v), box.append(row)
        return box

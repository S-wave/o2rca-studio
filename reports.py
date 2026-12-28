"""Crash reports: where an app fell over or got stuck, on this PC or on the phone, and how it got there."""
import re, threading, time
from pathlib import Path
from gi.repository import Gdk, GLib, Gtk, Pango
import phone as Far
import project as P

PLACES = {'pc': 'on this PC', 'try': 'on the phone, started from Studio', 'tile': 'on the phone'}


class Report:
    """One report, as the app wrote it (runtime/falls.h), read for people."""
    def __init__(self, name, text, project):
        self.name, self.project = name, project
        head, _, rest = text.partition('\nstack\n')
        self.facts = dict(l.split(' ', 1) for l in head.splitlines() if ' ' in l)
        stack, _, rest = rest.partition('\nend\n') if '\nend\n' in rest else rest.rpartition('end\n')
        self.again = m and float(m[1]) if (m := re.search(r'^again ([\d.]+)$', rest, re.M)) else 0
        self.printed = rest.partition('printed\n')[2].strip()
        self.kind, self.time, self.place = self.facts.get('kind', 'fell'), int(self.facts.get('time', 0)), self.facts.get('place', 'pc')
        self.steps = []   # (function, file, line), the innermost first; only your own code
        lines, i = stack.splitlines(), 0
        while i < len(lines) - 1:
            if lines[i].startswith('0x'):
                i += 1
                continue
            at = re.match(r'(.+?):(\d+)', lines[i + 1])
            if at and Path(at[1]).stem in project.forms and Path(at[1]).suffix in ('.c', '.cs'):
                f = Path(at[1]).name
                step = re.sub(r'^' + re.escape(Path(f).stem) + '_(?=.)', '', lines[i]) if lines[i] not in self.code(f) else lines[i], f, int(at[2])
                if step not in self.steps[-1:]:
                    self.steps.append(step)
            i += 2

    def code(self, file):
        try:
            return (self.project.folder / file).read_text(errors='replace')
        except OSError:
            return ''

    def line(self, file, n):
        lines = self.code(file).splitlines()
        return lines[n - 1].strip() if 0 < n <= len(lines) else ''

    def what(self):
        if self.kind == 'late':
            return 'It did not answer' + (f' for {self.again:.0f} seconds' if self.again >= 1 else '')
        if self.kind == 'memory':
            return 'The phone ended it: it took more memory than one app may have, 1 GB'
        return 'It ' + P.fell_words(int(self.facts.get('signal', 11)))

    def when(self):
        t = time.localtime(self.time)
        return time.strftime('%H:%M' if time.strftime('%x', t) == time.strftime('%x') else '%-d %b, %H:%M', t)

    def changed(self):
        return self.facts.get('code', '-') not in ('-', self.project.code_sum())

    def about(self):
        f, out = self.facts, [f'{self.when()}, {PLACES.get(self.place, "")}.']
        if 'after' in f:
            out.append(f'It had been running for {length(float(f["after"]))} and used {f.get("memory", "?")} MB.')
        if 'form' in f:
            out.append(f'The page was {f["form"]}' + (f', and it was busy with {f["control"]}' + (f', row {f["row"]}' if 'row' in f else '') if 'control' in f else '') + '.')
        if self.kind == 'late':
            out.append('After that it went on.' if self.again else 'It never came back.')
        if self.changed():
            out.append('Your code has changed since then, so the lines may have moved.')
        return ' '.join(out)

    def text(self):
        """All of it, to copy."""
        out = [f'{self.project.name}: {self.what()}', self.about(), '']
        out += [f'{n}()  {f} line {l}:  {self.line(f, l)}' for n, f, l in self.steps] or ['No line of your code was found in it.']
        return '\n'.join(out + (['', 'What it printed last:', self.printed] if self.printed else [])) + '\n'


def length(s):
    return f'{s:.0f} seconds' if s < 120 else f'{s / 60:.0f} minutes' if s < 7200 else f'{s / 3600:.0f} hours'


class Reports(Gtk.Box):
    """The tab next to Output: the reports on the left, the chosen one on the right."""
    def __init__(self, studio):
        super().__init__(css_classes=['reports'])
        self.studio, self.label, self.all, self.turn, self.chosen = studio, Gtk.Label(label='Crash reports'), [], 0, None
        self.list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
        self.list.connect('row-selected', lambda l, r: self.show(r and r.report))
        self.append(Gtk.ScrolledWindow(child=self.list, width_request=430, hscrollbar_policy=Gtk.PolicyType.NEVER))
        self.append(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL))
        self.page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin_start=14, margin_end=14, margin_top=8, margin_bottom=8, hexpand=True)
        self.append(Gtk.ScrolledWindow(child=self.page, hexpand=True))
        self.fill()

    def clear(self):
        self.all, self.chosen = [], None
        self.turn += 1
        self.fill()

    def look(self, said='', show=False):
        """Collects them: the PC's at once, the phone's when it has answered. `said`: what the app that just ran printed."""
        project = self.studio.project
        self.turn += 1
        turn = self.turn

        def work():
            here = [(f.name, f.read_text(errors='replace') + (('printed\n' + tail(said)) if show and f'/{f.name}\n' in said else '')) for f in sorted(self.folder(project).glob('*.txt'))]
            GLib.idle_add(self.came, turn, project, here, False, show)
            try:
                far = [(r['file'], r['text'] + (('printed\n' + tail(said)) if show and f'/{r["file"]}\n' in said else '')) for r in Far.apps('reports', project.id)]
            except (Far.Away, OSError, ValueError):
                return
            GLib.idle_add(self.came, turn, project, far, True, show)
        threading.Thread(target=work, daemon=True).start()

    @staticmethod
    def folder(project):
        return project.folder / 'build/crashes'

    def came(self, turn, project, found, far, show):
        if turn != self.turn or project is not self.studio.project:
            return
        had = {r.name for r in self.all}
        kept = {r.name: r.printed for r in self.all}
        new = [Report(n, t, project) for n, t in found]
        for r in new:
            r.far, r.printed = far, r.printed or kept.get(r.name, '')
        self.all = sorted([r for r in self.all if r.far != far] + new, key=lambda r: r.name, reverse=True)
        fresh = next((r for r in self.all if r.name not in had), None) if show else None
        self.fill(fresh or next((r for r in self.all if self.chosen and r.name == self.chosen.name), None))
        if fresh:
            self.studio.bottom.set_current_page(self.studio.bottom.page_num(self))
            paned = self.studio.bottom.get_parent()
            if paned.get_height() - paned.get_position() < 300:
                paned.set_position(paned.get_height() - 300)

    def fill(self, choose=None):
        self.label.set_text(f'Crash reports ({len(self.all)})' if self.all else 'Crash reports')
        while r := self.list.get_first_child():
            self.list.remove(r)
        for r in self.all:
            where = f'{r.steps[0][1]} line {r.steps[0][2]}' if r.steps else ''
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, margin_start=12, margin_end=12, margin_top=5, margin_bottom=5)
            box.append(Gtk.Label(label=r.what(), xalign=0, ellipsize=Pango.EllipsizeMode.END))
            box.append(Gtk.Label(label='  ·  '.join(x for x in (r.when(), 'phone' if r.far else 'PC', where) if x), xalign=0, css_classes=['dim']))
            row = Gtk.ListBoxRow(child=box)
            row.report = r
            self.list.append(row)
            if r is choose or (choose is None and r is self.all[0]):
                self.list.select_row(row)
        if not self.all:
            self.show(None)

    def show(self, r):
        self.chosen = r
        while c := self.page.get_first_child():
            self.page.remove(c)
        say = lambda t, *css: self.page.append(Gtk.Label(label=t, xalign=0, wrap=True, selectable=False, css_classes=list(css)))
        if not r:
            say('Nothing has gone wrong so far. When an app falls over, or does not answer for 5 seconds, it writes down where, here and on the phone.', 'dim')
            return
        say(r.what(), 'title'), say(r.about(), 'dim')
        for i, (name, file, n) in enumerate(r.steps):   # one is enough to click: the line opens
            b, line = Gtk.Button(css_classes=['step'], focus_on_click=False), Gtk.Box(spacing=12)
            line.append(Gtk.Label(label=f'{file} line {n}', xalign=0, width_chars=16, css_classes=['dim']))
            line.append(Gtk.Label(label=(r.line(file, n) or name + '()') if i == 0 else f'called from {name}()', xalign=0, ellipsize=Pango.EllipsizeMode.END, css_classes=['code'] if i == 0 else []))
            b.set_child(line)
            b.connect('clicked', lambda b, f=file, n=n: self.studio.goto(f, n, True))
            self.page.append(b)
            if i == 0:
                say(f'in {name}()', 'in')
        if not r.steps and r.kind != 'memory':
            say('No line of your code was found in it.')
        if r.printed:
            say('What it printed last', 'dim'), say(r.printed, 'code')
        ends, copy, forget = Gtk.Box(spacing=8, margin_top=6), Gtk.Button(label='Copy'), Gtk.Button(label='Delete all')
        copy.connect('clicked', lambda b: (self.get_clipboard().set(r.text()), self.studio.say('The report is copied.')))
        forget.connect('clicked', lambda b: self.forget())
        ends.append(copy), ends.append(forget), self.page.append(ends)

    def forget(self):
        project, far = self.studio.project, any(r.far for r in self.all)
        for r in self.all:
            if not r.far:
                (self.folder(project) / r.name).unlink(missing_ok=True)

        def work():
            try:
                Far.apps('forget', project.id)
            except (Far.Away, OSError) as e:
                GLib.idle_add(self.studio.say, f'The ones on the phone are still there: {e}')
        if far:
            threading.Thread(target=work, daemon=True).start()
        self.clear()


def tail(said):
    return '\n'.join([l for l in said.splitlines() if l.strip() and not l.startswith('o2-')][-20:])

"""Breakpoints: Studio's talk with gdb, and what it shows of an app that stands still.

The app holds itself at the very start (runtime/falls.h: hold_for_debugger) and says "o2-hold <process>".
Here on the PC gdb takes hold of that process. On the phone the app is root's, so it brings its own gdbserver,
behind a socket next to it, and gdb runs there too: nothing has to be copied, and it works over any way in.
"""
import re, shlex, subprocess
from pathlib import Path
import gi
gi.require_version('Gtk', '4.0')
from gi.repository import Gdk, GLib, Gtk, Pango
import os
import project as P

FELL = {'SIGSEGV': 'used a pointer that points nowhere', 'SIGBUS': 'threw something that nobody caught', 'SIGFPE': 'divided by zero', 'SIGABRT': 'broke its own memory', 'SIGTRAP': 'went past the end of an array', 'SIGILL': 'went past the end of an array'}


def words(s, i=0):
    """gdb's own writing (MI): name=value, {...}, [...], "...". Returns the value and where it ended."""
    if s[i] == '"':
        out, i = bytearray(), i + 1
        while s[i] != '"':
            if s[i] == '\\':
                i += 1
                if m := re.match(r'[0-7]{3}', s[i:]):
                    out.append(int(m[0], 8) & 255)
                    i += 3
                    continue
                out += {'n': b'\n', 't': b'\t', 'r': b'\r', 'e': b'\x1b'}.get(s[i], s[i].encode())
            else:
                out += s[i].encode()
            i += 1
        return out.decode(errors='replace'), i + 1
    if s[i] == '{':
        d, i = {}, i + 1
        while s[i] != '}':
            k = s.index('=', i)
            d[s[i:k]], i = words(s, k + 1)
            i += s[i] == ','
        return d, i + 1
    if s[i] == '[':
        l, i = [], i + 1
        while s[i] != ']':
            if m := re.match(r'[\w-]+=', s[i:]):   # [frame={...},frame={...}]
                i += m.end()
            v, i = words(s, i)
            l.append(v)
            i += s[i] == ','
        return l, i + 1
    raise ValueError(s[i:i + 20])


def results(s):
    """What follows ^done, or *stopped,"""
    d, i = {}, 0
    while i < len(s):
        i += s[i] == ','
        k = s.index('=', i)
        d[s[i:k]], i = words(s, k + 1)
    return d


class Debugger:
    """gdb, over its machine interface. Every answer comes later, on Studio's own thread."""
    def __init__(self, command, attach, breaks, sources, tell):
        self.tell, self.sources, self.n, self.waiting = tell, sources, 0, {}
        self.stopped = self.over = self.free = False   # free: the app was let go and has begun
        self.fell, self.why = False, None
        self.left, self.breaks, self.boxes = b'', {}, set()   # (file, line) -> gdb's number for it
        self.p = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True)
        os.set_blocking(self.p.stdout.fileno(), False)
        GLib.unix_fd_add_full(GLib.PRIORITY_DEFAULT, self.p.stdout.fileno(), GLib.IOCondition.IN | GLib.IOCondition.HUP, self.listen)
        for c in ('-gdb-set mi-async on', '-gdb-set pagination off', '-gdb-set confirm off', '-gdb-set debuginfod enabled off', '-gdb-set sysroot /', '-gdb-set print object off', '-gdb-set print elements 300'):
            self.ask(c)
        for c in ('handle all nostop noprint pass', 'handle SIGSEGV SIGBUS SIGFPE SIGILL SIGABRT SIGTRAP stop print', 'skip -gfi *runtime/*', 'skip -gfi *cs.gen.c'):
            self.ask('-interpreter-exec console ' + quoted(c))
        self.ask(attach, self.attached)
        for file, line in breaks:
            self.add(file, line)
        self.ask('-gdb-set var o2_go=1')

    def attached(self, ok, r):
        if not ok:
            self.tell('failed', r.get('msg', 'The debugger could not take hold of the app.'))

    # ---- the line to gdb
    def ask(self, words_, done=None):
        self.n += 1
        if done:
            self.waiting[self.n] = done
        try:
            self.p.stdin.write(f'{self.n}{words_}\n'.encode())
            self.p.stdin.flush()
        except OSError:
            pass

    def listen(self, fd, _):
        try:
            b = os.read(fd, 65536)
        except BlockingIOError:
            return True
        if not b:
            self.over = True
            self.p.wait()
            self.p.stdout.close()
            self.tell('ended')
            return False
        *lines, self.left = (self.left + b).split(b'\n')
        for l in lines:
            self.line(l.decode(errors='replace'))
        return True

    def line(self, l):
        m = re.match(r'(\d*)([\^*])([\w-]+)(.*)', l)
        if not m:
            return
        token, kind, what, rest = m.groups()
        try:
            r = results(rest)
        except (ValueError, IndexError):
            r = {}
        if kind == '^':
            if done := self.waiting.pop(int(token or 0), None):
                done(what != 'error', r)
        elif what == 'running':
            self.stopped = False
            self.tell('running')
        elif what == 'stopped':
            self.halted(r)

    def halted(self, r):
        reason = r.get('reason', '')
        if reason.startswith('exited'):
            return
        if not self.free:   # it was only taken hold of: with the breakpoints in, off it goes
            self.free = True
            return self.ask('-exec-continue')
        at = r.get('frame', {})
        mine = Path(at.get('file', '')).name in self.sources
        if not mine and reason in ('end-stepping-range', 'function-finished', 'location-reached'):   # out of your code and into Studio's: it goes on until yours is called again
            return self.ask('-exec-continue')
        self.stopped = True
        if reason == 'signal-received' and r.get('signal-name') in FELL:
            self.why, self.fell = 'It ' + FELL[r['signal-name']], True
        elif reason == 'breakpoint-hit':
            self.why = 'Breakpoint'
        else:
            self.why = 'Paused' if mine or reason != 'end-stepping-range' else 'Step'
        if reason in ('end-stepping-range', 'function-finished'):
            self.why = 'Step'
        # the thread that draws and calls your code is the first one: a pause may land in another
        if self.why == 'Paused':
            self.ask('-thread-select 1')
        self.ask('-stack-list-frames 0 40', self.frames)

    def frames(self, ok, r):
        out = []
        for f in r.get('stack', []):
            file = Path(f.get('file', '')).name
            out.append((int(f['level']), f.get('func', '?').removeprefix(file[:-2] + '_'), file if file in self.sources else '', int(f.get('line', 0))))
        self.tell('stopped', self.why, out)

    # ---- what the buttons do
    def go(self, how):
        if self.stopped:
            self.stopped = False
            if self.fell:   # nothing left to look at: the app writes its crash report and ends
                self.ask('-interpreter-exec console ' + quoted(f'handle {" ".join(FELL)} nostop noprint pass'))
                how = 'continue'
            self.ask('-stack-select-frame 0')   # from where it stands, not from the caller one was looking at
            self.ask({'continue': '-exec-continue', 'over': '-exec-next', 'into': '-exec-step', 'out': '-exec-finish'}[how])

    def pause(self):
        if self.free and not self.stopped:
            self.ask('-exec-interrupt')

    def add(self, file, line):
        def done(ok, r):
            if ok:
                b = r['bkpt']
                self.breaks[file, line] = b['number']
                real = int(b.get('line', line))
                if real != line:   # nothing happens on that line: the next one that does something
                    self.breaks[file, real] = self.breaks.pop((file, line))
                    self.tell('moved', file, line, real)
            else:
                self.tell('moved', file, line, 0)
        self.ask(f'-break-insert --source {file} --line {line}', done)

    def drop(self, file, line):
        if n := self.breaks.pop((file, line), None):
            self.ask(f'-break-delete {n}')

    def variables(self, frame, done):
        def got(ok, r):
            out = [(v['name'], v.get('type', ''), v.get('value')) for v in r.get('variables', []) if not v['name'].startswith('cs_')]
            self.boxes = {v[0].removesuffix('__box') for v in out if v[0].endswith('__box')}
            boxes = [i for i, v in enumerate(out) if v[0].endswith('__box')]   # C#: a => uses it too, so it lives in a box

            def look(left):
                if not left:
                    return done(out)
                i = left[0]
                n, t, _ = out[i]

                def told(ok, r):
                    out[i] = n.removesuffix('__box'), t.removesuffix('*').strip(), r.get('value') if ok else '?'
                    look(left[1:])
                self.ask(f'-data-evaluate-expression *{n}', told)
            look(boxes)
        self.ask(f'-stack-select-frame {frame}', lambda ok, r: self.ask('-stack-list-variables --simple-values', got))

    def look(self, expression, done):
        """done(name to open it with, type, value, how many are inside), or done(None, '', why, 0)"""
        expression = re.sub(r'(?<![\w.>])[A-Za-z_]\w*', lambda m: f'(*{m[0]}__box)' if m[0] in self.boxes else m[0], expression)
        self.ask('-var-create - * ' + quoted(expression), lambda ok, r: done(r['name'], r.get('type', ''), r.get('value', ''), int(r.get('numchild', 0))) if ok else done(None, '', 'not known here', 0))

    def inside(self, name, done):
        def got(ok, r):
            out = []
            left = [1]
            def one(i, text=None):
                if text is not None:   # letters read as a text, not one by one
                    out[i] = (*out[i][:3], text, 0)
                left[0] -= 1
                if not left[0]:
                    done(out)
            for i, c in enumerate(r.get('children', [])):
                out.append((c['name'], c.get('exp', ''), c.get('type', ''), c.get('value', ''), int(c.get('numchild', 0))))
                if re.fullmatch(r'(const )?char \[\d+\]', c.get('type', '')):
                    left[0] += 1
                    self.ask(f'-var-info-path-expression {c["name"]}', lambda ok, r, i=i: self.ask('-data-evaluate-expression ' + quoted(r['path_expr']), lambda ok, r: one(i, r.get('value', ''))) if ok else one(i))
            one(0)
        self.ask(f'-var-list-children --all-values {name} 0 100', got)

    def forget(self, names):
        for n in names:
            self.ask(f'-var-delete {n}')

    def leave(self):
        """gdb goes, whatever the app is doing."""
        if not self.over:
            self.p.kill()


def quoted(s):
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'


def here(program, pid, *more):
    return Debugger(['gdb', '--interpreter=mi3', '-q', '-nx', str(program)], f'-target-attach {pid}', *more)


def there(ssh, project, *more):
    """gdb on the phone, at the socket the app's own gdbserver sits behind."""
    return Debugger([*ssh, f'exec gdb --interpreter=mi3 -q -nx ~/.cache/o2rca-studio/{project.id}/app'], f'-target-select remote o2rca/apps/{project.id}/debug.sock', *more)


def short(value):
    """What one wants to read of a value."""
    if value is None:
        return '{…}'
    value = re.sub(r'^\(.*? \*\) ', '', value)
    return re.sub(r'^0x[0-9a-f]+ (?:<[^>]*> )?(?=")', '', value)


class Panel(Gtk.Box):
    """The page under the code: the buttons, the variables, and how it got here."""
    def __init__(self, studio):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.studio, self.label, self.d, self.stack, self.frame, self.opened, self.watch, self.values = studio, Gtk.Label(label='Debugger'), None, [], 0, [], [], {}
        bar = Gtk.Box(spacing=6, margin_start=12, margin_end=12, margin_top=6, margin_bottom=6, css_classes=['grid'])
        self.buttons = {}
        for how, name, tip in (('continue', '▶  Continue', 'F5'), ('over', 'Step over', 'F10: this line, and stop at the next'), ('into', 'Step into', 'F11: into your function that this line calls'), ('out', 'Step out', 'Shift+F11: to where this function was called'), ('pause', 'Pause', 'Stop it wherever it is right now')):
            b = self.buttons[how] = Gtk.Button(label=name, tooltip_text=tip, focus_on_click=False, sensitive=False)
            b.connect('clicked', lambda b, how=how: self.do(how))
            bar.append(b)
        self.note = Gtk.Label(xalign=0, hexpand=True, margin_start=8, ellipsize=Pango.EllipsizeMode.END, css_classes=['dim'])
        self.entry = Gtk.Entry(placeholder_text='Watch: a name, or a sum like count * 2', width_chars=8, max_width_chars=34)
        self.entry.connect('activate', self.watched)
        bar.append(self.note), bar.append(self.entry), self.append(bar)
        self.vars, self.calls = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE), Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
        self.vars.connect('row-activated', self.open_row), self.calls.connect('row-activated', lambda l, r: self.at(r.level))
        split = Gtk.Paned(start_child=Gtk.ScrolledWindow(child=self.vars, vexpand=True), end_child=Gtk.ScrolledWindow(child=self.calls, vexpand=True), position=640, vexpand=True)
        self.append(split)
        self.show_note()

    def show_note(self, text=None):
        self.note.set_text(text or ('Click left of a line number to stop there, then Start.' if not self.d else 'Running. It stops at the next breakpoint.'))
        for how, b in self.buttons.items():
            b.set_sensitive(bool(self.d) and (self.d.stopped != (how == 'pause')))

    def do(self, how):
        if not self.d:
            return
        self.d.pause() if how == 'pause' else self.d.go(how)

    @staticmethod
    def empty(box):
        while x := box.get_first_child():
            box.remove(x)

    def clear(self):
        self.empty(self.vars), self.empty(self.calls)
        self.stack, self.values = [], {}
        if self.d and not self.d.over:
            self.d.forget(self.opened)
        self.opened = []

    # ---- it stands still
    def stopped(self, why, stack):
        self.clear()
        self.studio.bottom.set_size_request(-1, 300)   # room for the variables
        self.stack = stack
        mine = [f for f in stack if f[2]]
        for level, func, file, line in stack:
            if not file:
                continue
            r = Gtk.ListBoxRow(child=Gtk.Label(label=f'{func}    {file}, line {line}', xalign=0, margin_start=12))
            r.level = level
            self.calls.append(r)
        if not mine:
            self.show_note('Paused. None of your code is running: it waits for a touch, a timer or an answer.')
            return
        self.show_note(f'{why}: {mine[0][2]}, line {mine[0][3]}')
        self.at(mine[0][0])

    def at(self, level):
        """The variables of one place on the way here, and its line in the code."""
        f = next(f for f in self.stack if f[0] == level)
        self.frame = level
        self.studio.stands(f[2], f[3], level == next(g[0] for g in self.stack if g[2]))
        self.empty(self.vars)
        self.d.forget(self.opened)
        self.opened, self.values = [], {}
        d = self.d
        def got(found):
            if d is not self.d or not d.stopped:
                return
            for name, kind, value in found:
                self.values[name] = short(value)
                self.row(0, name, kind, value, None, 1 if value is None or kind.endswith('*') and 'char' not in kind and value not in ('0x0', '<optimized out>') else 0)
            for w in self.watch:
                d.look(w, lambda name, kind, value, n, w=w: d is self.d and self.row(0, w, kind, value, name, n, True))
        d.variables(level, got)

    def row(self, depth, name, kind, value, var, inside, watch=False, after=None):
        line = Gtk.Box(spacing=10, margin_start=12 + 22 * depth, margin_end=12)
        arrow = Gtk.Label(label='▸' if inside else ' ', width_chars=1, css_classes=['dim'])
        line.append(arrow), line.append(Gtk.Label(label=name, xalign=0, width_chars=16, selectable=False))
        text = Gtk.Label(label=short(value), xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END)
        line.append(text), line.append(Gtk.Label(label=kind, css_classes=['dim'], ellipsize=Pango.EllipsizeMode.END, max_width_chars=24))
        r = Gtk.ListBoxRow(child=line)
        r.depth, r.name, r.var, r.inside, r.arrow, r.is_open, r.text = depth, name, var, inside, arrow, False, text
        if watch:
            x = Gtk.Button(label='×', tooltip_text='Do not watch it any more', css_classes=['flat'])
            x.connect('clicked', lambda b: (self.watch.remove(name), self.vars.remove(r)))
            line.append(x)
        if var:
            self.opened.append(var)
        self.vars.insert(r, -1 if after is None else after)
        if kind == 'Control *' and self.d and not var:   # its name says more than where it lies
            self.d.look(f'{name}->name', lambda v, k, value, n: v and (value and text.set_text(short(value).strip('"')), self.d and self.d.forget([v])))
        return True

    def open_row(self, box, r):
        if not r.inside or not self.d or not self.d.stopped:
            return
        if r.is_open:
            r.is_open = False
            r.arrow.set_label('▸')
            while (n := self.vars.get_row_at_index(r.get_index() + 1)) and n.depth > r.depth:
                self.vars.remove(n)
            return
        r.is_open = True
        r.arrow.set_label('▾')
        d = self.d
        def show(var, *_):
            r.var = var
            if var:
                d.inside(var, lambda found: d is self.d and [self.row(r.depth + 1, name, kind, value if value != '{...}' else None, v, n, after=r.get_index() + 1 + i) for i, (v, name, kind, value, n) in enumerate(found)])
        if r.var:
            show(r.var)
        else:
            d.look(r.name, lambda var, *a: (var and self.opened.append(var), show(var)))

    def watched(self, e):
        text = e.get_text().strip()
        if text and text not in self.watch:
            self.watch.append(text)
            d = self.d
            if d and d.stopped:
                d.look(text, lambda name, kind, value, n: d is self.d and self.row(0, text, kind, value, name, n, True))
        e.set_text('')

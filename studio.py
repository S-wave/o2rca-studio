#!/usr/bin/env python3
"""O²RCA Studio: draw a form, double-click a button, write what it does, press F5."""
import copy, html, json, mmap, os, re, signal, subprocess, sys, threading, time
from pathlib import Path
import gi
for n, v in (('Gtk', '4.0'), ('Gdk', '4.0'), ('Gsk', '4.0'), ('GtkSource', '5'), ('Graphene', '1.0')):
    gi.require_version(n, v)
from gi.repository import Gdk, Gio, GLib, GObject, Graphene, Gsk, Gtk, GtkSource, Pango
import helptext as H
import oap
import phone as Far
import project as P
from helpwin import HelpWindow
import editing
import hints
import sharp
from phonescreen import PhoneScreen
from reports import Reports
import debugger

APPS = Path(os.environ.get('O2RCA_APPS', Path.home() / 'o2rca-apps'))
LAST = Path(GLib.get_user_config_dir()) / 'o2rca-studio-last'
WHERE = Path(GLib.get_user_config_dir()) / 'o2rca-studio-where'   # F5: here or phone
BY = Path(GLib.get_user_config_dir()) / 'o2rca-studio-by'   # the maker's name, for .oap files
BLUE, WHITE, DARK = Gdk.RGBA(.25, .62, 1, 1), Gdk.RGBA(1, 1, 1, 1), Gdk.RGBA(.2, .2, .2, 1)


def rect(x, y, w, h):
    return Graphene.Rect().init(x, y, w, h)


def frame(snap, x, y, w, h, t, c):
    for r in ((x, y, w, t), (x, y + h - t, w, t), (x, y, t, h), (x + w - t, y, t, h)):
        snap.append_color(c, rect(*r))


class Phone:
    """A program that shows itself through the runtime: the designer's viewer, or the user's app."""
    def __init__(self, program, changed, said=None, keyboard=None, ended=None, size=(P.WIDE, P.HIGH), more={}):
        self.changed, self.said, self.keyboard, self.ended = changed, said, keyboard, ended
        self.texture, self.heard, self.map, self.bytes, self.stopping, self.watch = None, b'', None, 0, False, []
        self.mem = os.memfd_create('o2app')
        self.out, theirs_out = os.pipe()
        theirs_in, self.to = os.pipe()
        env = {**os.environ, 'O2APP_IN': str(theirs_in), 'O2APP_OUT': str(theirs_out), 'O2APP_FRAME': f'/proc/self/fd/{self.mem}', 'O2RCA_FONTDIR': str(P.FONTS), **more}
        self.p = subprocess.Popen([str(program)], pass_fds=(theirs_in, theirs_out, self.mem), env=env, cwd=Path(program).parent.parent, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        os.close(theirs_in), os.close(theirs_out)
        os.set_blocking(self.out, False), os.set_blocking(self.p.stdout.fileno(), False)
        self.open = 2
        for fd, f in ((self.out, self.listen), (self.p.stdout.fileno(), self.talk)):
            self.watch.append(GLib.unix_fd_add_full(GLib.PRIORITY_DEFAULT, fd, GLib.IOCondition.IN | GLib.IOCondition.HUP, f))
        self.send(f'size {size[0]} {size[1]}')

    media = None   # called with what the app says about its media activity
    called = None   # and about its call
    held = None   # and how its form wants to be held

    def send(self, line, more=b''):
        try:
            os.write(self.to, line.encode() + b'\n' + more)
        except OSError:
            pass

    def listen(self, fd, _):
        try:
            b = os.read(fd, 65536)
        except BlockingIOError:
            return True
        if not b:
            return self.closed()
        *lines, self.heard = (self.heard + b).split(b'\n')
        last = None
        for l in lines:
            w = l.split()
            if w[:1] == [b'frame']:
                last = tuple(map(int, w[1:4]))
            elif w[:1] == [b'way'] and len(w) == 3 and self.held:
                self.held(int(w[1]), w[2] == b'1')
            elif w[:1] == [b'keyboard'] and self.keyboard:
                self.keyboard(w[1] == b'1')
            elif l.startswith(b'media ') and self.media:
                self.media(l[6:].decode(errors='replace'))
            elif l.startswith(b'call ') and self.called:
                self.called(l[5:].decode(errors='replace'))
        if last:
            k, w, h = last
            n = w * h * 4
            if self.bytes != 2 * n:
                self.map, self.bytes = mmap.mmap(self.mem, 2 * n, prot=mmap.PROT_READ), 2 * n
            self.texture = Gdk.MemoryTexture.new(w, h, Gdk.MemoryFormat.B8G8R8X8, GLib.Bytes.new(self.map[k * n:(k + 1) * n]), w * 4)
            self.changed()
        return True

    def talk(self, fd, _):
        try:
            b = os.read(fd, 65536)
        except BlockingIOError:
            return True
        if not b:
            return self.closed()
        if self.said:
            self.said(b.decode(errors='replace'))
        return True

    def closed(self):
        self.open -= 1
        if not self.open:
            GLib.idle_add(self.reap)
        return False

    def reap(self):
        try:
            code = self.p.wait(.5)
        except subprocess.TimeoutExpired:   # it closed its pipes and lives on
            self.p.kill()
            code = self.p.wait()
        for fd in (self.out, self.to, self.mem):
            os.close(fd)
        self.p.stdout.close()
        if self.ended:
            self.ended(code, self.stopping)
        return False

    def stop(self):
        if not self.stopping:
            self.stopping = True
            self.send('quit')
            GLib.timeout_add(900, lambda: self.p.poll() is None and self.p.kill())


class Screen(Gtk.Widget):
    """The running app, the mouse as a finger."""
    def __init__(self):
        super().__init__(focusable=True, hexpand=True, vexpand=True)
        self.app, self.down, self.size = None, False, (P.WIDE, P.HIGH)
        click = Gtk.GestureClick(button=1)
        click.connect('pressed', lambda g, n, x, y: self.touch('down', x, y))
        click.connect('released', lambda g, n, x, y: self.touch('up', x, y))
        click.connect('cancel', lambda g, s: self.lost())
        move = Gtk.EventControllerMotion()
        move.connect('motion', lambda c, x, y: self.down and self.touch('move', x, y))
        wheel = Gtk.EventControllerScroll(flags=Gtk.EventControllerScrollFlags.VERTICAL)
        wheel.connect('scroll', self.wheel)
        move.connect('enter', lambda c, x, y: setattr(self, 'at', (x, y)))
        self.at = (0, 0)
        for c in (click, move, wheel):
            self.add_controller(c)

    def do_measure(self, way, other):
        return (100, 100, -1, -1)

    def box(self):
        w, h, (fw, fh) = self.get_width(), self.get_height(), self.size
        s = min(w / fw, h / fh) or 1
        return (w - fw * s) / 2, (h - fh * s) / 2, s

    def do_snapshot(self, snap):
        if self.app and self.app.texture:
            x, y, s = self.box()
            snap.append_scaled_texture(self.app.texture, Gsk.ScalingFilter.TRILINEAR, rect(x, y, self.size[0] * s, self.size[1] * s))

    def point(self, x, y):
        bx, by, s = self.box()
        return int((x - bx) / s), int((y - by) / s)

    def touch(self, what, x, y):
        self.grab_focus()
        self.at, self.down = (x, y), what != 'up'
        self.app.send('%s %d %d' % (what, *self.point(x, y)))

    def lost(self):
        self.down = False
        self.app.send('cancel')

    def wheel(self, c, dx, dy):
        self.app.send('wheel %d %d %d' % (*self.point(*self.at), dy * 104))
        return True


class MediaBar(Gtk.Box):
    """What the phone would show of the app's media activity, under it: to try its buttons here."""
    SIGNS = {'<': 'media-skip-backward-symbolic', 'p': 'media-playback-start-symbolic', '>': 'media-skip-forward-symbolic'}
    WORDS = {'l': 'like', 's': 'shuffle', 'r': 'repeat', 'w': 'lyrics', 'a': 'artist', 'b': 'album', 'd': 'keep', 'n': 'not for me'}

    def __init__(self, send):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4, css_classes=['mediabar'], visible=False)
        self.send, self.playing, self.buttons, self.at, self.length, self.timer = send, False, {}, (0, 0), 0, 0
        self.title, self.artist = (Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END, css_classes=[c]) for c in ('name', 'dim'))
        self.bar = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 1, 1)
        self.bar.connect('change-value', lambda s, kind, v: self.send(f'media seek {max(0, min(v, self.length)):.1f}') or self.moved(v))
        self.row = Gtk.Box(spacing=4)
        for x in (self.title, self.artist, self.bar, self.row):
            self.append(x)

    def moved(self, v):
        self.at = v, time.time()
        return False

    def button(self, key, state):
        on = key in 'lsrd' and state > 0
        b = Gtk.Button(focus_on_click=False, css_classes=['lit'] if on else [])
        if key in self.SIGNS:
            b.set_icon_name('media-playback-pause-symbolic' if key == 'p' and self.playing else self.SIGNS[key])
        else:
            b.set_label(self.WORDS.get(key, key) + (' one' if key == 'r' and state == 2 else ''))
        b.connect('clicked', lambda b: self.pressed(key))
        return b

    def pressed(self, key):
        if key != 'p':
            return self.send('media tap ' + key)
        self.send('media ' + ('pause' if self.playing else 'play'))   # like the phone, it knows by itself then
        self.playing, self.at = not self.playing, (self.bar.get_value(), time.time())
        self.fill()

    def fill(self):
        while x := self.row.get_first_child():
            self.row.remove(x)
        for key, state in self.buttons.items():
            if key != 'k':
                self.row.append(self.button(key, state))
        x = Gtk.Button(label='stop', focus_on_click=False, hexpand=True, halign=Gtk.Align.END)
        x.connect('clicked', lambda b: self.send('media stop') or self.set_visible(False))
        self.row.append(x)
        self.bar.set_visible(self.length > 0)
        self.bar.set_sensitive('k' in self.buttons)
        self.bar.set_range(0, max(self.length, 1))

    def hear(self, line):
        word, _, rest = line.partition(' ')
        if word == 'song':
            first, title, artist, album = (rest.split('\t') + [''] * 3)[:4]
            self.length = float(first.split()[0])
            self.title.set_text(title or 'no title'), self.artist.set_text(' / '.join(x for x in (artist, album) if x)), self.artist.set_visible(bool(artist or album))
        elif word == 'length':
            self.length = float(rest)
        elif word == 'buttons':
            self.buttons = {rest[i]: int(rest[i + 1]) for i in range(0, len(rest) - 1, 2)}
        elif word == 'at':
            self.playing, self.at = rest[0] == '1', (float(rest.split()[1]), time.time())
            self.set_visible(True)
        elif word == 'off':
            self.set_visible(False)
        self.fill(), self.tick()
        if not self.timer:
            self.timer = GLib.timeout_add(500, self.tick)

    def tick(self):
        self.bar.set_value(self.at[0] + (time.time() - self.at[1] if self.playing else 0))
        if self.get_root() is None or not self.get_visible():
            self.timer = 0
            return False
        return True


class CallBar(Gtk.Box):
    """What the phone would show of the app's call, under it: to answer and hang up here."""
    SAYS = {1: 'incoming call', 2: 'calling', 3: 'ringing', 4: 'in call', 5: 'on hold'}

    def __init__(self, send):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4, css_classes=['mediabar'], visible=False)
        self.send, self.state, self.can, self.muted = send, 0, 'mh', False
        self.who, self.line = (Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END, css_classes=[c]) for c in ('name', 'dim'))
        self.row, self.under = Gtk.Box(spacing=4), ''
        for x in (self.who, self.line, self.row):
            self.append(x)

    def tap(self, what):   # like the phone, it knows by itself then
        self.state = {'answer': 4, 'hold 1': 5, 'hold 0': 4}.get(what, self.state)
        self.muted = what == 'mute 1' if what.startswith('mute') else self.muted
        self.send('call ' + what), self.fill()

    def fill(self):
        while x := self.row.get_first_child():
            self.row.remove(x)
        talks = self.state in (4, 5)
        for word, what, lit in [('answer', 'answer', False)] * (self.state == 1) + [('muted' if self.muted else 'mute', f'mute {int(not self.muted)}', self.muted)] * (talks and 'm' in self.can) \
                + [('resume' if self.state == 5 else 'hold', f'hold {int(self.state != 5)}', self.state == 5)] * (talks and 'h' in self.can) + [(d, 'dtmf ' + d, False) for d in '123#'] * (talks and 'k' in self.can) \
                + [('decline', 'decline', False) if self.state == 1 else ('end call', 'end', False)]:
            b = Gtk.Button(label=word, focus_on_click=False, css_classes=['lit'] if lit else [])
            b.connect('clicked', lambda b, what=what: self.tap(what))
            self.row.append(b)
        self.line.set_text(' / '.join(x for x in (self.SAYS.get(self.state, ''), self.under) if x))

    def hear(self, line):
        word, _, rest = line.partition(' ')
        if word == 'state':
            first, who, self.under = (rest.split('\t') + ['', ''])[:3]
            if not self.get_visible():
                self.muted = False
            self.state = int(first)
            self.who.set_text(who or 'unknown'), self.set_visible(True)
        elif word == 'can':
            self.can = rest
        elif word == 'muted':
            self.muted = rest == '1'
        elif word == 'off':
            self.state = 0
            self.set_visible(False)
        self.fill()


class RunWindow(Gtk.Window):
    def __init__(self, studio, program, name, debug=False):
        super().__init__(title=name, default_width=432, default_height=912, css_classes=['phone'], icon_name='o2rca-studio')
        self.studio, self.screen = studio, Screen()
        self.media = MediaBar(lambda line: self.app and self.app.send(line))
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.call = CallBar(lambda line: self.app and self.app.send(line))
        box.append(self.screen), box.append(self.call), box.append(self.media), self.set_child(box)
        self.log = ''
        self.program, self.app = program, None
        self.app = self.screen.app = Phone(program, self.screen.queue_draw, self.said, None, self.ended, more={'O2APP_DEBUG': 'here'} if debug else {})
        self.app.media, self.app.called, self.app.held = self.media.hear, self.call.hear, self.held
        keys = Gtk.EventControllerKey()
        keys.connect('key-pressed', self.key)
        self.add_controller(keys)
        bar, turn = Gtk.HeaderBar(), Gtk.Button(label='Turn', tooltip_text='Hold the phone the other way (Ctrl+T)', focus_on_click=False)
        turn.connect('clicked', lambda b: self.turn())
        bar.pack_start(turn), self.set_titlebar(bar)
        self.turner = turn
        self.connect('close-request', lambda w: self.app.stop() or True if self.app else False)

    def held(self, way, turns):
        """Orientation and Autorotate of the form in front: the phone's shell turns, and here this window does."""
        self.turner.set_sensitive(not way and turns)
        if way and (way % 2 == 0) != (self.screen.size == P.LAND):
            self.turn(True)

    def turn(self, always=False):
        if self.app and (always or self.turner.get_sensitive()):
            self.screen.size = P.LAND if self.screen.size[0] < self.screen.size[1] else (P.WIDE, P.HIGH)
            self.app.send('size %d %d' % self.screen.size)
            self.set_default_size(*((1110, 560) if self.screen.size == P.LAND else (432, 912)))

    def key(self, c, val, code, state):
        name = Gdk.keyval_name(val)
        if (name or '').lower() == 't' and state & Gdk.ModifierType.CONTROL_MASK:
            self.turn()
            return True
        if name == 'F5' and state & Gdk.ModifierType.SHIFT_MASK:
            self.app.stop()
        elif name == 'Escape':
            self.app.send('back')
        elif name == 'BackSpace':
            self.app.send('press backspace')
        elif name in ('Return', 'KP_Enter'):
            self.app.send('press enter')
        elif name in ('Left', 'Right', 'Up', 'Down', 'Home', 'End', 'Delete') and not state & (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.ALT_MASK):
            self.app.send('press ' + name.lower())
        elif state & (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.ALT_MASK):
            return False
        elif (u := Gdk.keyval_to_unicode(val)) >= 32 and u != 127:
            self.app.send('text ' + chr(u))
        else:
            return False
        return True

    def said(self, text):
        self.log = (self.log + text)[-20000:]
        self.studio.output(self.studio.heard(self, text))

    def ended(self, code, asked):
        self.app = None
        self.studio.run_ended(self, code, asked)
        self.destroy()


class PhoneRun:
    """The app running on the phone: started and watched over ssh, its words come back here."""
    def __init__(self, studio, project, debug=False, before=()):
        self.studio, self.app, self.log, self.p, self.asked, self.running, self.program, self.gone = studio, self, '', None, False, False, None, threading.Event()
        def work():
            for r in before:   # the phone tries one app at a time: the last one says goodbye first
                r.gone.wait(5)
            try:
                ssh = Far.way(lambda t: GLib.idle_add(studio.say, t))
                Far.push(ssh, project, debug)
                self.ssh = ssh
                p = Far.agent(ssh, project, 'build', 'run')
            except (Far.Away, OSError) as e:
                GLib.idle_add(self.failed, str(e))
                return
            GLib.idle_add(self.began, p)
        threading.Thread(target=work, daemon=True).start()

    def began(self, p):
        self.p = p
        os.set_blocking(p.stdout.fileno(), False)
        GLib.unix_fd_add_full(GLib.PRIORITY_DEFAULT, p.stdout.fileno(), GLib.IOCondition.IN | GLib.IOCondition.HUP, self.talk)
        if self.asked:
            self.quit()
        return False

    def failed(self, text):
        self.app = None
        self.gone.set()
        self.studio.run_ended(self, 0, True)
        self.studio.say(text)
        self.studio.show_problems([('', 0, 0, 'error', text)])
        return False

    def talk(self, fd, _):
        try:
            b = os.read(fd, 65536)
        except BlockingIOError:
            return True
        if b:
            text = b.decode(errors='replace')
            self.log = (self.log + text)[-20000:]
            if not self.running and 'o2-running\n' in self.log:
                self.running = True
                self.studio.say(f'{self.studio.project.name} is running on the phone. Shift+F5 stops it.')
            self.studio.output(self.studio.heard(self, text))
            return True
        GLib.idle_add(self.reap)
        return False

    def reap(self):
        try:
            code = self.p.wait(3)
        except subprocess.TimeoutExpired:
            self.p.kill()
            code = self.p.wait()
        self.p.stdout.close()
        self.app = None
        self.gone.set()
        self.studio.run_ended(self, code, self.asked)
        if code and not self.running:   # it never came to run: say why
            why = self.log.strip().splitlines()[-1:] or ['The phone does not answer.']
            self.studio.say(why[0]), self.studio.show_problems([('', 0, 0, 'error', why[0])])
        return False

    def quit(self):
        try:
            self.p.stdin.close()
        except OSError:
            pass
        GLib.timeout_add(4000, lambda: self.p.poll() is None and self.p.kill())

    def stop(self):
        if not self.asked:
            self.asked = True
            if self.p:
                self.quit()


class TilePicture(Gtk.Widget):
    """The tile as the phone's home screen draws it."""
    W, H = 477, 330

    def __init__(self):
        super().__init__(halign=Gtk.Align.START)
        self.viewer = Phone(P.BUILD / 'o2view', self.queue_draw, size=(self.W, self.H))

    def show_tile(self, name, icon):
        f = P.Form('tile')
        f.title, f.size = '', (self.W, self.H)
        f.add('tile', 0, 0, self.W, self.H).update(text=name, heading=1, letterwidth=22, fontsize=9, **({'icon': icon} if icon else {}))
        t = f.text().encode()
        self.viewer.send(f'form {len(t)}', t)

    def do_measure(self, way, other):
        n = [self.W, self.H][way == Gtk.Orientation.VERTICAL] * .7
        return (int(n), int(n), -1, -1)

    def do_snapshot(self, snap):
        if self.viewer.texture:
            snap.append_scaled_texture(self.viewer.texture, Gsk.ScalingFilter.TRILINEAR, rect(0, 0, self.W * .7, self.H * .7))


class Canvas(Gtk.Widget):
    """The form as the phone draws it, with handles on top."""
    M = 34
    HANDLES = [(0, 0), (.5, 0), (1, 0), (0, .5), (1, .5), (0, 1), (.5, 1), (1, 1)]

    def __init__(self, studio, form):
        super().__init__(focusable=True, halign=Gtk.Align.CENTER, valign=Gtk.Align.START)
        self.studio, self.form, self.s, self.sel, self.mode, self.lines = studio, form, .36, [], None, []
        self.by_hand, self.way, self.auto = False, 'at', {}   # way: 'at' upright, 'wide' sideways
        self.undo, self.redo, self.now, self.start, self.band, self.pressed_at = [], [], form.text(), (0, 0), None, 0
        self.viewer = Phone(P.BUILD / 'o2view', self.queue_draw, size=form.size)
        self.fit = lambda: None
        click = Gtk.GestureClick(button=0)
        click.connect('pressed', lambda g, n, x, y: self.press(x, y, n, g.get_current_event_state(), g.get_current_button()))
        click.connect('released', lambda g, n, x, y: self.release())
        click.connect('cancel', lambda g, s: self.release())
        move = Gtk.EventControllerMotion()
        move.connect('motion', lambda c, x, y: self.motion(x, y, c.get_current_event_state()))
        keys = Gtk.EventControllerKey()
        keys.connect('key-pressed', lambda c, v, code, st: self.key(Gdk.keyval_name(v), st))
        wheel = Gtk.EventControllerScroll(flags=Gtk.EventControllerScrollFlags.VERTICAL)
        wheel.connect('scroll', self.wheel)
        self.view, self.over, pinch = None, (0, 0), Gtk.GestureZoom()   # two fingers on the touchpad, or on a screen
        pinch.connect('begin', self.pinch), pinch.connect('scale-changed', lambda g, by: self.zoom(self.pinched[0] * by, self.pinched[1]))
        drop = Gtk.DropTarget.new(GObject.TYPE_STRING, Gdk.DragAction.COPY)
        drop.connect('drop', self.dropped)
        for c in (click, move, keys, wheel, pinch, drop):
            self.add_controller(c)
        self.refresh()

    # ---- showing
    @property
    def size(self):
        return P.LAND if self.way == 'wide' else self.form.size

    def turn(self, way):
        """Portrait or landscape: the same things, places of their own."""
        if way == self.way:
            return
        self.way, self.mode, self.lines, self.by_hand = way, None, [], False
        self.sel = [n for n in self.sel if any(c['name'] == n for c in self.here())]
        self.viewer.send('size %d %d' % self.size)
        self.refresh(), self.queue_resize(), self.fit()
        self.studio.chosen(self)

    def here(self):
        return self.form.shown(self.way)

    def arrange(self):
        """Back to the sideways form that follows the upright one by itself."""
        self.form.land = False
        self.lay()
        self.changed()

    def lay(self):
        self.form.arrange_wide()
        self.auto = {c['name']: list(c['wide']) for c in self.form.controls if 'wide' in c}

    def refresh(self):
        if self.way == 'wide' and not self.form.land and not self.mode:
            self.lay()
        land, self.form.land = self.form.land, self.form.land or self.way == 'wide'
        t = self.form.text().encode()
        self.form.land = land
        if self.studio.project:
            self.viewer.send(f'folder {self.studio.project.folder}')
        self.viewer.send(f'form {len(t)}', t)
        self.queue_draw()

    def do_measure(self, way, other):
        n = int(self.size[way == Gtk.Orientation.VERTICAL] * self.s + 2 * self.M)
        return (n, n, -1, -1)

    def zoom(self, s, at=None):
        """at: a place in the window around it; what is under it stays under it."""
        was, self.s = self.s, max(.15, min(1.2, s))
        if at and self.view:
            for adj, n, here, middle in ((self.view.get_hadjustment(), self.size[0], at[0], True), (self.view.get_vadjustment(), self.size[1], at[1], False)):
                page = adj.get_page_size()
                left = lambda s: max(0, (page - int(n * s + 2 * self.M)) / 2) if middle else 0
                point = (here + adj.get_value() - left(was) - self.M) / was
                top = max(page, int(n * self.s + 2 * self.M))
                adj.configure(max(0, min(top - page, point * self.s + self.M + left(self.s) - here)), 0, top, adj.get_step_increment(), adj.get_page_increment(), page)
        self.queue_resize()
        self.studio.zoomed(self.s)

    def wheel(self, c, dx, dy):
        if not c.get_current_event_state() & Gdk.ModifierType.CONTROL_MASK:
            return False
        self.by_hand = True
        self.zoom(self.s * 1.1 ** -(dy / 20 if c.get_unit() == Gdk.ScrollUnit.SURFACE else dy), self.over)   # a touchpad counts in dots, a wheel in clicks
        return True

    def pinch(self, g, _):
        there, x, y = g.get_bounding_box_center()
        p = Graphene.Point()
        p.x, p.y = x, y
        there, p = self.compute_point(self.view, p) if there and self.view else (False, None)
        self.by_hand, self.pinched = True, (self.s, (p.x, p.y) if there else self.over)

    def whole(self):
        """All of the phone again, however big the window is."""
        self.by_hand = False
        self.fit()

    def on_screen(self, c):
        x, y, w, h = c[self.way]
        return self.M + x * self.s, self.M + y * self.s, w * self.s, h * self.s

    def do_snapshot(self, snap):
        w, h = self.size
        frame(snap, self.M - 9, self.M - 9, w * self.s + 18, h * self.s + 18, 1, DARK)
        if self.viewer.texture:
            snap.append_scaled_texture(self.viewer.texture, Gsk.ScalingFilter.TRILINEAR, rect(self.M, self.M, w * self.s, h * self.s))
        for a, b, c, d in self.lines:
            snap.append_color(BLUE, rect(self.M + a * self.s, self.M + b * self.s, max(1, (c - a) * self.s), max(1, (d - b) * self.s)))
        for i, c in enumerate(self.chosen()):
            if c['kind'] in P.UNSEEN:
                continue
            x, y, cw, ch = self.on_screen(c)
            frame(snap, x - 2, y - 2, cw + 4, ch + 4, 1, BLUE)
            for fx, fy in self.HANDLES if len(self.sel) == 1 else [(0, 0), (1, 0), (0, 1), (1, 1)]:
                hx, hy = x - 1 + fx * (cw + 2), y - 1 + fy * (ch + 2)
                snap.append_color(BLUE, rect(hx - 4, hy - 4, 8, 8))
                snap.append_color(WHITE if i == 0 else BLUE, rect(hx - 3, hy - 3, 6, 6))
        if self.band:
            x0, y0, x1, y1 = self.band
            frame(snap, min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0), 1, BLUE)

    # ---- what is chosen
    def chosen(self):
        return [c for n in self.sel if (c := self.form.control(n))]

    def choose(self, names):
        self.sel = list(names)
        self.queue_draw()
        self.studio.chosen(self)

    def hit(self, x, y):
        fx, fy = (x - self.M) / self.s, (y - self.M) / self.s
        for c in reversed(self.here()):
            a, b, w, h = c[self.way]
            if c['kind'] not in P.UNSEEN and a <= fx < a + w and b <= fy < b + h:
                return c
        return None

    def handle(self, x, y):
        c = self.chosen()
        if len(c) == 1 and c[0]['kind'] not in P.UNSEEN:
            a, b, w, h = self.on_screen(c[0])
            for fx, fy in self.HANDLES:
                if abs(x - a - fx * w) <= 6 and abs(y - b - fy * h) <= 6:
                    return fx, fy
        return None

    # ---- the mouse
    def press(self, x, y, n=1, state=0, button=1):
        self.grab_focus()
        self.start, self.was = (x, y), {c['name']: list(c[self.way]) for c in self.here()}
        tool, c = self.studio.tool, self.hit(x, y)
        many = state & (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.SHIFT_MASK)
        if button == 3:
            self.choose([c['name']] if c and c['name'] not in self.sel else self.sel if c else [])
            return self.studio.menu(self, x, y)
        if button != 1:
            return
        if tool:
            self.mode, self.band = 'draw', (x, y, x, y)
        elif n == 2:
            self.mode = None
            self.studio.wire(self.form, c, None)
        elif not many and (h := self.handle(x, y)):
            self.mode, self.grip = 'size', h
        elif c:
            if many:
                self.choose([s for s in self.sel if s != c['name']] if c['name'] in self.sel else [*self.sel, c['name']])
            elif c['name'] not in self.sel:
                self.choose([c['name']])
            elif self.sel[0] != c['name']:   # the one touched leads
                self.choose([c['name'], *[s for s in self.sel if s != c['name']]])
            self.mode = 'ready' if c['name'] in self.sel else None
        else:
            self.keep = self.sel if many else []
            self.choose(self.keep)
            self.mode, self.band = 'band', (x, y, x, y)

    def motion(self, x, y, state=0):
        if not self.mode:
            h = self.handle(x, y)
            self.set_cursor_from_name('crosshair' if self.studio.tool else None if not h and not self.hit(x, y) else 'move' if not h else
                                      'ew-resize' if h[1] == .5 else 'ns-resize' if h[0] == .5 else 'nwse-resize' if h[0] == h[1] else 'nesw-resize')
            return
        dx, dy = (x - self.start[0]) / self.s, (y - self.start[1]) / self.s
        if self.mode == 'ready' and max(abs(x - self.start[0]), abs(y - self.start[1])) > 4:
            self.mode = 'move'
        free = state & Gdk.ModifierType.ALT_MASK
        self.lines = []
        if self.mode in ('band', 'draw'):
            self.band = (*self.start, x, y)
        elif self.mode == 'move':
            cs = [c for c in self.chosen() if c['kind'] not in P.UNSEEN]
            at = [self.was[c['name']] for c in cs]
            a, b, r, d = min(v[0] for v in at), min(v[1] for v in at), max(v[0] + v[2] for v in at), max(v[1] + v[3] for v in at)
            dx, dy = round(dx), round(dy)
            if not free:
                dx += self.snap(0, [a + dx, r + dx, (a + r) / 2 + dx], b + dy, d + dy)
                dy += self.snap(1, [b + dy, d + dy, (b + d) / 2 + dy], a + dx, r + dx)
            for c, v in zip(cs, at):
                c[self.way][:2] = [int(v[0] + dx), int(v[1] + dy)]
            self.refresh()
        elif self.mode == 'size':
            c = self.chosen()[0]
            a, b, w, h = self.was[c['name']]
            e, f = [a, a + w], [b, b + h]
            for edges, grip, move, way in ((e, self.grip[0], dx, 0), (f, self.grip[1], dy, 1)):
                if grip != .5:
                    i = int(grip)
                    v = round(edges[i] + move)
                    if not free:
                        v += self.snap(way, [v], *((f[0], f[1]) if not way else (e[0], e[1])))
                    edges[i] = min(v, edges[1] - 20) if i == 0 else max(v, edges[0] + 20)
            c[self.way] = [int(e[0]), int(f[0]), int(e[1] - e[0]), int(f[1] - f[0])]
            self.refresh()
        self.queue_draw()

    def snap(self, way, mine, lo, hi):
        """How far to the nearest edge worth lining up with: the page margins, the middle, the others."""
        full, chosen, best = self.size[way], set(self.sel), None
        near = [(55, 0, self.size[1 - way]), (full - 55, 0, self.size[1 - way]), (full / 2, 0, self.size[1 - way])]
        for c in self.here():
            if c['name'] in chosen:
                continue
            a, b = c[self.way][way], c[self.way][way] + c[self.way][way + 2]
            o0, o1 = c[self.way][1 - way], c[self.way][1 - way] + c[self.way][3 - way]
            near += [(v, min(o0, lo), max(o1, hi)) for v in (a, b, a - 16, b + 16)]
        for m in mine:
            for v, a, b in near:
                if abs(v - m) <= 6 / self.s and (best is None or abs(v - m) < abs(best[0])):
                    best = (v - m, v, a, b)
        if best is None:
            return 0
        _, v, a, b = best
        self.lines.append((v, a, v, b) if way == 0 else (a, v, b, v))
        return round(best[0])

    def release(self):
        mode, band, self.mode, self.band, self.lines = self.mode, self.band, None, None, []
        if mode in ('band', 'draw') and band:
            x0, x1, y0, y1 = [int((v - self.M) / self.s) for v in (min(band[0], band[2]), max(band[0], band[2]), min(band[1], band[3]), max(band[1], band[3]))]
            if mode == 'draw':
                big = x1 - x0 > 20 and y1 - y0 > 20
                self.place(self.studio.tool, x0, y0, *((x1 - x0, y1 - y0) if big else (None, None)))
            else:
                self.choose([*self.keep, *[c['name'] for c in self.here() if c['name'] not in self.keep and c[self.way][0] < x1 and c[self.way][0] + c[self.way][2] > x0 and c[self.way][1] < y1 and c[self.way][1] + c[self.way][3] > y0]] if x1 - x0 > 5 or y1 - y0 > 5 else self.keep)
        elif mode in ('move', 'size'):
            self.changed()
        self.queue_draw()

    def dropped(self, target, kind, x, y):
        if kind not in P.KINDS:
            return False
        w, h = P.KINDS[kind][1]
        self.place(kind, int((x - self.M) / self.s - w / 2), int((y - self.M) / self.s - h / 2))
        return True

    def place(self, kind, x=None, y=None, w=None, h=None):
        """With no place: under what is already there."""
        if x is None:
            x, y = self.form.spot('wide', *P.KINDS[kind][1])[:2] if self.way == 'wide' else (55, min(max([330, *[c['at'][1] + c['at'][3] + 16 for c in self.here()]]), self.size[1] - P.KINDS[kind][1][1] - 40))
        self.studio.pick_tool(None)   # one at a time: the next press takes hold of it
        c = self.form.add(kind, x, y, w, h, self.way)
        if kind not in P.UNSEEN:   # wholly on the form
            for i in (0, 1):
                c[self.way][i] = max(0, min(c[self.way][i], self.size[i] - min(c[self.way][i + 2], self.size[i])))
        self.sel = [c['name']]
        self.changed()
        self.grab_focus()
        return c

    # ---- changes, and taking them back
    def changed(self):
        if self.way == 'wide' and not self.form.land and any(c['wide'] != self.auto.get(c['name']) for c in self.here()):
            self.form.land = True   # moved by hand: from here on it is its own
        t = self.form.text()
        if t != self.now:
            self.undo, self.redo, self.now = [*self.undo[-199:], self.now], [], t
            self.studio.dirty(self.form.name)
        self.refresh()
        self.studio.chosen(self)

    def step(self, back):
        a, b = (self.undo, self.redo) if back else (self.redo, self.undo)
        if a:
            b.append(self.now)
            self.now = a.pop()
            f = P.Form.read(self.now)
            self.form.title, self.form.events, self.form.controls, self.form.fullscreen, self.form.orientation, self.form.autorotate = f.title, f.events, f.controls, f.fullscreen, f.orientation, f.autorotate
            self.form.land = f.land
            self.sel = [n for n in self.sel if self.form.control(n)]
            self.studio.dirty(self.form.name)
            self.refresh()
            self.studio.chosen(self)

    def remove(self):
        if self.sel:
            self.form.controls[:] = [c for c in self.form.controls if c['name'] not in self.sel]
            self.sel = []
            self.changed()

    def copy(self):
        Shared.copied, Shared.home = copy.deepcopy(self.chosen()), self.studio.project

    def paste(self):
        new, here = [], self.studio.project
        for old in copy.deepcopy(Shared.copied):
            c = self.form.add(old['kind'], key=self.way)
            for key, _, typ, _ in P.KINDS[old['kind']][2]:   # from another app its pictures come along
                if typ == 'picture' and old.get(key) and Shared.home.folder != here.folder:
                    old[key] = here.take_picture(Shared.home.folder / old[key])
            c.update({k: v for k, v in copy.deepcopy(old).items() if k not in ('name', 'events', 'kind')})
            for way in ('at', 'wide'):
                if way in c and way in old:
                    c[way] = [old[way][0] + 24, old[way][1] + 24, *old[way][2:]]
            if self.way == 'wide' and c['kind'] not in P.UNSEEN:
                self.form.land = True
            elif not self.form.land:
                c.pop('wide', None)
            new.append(c)
        if new:
            Shared.copied, Shared.home = copy.deepcopy(new), here
        if new:
            self.sel = [c['name'] for c in new]
            self.changed()

    def order(self, front):
        mine = self.chosen()
        rest = [c for c in self.form.controls if c not in mine]
        self.form.controls[:] = [*rest, *mine] if front else [*mine, *rest]
        self.changed()

    def key(self, name, state=0):
        ctrl, shift = state & Gdk.ModifierType.CONTROL_MASK, state & Gdk.ModifierType.SHIFT_MASK
        arrows = {'Left': (-1, 0), 'Right': (1, 0), 'Up': (0, -1), 'Down': (0, 1)}
        low = (name or '').lower()
        if name in arrows and self.sel:
            n = 1 if ctrl else 8
            for c in self.chosen():
                if c['kind'] in P.UNSEEN:
                    continue
                i = 2 if shift else 0
                c[self.way][i] = max(c[self.way][i] + arrows[name][0] * n, 20 if shift else -9999)
                c[self.way][i + 1] = max(c[self.way][i + 1] + arrows[name][1] * n, 20 if shift else -9999)
            self.changed()
        elif name in ('Delete', 'BackSpace'):
            self.remove()
        elif name == 'Escape':
            self.studio.pick_tool(None)
            self.choose([])
        elif name == 'Return' and len(self.sel) == 1:
            self.studio.wire(self.form, self.chosen()[0], None)
        elif ctrl and low in 'cxvzya' and low:
            {'c': self.copy, 'x': lambda: (self.copy(), self.remove()), 'v': self.paste, 'z': lambda: self.step(not shift), 'y': lambda: self.step(False), 'a': lambda: self.choose([c['name'] for c in self.here()])}[low]()
        else:
            return False
        return True


class Shared:
    """What all windows have together: every app has a window of its own, in one Studio."""
    copied, home = [], None   # controls, and the project they are from
    far_screen = None         # there is one phone

    @staticmethod
    def windows():
        """The one used last comes first."""
        app = Gio.Application.get_default()
        return [w for w in app.get_windows() if isinstance(w, Studio)] if app else []

    @staticmethod
    def keep(but=None):
        """Which apps are open, for the next start. The last window that closes leaves its name there."""
        if open_ := [str(w.project.folder) for w in reversed(Shared.windows()) if w.project and w is not but]:
            LAST.write_text('\n'.join(open_))

    @staticmethod
    def phone_asks(text):
        for i, w in enumerate(Shared.windows()):
            w.phone_asks('' if i else text)
        return False


class Slim(Gtk.Widget):
    """Two ways to show the same: the wide one while there is room for it."""
    def __init__(self, wide, narrow):
        super().__init__()
        self.wide, self.narrow = wide, narrow
        wide.set_parent(self), narrow.set_parent(self)

    def do_measure(self, way, other):
        w, n = self.wide.measure(way, -1), self.narrow.measure(way, -1)
        return (n[0], w[1], -1, -1) if way == Gtk.Orientation.HORIZONTAL else (max(w[0], n[0]), max(w[1], n[1]), -1, -1)

    def do_size_allocate(self, w, h, base):
        roomy = w >= self.wide.measure(Gtk.Orientation.HORIZONTAL, -1)[0]
        for x, on in ((self.wide, roomy), (self.narrow, not roomy)):
            x.set_child_visible(on)
            if on:
                x.allocate(w, h, base, None)


class Row(Gtk.Widget):
    """The top of the window: what there is no room for folds into its menu, and the title takes the rest. (GTK's own bar lets its two
    ends run into each other as soon as both can shrink.)"""
    GAP = 6

    def __init__(self, title, *widgets):
        super().__init__(hexpand=True)
        self.title, self.widgets = title, widgets
        for w in widgets:
            w.set_valign(Gtk.Align.CENTER), w.set_parent(self)

    def do_measure(self, way, other):
        all = [w.measure(way, -1) for w in self.widgets]
        if way == Gtk.Orientation.VERTICAL:
            return max(m[0] for m in all), max(m[1] for m in all), -1, -1
        gaps = self.GAP * (len(all) - 1)
        return sum(m[0] for m in all) + gaps, 9000, -1, -1   # it wants all there is, or it would be put in the middle

    def do_size_allocate(self, w, h, base):
        across = Gtk.Orientation.HORIZONTAL
        wide = {x: x.measure(across, -1)[0 if isinstance(x, Slim) or x is self.title else 1] for x in self.widgets}
        left = w - sum(wide.values()) - self.GAP * (len(wide) - 1)
        for x in reversed(self.widgets):   # the phone's buttons unfold first, then the others
            if isinstance(x, Slim) and (more := x.wide.measure(across, -1)[1] - wide[x]) <= left:
                wide[x] += more
                left -= more
        wide[self.title] += max(0, left)
        at = 0
        for x in self.widgets:
            x.allocate(wide[x], h, -1, Gsk.Transform().translate(Graphene.Point().init(at, 0)))
            at += wide[x] + self.GAP


class Studio(Gtk.ApplicationWindow, editing.Editing):
    def __init__(self, app):
        super().__init__(application=app, title='O²RCA Studio', default_width=1500, default_height=940, css_classes=['studio'], icon_name='o2rca-studio')
        self.asked_on_phone, self.pairing, self.shown_files = None, None, []
        Far.asking = lambda text: GLib.idle_add(Shared.phone_asks, text)
        self.project, self.tool, self.canvases, self.code, self.pages, self.run, self.busy, self.unsaved, self.events_shown, self.filling = None, None, {}, {}, {}, None, False, set(), False, False
        bar = Gtk.HeaderBar()
        self.set_titlebar(bar)
        name = Gtk.Label(ellipsize=Pango.EllipsizeMode.END, css_classes=['title'], margin_start=8, margin_end=8)   # gets shorter where there is little room
        self.bind_property('title', name, 'label', GObject.BindingFlags.SYNC_CREATE, lambda b, title: title.removesuffix(' - O²RCA Studio'))
        row = []
        def button(label, action, tip, into=None, **k):
            b = Gtk.Button(label=label, action_name='win.' + action, tooltip_text=tip, focus_on_click=False, **k)
            into.append(b) if into else row.append(b)
        def menu(label, tip, *parts):
            return Gtk.MenuButton(label=label, menu_model=editing.menu(parts), tooltip_text=tip, focus_on_click=False)
        logo = Gtk.Image(file=str(P.HERE / 'logo.svg'), pixel_size=32, margin_start=6, margin_end=10)
        row.append(logo)
        apps, more, far = Gtk.Box(spacing=6), Gtk.Box(spacing=6), Gtk.Box(spacing=6)
        button('New app', 'new', 'Ctrl+Shift+N, in a window of its own', apps), button('Open', 'open', 'Ctrl+O, in a window of its own', apps), button('Save', 'save', 'Ctrl+S', apps)
        button('Add form', 'addform', 'One more page for this app', more), button('Add Python', 'addpython', 'A Python helper that runs beside the app and talks with it', more)
        button('Put on phone', 'publish', 'Give it a tile on the phone', far), button('Make .oap', 'oap', 'O²RCA Application Package: the whole app in one file, to give away. It opens on any phone with O²RCA', far), button('Phone screen', 'phonescreen', 'F8: see the phone and use it from here', far), button('Apps on phone', 'phoneapps', 'What is on the phone, and deleting it', far)
        row.append(Slim(apps, menu('App', 'New, open, save', (('New app', 'new'), ('Open', 'open'), ('Save', 'save')))))
        row.append(Gtk.MenuButton(label='Edit', menu_model=editing.menu(editing.MENU), tooltip_text='Find, go somewhere, rename, tidy', focus_on_click=False))
        row.append(Slim(more, menu('Add', 'A form, a Python helper', (('Form', 'addform'), ('Python helper', 'addpython')))))
        button('▶  Start', 'run', 'F5', css_classes=['start']), button('Stop', 'stop', 'Shift+F5')
        self.where = Gtk.DropDown.new_from_strings(['on this PC', 'on the phone'])
        self.where.set_tooltip_text('Where Start runs your app'), self.where.set_focus_on_click(False), self.where.set_selected(WHERE.exists() and WHERE.read_text().strip() == 'phone')
        self.where.connect('notify::selected', lambda w, p: WHERE.write_text('phone' if w.get_selected() else 'here'))
        row.append(self.where)
        row.append(name)
        row.append(Slim(far, menu('Phone', 'Your app on it, its screen, what is on it', (('Put on phone', 'publish'), ('Make .oap', 'oap'), ('Phone screen', 'phonescreen'), ('Apps on phone', 'phoneapps'), ('Pair', 'pair')))))
        row.append(Gtk.Button(label='Help', action_name='win.help', tooltip_text='F1: about what is chosen, or the word under the cursor', focus_on_click=False))
        bar.set_title_widget(Row(name, *row))
        for name, f, keys in (('new', self.new_app, ['<Ctrl><Shift>n']), ('open', self.open_app, ['<Ctrl>o']), ('save', self.save, ['<Ctrl>s']), ('addform', self.add_form, []), ('addpython', self.add_python, []), ('run', self.start, ['F5']), ('stop', self.stop, ['<Shift>F5']), ('over', lambda: self.debug.do('over'), ['F10']), ('into', lambda: self.debug.do('into'), ['F11']), ('out', lambda: self.debug.do('out'), ['<Shift>F11']), ('break', self.toggle_break, ['F9']), ('publish', self.publish, []), ('oap', self.make_oap, []),
                              ('build', self.build, ['F6', '<Ctrl><Shift>b']), ('code', lambda: self.go('code'), ['F7']), ('design', lambda: self.go('design'), ['<Shift>F7']), ('props', self.to_props, ['F4']), ('help', self.help, ['F1']), ('phonescreen', self.phone_screen, ['F8']), ('folder', self.open_folder, ['<Ctrl><Shift>o']), ('phoneapps', self.phone_apps, []), ('pair', self.pair_phone, []), ('quit', self.quit, ['<Ctrl>q'])):
            a = Gio.SimpleAction.new(name)
            a.connect('activate', lambda a, p, f=f: f())
            self.add_action(a)
            app.set_accels_for_action('win.' + name, keys)
        self.status, self.spot = Gtk.Label(xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END), Gtk.Label(xalign=1)
        self.begin_editing(app)
        self.stack = Gtk.Stack()
        self.set_child(self.stack)
        self.stack.add_named(self.welcome(), 'welcome')
        self.stack.add_named(self.desk(), 'desk')
        self.enabled()
        self.connect('close-request', self.leave)

    # ---- the window's parts
    def welcome(self):
        b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER, css_classes=['welcome'])
        logo = Gtk.Image(file=str(P.HERE / 'logo.svg'), pixel_size=220)
        b.append(logo)
        row = Gtk.Box(spacing=12, halign=Gtk.Align.CENTER, margin_top=20)
        row.append(Gtk.Button(label='New app', action_name='win.new', css_classes=['start'])), row.append(Gtk.Button(label='Open', action_name='win.open')), row.append(Gtk.Button(label='Help', action_name='win.help'))
        b.append(row)
        more = Gtk.Box(spacing=12, halign=Gtk.Align.CENTER)
        more.append(Gtk.Label(label='or look inside one:', css_classes=['dim']))
        for p in sorted((P.HERE / 'examples').glob('*/app.o2app')):
            e = Gtk.Button(label=p.parent.name, tooltip_text='Makes a copy of this example for you to change')
            e.connect('clicked', lambda b, p=p: self.open_example(p.parent))
            more.append(e)
        b.append(more)
        return b

    def open_example(self, folder):
        n, to = 1, APPS / folder.name
        while to.exists():
            n += 1
            to = APPS / f'{folder.name} {n}'
        APPS.mkdir(parents=True, exist_ok=True)
        self.bring(P.Project.copy(folder, to))

    def side(self, title, child, top=None):
        b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=['side'])
        h = Gtk.Box()
        h.append(Gtk.Label(label=title, xalign=0, hexpand=True, css_classes=['head']))
        if top:
            h.append(top)
        b.append(h), b.append(child)
        return b

    def desk(self):
        self.tools = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE, can_focus=False)   # with the focus it would light up its first row
        for kind, group in ((k, g) for g, ks in P.GROUPS.items() for k in ks.split()):
            label = P.KINDS[kind][0]
            r = Gtk.ListBoxRow(child=Gtk.Label(label=label, xalign=0))
            r.kind, r.group = kind, group
            drag = Gtk.DragSource(actions=Gdk.DragAction.COPY)
            drag.connect('prepare', lambda d, x, y, k=kind: Gdk.ContentProvider.new_for_value(k))
            click = Gtk.GestureClick()
            click.connect('pressed', lambda g, n, x, y, k=kind: self.tool_clicked(k, n))
            over = Gtk.EventControllerMotion()
            over.connect('enter', lambda c, x, y, r=r: self.tip_soon(r)), over.connect('leave', lambda c: self.tip_away())
            r.add_controller(drag), r.add_controller(click), r.add_controller(over)
            self.tools.append(r)
        self.tools.set_header_func(lambda r, was: r.set_header(None if was and was.group == r.group else Gtk.Label(label=r.group, xalign=0, margin_start=12, margin_top=12, margin_bottom=2, css_classes=['dim'])))
        left = self.side('toolbox', Gtk.ScrolledWindow(child=self.tools, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER))
        self.tabs = Gtk.Notebook(scrollable=True, show_border=False)
        self.tabs.connect('switch-page', lambda n, w, i: GLib.idle_add(self.tab_shown))
        self.errors = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
        self.errors.connect('row-activated', lambda l, r: r.where[1] and self.goto(*r.where))
        menu = Gtk.GestureClick(button=3)
        menu.connect('pressed', lambda g, n, x, y: self.error_menu(x, y))
        self.errors.add_controller(menu)
        keys = Gtk.EventControllerKey()
        keys.connect('key-pressed', lambda c, val, code, state: bool(val in (Gdk.KEY_c, Gdk.KEY_C) and state & Gdk.ModifierType.CONTROL_MASK and (r := self.errors.get_selected_row()) and (self.copy_errors([r]) or True)))
        self.errors.add_controller(keys)
        self.out = Gtk.TextView(editable=False, monospace=True, left_margin=12, top_margin=8, wrap_mode=Gtk.WrapMode.WORD_CHAR, css_classes=['code'])
        self.bottom = Gtk.Notebook(show_border=False, height_request=190)
        self.errors_label = Gtk.Label(label='Error list')
        self.bottom.append_page(Gtk.ScrolledWindow(child=self.errors), self.errors_label), self.bottom.append_page(Gtk.ScrolledWindow(child=self.out), Gtk.Label(label='Output'))
        self.reports = Reports(self)
        self.bottom.append_page(self.reports, self.reports.label)
        self.debug = debugger.Panel(self)
        self.bottom.append_page(self.debug, self.debug.label)
        self.everywhere = editing.Everywhere(self)
        self.bottom.append_page(self.everywhere, self.everywhere.label)
        middle = Gtk.Paned(orientation=Gtk.Orientation.VERTICAL, start_child=self.tabs, end_child=self.bottom, position=5000, resize_end_child=False, shrink_start_child=False, shrink_end_child=False)
        self.files = Gtk.ListBox()
        self.files.connect('row-activated', lambda l, r: self.show_tab(*r.what))
        self.grid = Gtk.Grid(column_spacing=8, row_spacing=3, margin_start=12, margin_end=12, margin_bottom=20, css_classes=['grid'])
        kind = Gtk.Box(css_classes=['grid'], margin_end=12, valign=Gtk.Align.CENTER)
        self.show_props, self.show_events = Gtk.ToggleButton(label='Properties', active=True), Gtk.ToggleButton(label='Events')
        self.show_events.set_group(self.show_props)
        self.show_events.connect('toggled', lambda b: (setattr(self, 'events_shown', b.get_active()), self.fill_grid()))
        kind.append(self.show_props), kind.append(self.show_events)
        self.who = Gtk.Label(xalign=0, margin_start=12, margin_bottom=8, css_classes=['dim'], ellipsize=Pango.EllipsizeMode.END)
        props = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        props.append(self.who), props.append(Gtk.ScrolledWindow(child=self.grid, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER))
        folder = Gtk.Box(css_classes=['grid'], margin_end=12, valign=Gtk.Align.CENTER)
        folder.append(Gtk.Button(label='Open folder', action_name='win.folder', tooltip_text='Ctrl+Shift+O: the project in the file manager', focus_on_click=False))
        right = Gtk.Paned(orientation=Gtk.Orientation.VERTICAL, position=210, start_child=self.side('app', Gtk.ScrolledWindow(child=self.files, vexpand=True), folder), end_child=self.side('properties', props, kind), shrink_start_child=False, shrink_end_child=False)
        low = Gtk.Box(css_classes=['status'])
        low.append(self.status), low.append(self.spot)
        inner = Gtk.Paned(start_child=middle, end_child=right, position=960, resize_end_child=False, shrink_start_child=False, shrink_end_child=False)
        outer = Gtk.Paned(start_child=left, end_child=inner, position=170, resize_start_child=False, shrink_start_child=False, shrink_end_child=False)
        all = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        outer.set_vexpand(True)
        all.append(outer), all.append(low)
        return all

    def say(self, text):
        self.status.set_text(text)

    def enabled(self):
        for n in ('save', 'addform', 'addpython', 'build', 'code', 'design', 'props', 'publish', 'oap'):
            self.lookup_action(n).set_enabled(bool(self.project))
        self.lookup_action('run').set_enabled(bool(self.project) and not self.busy)
        self.lookup_action('stop').set_enabled(bool(self.run))

    # ---- apps
    def new_app(self):
        def make(name):
            folder = APPS / name
            if not re.fullmatch(r'[\w][\w .-]{0,40}', name):
                return 'Letters, digits, blanks, - and _ only.'
            if folder.exists():
                return f'There is already an app called "{name}".'
            APPS.mkdir(parents=True, exist_ok=True)
            self.bring(P.Project.new(folder, name, self.picked == 0))
        self.ask('A new app', 'its name', 'Make it', make, pick=['written in C#', 'written in C'])

    def ask(self, title, hint, label, done, text='', pick=None):
        w = Gtk.Window(title=title, transient_for=self, modal=True, default_width=380, css_classes=['studio'], resizable=False)
        b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin_top=18, margin_bottom=18, margin_start=18, margin_end=18, css_classes=['welcome'])
        e, wrong, ok = Gtk.Entry(placeholder_text=hint, text=text), Gtk.Label(xalign=0, wrap=True, css_classes=['error'], visible=False), Gtk.Button(label=label, css_classes=['start'])
        def go(*_):
            bad = done(e.get_text().strip())
            wrong.set_text(bad or ''), wrong.set_visible(bool(bad))
            if not bad:
                w.destroy()
        e.connect('activate', go), ok.connect('clicked', go)
        self.picked = 0
        if pick:
            which = Gtk.DropDown.new_from_strings(pick)
            which.connect('notify::selected', lambda d, p: setattr(self, 'picked', d.get_selected()))
        esc = Gtk.EventControllerKey()
        esc.connect('key-pressed', lambda c, v, *a: v == Gdk.KEY_Escape and (w.destroy() or True))
        w.add_controller(esc)
        b.append(e), pick and b.append(which), b.append(wrong), b.append(ok), w.set_child(b), w.present()
        self.asking = (w, e, go)

    def open_app(self):
        d = Gtk.FileDialog(title='Open an app', initial_folder=Gio.File.new_for_path(str(APPS if APPS.is_dir() else Path.home())))
        def got(d, r):
            try:
                self.bring(Path(d.select_folder_finish(r).get_path()))
            except GLib.Error:
                pass
        d.select_folder(self, None, got)

    def bring(self, project):
        """An app in a window of its own: the one where it is open already, this one if it is still empty, or a new one."""
        if not isinstance(project, P.Project):
            try:
                project = P.Project(project)
            except (OSError, ValueError) as e:
                return self.tell('This is not an O²RCA app', f'{project}\n{e}')
        w = next((w for w in Shared.windows() if w.project and w.project.folder.resolve() == project.folder.resolve()), None)
        if not w:
            w = Studio(self.get_application()) if self.project else self
            w.load(project)
        w.present()

    def load(self, project):
        try:
            project = project if isinstance(project, P.Project) else P.Project(project)
        except (OSError, ValueError) as e:
            return self.tell('This is not an O²RCA app', f'{project}\n{e}')
        if self.project and not self.save():
            return
        self.keep_desk()
        self.stop()
        for c in self.canvases.values():
            c.viewer.stop()
        while self.tabs.get_n_pages():
            self.tabs.remove_page(0)
        self.project, self.canvases, self.code, self.pages, self.unsaved = project, {}, {}, {}, set()
        self.reports.clear(), self.reports.look()
        self.everywhere.show([], ''), self.went.clear()
        self.went_at = 0
        self.set_title(f'{project.name} - O²RCA Studio')
        self.stack.set_visible_child_name('desk')
        self.show_problems([])
        self.out.get_buffer().set_text('')
        self.fill_files()
        self.enabled()
        self.say(str(project.folder))
        Shared.keep()
        if not self.old_desk() and project.start:
            self.show_tab('design', project.start)

    def tell(self, title, text):
        Gtk.AlertDialog(message=title, detail=text).show(self)

    def phone_asks(self, text):
        """The first time, the phone asks its owner about this computer: a window with the same number, until it is answered there."""
        if self.asked_on_phone:
            self.asked_on_phone.destroy()
            self.asked_on_phone = None
        if text and self.pairing:   # its own window shows it
            self.pairing(text)
        elif text and (number := re.search(r'\b\d{4}\b(?=\.$)', text)):
            w = Gtk.Window(title='Look at your phone', transient_for=self, modal=True, default_width=420, css_classes=['studio'], resizable=False)
            b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin_top=24, margin_bottom=24, margin_start=24, margin_end=24, css_classes=['welcome'])
            big = Gtk.Label(css_classes=['phone-number'], label=number[0])
            new = Far.bridge.state().get('pairing')
            b.append(Gtk.Label(label=f'Your phone asks whether to pair with "{Far.bridge.called()}".' if new else 'Your phone asks whether to let this computer in.', wrap=True, xalign=0)), b.append(big)
            b.append(Gtk.Label(label=('Tap Pair there if it shows the same name and number.' if new else 'Tap Allow there if it shows the same number.') + ' It asks only once. The phone has to be unlocked.', wrap=True, xalign=0, css_classes=['dim']))
            w.set_child(b), w.present()
            self.asked_on_phone = w
        return False

    def pair_phone(self):
        """Phone > Pair: brings this computer and a phone together, or shows that they are, and parts them again."""
        w = Gtk.Window(title='Pair with a phone', transient_for=self, modal=True, default_width=460, css_classes=['studio'], resizable=False)
        b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin_top=24, margin_bottom=24, margin_start=24, margin_end=24, css_classes=['welcome'])
        what, big, more = Gtk.Label(wrap=True, xalign=0), Gtk.Label(css_classes=['phone-number'], visible=False), Gtk.Label(wrap=True, xalign=0, css_classes=['dim'])
        part, shut = Gtk.Button(label='Unpair', visible=False), Gtk.Button(label='Close')
        row = Gtk.Box(spacing=8, halign=Gtk.Align.END)
        row.append(part), row.append(shut)
        for x in (what, big, more, row):
            b.append(x)
        w.set_child(b)
        w.open, w.parts = True, (what, big, more, part, shut)   # the tests look at them
        name = Far.bridge.called()
        def show(text, number='', small='', paired=False):
            if w.open:
                what.set_text(text), big.set_text(number), big.set_visible(bool(number)), more.set_text(small), more.set_visible(bool(small)), part.set_visible(paired), part.set_sensitive(True)
            return False
        def asks(text):   # the phone asks right now
            show(f'Your phone asks whether to pair with "{name}".', Far.bridge.code(), 'Tap Pair there if it shows the same name and number.')
        def work():
            was, tries = Far.bridge.paired(), 0
            while w.open:
                try:
                    Far.way(lambda text: None)
                    over = Far.bridge.state().get('last')
                    if over == 'old ssh':
                        raise Far.Away('The phone answers, but does not pair. On the phone: Settings > Developer > Let computers debug.')
                    return GLib.idle_add(show, 'This computer is paired with your phone.' if was else 'Paired.', '', f'The phone calls it "{name}". They are connected over ' + {'wi-fi': 'Wi-Fi', 'bluetooth': 'Bluetooth'}.get(over, 'the cable') + '. On the phone it is in Settings > Developer.', True)
                except (Far.Away, OSError) as e:
                    if 'did not let this computer in' in str(e):
                        return GLib.idle_add(show, 'Not paired.', '', str(e))
                    GLib.idle_add(show, 'Connect your phone with the cable and unlock it.', '', 'On the phone: Settings > Developer > Pair a computer.' + (f' {e}' if tries > 2 else ''), was)
                tries += 1
                time.sleep(2)
        def away():
            gone = Far.bridge.unpair()
            GLib.idle_add(show, 'This computer is not paired any more.' if gone else 'Forgotten here.', '', '' if gone else 'The phone was not there: remove this computer on it, in Settings > Developer.')
        def end(*_):
            w.open, self.pairing = False, None
            return False
        part.connect('clicked', lambda *_: (part.set_sensitive(False), threading.Thread(target=away, daemon=True).start()))
        shut.connect('clicked', lambda *_: w.close()), w.connect('close-request', end)
        self.pairing = asks
        show('Looking for your phone…'), w.present()
        threading.Thread(target=work, daemon=True).start()
        return w

    def fill_files(self):
        self.shown_files = self.project.others()
        while r := self.files.get_first_child():
            self.files.remove(r)
        for n in self.project.forms:
            for what, label in (('design', f'{n}.form' + ('   (starts first)' if n == self.project.start else '')), ('code', f'     {self.project.code_path(n).name}')):
                r = Gtk.ListBoxRow(child=Gtk.Label(label=label, xalign=0))
                r.what = (what, n)
                if what == 'design':
                    menu = Gtk.GestureClick(button=3)
                    menu.connect('pressed', lambda g, k, x, y, r=r, n=n: self.popup(r, x, y, [('Start with this form', lambda: self.start_with(n)), ('Remove from the app', lambda: self.drop_form(n))]))
                    r.add_controller(menu)
                else:
                    menu = Gtk.GestureClick(button=3)
                    menu.connect('pressed', lambda g, k, x, y, r=r, n=n: self.popup(r, x, y, [('Write it in C' if self.sharp(n) else 'Write it in C#', lambda: self.other_language(n))]))
                    r.add_controller(menu)
                self.files.append(r)
        for n in self.project.others():
            r = Gtk.ListBoxRow(child=Gtk.Label(label=n + (f'   (made from {n}s)' if self.project.made(n) else ''), xalign=0))
            r.what = ('code', n)
            self.files.append(r)

    def start_with(self, n):
        self.project.start = n
        self.project.save()
        self.fill_files()

    def drop_form(self, n):
        """Out of the app; its two files stay in the folder."""
        if len(self.project.forms) == 1:
            return self.say('An app needs at least one form.')
        self.write_code()
        del self.project.forms[n]
        for what in ('design', 'code'):
            if p := self.pages.pop((what, n), None):
                self.tabs.remove_page(self.tabs.page_num(p))
        if c := self.canvases.pop(n, None):
            c.viewer.stop()
        self.code.pop(n, None)
        if self.project.start == n:
            self.project.start = next(iter(self.project.forms))
        self.project.save()
        self.fill_files()
        self.say(f'{n} is out of the app. {n}.form and {self.project.code_path(n).name} are still in the folder.')

    def sharp(self, form):
        """Whether a form is written in C#."""
        return bool(form in self.project.forms and self.project.code_path(form).suffix == '.cs')

    def add_form(self, sharp=None):
        """In the language of the form that is open, or in the other one."""
        now = self.current()[1]
        f = self.project.add_form(self.sharp(now if now in self.project.forms else self.project.start) if sharp is None else sharp)
        self.fill_files()
        self.show_tab('design', f.name)
        self.say(f'Show it from your code with: {f.name}.Show(); in C#, #include "{f.name}.h" and show_form({f.name}); in C')

    def other_language(self, n):
        """A form that has no code yet can still change its language."""
        old, sharp = self.project.code_path(n), self.sharp(n)
        if self.text(n).strip() not in ('', P.Project.blank(n).strip(), P.Project.blank(n, True).strip()):
            return self.say(f'{old.name} has code in it already. Only an empty form can change its language.')
        if p := self.pages.pop(('code', n), None):
            self.tabs.remove_page(self.tabs.page_num(p))
        self.code.pop(n, None), self.unsaved.discard(n)
        old.unlink()
        (self.project.folder / f'{n}{".c" if sharp else ".cs"}').write_text(P.Project.blank(n, not sharp))
        self.fill_files()
        self.show_tab('code', n)

    def add_python(self):
        n = self.project.add_python()
        self.fill_files()
        self.show_tab('code', n)
        self.say(f'Start it from your code: start_python("{Path(n).name}", heard, NULL);')

    # ---- tabs
    def show_tab(self, what, form):
        if (what, form) not in self.pages:
            try:
                page = self.design_page(form) if what == 'design' else self.code_page(form)
            except (UnicodeDecodeError, OSError):
                return self.say(f'{form} is not text. It goes along with the app as it is.')
            self.pages[what, form] = page
            page.what = (what, form)
            label = Gtk.Box()
            page.label = Gtk.Label(label=self.tab_name(what, form))
            x = Gtk.Button(icon_name='window-close-symbolic', has_frame=False, focus_on_click=False)
            x.connect('clicked', lambda b: self.close_tab(page))
            label.append(page.label), label.append(x)
            self.tabs.append_page(page, label)
            self.tabs.set_tab_reorderable(page, True)
        page = self.pages[what, form]
        self.tabs.set_current_page(self.tabs.page_num(page))
        (self.canvases[form] if what == 'design' else self.view(form)).grab_focus()
        return page

    def tab_name(self, what, form):
        return f'{form} [Design]' if what == 'design' else (form if '.' in form else self.project.code_path(form).name) + ('*' if form in self.unsaved else '')

    def current(self):
        i = self.tabs.get_current_page()
        return self.tabs.get_nth_page(i).what if i >= 0 else (None, None)

    def go(self, what):
        form = self.current()[1] if self.current()[1] in self.project.forms else self.project.start
        self.show_tab(what, form)

    def tab_shown(self):
        what, form = self.current()
        c = self.canvases.get(form) if what == 'design' else None
        self.where_it_is()
        self.chosen(c) if c else self.fill_grid()
        if c:
            self.zoomed(c.s)
        else:   # a tool is for the form only: none stays picked over the code
            self.pick_tool(None)
            if self.status.get_text().endswith('to zoom'):
                self.say(str(self.project.folder))
        for r in self.rows(self.files):
            if r.what == (what, form):
                self.files.select_row(r)

    @staticmethod
    def rows(box):
        r = box.get_first_child()
        while r:
            yield r
            r = r.get_next_sibling()

    def design_page(self, form):
        f = self.project.forms[form]
        c = self.canvases.get(form)
        if c and c.get_parent():
            c.unparent()
        c = c or Canvas(self, f)
        self.canvases[form] = c
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        view = Gtk.ScrolledWindow(vexpand=True)
        view.set_child(c)
        over = Gtk.EventControllerMotion(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        over.connect('enter', lambda m, x, y: setattr(c, 'over', (x, y))), over.connect('motion', lambda m, x, y: setattr(c, 'over', (x, y)))
        view.add_controller(over)
        c.view = view
        c.tray = Gtk.FlowBox(css_classes=['tray'], selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=9, halign=Gtk.Align.START, margin_start=12, margin_top=6, margin_bottom=6, visible=False)
        ways, first = Gtk.Box(css_classes=['ways'], margin_start=12, margin_top=8, margin_bottom=2), None
        c.ways = {}
        for way, label, tip in (('at', 'Portrait', 'The form with the phone upright'), ('wide', 'Landscape', 'The same form with the phone on its side: every thing has its own place here')):
            b = c.ways[way] = Gtk.ToggleButton(label=label, active=way == c.way, tooltip_text=tip, focus_on_click=False, css_classes=['way'])
            b.set_group(first)
            first = first or b
            b.connect('toggled', lambda b, way=way: b.get_active() and c.turn(way))
            ways.append(b)
        box.append(ways), box.append(view), box.append(c.tray)
        def fit(*_):   # the whole phone, until someone zooms by hand
            w, h = int(view.get_hadjustment().get_page_size()), int(view.get_vadjustment().get_page_size())
            if not c.by_hand and h > 100 and w > 100:
                GLib.idle_add(lambda: c.zoom(min((h - 2 * c.M - 2) / c.size[1], (w - 2 * c.M - 2) / c.size[0])) and False)
        c.fit = fit
        view.get_vadjustment().connect('notify::page-size', fit), view.get_hadjustment().connect('notify::page-size', fit)
        self.fill_tray(c)
        return box

    def zoomed(self, s):
        self.say(f'{self.project.folder}      {round(s * 100)} %, pinch or Ctrl and wheel to zoom')

    # ---- the code
    # ---- help
    @staticmethod
    def scheme():
        all = GtkSource.StyleSchemeManager.get_default()
        if str(P.HERE) not in all.get_search_path():
            all.append_search_path(str(P.HERE))
        return all.get_scheme('o2rca') or all.get_scheme('classic-dark')

    def help(self, word=None):
        """F1. In the code: the word under the cursor. In the designer: what is chosen, or the tool."""
        self.helper = getattr(self, 'helper', None) or HelpWindow(self)
        what, form = self.current() if self.project else (None, None)
        if not word and getattr(self, 'tip', None):   # the tool the mouse rests on
            word = self.tip.kind
            self.tip_away()
        if not word and what == 'code':
            b = self.buffer(form)
            a = b.get_iter_at_mark(b.get_insert())
            line, at = b.get_text(*(lambda i, j: (i, j if j.ends_line() else (j.forward_to_line_end(), j)[1]))(*(lambda i: (i, i.copy()))(b.get_iter_at_line(a.get_line())[1])), True), a.get_line_offset()
            word = next((m[0] for m in re.finditer(r'\w+', line) if m.start() <= at <= m.end()), None)
            who = {c['name']: c['kind'] for f in self.project.forms.values() for c in f.controls}
            word = who.get(word) or who.get((word or '').rpartition('_')[0]) or word
        elif not word and what == 'design':
            cs = self.canvases[form].chosen()
            word = cs[0]['kind'] if cs else self.tool or 'form'
        if not self.helper.about(word) and word:
            self.say(f'There is no page about "{word}".')

    def insert_demo(self, text):
        """A demo from the help, into the open form: whole functions at the end, single lines where the cursor is. Says how it went."""
        what, form = self.current() if self.project else (None, None)
        if not form or form not in self.project.forms:
            return 'Open a form first'
        b, f = self.buffer(form), self.project.forms[form]
        if self.sharp(form):
            text = text if sharp.in_c(text) != text else sharp.in_sharp(text)
        else:
            text = sharp.in_c(text)
        if not text:
            return 'Only for C' if self.sharp(form) else 'Only for C#'
        if not H.whole(text):
            a = b.get_iter_at_mark(b.get_insert())
            before = re.sub(r'//[^\n]*|/\*.*?\*/|"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'', '', b.get_text(b.get_start_iter(), a, True), flags=re.S)
            if before.count('{') <= before.count('}'):
                return 'Put the cursor into a function'
            line = before.rpartition('\n')[2]
            pad = re.match(r'\s*', line)[0]
            b.insert_at_cursor(('\n' + pad if line.strip() else '' if pad else '\t') + text.replace('\n', '\n' + (pad or '\t')) + '\n')
        else:
            now = self.text(form)
            made = re.findall(r'^(?:static )?(?:const )?\w+ \*?(\w+)\([^;]*\)(?:\s*\{.*)?$', text, re.M)
            if any(re.search(rf'^[^\n;#/]*\b{n}\s*\([^;\n]*\)[^;\n]*$', now, re.M) for n in made):
                return 'It is there already'
            heads = [l for l in re.findall(r'^#include .*$', text, re.M) if l not in now]
            body = re.sub(r'^#include .*\n+', '', text, flags=re.M)
            b.begin_user_action()
            if heads:
                last = max((n for n, l in enumerate(now.split('\n')) if l.startswith('#include')), default=-1)
                b.insert(b.get_iter_at_line(last + 1)[1], '\n'.join(heads) + '\n')
            at = b.get_line_count()
            b.insert(b.get_end_iter(), ('' if self.text(form).endswith('\n') else '\n') + '\n' + body + '\n')
            b.end_user_action()
            here, missing = {c['name']: c for c in f.controls}, []
            for name, event in re.findall(r'^void (\w+)_(\w+)\((?:Control|Form) ', body, re.M):   # and tied to what is on the form
                to = f.events if name == form and event in P.FORM_EVENTS else here[name]['events'] if name in here and event in P.KINDS[here[name]['kind']][3] else None
                if to is None:
                    missing.append(name)
                else:
                    to.setdefault(event, f'{name}_{event}')
            if form in self.canvases:
                self.canvases[form].changed()
            self.dirty(form), self.fill_grid()
            self.goto(self.project.code_path(form).name, at + 1)
            self.say('Inserted.' + (f' Not on this form: {", ".join(dict.fromkeys(missing))}.' if missing else ''))
            return 'Inserted'
        self.show_tab('code', form)
        return 'Inserted'

    def buffer(self, form):
        if form not in self.code:
            b = GtkSource.Buffer(language=GtkSource.LanguageManager.get_default().get_language('python3' if form.endswith('.py') else 'c-sharp' if form.endswith('.cs') or self.sharp(form) else 'c' if form.endswith(('.c', '.h')) or '.' not in form else 'json' if form.endswith('.json') else 'text'), style_scheme=self.scheme(), highlight_matching_brackets=True)
            b.begin_irreversible_action()
            b.set_text(self.project.code_path(form).read_text())
            b.end_irreversible_action()
            b.create_tag('error', underline=Pango.Underline.ERROR, underline_rgba=Gdk.RGBA(1, .35, .35, 1))
            b.create_tag('warning', underline=Pango.Underline.ERROR, underline_rgba=Gdk.RGBA(.9, .75, .3, 1))
            b.create_tag('fell', background_rgba=Gdk.RGBA(.55, .1, .1, 1))
            for n in self.project.breaks.get(form, []):
                if n <= b.get_line_count():
                    b.create_source_mark(None, 'break', b.get_iter_at_line(n - 1)[1])
            b.checks = 0
            b.on_typed = b.connect('changed', lambda b: self.typed(form, b))
            self.code[form] = b
        return self.code[form]

    def code_page(self, form):
        b = self.buffer(form)
        v = GtkSource.View(buffer=b, show_line_numbers=True, auto_indent=True, highlight_current_line=True, tab_width=4, insert_spaces_instead_of_tabs=False, smart_backspace=True, monospace=True, left_margin=8, top_margin=8, css_classes=['code'])
        made = self.project.made(form)
        if made:   # form1.c, from form1.cs: to look at
            v.set_editable(False)
        elif form.endswith(('.c', '.h', '.cs')) or '.' not in form:
            v.offers = hints.Offers(self, v, (hints.Sharp if form.endswith('.cs') or self.sharp(form) else hints.Known)(self.project))
        if form.endswith(('.c', '.cs')) and not made or '.' not in form:
            for kind, icon, shade, first in (('break', 'media-record-symbolic', None, 1), ('here', 'media-playback-start-symbolic', .27, 3), ('caller', 'go-next-symbolic', .17, 2)):
                look = GtkSource.MarkAttributes(icon_name=icon)
                if shade:
                    look.set_background(Gdk.RGBA(shade, shade, shade, 1))
                v.set_mark_attributes(kind, look, first)
            v.set_show_line_marks(True)
            v.connect('line-mark-activated', lambda v, i, *a: self.toggle_break(form, i.get_line() + 1))
            v.set_has_tooltip(True)
            v.connect('query-tooltip', lambda v, x, y, k, tip: self.tip_value(form, v, x, y, tip))
        v.set_smart_home_end(GtkSource.SmartHomeEndType.BEFORE)
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        page.view, page.bar = v, editing.Bar(self, v, made)
        v.hands = editing.Hands(self, v, form, made)
        page.append(page.bar), page.append(Gtk.ScrolledWindow(child=v, vexpand=True))
        return page

    def view(self, form):
        return self.pages['code', form].view

    def text(self, form):
        b = self.buffer(form)
        return b.get_text(b.get_start_iter(), b.get_end_iter(), True)

    def typed(self, form, b):
        self.dirty(form)
        b.remove_tag_by_name('fell', b.get_start_iter(), b.get_end_iter())
        b.checks += 1
        GLib.timeout_add(500, lambda n=b.checks: n == b.checks and self.check(form, b, n))

    def check(self, form, b, n):
        project, code = self.project, self.text(form)
        def work():
            found = project.check(form, code)
            GLib.idle_add(lambda: n == b.checks and project is self.project and self.mark(form, found))
        if form in project.forms:
            threading.Thread(target=work, daemon=True).start()

    def mark(self, form, found):
        b = self.buffer(form)
        b.wrong = [(line, col, text) for f, line, col, kind, text in found if f == self.project.code_path(form).name]
        for t in ('error', 'warning'):
            b.remove_tag_by_name(t, b.get_start_iter(), b.get_end_iter())
        for f, line, col, kind, text in found:
            if f == self.project.code_path(form).name and line:
                ok, a = b.get_iter_at_line_index(line - 1, max(0, col - 1))
                if not ok:
                    ok, a = b.get_iter_at_line(line - 1)
                e = a.copy()
                if not e.forward_word_end() or e.get_line() != a.get_line():
                    e = a.copy()
                    e.forward_to_line_end()
                if e.equal(a):
                    a.set_line_offset(0)
                b.apply_tag_by_name(kind, a, e)

    def dirty(self, form):
        self.unsaved.add(form)
        if p := self.pages.get(('code', form)):
            p.label.set_text(self.tab_name('code', form))

    def write_code(self):
        for n, b in self.code.items():
            if self.project.made(n):
                continue
            p, t = self.project.code_path(n), self.text(n)
            if not p.exists() or p.read_text() != t:
                p.write_text(t)

    def save(self):
        try:
            self.write_code()
            self.project.save()
        except OSError as e:
            self.tell('Could not save', str(e))
            return False
        self.unsaved.clear()
        for (what, n), p in self.pages.items():
            p.label.set_text(self.tab_name(what, n))
        self.say('Saved')
        return True

    def goto(self, file, line, fell=False):
        form = file.rpartition('.')[0]
        if form in self.project.forms and self.project.code_path(form).name != file:   # form1.c, opened to look at what form1.cs became
            form = file
        if form not in self.project.forms:
            form = file
            if not file.endswith(('.c', '.cs')) or not (self.project.folder / file).exists():
                return
        self.remember()
        self.show_tab('code', form)
        b, v = self.buffer(form), self.view(form)
        ok, a = b.get_iter_at_line(max(0, line - 1))
        e = a.copy()
        if not e.ends_line():
            e.forward_to_line_end()
        while a.get_char() in (' ', '\t') and a.compare(e) < 0:
            a.forward_char()
        b.place_cursor(a)
        if fell:
            b.apply_tag_by_name('fell', a, e)
        GLib.timeout_add(60, lambda: v.scroll_to_mark(b.get_insert(), .1, True, 0, .4))

    def wire(self, form, c, event):
        """Double click: the event's function, made when it is not there yet, and the cursor in it."""
        if event is None:
            kinds = P.FORM_EVENTS if c is None else P.KINDS[c['kind']][2 + 1]
            if not kinds:
                return self.say(f'A {P.KINDS[c["kind"]][0]} has no events.')
            event = kinds[0]
        events, who = (form.events, form.name) if c is None else (c['events'], c['name'])
        name = events.get(event) or f'{who}_{event}'
        events[event] = name
        if canvas := self.canvases.get(form.name):
            canvas.changed()
        if not (m := re.search(rf'\bvoid\s+{re.escape(name)}\s*\(', self.text(form.name))):
            b = self.buffer(form.name)
            b.insert(b.get_end_iter(), P.handler_stub(name, c is None, self.sharp(form.name)))
            m = re.search(rf'\bvoid\s+{re.escape(name)}\s*\(', self.text(form.name))
        at = self.text(form.name).count('\n', 0, m.start())
        self.goto(self.project.code_path(form.name).name, at + 3)
        self.fill_grid()

    # ---- toolbox and properties
    def tip_soon(self, row):
        """The mouse rests on a tool for a second: what it is for, and how it is used."""
        self.tip_away()
        def show():
            self.tip_timer = 0
            self.help_pages = getattr(self, 'help_pages', None) or {p.kind: p for p in H.read() if p.kind}
            words, code = H.tip(self.help_pages[row.kind])
            now = self.current()[1] if self.project else None
            as_sharp = now and self.sharp(now if now in self.project.forms else self.project.start) and sharp.in_sharp(code)
            code = as_sharp or code
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, css_classes=['tip'])
            text = Gtk.Label(xalign=0, wrap=True, max_width_chars=52)
            text.set_markup(H.marks(words, '<span font_family="monospace" foreground="#fff">%s</span>', '<b>%s</b>'))
            b = GtkSource.Buffer(language=GtkSource.LanguageManager.get_default().get_language('c-sharp' if as_sharp else 'c'), style_scheme=self.scheme(), highlight_matching_brackets=False)
            b.set_text(code.replace('\t', '    '))
            b.ensure_highlight(*b.get_bounds())
            code_ = Gtk.Label(xalign=0, css_classes=['code'])   # a text view would take the focus, and the pop-up would close
            code_.set_markup(b.get_markup(*b.get_bounds()))
            self.functions = getattr(self, 'functions', None) or H.tables()
            table = Gtk.Grid(column_spacing=18, row_spacing=2)
            for n, (name, says) in enumerate(H.names(self.help_pages[row.kind], *self.functions)):
                for col, (s, css) in enumerate(((html.escape(name), 'what'), (H.marks(says, '<span font_family="monospace" foreground="#fff">%s</span>', '<b>%s</b>'), 'says'))):
                    l = Gtk.Label(xalign=0, css_classes=[css], ellipsize=Pango.EllipsizeMode.END if col else Pango.EllipsizeMode.NONE, max_width_chars=44 if col else -1)
                    l.set_markup(s)
                    table.attach(l, col, n, 1, 1)
            for x in (Gtk.Label(label=P.KINDS[row.kind][0], xalign=0, css_classes=['name']), text, table, Gtk.Label(label='For example', xalign=0, css_classes=['dim']), code_,
                      Gtk.Label(label='Click it, then draw it on the form. Or drag it there, or double-click.   F1: more', xalign=0, css_classes=['dim'])):
                box.append(x)
            pop = self.tip = Gtk.Popover(child=box, autohide=False, has_arrow=False, position=Gtk.PositionType.RIGHT, can_target=False, can_focus=False)
            pop.kind = row.kind
            pop.set_parent(row), pop.popup()
            return False
        self.tip_timer = GLib.timeout_add(1000, show)

    def tip_away(self):
        if getattr(self, 'tip_timer', 0):
            GLib.source_remove(self.tip_timer)
        self.tip_timer, pop, self.tip = 0, getattr(self, 'tip', None), None
        if pop:
            pop.popdown(), pop.unparent()

    def tool_clicked(self, kind, n):
        self.tip_away()
        what, form = self.current()
        if n == 2 and what == 'design':
            self.pick_tool(None)
            self.canvases[form].place(kind)
        elif n == 1:
            self.pick_tool(kind)

    def pick_tool(self, kind):
        self.tool = kind
        row = next((r for r in self.rows(self.tools) if kind and getattr(r, 'kind', None) == kind), None)
        GLib.idle_add(lambda: (self.tools.select_row(row) if row and self.tool == kind else None if self.tool else self.tools.unselect_all()) and False)

    def canvas(self):
        what, form = self.current()
        return self.canvases.get(form) if what == 'design' else None

    def chosen(self, canvas):
        if canvas is self.canvas():
            self.fill_tray(canvas)
            self.fill_grid()

    def fill_tray(self, c):
        if not hasattr(c, 'tray'):
            return
        while k := c.tray.get_first_child():
            c.tray.remove(k)
        timers = [t['name'] for t in c.form.controls if t['kind'] in P.UNSEEN]
        c.tray.set_visible(bool(timers))
        for n in timers:
            b = Gtk.ToggleButton(label=n, active=n in c.sel, focus_on_click=False)
            g = Gtk.GestureClick(propagation_phase=Gtk.PropagationPhase.CAPTURE)
            g.connect('pressed', lambda g, k, x, y, n=n: (self.wire(c.form, c.form.control(n), None) if k == 2 else GLib.idle_add(lambda: c.choose([n]) and False)))
            b.add_controller(g)
            c.tray.append(b)

    def to_props(self):
        self.go('design')
        GLib.idle_add(lambda: self.grid.child_focus(Gtk.DirectionType.TAB_FORWARD) and False)

    def fill_grid(self):
        if self.filling:
            return
        self.filling = True
        GLib.idle_add(self.fill_grid_now)

    def fill_grid_now(self):
        self.filling = False
        while k := self.grid.get_first_child():
            self.grid.remove(k)
        self.edits = {}
        canvas = self.canvas()
        if not canvas:
            self.who.set_text('')
            return
        form, cs, row = canvas.form, canvas.chosen(), 0
        self.who.set_text('%s   %s' % ((form.name, 'Form') if not cs else (cs[0]['name'], P.KINDS[cs[0]['kind']][0]) if len(cs) == 1 else (f'{len(cs)} things', '')))
        def add(name, widget, key=None):
            nonlocal row
            self.grid.attach(Gtk.Label(label=name, xalign=0, valign=Gtk.Align.CENTER, width_chars=11), 0, row, 1, 1)
            widget.set_hexpand(True)
            self.grid.attach(widget, 1, row, 1, 1)
            self.edits[key or name] = widget
            row += 1
        if self.events_shown:
            for e in P.FORM_EVENTS if not cs else P.KINDS[cs[0]['kind']][3] if len(cs) == 1 else []:
                events = cs[0]['events'] if cs else form.events
                box, entry, go = Gtk.Box(spacing=3), self.entry(events.get(e, ''), lambda t, e=e, events=events: self.set_event(canvas, events, e, t)), Gtk.Button(label='code', tooltip_text='Write what happens')
                entry.set_hexpand(True), entry.set_placeholder_text('double-click to make')
                twice = Gtk.GestureClick(propagation_phase=Gtk.PropagationPhase.CAPTURE)
                twice.connect('pressed', lambda g, n, x, y, e=e: n == 2 and self.wire(form, cs[0] if cs else None, e))
                entry.add_controller(twice)
                go.connect('clicked', lambda b, e=e: self.wire(form, cs[0] if cs else None, e))
                box.append(entry), box.append(go)
                box.set_tooltip_text(H.WHEN_HERE.get((cs[0]['kind'] if cs else 'form', e), H.WHEN[e]).replace('`', ''))
                add(P.EVENTS[e], box)
            return
        if not cs:
            add('Text', self.entry(form.title, lambda t: self.set_form(canvas, t)))
            add('Size', Gtk.Label(label='%d × %d' % canvas.size, xalign=0))
            full = Gtk.CheckButton(active=bool(form.fullscreen), tooltip_text='No heading and no status bar')
            full.connect('toggled', lambda b: self.set_full(canvas, int(b.get_active())))
            add('Fullscreen', full)
            way = Gtk.DropDown.new_from_strings(list(P.WAYS.values()))
            way.set_tooltip_text('How the phone shows it. Auto: however it is held')
            way.set_selected(list(P.WAYS).index(form.orientation))
            way.connect('notify::selected', lambda d, _: self.set_way(canvas, orientation=list(P.WAYS)[d.get_selected()]))
            add('Orientation', way)
            turns = Gtk.CheckButton(active=bool(form.autorotate), tooltip_text='It turns with the phone. With an Orientation: only between the two ways of that kind')
            turns.connect('toggled', lambda b: self.set_way(canvas, autorotate=int(b.get_active())))
            add('Autorotate', turns)
            return
        if len(cs) == 1:
            add('(Name)', self.entry(cs[0]['name'], lambda t: self.rename(canvas, cs[0], t)))
        shared = [p for p in P.KINDS[cs[0]['kind']][2] if all(any(p[:3] == q[:3] for q in P.KINDS[c['kind']][2]) for c in cs)]
        for key, name, typ, usual in shared:
            v = form.get(cs[0], key)
            put = lambda v, key=key: self.set_prop(canvas, key, v)
            if typ == 'text':
                add(name, self.long_entry(v, put, True))
            elif typ == 'rows':
                add(name, self.long_entry('\n'.join(v), lambda t, key=key: self.set_prop(canvas, key, t.split('\n') if t else []), False))
            elif typ == 'int':
                add(name, self.entry(str(v), lambda t, put=put: self.number(t, put)))
            elif typ == 'bool':
                w = Gtk.CheckButton(active=bool(v))
                w.connect('toggled', lambda b, put=put: put(int(b.get_active())))
                add(name, w)
            elif typ == 'anchor':
                box = Gtk.Box(homogeneous=True, spacing=2)
                for side, sign in (('left', '←'), ('top', '↑'), ('right', '→'), ('bottom', '↓')):
                    t = Gtk.ToggleButton(label=sign, active=side in v.split(','), tooltip_text=f'keep the distance to the {side} edge on other screens')
                    t.side = side
                    t.connect('toggled', lambda t, put=put, box=box: put(','.join(b.side for b in self.rows(box) if b.get_active()) or 'none'))
                    box.append(t)
                add(name, box)
            elif typ == 'picture':
                names = ['', *[p.name for p in self.project.pictures()]]
                box, w, more = Gtk.Box(spacing=3), Gtk.DropDown.new_from_strings(['(none)', *names[1:]]), Gtk.Button(label='…', tooltip_text='A picture from this computer')
                w.set_hexpand(True), w.set_selected(names.index(v) if v in names else 0)
                w.connect('notify::selected', lambda w, p, put=put, names=names: put(names[w.get_selected()]))
                more.connect('clicked', lambda b, put=put: self.choose_picture(put))
                box.append(w), box.append(more)
                add(name, box)
            elif typ == 'only':
                names = ['', 'portrait', 'landscape']
                w = Gtk.DropDown.new_from_strings(['both', 'portrait only', 'landscape only'])
                w.set_selected(names.index(v) if v in names else 0)
                w.connect('notify::selected', lambda w, p, put=put, names=names: put(names[w.get_selected()]))
                add(name, w)
            else:
                names = ['left', 'center', 'right'] if typ == 'align' else P.FACES if typ == 'face' else ['(none)', *P.ICONS]
                w = Gtk.DropDown.new_from_strings(names)
                if typ == 'icon':
                    w.set_expression(Gtk.PropertyExpression.new(Gtk.StringObject, None, 'string')), w.set_enable_search(True)
                w.set_selected(names.index(v) if v in names else 0)
                w.connect('notify::selected', lambda w, p, put=put, names=names: put('' if names[w.get_selected()] == '(none)' else names[w.get_selected()]))
                add(name, w)
        if all(c['kind'] not in P.UNSEEN for c in cs):
            for i, name in enumerate(('X', 'Y', 'Width', 'Height')):
                add(name, self.entry(str(cs[0][canvas.way][i]), lambda t, i=i: self.number(t, lambda v: self.set_at(canvas, i, v))))

    def entry(self, text, done):
        e = Gtk.Entry(text=text, width_chars=8)
        e.last = text
        def put(*_):
            t = e.get_text()
            if t != e.last and e.get_root():
                e.last = t
                done(t)
        e.connect('activate', put)
        focus = Gtk.EventControllerFocus()
        focus.connect('leave', put)
        e.add_controller(focus)
        return e

    def long_entry(self, text, done, inline):
        """One line in the grid, and a button for more of them."""
        box, more = Gtk.Box(spacing=3), Gtk.MenuButton(label='…')
        show = lambda t: t.replace('\n', '\\n') if inline else f'({len(t.splitlines())} rows)'
        e = self.entry(show(text), lambda t: done(t.replace('\\n', '\n')))
        e.set_hexpand(True), e.set_editable(inline)
        pop, view = Gtk.Popover(), Gtk.TextView(left_margin=8, top_margin=8, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        view.get_buffer().set_text(text)
        pop.set_child(Gtk.ScrolledWindow(child=view, width_request=320, height_request=220))
        more.set_popover(pop)
        def closed(p):
            b = view.get_buffer()
            t = b.get_text(b.get_start_iter(), b.get_end_iter(), True)
            if t != text:
                done(t)
        pop.connect('closed', closed)
        box.append(e), box.append(more)
        box.entry, box.view, box.pop = e, view, pop
        return box

    def choose_picture(self, put):
        only = Gtk.FileFilter(name='Pictures')
        only.add_pixbuf_formats()
        d = Gtk.FileDialog(title='A picture for the app', default_filter=only)
        def chosen(d, r):
            try:
                put(self.project.add_picture(d.open_finish(r).get_path()))
            except GLib.Error as e:
                if not e.matches(Gtk.dialog_error_quark(), Gtk.DialogError.DISMISSED):
                    self.say(e.message)
                return
            self.fill_grid()
        d.open(self, None, chosen)

    def number(self, t, put):
        try:
            put(int(t))
        except ValueError:
            self.say(f'"{t}" is not a number')
            self.fill_grid()

    def set_prop(self, canvas, key, v):
        for c in canvas.chosen():
            c[key] = v
        canvas.changed()

    def set_at(self, canvas, i, v):
        for c in canvas.chosen():
            if c['kind'] not in P.UNSEEN:
                c[canvas.way][i] = max(v, 1) if i > 1 else v
        canvas.changed()

    def set_form(self, canvas, title):
        canvas.form.title = title
        canvas.changed()

    def set_full(self, canvas, on):
        canvas.form.fullscreen = on
        canvas.changed()

    def set_way(self, canvas, **what):
        for k, v in what.items():
            setattr(canvas.form, k, v)
        canvas.changed()

    def set_event(self, canvas, events, e, t):
        if t and (bad := P.name_problem(t)):
            self.say(bad)
            return self.fill_grid()
        events.pop(e, None) if not t else events.__setitem__(e, t)
        canvas.changed()

    def rename(self, canvas, c, new):
        form, old = canvas.form, c['name']
        if bad := P.name_problem(new, form.names() - {old}):
            self.say(bad)
            return self.fill_grid()
        c['name'] = new
        canvas.sel = [new]
        for n in self.project.forms:   # the code follows
            a, b = (old, new) if n == form.name else (f'{form.name}.{old}', f'{form.name}.{new}') if self.sharp(n) else (f'{form.name}_{old}', f'{form.name}_{new}')
            t = self.text(n)
            if (r := P.rename_in_code(t, a, b, self.kind(n))) != t:
                buf = self.buffer(n)
                buf.begin_user_action(), buf.delete(buf.get_start_iter(), buf.get_end_iter()), buf.insert(buf.get_start_iter(), r), buf.end_user_action()
        canvas.changed()

    def popup(self, widget, x, y, items):
        pop, box = Gtk.Popover(has_arrow=False, halign=Gtk.Align.START), Gtk.ListBox()
        for label, f in items:
            r = Gtk.ListBoxRow(child=Gtk.Label(label=label, xalign=0))
            r.run = f
            box.append(r)
        box.connect('row-activated', lambda l, r: (pop.popdown(), r.run()))
        pop.set_child(box), pop.set_parent(widget)
        pop.set_pointing_to(Gdk.Rectangle()) if False else None
        spot = Gdk.Rectangle()
        spot.x, spot.y, spot.width, spot.height = int(x), int(y), 1, 1
        pop.set_pointing_to(spot)
        pop.connect('closed', lambda p: GLib.idle_add(lambda: p.unparent() and False))
        pop.popup()

    def menu(self, c, x, y):
        one = c.chosen()
        self.popup(c, x, y, [('Help on this' if one else 'Help', self.help), ('View code', lambda: self.go('code'))] + ([('Write its event', lambda: self.wire(c.form, one[0], None))] if len(one) == 1 else []) +
                   ([('Bring to front', lambda: c.order(True)), ('Send to back', lambda: c.order(False)), ('Copy', c.copy), ('Delete', c.remove)] if one else []) + ([('Paste', c.paste)] if Shared.copied else []) + ([('Arrange landscape for me', c.arrange)] if c.way == 'wide' and c.form.land else []))

    # ---- building and running
    def output(self, text):
        b = self.out.get_buffer()
        b.insert(b.get_end_iter(), text)
        if b.get_line_count() > 5000:
            _, a = b.get_iter_at_line(b.get_line_count() - 4000)
            b.delete(b.get_start_iter(), a)
        GLib.idle_add(lambda: self.out.scroll_to_iter(b.get_end_iter(), 0, False, 0, 0) and False)

    def copy_errors(self, rows):
        self.get_clipboard().set('\n'.join(r.said for r in rows))
        self.say('The error is copied.' if len(rows) == 1 else f'{len(rows)} errors are copied.')

    def error_menu(self, x, y):
        r, all = self.errors.get_row_at_y(int(y)), []
        while o := self.errors.get_row_at_index(len(all)):
            all.append(o)
        if r:
            self.errors.select_row(r)
        if all:
            self.popup(self.errors, x, y, ([('Copy', lambda: self.copy_errors([r]))] if r else []) + ([('Copy all', lambda: self.copy_errors(all))] if len(all) > 1 or not r else []))

    def show_problems(self, found):
        for n, b in self.code.items():   # what was made anew while it is open
            if self.project and self.project.made(n) and (t := self.project.code_path(n).read_text()) != self.text(n):
                b.handler_block(b.on_typed), b.set_text(t), b.handler_unblock(b.on_typed)
        if self.project and self.project.sharps() and self.shown_files != self.project.others():
            self.fill_files()
        while r := self.errors.get_first_child():
            self.errors.remove(r)
        for f, line, col, kind, text in found:
            box = Gtk.Box(spacing=14)
            box.append(Gtk.Label(label=kind, xalign=0, width_chars=8, css_classes=[kind]))
            box.append(Gtk.Label(label=text, xalign=0, hexpand=True, wrap=True))
            box.append(Gtk.Label(label=f'{f}  {line}' if line else f, xalign=1, css_classes=['dim']))
            copy = Gtk.Button(label='Copy', focus_on_click=False, valign=Gtk.Align.CENTER)
            box.append(copy)
            r = Gtk.ListBoxRow(child=box)
            r.where, r.said = (f, line), (f'{f}, line {line}: ' if line else f'{f}: ' if f else '') + f'{kind}: {text}'
            copy.connect('clicked', lambda w, r=r: self.copy_errors([r]))
            self.errors.append(r)
        self.errors_label.set_text(f'Error list ({len(found)})' if found else 'Error list')
        if found:
            self.bottom.set_current_page(0)

    def build(self, then=None, debug=False):
        if self.busy or not self.save():
            return
        self.busy, project, began = True, self.project, time.time()
        self.enabled()
        self.say('Building…')
        self.out.get_buffer().set_text('')
        def work():
            try:
                r = project.build(debug=debug)
            except Exception as e:
                r = None, [('', 0, 0, 'error', f'{type(e).__name__}: {e}')], ''
            GLib.idle_add(done, r)
        def done(r):
            program, found, said = r
            self.busy = False
            self.enabled()
            if project is not self.project:
                return False
            self.output(said)
            self.show_problems(found)
            for n in self.code:
                self.mark(n, found)
            wrong = [f for f in found if f[3] == 'error']
            self.say(f'Built in {time.time() - began:.1f} s' if program else f'{len(wrong)} error' + 's' * (len(wrong) != 1) + ', not built')
            if program and then:
                then(program)
            elif wrong and wrong[0][1]:
                self.goto(wrong[0][0], wrong[0][1])
            return False
        threading.Thread(target=work, daemon=True).start()

    def start(self):
        if self.debug.d and self.debug.d.stopped:   # F5 on an app that stands still: on with it
            return self.debug.do('continue')
        self.stop()
        debug = bool(self.breaks())   # without a breakpoint it runs as it always did, at full speed
        self.build(lambda program: self.launch(program, debug), debug)

    def launch(self, program, debug=False):
        if self.where.get_selected():
            before = [w for w in Shared.windows() if w is not self and isinstance(w.run, PhoneRun)]
            self.run = PhoneRun(self, self.project, debug, [w.run for w in before])
            for w in before:
                w.run.stop()
                w.say(f'{self.project.name} took its place on the phone.')
            self.bottom.set_current_page(1)
            self.enabled()
            return self.say('Sending it to the phone…')
        self.run = RunWindow(self, program, self.project.name, debug)
        self.run.set_transient_for(None)
        self.run.present()
        self.bottom.set_current_page(1)
        self.enabled()
        self.say(f'{self.project.name} is running. Shift+F5 stops it, Escape is the back arrow.')

    # ---- the tile
    def publish(self):
        project = self.project
        w = Gtk.Window(title='Put on phone', transient_for=self, modal=True, resizable=False, css_classes=['studio'])
        out = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16, margin_top=20, margin_bottom=20, margin_start=20, margin_end=20)
        row, side = Gtk.Box(spacing=20), Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, css_classes=['grid'], width_request=260)
        tile, name, icons = TilePicture(), Gtk.Entry(text=project.tile or project.name, max_length=40), ['(none)', *P.ICONS]
        icon = Gtk.DropDown.new_from_strings(icons)
        icon.set_expression(Gtk.PropertyExpression.new(Gtk.StringObject, None, 'string')), icon.set_enable_search(True), icon.set_selected(icons.index(project.icon) if project.icon in icons else 0)
        note = Gtk.Label(xalign=0, wrap=True, max_width_chars=60, visible=False)
        go, off = Gtk.Button(label='Put it on the phone', css_classes=['start']), Gtk.Button(label='Take it off')
        back = Gtk.CheckButton(label='Goes on in the background', active=project.back == '1', margin_top=8, tooltip_text='It starts with the phone, and closing its card does not end it. For apps that wait for messages.')
        for x in (Gtk.Label(label="The tile's name", xalign=0), name, Gtk.Label(label='Its icon', xalign=0, margin_top=8), icon, back):
            side.append(x)
        ends = Gtk.Box(spacing=10)
        ends.append(go), ends.append(off)
        row.append(tile), row.append(side), out.append(row), out.append(note), out.append(ends), w.set_child(out)
        chosen = lambda: '' if not icon.get_selected() else icons[icon.get_selected()]
        words = lambda: ' '.join(name.get_text().split())
        def look(*_):
            tile.show_tile(words() or ' ', chosen())
            go.set_sensitive(bool(words()) and not self.busy), off.set_sensitive(not self.busy)
        def tell(text, bad=False):
            note.set_text(text), note.set_visible(True), note.set_css_classes(['error'] if bad else ['dim'])
        def act(*steps):
            project.tile, project.icon, project.back = words(), chosen(), '1' if back.get_active() else ''
            if not self.save():
                return
            self.busy = True
            self.enabled(), look()
            tell('Building and sending it…' if 'build' in steps else 'Taking it off…')
            def work():
                try:
                    if 'build' in steps:
                        program, found, said = project.build()
                        if not program:
                            GLib.idle_add(lambda: self.show_problems(found) and False)
                            raise Far.Away('Your code has errors. They are in the Error list.')
                    else:
                        project.headers(), project.translate()
                        (project.folder / 'build/app.gen.c').write_text(project.glue())
                    ssh = Far.way(lambda t: GLib.idle_add(tell, t))
                    Far.push(ssh, project)
                    p = Far.agent(ssh, project, *steps)
                    said = p.communicate()[0].decode(errors='replace').strip()
                    if p.returncode:
                        raise Far.Away(said.splitlines()[-1] if said else 'The phone does not answer.')
                    GLib.idle_add(done, f'"{project.tile}" is on your phone.' if 'publish' in steps else f'"{project.tile}" is off the phone. What it saved there is kept.', False)
                except (Far.Away, OSError) as e:
                    GLib.idle_add(done, str(e), True)
            threading.Thread(target=work, daemon=True).start()
        def done(text, bad):
            self.busy = False
            self.enabled()
            self.say(text)
            if w.get_visible():
                look(), tell(text, bad)
            return False
        name.connect('changed', look), icon.connect('notify::selected', look), name.connect('activate', lambda e: go.get_sensitive() and act('build', 'publish'))
        go.connect('clicked', lambda b: act('build', 'publish')), off.connect('clicked', lambda b: act('remove'))
        esc = Gtk.EventControllerKey()
        esc.connect('key-pressed', lambda c, v, *a: v == Gdk.KEY_Escape and (w.close() or True))
        w.add_controller(esc)
        w.connect('close-request', lambda w: (tile.viewer.stop(), False)[1])
        look()
        w.present()
        self.publishing = (w, name, icon, go, off, note)

    # ---- the whole app in one file
    def make_oap(self):
        project = self.project
        w = Gtk.Window(title='Make an O²RCA Application Package', transient_for=self, modal=True, resizable=False, css_classes=['studio'])
        out = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16, margin_top=20, margin_bottom=20, margin_start=20, margin_end=20)
        row, side = Gtk.Box(spacing=20), Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, css_classes=['grid'], width_request=320)
        tile, icons = TilePicture(), ['(none)', *P.ICONS]
        name, version, about = Gtk.Entry(text=project.tile or project.name, max_length=40), Gtk.Entry(text=project.version or '1.0', max_length=23), Gtk.Entry(text=project.about, max_length=200, placeholder_text='one or two sentences')
        by = Gtk.Entry(text=BY.read_text().strip() if BY.exists() else '', max_length=40, placeholder_text='any name you like, or nothing')
        icon = Gtk.DropDown.new_from_strings(icons)
        icon.set_expression(Gtk.PropertyExpression.new(Gtk.StringObject, None, 'string')), icon.set_enable_search(True), icon.set_selected(icons.index(project.icon) if project.icon in icons else 0)
        back = Gtk.CheckButton(label='Goes on in the background', active=project.back == '1', margin_top=8, tooltip_text='It starts with the phone, and closing its card does not end it. For apps that wait for messages.')
        ready = Gtk.CheckButton(label='The program', active=True, tooltip_text='Your phone builds it, so it has to be connected. Nobody sees your code.')
        source = Gtk.CheckButton(label='Its C code', group=ready, tooltip_text='Needs no phone now. The phone that installs it builds it, and everybody can read your code.')
        for label, x in (("The tile's name", name), ('Its icon', icon), ('Version', version), ('Made by', by), ('What it is', about)):
            side.append(Gtk.Label(label=label, xalign=0, margin_top=0 if x is name else 8)), side.append(x)
        for x in (back, Gtk.Label(label='What goes in', xalign=0, margin_top=8), ready, source):
            side.append(x)
        note, care = Gtk.Label(xalign=0, wrap=True, max_width_chars=60, visible=False), Gtk.Label(xalign=0, wrap=True, max_width_chars=60, visible=False, css_classes=['error'])
        ends, go, show = Gtk.Box(spacing=10), Gtk.Button(label='Make it', css_classes=['start']), Gtk.Button(label='Show the file', visible=False)
        ends.append(go), ends.append(show)
        row.append(tile), row.append(side), out.append(row)
        for x in (care, note, ends):
            out.append(x)
        w.set_child(out)
        chosen = lambda: '' if not icon.get_selected() else icons[icon.get_selected()]
        words = lambda e: ' '.join(e.get_text().split())
        made = []
        def look(*_):
            tile.show_tile(words(name) or ' ', chosen())
            wrong = oap.version_problem(words(version))
            go.set_sensitive(bool(words(name)) and not wrong and not self.busy)
            if wrong:
                tell(wrong, True)
            elif note.has_css_class('error') and note.get_text().startswith('A version'):
                note.set_visible(False)
        def tell(text, bad=False):
            note.set_text(text), note.set_visible(True), note.set_css_classes(['error'] if bad else ['dim'])
        def keep():
            project.tile, project.icon, project.back, project.version, project.about = words(name), chosen(), '1' if back.get_active() else '', words(version), words(about)
            BY.write_text(words(by) + '\n')
            return self.save()
        def ask(*_):
            if not keep():
                return
            d = Gtk.FileDialog(title='Where to', initial_name=oap.file_name(project))
            if folder := GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD):
                d.set_initial_folder(Gio.File.new_for_path(folder))
            def there(d, r):
                try:
                    act(Path(d.save_finish(r).get_path()))
                except GLib.Error:
                    pass
            d.save(w, None, there)
        def act(path):
            path = path if path.suffix == '.oap' else path.with_name(path.name + '.oap')
            with_code, whose = source.get_active(), words(by)
            self.busy = True
            self.enabled(), look(), show.set_visible(False), tell('Making it…')
            def work():
                try:
                    program, found, said = project.build()
                    if not program:
                        GLib.idle_add(lambda: self.show_problems(found) and False)
                        raise Far.Away('Your code has errors. They are in the Error list.')
                    inside = {'code': Far.code(project, files=False)} if with_code else {'program': Far.program(Far.way(lambda t: GLib.idle_add(tell, t)), project)}
                    size = oap.make(path, project, whose, **inside)
                    GLib.idle_add(done, f'{path.name} is made, {size / 1e6:.1f} MB. Copy it to a phone and tap it in Files.', False, path)
                except (Far.Away, oap.Not, OSError) as e:
                    GLib.idle_add(done, str(e), True, None)
            threading.Thread(target=work, daemon=True).start()
        def done(text, bad, path):
            self.busy = False
            self.enabled()
            self.say(text)
            made[:] = [path] if path else []
            if w.get_visible():
                look(), tell(text, bad), show.set_visible(bool(path))
            return False
        if found := oap.secrets_in(project):
            f, n = found[0]
            care.set_text(f'{f}, line {n}{" and others" if len(found) > 1 else ""}: that looks like a key or a password. Whoever has the file can read it out of the app, also without the code.'), care.set_visible(True)
        for e in (name, version):
            e.connect('changed', look)
        icon.connect('notify::selected', look), go.connect('clicked', ask)
        show.connect('clicked', lambda b: made and Gtk.FileLauncher.new(Gio.File.new_for_path(str(made[0]))).open_containing_folder(w, None, None))
        esc = Gtk.EventControllerKey()
        esc.connect('key-pressed', lambda c, v, *a: v == Gdk.KEY_Escape and (w.close() or True))
        w.add_controller(esc)
        w.connect('close-request', lambda w: (tile.viewer.stop(), False)[1])
        look()
        w.present()
        self.making = {'window': w, 'name': name, 'icon': icon, 'version': version, 'by': by, 'about': about, 'code': source, 'note': note, 'care': care, 'go': go, 'keep': keep, 'act': act}

    # ---- what is on the phone
    def open_folder(self):
        """The project in the file manager, as it is now."""
        if not self.project or not self.save():
            return
        def opened(launcher, result):
            try:
                launcher.launch_finish(result)
            except GLib.Error as e:
                self.say(f'The file manager did not open ({e.message}). The project is in {self.project.folder}')
        Gtk.FileLauncher.new(Gio.File.new_for_path(str(self.project.folder))).launch(self, None, opened)

    def phone_screen(self):
        """The phone, live, in a window of its own."""
        if not Shared.far_screen:
            Shared.far_screen = PhoneScreen(lambda: setattr(Shared, 'far_screen', None))
        Shared.far_screen.present()

    def phone_apps(self):
        w = Gtk.Window(title='Apps on the phone', transient_for=self, modal=True, default_width=560, default_height=460, css_classes=['studio'])
        box, rows, note = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin_top=18, margin_bottom=18, margin_start=18, margin_end=18), Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10), Gtk.Label(xalign=0, wrap=True, css_classes=['dim'])
        box.append(note), box.append(Gtk.ScrolledWindow(child=rows, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)), w.set_child(box)
        def far(words, done):   # over there, without holding the window up
            rows.set_sensitive(False)
            def work():
                try:
                    if words:
                        Far.apps(*words)
                    found, bad = Far.apps('list'), ''
                except (Far.Away, OSError, ValueError) as e:
                    found, bad = None, str(e)
                GLib.idle_add(lambda: fill(found, bad or done) and False)
            threading.Thread(target=work, daemon=True).start()
        def fill(found, text):
            rows.set_sensitive(True)
            note.set_text(text or ('' if found else 'None yet. Put on phone gives an app its tile.'))
            if found is None:
                return
            while x := rows.get_first_child():
                rows.remove(x)
            for a in found:
                rows.append(line(a))
        def line(a):
            one, row, sure = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8), Gtk.Box(spacing=10), Gtk.Box(spacing=8, visible=False, css_classes=['grid'])
            kept = f'{a["saved"] / 1e6:.1f} MB saved' if a['saved'] > 99999 else f'{(a["saved"] + 999) // 1000} KB saved' if a['saved'] > 0 else 'nothing saved' if not a['saved'] else 'may have saved something'
            row.append(Gtk.Label(label=a['name'], xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END)), row.append(Gtk.Label(label=kept + (', runs in the background' if a['back'] else ''), css_classes=['dim']))
            ask = Gtk.Button(label='Delete')
            ask.connect('clicked', lambda b: sure.set_visible(not sure.get_visible()))
            row.append(ask), one.append(row), one.append(sure)
            ways = [('Delete, keep what it saved', ('delete', a['id'])), ('Delete everything', ('delete', a['id'], 'saved'))] if a['saved'] else [('Yes, delete it', ('delete', a['id']))]
            for label, words in ways:
                b = Gtk.Button(label=label)
                b.connect('clicked', lambda b, words=words: (note.set_text('Deleting it…'), far(words, f'"{a["name"]}" is deleted from the phone.')))
                sure.append(b)
            no = Gtk.Button(label='No')
            no.connect('clicked', lambda b: sure.set_visible(False))
            sure.append(no)
            one.ask, one.sure, one.app = ask, sure, a
            return one
        esc = Gtk.EventControllerKey()
        esc.connect('key-pressed', lambda c, v, *a: v == Gdk.KEY_Escape and (w.close() or True))
        w.add_controller(esc)
        note.set_text('Asking the phone…')
        far(None, ''), w.present()
        self.on_phone = (w, rows, note)

    def stop(self):
        d, run = self.debug.d, self.run
        if run and run.app:
            run.app.stop()
            if d and d.stopped and run.program:   # it stands still and cannot say goodbye
                run.app.p.kill()
        if d:
            d.leave()

    # ---- breakpoints: a mark in the code, and it moves along with its line
    def breaks(self):
        """[(file, line)], from the open pages and, for the others, as they were last."""
        if not self.project:
            return []
        kept = self.project.breaks
        for form, b in self.code.items():
            lines = [i + 1 for i in range(b.get_line_count()) if b.get_source_marks_at_line(i, 'break')]
            kept[form] = lines
            if not lines:
                del kept[form]
        try:
            (self.project.folder / 'build').mkdir(exist_ok=True)
            (self.project.folder / 'build/breaks.json').write_text(json.dumps(kept))
        except OSError:
            pass
        return [(self.project.code_path(form).name, n) for form, lines in kept.items() for n in lines if form in self.project.forms or form.endswith(('.c', '.cs'))]

    def toggle_break(self, form=None, line=None):
        if form is None:
            page = self.tabs.get_nth_page(self.tabs.get_current_page()) if self.project else None
            if not page or page.what[0] != 'code':
                return
            form = page.what[1]
            b = self.buffer(form)
            line = b.get_iter_at_mark(b.get_insert()).get_line() + 1
        if form.endswith(('.py', '.h')) or ('.' in form and not form.endswith(('.c', '.cs'))) or self.project.made(form):
            return self.say(f'Put it into {form}s, where this comes from.' if self.project.made(form) else 'Breakpoints work in C and C# files.')
        b, file, d = self.buffer(form), self.project.code_path(form).name, self.debug.d
        a = b.get_iter_at_line(line - 1)[1]
        if marks := b.get_source_marks_at_line(line - 1, 'break'):
            for m in marks:
                b.delete_mark(m)
            if d:
                d.drop(file, line)
        else:
            b.create_source_mark(None, 'break', a)
            if d:
                d.add(file, line)
        self.breaks()
        if not d and self.run and self.run.app:
            self.say('It works from the next start on.')

    def held(self, window, pid):
        """The app stands at its very beginning and waits for the debugger."""
        sources = {p.name for p, _ in self.project.sources()} - {'app.gen.c', 'cs.gen.c'} | {p.name for p in self.project.sharps().values()}
        more = (self.breaks(), sources, self.debugger_said)
        self.debug.d = debugger.here(window.program, pid, *more) if window.program else debugger.there(window.ssh, self.project, *more)
        self.debug.show_note()

    def debugger_said(self, what, *more):
        if what == 'stopped':
            self.debug.stopped(*more)
            self.bottom.set_current_page(self.bottom.page_num(self.debug))
            self.present()
            self.say(self.debug.note.get_text())
        elif what == 'running':
            self.stands(None, 0), self.debug.clear(), self.debug.show_note()
        elif what == 'moved':
            file, line, real = more
            b = self.buffer(file[:-2] if file[:-2] in self.project.forms else file)
            for m in b.get_source_marks_at_line(line - 1, 'break'):
                b.delete_mark(m)
            if real and not b.get_source_marks_at_line(real - 1, 'break'):
                b.create_source_mark(None, 'break', b.get_iter_at_line(real - 1)[1])
            if not real:
                self.say(f'{file}, line {line}: there is nothing to stop at.')
        elif what == 'failed':
            self.say(more[0]), self.output(more[0] + '\n')
        elif what == 'ended':
            self.stands(None, 0)
            self.debug.d = None
            self.debug.clear(), self.debug.show_note()

    def stands(self, file, line, top=True):
        """The arrow at the line where it stands, or none."""
        for b in self.code.values():
            for kind in ('here', 'caller'):
                b.remove_source_marks(b.get_start_iter(), b.get_end_iter(), kind)
        if file:
            form = file[:-2] if file[:-2] in self.project.forms else file
            self.goto(file, line)
            if form in self.code:
                b = self.code[form]
                b.create_source_mark(None, 'here' if top else 'caller', b.get_iter_at_line(max(0, line - 1))[1])

    def tip_value(self, form, v, x, y, tip):
        """The mouse over a name while the app stands still: what is in it."""
        if not self.debug.values:
            return self.tip_here(form, v, x, y, tip)
        ok, a = v.get_iter_at_location(*v.window_to_buffer_coords(Gtk.TextWindowType.WIDGET, int(x), int(y)))
        if not ok:
            return False
        e = a.copy()
        while (e.get_char().isalnum() or e.get_char() == '_') and e.forward_char():
            pass
        while a.backward_char():
            if not (a.get_char().isalnum() or a.get_char() == '_'):
                a.forward_char()
                break
        value = self.debug.values.get(a.get_text(e))
        if value is None:
            return False
        tip.set_text(f'{a.get_text(e)} = {value}')
        return True

    def heard(self, window, text):
        """What the app printed, without the lines that are for Studio."""
        if m := re.search(r'^o2-late\b', text, re.M):
            self.say('Your app has not answered for 5 seconds. Where it is stuck is in Crash reports.')
        if m := re.search(r'^o2-hold (\d+)$', text, re.M):
            self.held(window, int(m[1]))
        if re.search(r'^o2-report ', text, re.M):
            window.reported = True
            self.reports.look(window.log, show=True)
        return re.sub(r'^o2-(fell|late|running|report|killed|hold)\b.*\n?', '', text, flags=re.M)

    def run_ended(self, window, code, asked):
        if self.run is window:
            self.run = None
            if self.debug.d:
                self.debug.d.leave()
        self.enabled()
        fell = P.crash_line(window.log, self.project.folder) if self.project else None
        if 'o2-killed\n' in window.log and not asked:
            self.show_problems([('', 0, 0, 'error', 'The phone ended your app. Most likely it took more memory than one app may have, 1 GB.')])
        if fell and not asked:
            file, line, what = fell
            self.show_problems([(file, line, 0, 'error', f'Your app stopped: it {what}')])
            self.say(f'Your app stopped: it {what}' + (f' ({file}, line {line})' if file else ''))
            if file:
                self.goto(file, line, True)
            if getattr(window, 'reported', False):
                self.bottom.set_current_page(self.bottom.page_num(self.reports))
        else:
            self.say('The app has ended.' if code == 0 or asked else f'The app has ended with {code}.')

    def leave(self, *_):
        if self.project and not self.save():
            return True
        self.keep_desk()
        self.stop()
        for c in self.canvases.values():
            c.viewer.stop()
        Shared.keep(but=self)
        if Shared.far_screen and Shared.windows() in ([self], []):
            Shared.far_screen.close()
        return False

    def quit(self):
        """All windows at once; the next start brings all of them back."""
        all = Shared.windows()
        folders = [str(w.project.folder) for w in reversed(all) if w.project]
        for w in all:
            if w.leave():   # it could not be saved: this window stays, and says why
                return w.present()
            w.destroy()
        if folders:
            LAST.write_text('\n'.join(folders))


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id='o2rca.studio', flags=Gio.ApplicationFlags.HANDLES_OPEN)

    @property
    def window(self):
        return next(iter(Shared.windows()), None)

    def do_startup(self):
        Gtk.Application.do_startup(self)
        GtkSource.init()
        Gtk.Settings.get_default().set_property('gtk-application-prefer-dark-theme', True)
        css = Gtk.CssProvider()
        css.load_from_path(str(P.HERE / 'style.css'))
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)   # above the desktop's own gtk.css: half of its colours and half of ours cannot be read
        Gtk.IconTheme.get_for_display(Gdk.Display.get_default()).add_search_path(str(P.HERE / 'icons'))   # our icon, wherever the Studio lies
        P.runtime()

    def show(self, *folders):
        w = self.window or Studio(self)
        w.present()
        for f in folders:
            w.bring(Path(f))

    def do_activate(self):
        last = [f for f in LAST.read_text().splitlines() if f and (Path(f) / 'app.o2app').exists()] if LAST.exists() and not self.window else []
        self.show(*last)

    def do_open(self, files, n, hint):
        self.show(*(p if p.is_dir() else p.parent for p in (Path(f.get_path()) for f in files)))


if __name__ == '__main__':
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    sys.exit(App().run(sys.argv))

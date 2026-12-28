"""The phone's screen in a window of Studio: seen as it happens, the mouse as a finger, the keyboard as its keyboard."""
import os, struct, subprocess, threading, time
from gi.repository import Gdk, GLib, Graphene, Gtk
import phone as Far
import project as P
try:
    import gi
    gi.require_version('Gst', '1.0')
    from gi.repository import Gst
    Gst.init(None)
except (ImportError, ValueError):
    Gst = None

PANEL = 1440, 2960   # until the phone says
BUILD = 'gcc -O2 -w %s live.c.new -x none -o live.new -lEGL -lGLESv2 -lgbm -lm'
POWER, LOUDER, QUIETER = 116, 115, 114


class Live:
    """live.c on the phone, over ssh. Its words and its film come back; what is done here goes there."""
    def __init__(self, said, film, flags=''):
        self.said, self.film, self.flags, self.p, self.over = said, film, flags, None, False
        self.lock = threading.Lock()
        threading.Thread(target=self.work, daemon=True).start()

    def work(self):
        why = ''
        try:
            source = (P.HERE / 'live/live.c').read_bytes()
            there = f'{Far.ROOM}/live{"-try" if self.flags else ""}'
            far = (f'mkdir -p {there} && cd {there} && head -c {len(source)} > live.c.new && '
                   f'{{ cmp -s live.c live.c.new && [ -x live ] || {{ {BUILD % (self.flags + " -x c")} && mv live.new live && mv live.c.new live.c; }}; }} && exec ./live')
            ssh = Far.way(lambda t: GLib.idle_add(self.tell, t))
            with self.lock:
                if self.over:
                    return
                self.p = subprocess.Popen([*ssh, far], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.p.stdin.write(source)
            self.p.stdin.flush()
            while (head := self.p.stdout.read(8)) and len(head) == 8:
                n, what = struct.unpack('<II', head)
                piece = self.p.stdout.read(n)
                if what:
                    self.film(piece)
                else:
                    GLib.idle_add(self.tell, piece.decode(errors='replace'))
            why = '' if self.over else self.p.stderr.read().decode(errors='replace').strip().split('\n')[-1]
        except (Far.Away, OSError) as e:
            why = str(e)
        if not self.over:
            GLib.idle_add(self.tell, 'end ' + why)

    def tell(self, words):
        if not self.over:
            self.said(words)

    def send(self, line):
        if self.p and not self.over:
            try:
                self.p.stdin.write(line.encode() + b'\n')
                self.p.stdin.flush()
            except OSError:
                pass

    def stop(self):
        with self.lock:
            self.over = True
        if self.p:
            try:
                self.p.stdin.close()   # it lets go of everything and leaves
            except OSError:
                pass
            GLib.timeout_add(1500, lambda: self.p.poll() is None and self.p.kill())


class Film:
    """H.264 in, a picture for the window out."""
    READERS = 'openh264dec', 'avdec_h264', 'vah264dec', 'nvh264dec', 'v4l2h264dec'

    def __init__(self, changed):
        reader = next((r for r in self.READERS if Gst and Gst.ElementFactory.find(r)), None)
        self.why = '' if Gst else 'GStreamer for Python is not installed on this PC.'
        self.line, self.paintable = None, None
        if Gst and not (reader and Gst.ElementFactory.find('gtk4paintablesink')):
            self.why = 'This PC has no reader for H.264 film (GStreamer: openh264 and the GTK 4 sink).'
        if self.why:
            return
        self.line = Gst.parse_launch(f'appsrc name=in is-live=true format=time do-timestamp=true caps=video/x-h264,stream-format=byte-stream,alignment=au ! h264parse ! {reader} ! '
                                     'queue max-size-buffers=2 leaky=downstream ! videoconvert ! gtk4paintablesink name=out sync=false')
        self.way_in, self.paintable = self.line.get_by_name('in'), self.line.get_by_name('out').props.paintable
        self.paintable.connect('invalidate-contents', lambda p: changed())
        self.line.set_state(Gst.State.PLAYING)

    def feed(self, piece):
        self.way_in.emit('push-buffer', Gst.Buffer.new_wrapped(piece))

    def stop(self):
        if self.line:
            self.line.set_state(Gst.State.NULL)


class Panel(Gtk.Widget):
    """The picture, upright however the phone is held; the mouse on it is a finger, with Ctrl two."""
    def __init__(self, send):
        super().__init__(focusable=True, hexpand=True, vexpand=True)
        self.send, self.film, self.words, self.turn, self.size, self.live = send, None, 'Looking for the phone…', 0, PANEL, False
        self.at, self.down, self.two, self.rolled, self.rolling = (0, 0), False, False, 0, 0
        click = Gtk.GestureClick(button=1)
        click.connect('pressed', self.pressed)
        click.connect('released', lambda g, n, x, y: self.lift())
        click.connect('cancel', lambda g, s: self.lift())
        move = Gtk.EventControllerMotion()
        move.connect('enter', lambda c, x, y: self.moved(x, y))
        move.connect('motion', lambda c, x, y: self.moved(x, y))
        wheel = Gtk.EventControllerScroll(flags=Gtk.EventControllerScrollFlags.VERTICAL)
        wheel.connect('scroll', self.wheel)
        for c in (click, move, wheel):
            self.add_controller(c)

    def do_measure(self, way, other):
        return 100, 100, -1, -1

    def shape(self):
        return self.size[::-1] if self.turn & 1 else self.size

    def box(self):
        w, h, (fw, fh) = self.get_width(), self.get_height(), self.shape()
        s = min(w / fw, h / fh) or 1
        return (w - fw * s) / 2, (h - fh * s) / 2, fw * s, fh * s

    def do_snapshot(self, snap):
        x, y, w, h = self.box()
        if self.live and self.film and self.film.paintable:
            long, short = max(w, h), min(w, h)   # the film has the panel lying on its left side
            snap.save()
            snap.translate(self.spot(x + w / 2, y + h / 2))
            snap.rotate(90 * (1 - self.turn))
            snap.translate(self.spot(-long / 2, -short / 2))
            self.film.paintable.snapshot(snap, long, short)
            snap.restore()
        if self.words:
            snap.append_color(Gdk.RGBA(0, 0, 0, .8 if self.live else 0), Graphene.Rect().init(x, y, w, h))
            say = self.create_pango_layout(self.words)
            say.set_width(int(min(w - 40, 420) * 1024)), say.set_alignment(1)
            a, b = say.get_pixel_size()
            snap.save()
            snap.translate(self.spot(x + (w - min(w - 40, 420)) / 2, y + (h - b) / 2))
            snap.append_layout(say, Gdk.RGBA(1, 1, 1, 1))
            snap.restore()

    @staticmethod
    def spot(x, y):
        return Graphene.Point().init(x, y)

    def point(self, x, y):
        """A place in the window, as 0 to 65535 across the panel as it is built in."""
        bx, by, w, h = self.box()
        a, b = min(1, max(0, (x - bx) / w)), min(1, max(0, (y - by) / h))
        a, b = ((a, b), (1 - b, a), (1 - a, 1 - b), (b, 1 - a))[self.turn & 3]
        return int(a * 65535), int(b * 65535)

    def across(self, x, y):   # the second finger: over the middle of the screen from the first
        return self.get_width() - x, self.get_height() - y

    def pressed(self, g, n, x, y):
        self.grab_focus()
        if self.words == DARK:
            self.send(f'key {POWER} 1'), self.send(f'key {POWER} 0')
            return
        self.stop_roll()
        self.at, self.down = (x, y), True
        self.send('down %d %d' % self.point(x, y))
        if g.get_current_event_state() & Gdk.ModifierType.CONTROL_MASK:
            self.two = True
            self.send('two %d %d' % self.point(*self.across(x, y)))

    def moved(self, x, y):
        self.at = x, y
        if self.down:
            self.send('move %d %d' % self.point(x, y))
            if self.two:
                self.send('two %d %d' % self.point(*self.across(x, y)))

    def lift(self):
        if self.down:
            self.send('up')
        self.down = self.two = False

    # ---- the wheel is a finger that pulls
    def wheel(self, c, dx, dy):
        if self.down or self.words:
            return True
        x, y = self.at
        if not self.rolling:
            self.rolled = 0
            self.send('down %d %d' % self.point(x, y))
        else:
            GLib.source_remove(self.rolling)
        bx, by, w, h = self.box()
        was = self.rolled
        self.rolled = min(by + h - 4 - y, max(by + 4 - y, self.rolled - dy * h * .055))
        for i in range(1, 4):
            self.send('move %d %d' % self.point(x, y + was + (self.rolled - was) * i / 3))
        self.rolling = GLib.timeout_add(30 if abs(self.rolled - was) < 1 else 110, self.stop_roll)
        return True

    def stop_roll(self):
        if self.rolling:
            self.rolling = 0
            self.send('up')
        return False


DARK = "The phone's screen is off.\nClick to wake it."


class PhoneScreen(Gtk.Window):
    def __init__(self, gone=lambda: None, flags=''):
        super().__init__(title="The phone's screen", default_width=432, default_height=936, css_classes=['phone'], icon_name='o2rca-studio')
        self.gone, self.rate, self.back = gone, '', {}
        self.panel = Panel(self.send)
        self.set_child(self.panel)
        bar = Gtk.HeaderBar()
        for icon, code, tip in (('system-shutdown-symbolic', POWER, 'The Power button. Hold it as you would there'), ('audio-volume-low-symbolic', QUIETER, 'Volume down'), ('audio-volume-high-symbolic', LOUDER, 'Volume up')):
            b, hold = Gtk.Button(icon_name=icon, tooltip_text=tip, focus_on_click=False), Gtk.GestureClick(button=1, propagation_phase=Gtk.PropagationPhase.CAPTURE)
            hold.connect('pressed', lambda g, n, x, y, c=code: self.send(f'key {c} 1'))
            for end in ('released', 'cancel'):
                hold.connect(end, lambda *a, c=code: self.send(f'key {c} 0'))
            b.add_controller(hold)
            bar.pack_start(b)
        self.set_titlebar(bar)
        keys = Gtk.EventControllerKey()
        keys.connect('key-pressed', self.key)
        self.add_controller(keys)
        self.film = self.panel.film = Film(self.panel.queue_draw)
        self.live = None
        if self.film.why:
            self.show_words(self.film.why)
        else:
            self.live = Live(self.said, self.film.feed, flags)
        self.connect('close-request', self.leave)

    def send(self, line):
        if self.live:
            self.live.send(line)

    def show_words(self, words):
        self.panel.words = words
        self.panel.queue_draw()

    def said(self, words):
        what, _, rest = words.partition(' ')
        if what == 'size':
            self.panel.size = tuple(map(int, rest.split()))
        elif what == 'turn':
            was, self.panel.turn = self.panel.turn & 1, int(rest)
            if was != self.panel.turn & 1:
                self.set_default_size(*((1000, 530) if self.panel.turn & 1 else (432, 936)))
        elif what == 'dark':
            self.show_words(DARK)
        elif what == 'rate':
            self.rate = rest
        elif what == 'pong':
            self.back[rest] = time.monotonic()
        elif what in ('no', 'end'):
            if what == 'no' or not self.panel.words.startswith('The phone:'):
                self.show_words(('The phone: ' if what == 'no' else '') + (rest or 'The phone has ended it.'))
        if what in ('size', 'lit', 'front'):
            self.panel.live = True
            if self.panel.words in (DARK, 'Looking for the phone…'):
                self.panel.words = ''
        self.panel.queue_resize()

    def key(self, c, val, code, state):
        name = Gdk.keyval_name(val) or ''
        if state & Gdk.ModifierType.CONTROL_MASK:
            if name.lower() == 'v':
                self.get_clipboard().read_text_async(None, self.pasted)
                return True
            return False
        if name in ('Return', 'KP_Enter', 'BackSpace'):
            self.send('type \\' + ('b' if name == 'BackSpace' else 'n'))
        elif (u := Gdk.keyval_to_unicode(val)) >= 32 and u != 127:
            self.type(chr(u))
        else:
            return False
        return True

    def type(self, text):
        self.send('type ' + text.replace('\\', '\\\\').replace('\r', '').replace('\n', '\\n'))

    def pasted(self, board, r):
        try:
            text = board.read_text_finish(r)
        except GLib.Error:
            return
        for i in range(0, len(text or ''), 1000):
            self.type(text[i:i + 1000])

    def leave(self, *_):
        if self.live:
            self.live.stop()
        self.film.stop()
        self.gone()
        return False

"""O²RCA Studio without its windows: forms as text, the C around them, building an app."""
import hashlib, copy, functools, json, os, re, secrets, shutil, subprocess
from pathlib import Path
import names

HERE = Path(__file__).resolve().parent
RUNTIME, FONTS, BUILD = HERE / 'runtime', HERE / 'fonts', HERE / 'build'
WIDE, HIGH = 1080, 2162
LAND = 2339, 1080   # the same phone, held sideways
ICONS = (RUNTIME / 'shell/icons.txt').read_text().split()
FACES = 'calm closed curious focused happy smug bored surprised singing angry'.split()   # Orcinus'

# property: (name in the file, what the grid calls it, type, usual value)
T, SIZE, SHADE = ('text', 'Text', 'text', ''), ('fontsize', 'FontSize', 'int', 5), ('shade', 'Brightness', 'int', 255)
ENABLED, VISIBLE = ('enabled', 'Enabled', 'bool', 1), ('visible', 'Visible', 'bool', 1)
ANCHOR = ('anchor', 'Anchor', 'anchor', 'left,top')
ICON, FILLED, HEAD = ('icon', 'Icon', 'icon', ''), ('filled', 'Filled', 'bool', 0), ('heading', 'HeadingFont', 'bool', 0)
LETTERS = ('letterwidth', 'LetterWidth', 'int', 100)   # of the heading font
MIN, MAX, VALUE = ('min', 'Minimum', 'int', 0), ('max', 'Maximum', 'int', 100), ('value', 'Value', 'int', 0)
SUB, BIG, ON = ('sub', 'SmallText', 'text', ''), ('fontsize', 'FontSize', 'int', 6), ('checked', 'Checked', 'bool', 0)
ROWS, PICKED = ('rows', 'Items', 'rows', []), ('selected', 'Selected', 'int', -1)
KINDS = {   # kind: (toolbox name, size when dropped, properties, events; the first is the double-click one)
    'label': ('Label', (500, 46), [T, SIZE, HEAD, LETTERS, ('align', 'TextAlign', 'align', 'left'), SHADE, ANCHOR, VISIBLE], ['click', 'hold']),
    'button': ('Button', (470, 132), [T, ICON, FILLED, SIZE, SHADE, ANCHOR, ENABLED, VISIBLE], ['click', 'hold', 'twice', 'press', 'release']),
    'tile': ('Tile', (477, 300), [T, ICON, FILLED, ('fontsize', 'FontSize', 'int', 6), HEAD, LETTERS, SHADE, ANCHOR, ENABLED, VISIBLE], ['click', 'hold', 'twice', 'press', 'release']),
    'switch': ('Switch', (970, 110), [T, ('checked', 'Checked', 'bool', 0), SIZE, SHADE, ANCHOR, ENABLED, VISIBLE], ['changed', 'hold']),
    'slider': ('Slider', (970, 100), [VALUE, MIN, MAX, SHADE, ANCHOR, ENABLED, VISIBLE], ['changed', 'press', 'release']),
    'textbox': ('TextBox', (970, 110), [T, ('hint', 'Hint', 'text', ''), ICON, ('multiline', 'Multiline', 'bool', 0), ('password', 'Password', 'bool', 0), SIZE, SHADE, ANCHOR, ENABLED, VISIBLE], ['changed', 'enter', 'focus', 'leave']),
    'list': ('ListBox', (970, 624), [('rows', 'Items', 'rows', []), ('filled', 'Background', 'bool', 0), SIZE, SHADE, ANCHOR, ENABLED, VISIBLE], ['changed', 'hold', 'twice', 'scrolled', 'end']),
    'progress': ('ProgressBar', (970, 60), [VALUE, MIN, MAX, SHADE, ANCHOR, VISIBLE], ['click', 'hold']),
    'canvas': ('Canvas', (970, 600), [ANCHOR, ENABLED, VISIBLE], ['paint', 'touch', 'pinch', 'hold', 'twice']),
    'activity': ('MediaActivity', (0, 0), [('text', 'Title', 'text', ''), ('sub', 'Artist', 'text', ''), ('picture', 'Cover', 'picture', ''), ('max', 'Seconds', 'int', 0), ('hint', 'Buttons', 'text', 'play'), ('enabled', 'Enabled', 'bool', 1)], ['click', 'changed']),
    'call': ('CallActivity', (0, 0), [('text', 'Caller', 'text', ''), ('sub', 'Line', 'text', ''), ('picture', 'Face', 'picture', ''), ('hint', 'Buttons', 'text', 'mute hold'), ('enabled', 'Enabled', 'bool', 1)], ['changed', 'click']),
    'timer': ('Timer', (0, 0), [('interval', 'Interval', 'int', 1000), ENABLED], ['tick']),
    # what the shell's own pages are made of
    'row': ('Row', (970, 142), [T, SUB, ICON, BIG, HEAD, LETTERS, SHADE, ANCHOR, ENABLED, VISIBLE], ['click', 'hold', 'twice', 'press', 'release']),
    'round': ('RoundButton', (150, 150), [ICON, FILLED, SHADE, ANCHOR, ENABLED, VISIBLE], ['click', 'hold', 'twice', 'press', 'release']),
    'toggle': ('ToggleTile', (312, 200), [T, SUB, ICON, ON, SIZE, SHADE, ANCHOR, ENABLED, VISIBLE], ['changed', 'hold']),
    'check': ('CheckBox', (970, 90), [T, ON, SIZE, SHADE, ANCHOR, ENABLED, VISIBLE], ['changed', 'hold']),
    'radio': ('RadioList', (970, 312), [ROWS, PICKED, SIZE, SHADE, ANCHOR, ENABLED, VISIBLE], ['changed']),
    'tabs': ('Tabs', (970, 90), [ROWS, ('selected', 'Selected', 'int', 0), SIZE, SHADE, ANCHOR, ENABLED, VISIBLE], ['changed', 'click']),
    'choice': ('DropDown', (970, 110), [ROWS, PICKED, ('text', 'Text', 'text', ''), BIG, SHADE, ANCHOR, ENABLED, VISIBLE], ['changed', 'open', 'shut']),
    'stepper': ('NumberBox', (470, 120), [('text', 'Text', 'text', ''), VALUE, MIN, MAX, ('step', 'Step', 'int', 1), SHADE, ANCHOR, ENABLED, VISIBLE], ['changed']),
    'keypad': ('Keypad', (970, 900), [('pin', 'ForCodes', 'bool', 0), ('letters', 'Letters', 'bool', 0), ('text', 'DoneText', 'text', ''), SHADE, ANCHOR, ENABLED, VISIBLE], ['click', 'hold', 'press', 'release']),
    'pindots': ('CodeDots', (560, 40), [VALUE, ('max', 'Maximum', 'int', 8), SHADE, ANCHOR, VISIBLE], []),
    'blocks': ('LevelBlocks', (970, 110), [VALUE, MIN, MAX, ICON, SHADE, ANCHOR, ENABLED, VISIBLE], ['changed', 'press', 'release']),
    'colour': ('ColourPicker', (970, 390), [VALUE, ANCHOR, ENABLED, VISIBLE], ['changed', 'press', 'release']),
    'grid': ('TileGrid', (970, 970), [ROWS, ('columns', 'Columns', 'int', 2), BIG, HEAD, LETTERS, SHADE, ANCHOR, ENABLED, VISIBLE], ['changed', 'hold', 'twice', 'scrolled', 'end']),
    'fact': ('BigNumber', (470, 130), [T, ('unit', 'Unit', 'text', ''), SUB, ('fontsize', 'FontSize', 'int', 10), SHADE, ANCHOR, VISIBLE], ['click', 'hold']),
    'ring': ('Ring', (330, 330), [VALUE, MIN, MAX, ('text', 'Text', 'text', ''), SUB, ('fontsize', 'FontSize', 'int', 10), SHADE, ANCHOR, VISIBLE], ['click', 'hold']),
    'chart': ('LineChart', (970, 420), [MIN, MAX, SHADE, ANCHOR, VISIBLE], ['click', 'hold']),
    'bars': ('BarChart', (970, 420), [MAX, SHADE, ANCHOR, ENABLED, VISIBLE], ['changed', 'hold']),
    'signal': ('Signal', (72, 60), [VALUE, MIN, MAX, SHADE, ANCHOR, VISIBLE], ['click', 'hold']),
    'battery': ('Battery', (120, 60), [VALUE, ('checked', 'Charging', 'bool', 0), SHADE, ANCHOR, VISIBLE], ['click', 'hold']),
    'badge': ('Badge', (80, 48), [T, ('fontsize', 'FontSize', 'int', 4), ('align', 'TextAlign', 'align', 'left'), SHADE, ANCHOR, VISIBLE], ['click', 'hold']),
    'orcinus': ('Orcinus', (970, 420), [('text', 'Says', 'text', ''), ('face', 'Face', 'face', 'calm'), ('checked', 'Clicks', 'bool', 1), ('filled', 'LineBelow', 'bool', 1), ('fontsize', 'FontSize', 'int', 7), SHADE, ANCHOR, ENABLED, VISIBLE], ['click', 'changed', 'hold']),
    'icon': ('Icon', (110, 110), [ICON, SHADE, ANCHOR, ENABLED, VISIBLE], ['click', 'hold', 'twice', 'press', 'release']),
    'picture': ('Picture', (470, 470), [('picture', 'Picture', 'picture', ''), ('filled', 'CutToFill', 'bool', 0), ANCHOR, ENABLED, VISIBLE], ['click', 'hold', 'twice', 'press', 'release']),
    'face': ('Face', (128, 128), [T, ('picture', 'Picture', 'picture', ''), ANCHOR, ENABLED, VISIBLE], ['click', 'hold', 'twice', 'press', 'release']),
    'card': ('Card', (970, 420), [T, BIG, HEAD, LETTERS, SHADE, ANCHOR, VISIBLE], ['click', 'hold']),
    'line': ('Line', (970, 2), [('shade', 'Brightness', 'int', 255), ANCHOR, VISIBLE], []),
    'seek': ('SeekBar', (970, 130), [VALUE, ('max', 'Seconds', 'int', 100), SHADE, ANCHOR, ENABLED, VISIBLE], ['changed', 'press', 'release']),
    'media': ('MediaButtons', (700, 180), [('checked', 'Playing', 'bool', 0), SHADE, ANCHOR, ENABLED, VISIBLE], ['click', 'hold']),
    'wave': ('SoundWave', (970, 130), [SHADE, ANCHOR, VISIBLE], ['click', 'hold']),
    'drawlist': ('DrawList', (970, 900), [('interval', 'RowHeight', 'int', 130), ('stay', 'StayAtEnd', 'bool', 0), ANCHOR, ENABLED, VISIBLE], ['paint', 'changed', 'measure', 'hold', 'twice', 'scrolled', 'end']),
    'lyrics': ('Lyrics', (970, 800), [ROWS, ('selected', 'Selected', 'int', -1), ('fontsize', 'FontSize', 'int', 9), SHADE, ANCHOR, ENABLED, VISIBLE], ['changed', 'hold', 'scrolled']),
    'chat': ('Chat', (970, 900), [SIZE, SHADE, ANCHOR, ENABLED, VISIBLE], ['click', 'hold', 'scrolled']),
    'log': ('Log', (970, 600), [('fontsize', 'FontSize', 'int', 4), SHADE, ANCHOR, ENABLED, VISIBLE], ['click', 'hold']),
}
UNSEEN = 'timer', 'activity', 'call'   # not on the form: under it
GROUPS = {   # the toolbox
    'common': 'label button tile textbox switch check slider list timer',
    'choosing': 'row toggle round radio choice tabs grid stepper blocks colour keypad pindots',
    'showing': 'orcinus progress ring fact chart bars signal battery badge icon picture face card line drawlist canvas',
    'talk and sound': 'activity call media seek wave lyrics chat log',
}
STARTERS = {   # what one has when it is dropped, so that there is something to see
    'orcinus': {'text': 'I am Orcinus. Tell me what to say.'},
    'row': {'icon': 'settings', 'sub': 'the small line'}, 'round': {'icon': 'plus'}, 'toggle': {'icon': 'torch'}, 'radio': {'rows': ['one', 'two', 'three'], 'selected': 0},
    'tabs': {'rows': ['one', 'two', 'three']}, 'choice': {'rows': ['one', 'two', 'three'], 'text': ''}, 'stepper': {'text': ''}, 'keypad': {'text': ''}, 'pindots': {'value': 3}, 'blocks': {'value': 60, 'icon': 'sound'},
    'colour': {'value': 0x2a7fd4}, 'grid': {'rows': ['one', 'two', 'three', 'four']}, 'fact': {'text': '42', 'unit': 'units', 'sub': 'what it counts'}, 'ring': {'value': 65, 'text': ''}, 'signal': {'value': 75}, 'battery': {'value': 80},
    'badge': {'text': '3'}, 'icon': {'icon': 'heart'}, 'line': {'shade': 60}, 'seek': {'value': 72, 'max': 240}, 'lyrics': {'rows': ['the line before', 'the line being sung', 'the line after'], 'selected': 1},
}
for _k in KINDS.values():
    if _k[1][0]:
        _k[2].append(('only', 'ShowIn', 'only', ''))   # '': both ways of holding the phone, or portrait, or landscape
EVENTS = {'click': 'Click', 'changed': 'Changed', 'tick': 'Tick', 'paint': 'Paint', 'touch': 'Touch', 'pinch': 'Pinch', 'measure': 'MeasureRow', 'hold': 'LongPress', 'twice': 'DoubleClick', 'press': 'Press', 'release': 'Release', 'enter': 'HitEnter', 'focus': 'GotFocus', 'leave': 'LostFocus',
          'scrolled': 'Scrolled', 'end': 'ReachedEnd', 'open': 'Opened', 'shut': 'Closed', 'load': 'Load', 'shown': 'Shown', 'hidden': 'Hidden', 'resized': 'Resized', 'back': 'Back', 'close': 'Close'}
FORM_EVENTS = ['load', 'shown', 'hidden', 'resized', 'back', 'close']
# What C# people know them as.
EVENT_ALSO = {'textchanged': 'changed', 'checkedchanged': 'changed', 'selectedindexchanged': 'changed', 'selecteditemchanged': 'changed', 'valuechanged': 'changed', 'mousedown': 'press', 'mouseup': 'release', 'doubletap': 'twice', 'longclick': 'hold', 'scroll': 'scrolled', 'dropdown': 'open', 'dropdownclosed': 'shut', 'resize': 'resized', 'formclosed': 'close'}
C_WORDS = set('''auto break case char const continue default do double else enum extern float for goto if inline int long register
restrict return short signed sizeof static struct switch typedef union unsigned void volatile while bool true false main NULL
Form Control Handler FormHandler Colour'''.split())
API = set(re.findall(r'\b([a-z][a-z_]*)\(', (RUNTIME / 'o2app.h').read_text())) | {'sender', 'form'}


def quote(s):
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'


def unquote(s):
    """All "quoted" pieces of a line."""
    return [re.sub(r'\\(.)', lambda m: '\n' if m[1] == 'n' else m[1], p) for p in re.findall(r'"((?:[^"\\]|\\.)*)"', s)]


@functools.lru_cache(None)
def c_library():
    """What the C headers behind o2app.h call theirs: log2, y1, remove..."""
    said = subprocess.run(['gcc', '-E', '-P', '-w', '-I', str(RUNTIME), '-x', 'c', '-'], input='#include "o2app.h"', capture_output=True, text=True).stdout
    return set(re.findall(r'\b([A-Za-z]\w*) ?\(', said)) - {'defined'}


def name_problem(name, taken=()):
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,39}', name):
        return 'A name starts with a letter and has only letters, digits and _.'
    if name in C_WORDS or name in API or name in c_library():
        return f'"{name}" already means something in C or in o2app.h.'
    return f'There is already something called "{name}".' if name in taken else ''


WAYS = {'': 'Auto', 'portrait': 'Portrait', 'landscape': 'Landscape', 'portrait-reversed': 'Portrait, reversed', 'landscape-reversed': 'Landscape, reversed'}


class Form:
    def __init__(self, name):
        self.name, self.title, self.size, self.events, self.controls, self.fullscreen = name, name, (WIDE, HIGH), {}, [], 0
        self.orientation, self.autorotate = '', 1   # '' : however the phone is held
        self.land = False   # sideways was arranged by hand; else arrange_wide() does it

    def control(self, name):
        return next((c for c in self.controls if c['name'] == name), None)

    def names(self):
        return {c['name'] for c in self.controls} | {self.name}

    def shown(self, key):
        """What has a place upright ('at') or sideways ('wide')."""
        return [c for c in self.controls if c['kind'] not in UNSEEN and c.get('only', '') != ('landscape' if key == 'at' else 'portrait')]

    def top2(self):
        """Sideways, where the right half may start: beside a short title, or under a long one."""
        return 60 if self.fullscreen or len(self.title) <= 8 else 340

    def spot(self, key, w, h, but=None):
        """A free place for something new."""
        taken = [c[key] for c in self.shown(key) if c is not but and key in c]
        for x, top, end in ((55, 330, self.size[1]),) if key == 'at' else ((55, 340, LAND[1]), (1314, self.top2(), LAND[1])):
            for y in range(top, end - h - 39, 10):
                if not any(x < a + c and a < x + w and y < b + d + 16 and b < y + h + 16 for a, b, c, d in taken):
                    return [x, y, w, h]
        return [55, (self.size if key == 'at' else LAND)[1] - h - 40, w, h]

    def arrange_wide(self):
        """Sideways from the upright form: its rows, down the left half and on in the right one, squeezed when they must."""
        rows = []
        for c in sorted(self.shown('wide'), key=lambda c: c['at'][1]):
            a, b = c['at'][1], c['at'][1] + c['at'][3]
            if rows and a < rows[-1][1]:
                rows[-1][1] = max(rows[-1][1], b)
                rows[-1][2].append(c)
            else:
                rows.append([a, b, [c]])
        end = LAND[1] - 40
        for k in [v / 20 for v in range(20, 3, -1)]:
            half, y, places, fits = 0, 340, [], True
            for i, (a, b, cs) in enumerate(rows):
                room, gap = end - 340, max(8, min(40, a - rows[i - 1][1]) * k) if i else 0
                q = min(k, room / max(1, b - a))
                if y + gap + (b - a) * q > end and y > (340, self.top2())[half]:
                    if half:
                        fits = False
                        break
                    half, y, gap = 1, self.top2(), 0
                y += gap
                for c in cs:
                    x, w = max(0, c['at'][0]), min(c['at'][2], WIDE)
                    places.append((c, [int(x + 1259 * half), int(y + (c['at'][1] - a) * q), int(w), max(20, int(c['at'][3] * q))]))
                y += (b - a) * q
            if fits:
                break
        for c in self.controls:
            if c['kind'] not in UNSEEN:
                c['wide'] = list(c.get('wide') or c['at'])
        for c, at in places:
            c['wide'] = at

    def add(self, kind, x=None, y=None, w=None, h=None, key='at'):
        n = 1
        while name_problem(f'{kind}{n}', self.names()):   # log2 is one of C's own
            n += 1
        dw, dh = KINDS[kind][1]
        c = {'kind': kind, 'name': f'{kind}{n}', 'at': [x or 0, y or 0, w or dw, h or dh], 'events': {}}
        if any(p[0] == 'text' for p in KINDS[kind][2]) and kind != 'textbox':
            c['text'] = c['name']
        c.update(copy.deepcopy(STARTERS.get(kind, {})))
        self.controls.append(c)
        if kind not in UNSEEN and (key == 'wide' or self.land):   # a place the other way too
            c[key], other = c['at'], 'at' if key == 'wide' else 'wide'
            c[other] = self.spot(other, w or dw, min(h or dh, 600), c)
        return c

    def get(self, c, key):
        return c.get(key, next(p[3] for p in KINDS[c['kind']][2] if p[0] == key))

    def text(self, whole=False):
        """The .form file. whole: with the sideways places even when nobody arranged them, for the phone."""
        wide = self.land or whole
        if whole and not self.land:
            self.arrange_wide()
        out = [f'form {self.name}', f'  title {quote(self.title)}', f'  size {self.size[0]} {self.size[1]}', *([f'  landscape {LAND[0]} {LAND[1]}'] if wide else []), *(['  fullscreen 1'] if self.fullscreen else []), *([f'  orientation {self.orientation}'] if self.orientation else []), *([] if self.autorotate else ['  autorotate 0'])]
        out += [f'  {e} {h}' for e, h in self.events.items() if h]
        for c in self.controls:
            out += ['', f"{c['kind']} {c['name']}"]
            if c['kind'] not in UNSEEN:
                out.append('  at ' + ' '.join(str(int(v)) for v in c['at']))
                if wide and 'wide' in c:
                    out.append('  wide ' + ' '.join(str(int(v)) for v in c['wide']))
            for key, _, typ, usual in KINDS[c['kind']][2]:
                v = c.get(key, usual)
                if v == usual or v is None:
                    continue
                out.append(f'  {key} ' + (quote(v) if typ in ('text', 'picture') else ' '.join(map(quote, v)) if typ == 'rows' else str(v)))
            out += [f'  {e} {h}' for e, h in c['events'].items() if h]
        return '\n'.join(out) + '\n'

    @classmethod
    def read(cls, text):
        f, c = cls('form1'), None
        for line in text.splitlines():
            if not line.strip() or line.startswith('#'):
                continue
            word, _, rest = line.strip().partition(' ')
            if not line.startswith(' '):
                if word == 'form':
                    f.name, c = rest.strip(), None
                elif word in KINDS:
                    c = {'kind': word, 'name': rest.strip(), 'at': [0, 0, *KINDS[word][1]], 'events': {}}
                    f.controls.append(c)
                else:
                    raise ValueError(f'unknown part: {word}')
            elif c is None:
                if word == 'title':
                    f.title = (unquote(rest) or [''])[0]
                elif word == 'size':
                    f.size = tuple(map(int, rest.split()))
                elif word == 'fullscreen':
                    f.fullscreen = int(rest)
                elif word == 'orientation':
                    f.orientation = rest.strip() if rest.strip() in WAYS else ''
                elif word == 'autorotate':
                    f.autorotate = int(rest)
                elif word == 'landscape':
                    f.land = True
                elif word in FORM_EVENTS:
                    f.events[word] = rest.strip()
            elif word in ('at', 'wide'):
                c[word] = list(map(int, rest.split()))
            elif word == 'click' and c['kind'] == 'textbox':   # Enter came as its Click once
                c['events']['enter'] = rest.strip()
            elif word in EVENTS:
                c['events'][word] = rest.strip()
            else:
                typ = next((p[2] for p in KINDS[c['kind']][2] if p[0] == word), None)
                if typ:
                    c[word] = (unquote(rest) or [''])[0] if typ in ('text', 'picture') else unquote(rest) if typ == 'rows' else int(rest) if typ in ('int', 'bool') else rest.strip()
        for c in f.controls:
            if f.land and c['kind'] not in UNSEEN and 'wide' not in c:
                c['wide'] = f.spot('wide', c['at'][2], min(c['at'][3], 600), c)
        return f

    def handlers(self):
        """(handler, whose, event) for everything that calls into the code."""
        return [(h, self.name, e) for e, h in self.events.items() if h] + [(h, c['name'], e) for c in self.controls for e, h in c['events'].items() if h]

    def header(self):
        """What form1.c sees: every control and handler by its own short name. Outside form1.c they are
        form1_button1 and so on, so two forms can both have a button1."""
        n, up = self.name, self.name
        own = [f'extern Control *{c["name"]} __asm__("{n}_{c["name"]}");' for c in self.controls]
        seen, hs = set(), []
        for h, who, e in self.handlers():
            if h not in seen:
                seen.add(h)
                hs.append(f'void {h}({"Form *form" if who == n else "Control *sender"}) __asm__("{n}_{h}");')
        return '\n'.join([f'/* Written by O²RCA Studio from {n}.form. Changes here are lost. */', '#pragma once', '#include "o2app.h"', f'extern Form *{n};',
                          *[f'extern Control *{n}_{c["name"]};   /* {c["kind"]} */' for c in self.controls], f'#ifdef O2_IN_{up}', *own, *hs, '#endif', ''])


PYTHON = '''"""Started by the app with: helper = start_python("helper.py", helper_said, NULL);
It hears a line for every send_line(helper, "..."), and every line it prints goes to helper_said()."""
import sys

for line in sys.stdin:
    line = line.rstrip("\\n")
    print("you said " + line)
'''


class Project:
    """A folder: app.o2app, and for each form its .form and .c."""
    def __init__(self, folder):
        self.folder = Path(folder)
        self.name, self.forms, self.start = self.folder.name, {}, ''
        self.tile, self.icon, self.id, self.back = '', '', '', ''   # on the phone: its tile's name and icon, and its folder there
        self.version, self.about = '', ''   # in an .oap
        try:   # where it stops for the debugger: {form or file: [lines]}
            self.breaks = {f: [int(n) for n in l] for f, l in json.loads((self.folder / 'build/breaks.json').read_text()).items()}
        except (OSError, ValueError, AttributeError, TypeError):
            self.breaks = {}
        for line in (self.folder / 'app.o2app').read_text().splitlines():
            k, _, v = line.partition(' ')
            if k == 'app':
                self.name = v.strip()
            elif k in ('start', 'tile', 'icon', 'id', 'back', 'version', 'about'):
                setattr(self, k, v.strip())
            elif k == 'form':
                f = Form.read((self.folder / f'{v.strip()}.form').read_text())
                f.name = v.strip()
                self.forms[f.name] = f
        if self.start not in self.forms:
            self.start = next(iter(self.forms), '')
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,38}', self.id):   # its own for good, whatever it is called later
            self.id = self.new_id()

    def new_id(self):
        return (re.sub(r'[^a-z0-9]+', '-', self.name.lower()).strip('-')[:24].strip('-') or 'app') + '-' + secrets.token_hex(2)

    @classmethod
    def copy(cls, folder, to):
        """An app of its own from another one."""
        shutil.copytree(folder, to, ignore=shutil.ignore_patterns('build'))
        p = cls(to)
        p.name = to.name
        p.id = p.new_id()
        p.save()
        return p

    @classmethod
    def new(cls, folder, name, sharp=False):
        folder = Path(folder)
        folder.mkdir(parents=True)
        (folder / 'app.o2app').write_text(f'app {name}\nstart form1\nform form1\n')
        f = Form('form1')
        f.title = name
        (folder / 'form1.form').write_text(f.text())
        (folder / ('form1.cs' if sharp else 'form1.c')).write_text(cls.blank('form1', sharp))
        return cls(folder)

    @staticmethod
    def blank(form, sharp=False):
        return f'// {form}: what it does. Double-click a control in the designer to write what happens.\n' if sharp else f'#include "{form}.h"\n'

    def code_path(self, form):
        if '.' in form:
            return self.folder / form
        p = self.folder / f'{form}.cs'   # each form in its own language
        return p if p.exists() else self.folder / f'{form}.c'

    def made(self, name):
        """Whether a .c is what became of a .cs: written anew at every build."""
        p = self.folder / name
        return name.endswith('.c') and p.exists() and p.read_text(errors='replace').startswith('/* Written by O²RCA Studio from ')

    def c_texts(self):
        """The C one writes oneself: what is in there can be called from C# too."""
        return [p.read_text() for p in sorted(self.folder.glob('*.c')) if not self.made(p.name)]

    def sharps(self):
        return {p.stem: p for p in sorted(self.folder.glob('*.cs'))}

    def world(self, instead=None):
        import cs
        return cs.World(self, {n: (instead or {}).get(n) or p.read_text() for n, p in self.sharps().items()})

    def clash(self):
        return [(f'{n}.cs', 0, 0, 'error', f'there is a {n}.c of your own beside it, and {n}.cs would be turned into that. Rename one of them')
                for n in self.sharps() if (self.folder / f'{n}.c').exists() and not self.made(f'{n}.c')]

    def translate(self):
        """form1.cs becomes form1.c, beside it. What is wrong with the C#, as build() says it."""
        mine = self.sharps()
        for p in self.folder.glob('*.c'):
            if self.made(p.name) and p.stem not in mine:   # its .cs is gone
                p.unlink()
        if not mine:
            return []
        w = self.world()
        c = {n: u.c() for n, u in w.units.items()}
        head = '' if w.problems else w.header()
        if w.problems:
            return [(f'{f}.cs', *rest) for f, *rest in sorted(w.problems)]
        out = self.headers()
        for p, t in [*((self.folder / f'{n}.c', t) for n, t in c.items()), (out / 'cs_types.h', head), (out / 'cs.gen.c', w.main())]:
            if not p.exists() or p.read_text() != t:
                p.write_text(t)
        return []

    def others(self):
        """What Studio can edit besides the forms: more C, and what goes along in the files folder."""
        more = [p.name for p in sorted([*self.folder.glob('*.c'), *self.folder.glob('*.cs'), *self.folder.glob('*.h')]) if p.stem not in self.forms or self.made(p.name)]
        return more + ['files/' + str(p.relative_to(self.folder / 'files')) for p in sorted((self.folder / 'files').rglob('*')) if p.is_file() and '__pycache__' not in p.parts]

    def add_python(self):
        (self.folder / 'files').mkdir(exist_ok=True)
        n = 1
        while (p := self.folder / 'files' / f'helper{n if n > 1 else ""}.py').exists():
            n += 1
        p.write_text(PYTHON.replace('helper.py', p.name))
        return 'files/' + p.name

    def add_form(self, sharp=False):
        n = 1
        while f'form{n}' in self.forms or self.code_path(f'form{n}').exists():
            n += 1
        f = self.forms[f'form{n}'] = Form(f'form{n}')
        (self.folder / f'{f.name}{".cs" if sharp else ".c"}').write_text(self.blank(f.name, sharp))
        self.save()
        return f

    def save(self):
        (self.folder / 'app.o2app').write_text('\n'.join([f'app {self.name}', f'id {self.id}', *[f'{k} {getattr(self, k)}' for k in ('tile', 'icon', 'back', 'version', 'about') if getattr(self, k)], f'start {self.start}', *[f'form {n}' for n in self.forms]]) + '\n')
        for n, f in self.forms.items():
            p = self.folder / f'{n}.form'
            t = f.text()
            if not p.exists() or p.read_text() != t:
                p.write_text(t)

    def missing(self):
        """Events that call something that is not in the code: (form, whose, event, handler)."""
        out = []
        for n, f in self.forms.items():
            code = self.code_path(n).read_text()
            out += [(n, who, e, h) for h, who, e in f.handlers() if not re.search(rf'\bvoid\s+{re.escape(h)}\s*\(', code)]
        return out

    def code_sum(self):
        """Which code this is: a crash report says which one it came from."""
        return hashlib.md5(b''.join(self.code_path(f).read_bytes() for f in self.forms if self.code_path(f).exists())).hexdigest()[:12]

    def glue(self):
        n, out = list(self.forms), ['/* Written by O²RCA Studio. Changes here are lost. */']
        out += [f'#include "{f}.h"' for f in n] + ['#include "o2app-inside.h"', *[f'Form *{f};' for f in n], f'const char o2_code[] = "{self.code_sum()}";']
        for name, f in self.forms.items():
            out += [f'Control *{name}_{c["name"]};' for c in f.controls]
            for h in dict.fromkeys(h for h, who, _ in f.handlers() if who != name):
                out.append(f'void {name}_{h}(Control *);')
            out += [f'void {name}_{h}(Form *);' for h in dict.fromkeys(f.events.values()) if h]
            out.append(f'static const O2Bind {name}_binds[] = {{')
            for c in f.controls:
                hs = ''.join(f', .{e} = {name}_{h}' for e, h in c['events'].items() if h)
                out.append(f'    {{.name = "{c["name"]}", .where = &{name}_{c["name"]}{hs}}},')
            out.append('    {0}};')
            out.append(f'static const char {name}_text[] =\n' + '\n'.join('    ' + quote(l + '\n') for l in f.text(True).splitlines()) + ';')
        shots = self.pictures()
        for i, p in enumerate(shots):   # they go into the program
            out.append(f'__asm__(".section .rodata\\n.balign 8\\no2_shot{i}: .incbin \\"{p.name}\\"\\no2_shot{i}_end: .byte 0\\n.previous"); extern const unsigned char o2_shot{i}[], o2_shot{i}_end[];')
        out.append('int main(void) {')
        if shots:
            out.append(f'    static O2Picture shots[{len(shots) + 1}];')
            out += [f'    shots[{i}] = (O2Picture){{{quote(p.name)}, o2_shot{i}, (size_t)(o2_shot{i}_end - o2_shot{i})}};' for i, p in enumerate(shots)] + ['    o2_pictures_are(shots);']
        for name, f in self.forms.items():
            out.append(f'    {name} = o2_form_read({name}_text, {name}_binds);')
            out += [f'    {name}->on_{e} = {name}_{h};' for e, h in f.events.items() if h]
        return '\n'.join(out + [f'    return o2_run({self.start});', '}', ''])

    def pictures(self):
        return [p for p in sorted(self.folder.glob('*.png')) if re.fullmatch(r'[\w .()+-]+', p.name)]

    def add_picture(self, path):
        """Into the project's folder as a PNG no bigger than the screen needs; its name there."""
        import gi
        gi.require_version('GdkPixbuf', '2.0')
        from gi.repository import GdkPixbuf
        b = GdkPixbuf.Pixbuf.new_from_file(str(path)).apply_embedded_orientation()
        k = min(1, 2160 / max(b.get_width(), b.get_height()))
        if k < 1:
            b = b.scale_simple(max(1, int(b.get_width() * k)), max(1, int(b.get_height() * k)), GdkPixbuf.InterpType.HYPER)
        stem = re.sub(r'\W+', '-', Path(path).stem, flags=re.A).strip('-') or 'picture'
        n, name = 1, stem + '.png'
        while (self.folder / name).exists() and (self.folder / name).resolve() != Path(path).resolve():
            n += 1
            name = f'{stem}-{n}.png'
        if (self.folder / name).resolve() != Path(path).resolve():
            b.savev(str(self.folder / name), 'png', [], [])
        return name

    def take_picture(self, path):
        """One from another app: its name here. The same one is not taken twice."""
        path = Path(path)
        if not path.exists():
            return path.name
        same = next((p.name for p in self.pictures() if p.read_bytes() == path.read_bytes()), None)
        return same or self.add_picture(path)

    def sources(self):
        """Everything to compile, each with its own flags."""
        extra = [p for p in sorted(self.folder.glob('*.c')) if p.stem not in self.forms]
        sharp = self.sharps()
        plain = ['-fwrapv', '-Wno-unused-value', '-Wno-unused-but-set-variable', '-Wno-parentheses', '-Wno-format-security']   # what the translator knows better
        return [(p, (['-DO2_IN_' + p.stem] if p.stem in self.forms else []) + (plain if p.stem in sharp else [])) for p in [self.folder / f'{n}.c' for n in self.forms] + extra] + [(self.folder / 'build/app.gen.c', []), *([(self.folder / 'build/cs.gen.c', ['-w'])] if sharp else [])]

    def headers(self):
        out = self.folder / 'build'
        out.mkdir(exist_ok=True)
        for n, f in self.forms.items():
            p, t = out / f'{n}.h', f.header()
            if not p.exists() or p.read_text() != t:
                p.write_text(t)
        return out

    def check(self, form, code):
        """What the compiler thinks of code that is still being typed."""
        if form in self.sharps() or form.endswith('.cs'):
            n = form.removesuffix('.cs')
            w = self.world({n: code})
            for u in w.units.values():
                u.c()
            if not w.problems:
                w.header()   # a struct inside of itself shows only there
            return [(f'{f}.cs', *rest) for f, *rest in sorted(w.problems) if f == n]
        r = subprocess.run(['gcc', '-fsyntax-only', '-Wall', '-Wno-format-zero-length', '-fdiagnostics-color=never', '-DO2_IN_' + form, '-I', str(self.headers()), '-I', str(RUNTIME), '-I', str(self.folder), '-x', 'c', '-'],
                           input=f'#line 1 "{form}.c"\n{code}', capture_output=True, text=True, cwd=self.folder)
        return said_problems(r.stderr)

    def build(self, safe=True, debug=False):
        """(program or None, [(file, line, column, 'error'|'warning', text)], everything the compiler said)."""
        self.save()
        problems = self.clash() or [(self.code_path(f).name, 0, 0, 'error', f"{who}'s {EVENTS[e]} event calls {h}, which is not in {self.code_path(f).name}") for f, who, e, h in self.missing()] or self.translate()
        if problems:
            return None, problems, ''
        out = self.headers()
        (out / 'app.gen.c').write_text(self.glue())
        checks = ['-fsanitize=bounds', '-fsanitize-trap=bounds', '-fstack-protector-strong', *([] if debug else ['-D_FORTIFY_SOURCE=2'])] if safe else []
        base = ['gcc', '-g', '-O0' if debug else '-O1', '-fPIE', '-Wall', '-Wno-format-zero-length', '-fdiagnostics-color=never', '-fno-omit-frame-pointer', *checks, '-I', str(out), '-I', str(RUNTIME), '-I', str(self.folder)]
        jobs = self.sources()
        running = [(p, subprocess.Popen([*base, *d, '-c', str(p), '-o', str(out / (p.stem + '.o'))], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=self.folder)) for p, d in jobs]
        said, ok = '', True
        for p, r in running:
            said += r.communicate()[0]
            ok &= r.returncode == 0
        program = out / 'app'
        if ok:
            r = subprocess.run([*base, *[str(out / (p.stem + '.o')) for p, _ in jobs], str(runtime()), '-pie', '-l:libfreetype.so.6', '-lm', '-o', str(program)], capture_output=True, text=True)
            said += r.stdout + r.stderr
            ok = r.returncode == 0
        problems += said_problems(said)
        for m in dict.fromkeys(re.findall(r"undefined reference to [`'](\w+)'", said)):
            problems.append(('', 0, 0, 'error', f'{m} is used, but it is written nowhere'))
        if not ok and not any(p[3] == 'error' for p in problems):
            problems.append(('', 0, 0, 'error', 'the build failed, see Output'))
        return (program if ok else None), problems, said


def said_problems(said):
    return [(Path(m[1]).name, int(m[2]), int(m[3]), m[4], re.sub(r' \[-W[^\]]*\]$', '', m[5])) for m in re.finditer(r'^(.+?):(\d+):(\d+): (?:fatal )?(error|warning): (.*)$', said, re.M)]


def rename_in_code(code, old, new, kind='c'):
    """Whole words only, and not inside comments or text; but in C# also in the { } of $"{label1.Text}"."""
    for i in reversed(names.used(code, old, kind)):
        code = code[:i] + new + code[i + len(old):]
    return code


def runtime():
    """The shared part, built when it is older than its source."""
    BUILD.mkdir(exist_ok=True)
    o, src = BUILD / 'o2app.o', [p for p in (*RUNTIME.glob('*.[ch]'), *RUNTIME.glob('shell/*.h')) if p.name != 'cs.h']
    if not o.exists() or o.stat().st_mtime < max(p.stat().st_mtime for p in src):
        inc = ['-I', str(RUNTIME), '-I', str(RUNTIME / 'inc/freetype2')]
        subprocess.run(['gcc', '-O2', '-g', '-w', '-fPIE', *inc, '-c', str(RUNTIME / 'o2app.c'), '-o', str(o)], check=True)
        subprocess.run(['gcc', '-O1', '-fPIE', '-pie', *inc, str(RUNTIME / 'viewer.c'), str(o), '-l:libfreetype.so.6', '-lm', '-o', str(BUILD / 'o2view')], check=True)
    return o


def handler_stub(name, whose_form, sharp=False):
    if sharp:
        return f'\nvoid {name}({"Form form" if whose_form else "Control sender"})\n{{\n\t\n}}\n'
    return f'\nvoid {name}({"Form *form" if whose_form else "Control *sender"})\n{{\n\t\n}}\n'


def fell_words(signal):
    return {4: 'went past the end of an array', 5: 'went past the end of an array', 6: 'broke its own memory', 7: 'threw something that nobody caught', 8: 'divided by zero', 11: 'used a pointer that points nowhere', 99: 'called itself without end'}.get(signal, 'stopped')


def crash_line(said, folder):
    """('form1.c', 23, what) where the app itself fell over, or None when it did not."""
    if m := re.search(r'^o2-fell-at (\d+) (\S+) (\d+)$', said, re.M):   # the phone has looked it up
        return ('' if m[2] == '-' else m[2]), int(m[3]), fell_words(int(m[1]))
    m = re.search(r'^o2-fell (\d+)((?: [0-9a-f]+)*)$', said, re.M)
    if not m:
        return None
    what = fell_words(int(m[1]))
    said = subprocess.run(['addr2line', '-i', '-e', str(Path(folder) / 'build/app'), *m[2].split()], capture_output=True, text=True).stdout if m[2] else ''
    for f, n in re.findall(r'^(.+):(\d+)', said, re.M):
        if (Path(folder) / Path(f).name).exists():
            return Path(f).name, int(n), what
    return '', 0, what

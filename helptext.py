"""The help of O²RCA Studio, without a window: the pages in help/, what F1 finds, and the same as one web page.

A page is "# Title", then "kind: button" (a control's; "use:" is its demo in the toolbox when the page's own is long) or "keys: words F1 finds it by". In it: paragraphs, "- " lists,
"> " notes, "| a | b |" tables and ``` code, which test/help-test.py compiles."""
import html, re, sys
import project as P

SECTIONS = {'1-start.md': 'start here', '2-controls.md': 'controls', '3-doing.md': 'how to', '4-notes.md': 'notes', '5-book.md': 'in depth'}
PARTS = [('First steps', lambda p: p.section == 'start here'), ('C from the beginning', lambda p: p.title.startswith('C: ')), ('How it all works', lambda p: p.section == 'in depth' and not p.title.startswith(('C: ', 'Every ', 'What an', 'Words'))),
         ('How to', lambda p: p.section == 'how to'), ('Every control', lambda p: p.section == 'controls'), ('Every function and field', lambda p: p.title.startswith('Every ')), ('Good to know', lambda p: True)]   # the order of the one long document
MEANS = {   # property: what it is, and how the code says it
    'text': ('the words on it', 'set_text(c, "...")'), 'sub': ('the small line', 'set_sub(c, "...")'), 'fontsize': ('how big the letters are, 3 to 16', 'size'), 'heading': ('the wide letters of headings', ''), 'letterwidth': ('how wide the letters of the heading font are: 100 as they are, 0 the narrowest', 'letter_width'),
    'align': ('left, in the middle or right', ''), 'shade': ('0 black to 255 white', 'shade'), 'anchor': ('the edges it keeps its distance to', ''), 'visible': ('whether it is there', 'visible'),
    'enabled': ('whether it can be touched', 'enabled'), 'only': ('for only one way of holding the phone', ''), 'icon': ('a picture from the list of icons', ''), 'filled': ('white with black words, or with a ground of its own', 'filled'),
    'checked': ('on or off, 1 or 0', 'checked'), 'value': ('the number it shows', 'value'), 'min': ('the lowest number', 'min'), 'max': ('the highest number', 'max'), 'hint': ('grey words while it is empty', ''),
    'multiline': ('Enter makes a new line', 'multiline'), 'password': ('shows dots', ''), 'rows': ('its rows, one a line', 'list_add(c, "...")'), 'selected': ('the chosen one, from 0; -1: none', 'selected'),
    'interval': ('milliseconds from one tick to the next', 'interval'), 'step': ('how far one tap goes', 'step'), 'pin': ('with delete and done in the lower corners', ''), 'letters': ('abc under the digits', ''),
    'columns': ('how many beside each other', 'columns'), 'unit': ('small, behind the number', ''), 'picture': ('one of the app\'s pictures', 'set_picture(c, "...")'), 'face': ('how he looks', 'set_face(c, "happy")'), 'stay': ('keeps the newest row in sight', ''),
}
MEANS_HERE = {('orcinus', 'text'): ('what he says, letter by letter', 'set_text(c, "...")'), ('orcinus', 'checked'): ('a click of the motor for every letter', 'checked'), ('orcinus', 'filled'): ('the line he stands on', 'filled'), ('activity', 'text'): ('what plays', 'set_text(c, "...")'), ('activity', 'sub'): ('who plays it', 'set_sub(c, "...")'), ('activity', 'picture'): ('its picture, square', 'set_picture(c, "...")'), ('activity', 'max'): ('how long it is; 0: not known, like radio', 'max'),
              ('activity', 'hint'): ('only the ones your app has, or none', 'set_buttons(c, "...")'), ('activity', 'enabled'): ('0 takes it off the phone', 'enabled'),
              ('call', 'text'): ('who it is', 'set_text(c, "...")'), ('call', 'sub'): ('a line under the name', 'set_sub(c, "...")'), ('call', 'picture'): ('a face, shown square', 'set_picture(c, "...")'), ('call', 'hint'): ('which of mute, hold and keypad it has', 'set_buttons(c, "...")'), ('call', 'enabled'): ('0 ends the call', 'enabled'),
              ('drawlist', 'interval'): ('how high a row is', ''), ('seek', 'max'): ('how long it is, in seconds', 'max'), ('picture', 'filled'): ('fills its place and is cut', 'filled'), ('list', 'filled'): ('a dark ground behind the rows', 'filled'),
              ('media', 'checked'): ('it plays: shows pause', 'checked'), ('battery', 'checked'): ('it charges', 'checked'), ('keypad', 'text'): ('the word on the done key', 'set_text(c, "...")'), ('pindots', 'value'): ('how many are filled', 'value')}
WHEN = {'click': 'it was tapped', 'changed': 'a finger changed it, or chose something', 'tick': 'the interval is over', 'paint': 'it has to be drawn', 'touch': 'a finger is on it, moves or leaves', 'pinch': 'two fingers move', 'measure': 'a row\'s height is needed', 'hold': 'a finger stayed on it for half a second; then no Click comes', 'twice': 'it was tapped twice, quickly; Click came both times', 'press': 'a finger came down on it', 'release': 'the finger let go, or slid away', 'enter': 'Enter was pressed', 'focus': 'the cursor came into it, and with it the keyboard', 'leave': 'the cursor left it: another box, another form, or the keyboard was put away',
        'scrolled': 'it was moved; `row` is the first one seen', 'end': 'the last row came into sight: time to add more', 'open': 'it opens; the rows can still be changed', 'shut': 'it closed, with a new choice or without', 'load': 'the form opens', 'shown': 'it is on the screen, for the first time or again', 'hidden': 'it is not on the screen any more: another form, another app, or the screen went off', 'resized': 'the phone was turned; `w` and `h` are new', 'back': 'the back arrow or the back swipe; `keep_open` = 1 in it, and the form stays', 'close': 'the form closed'}
WHEN_HERE = {('orcinus', 'changed'): 'he has said all of it', ('list', 'hold'): 'a row was held for half a second; `row` is which', ('grid', 'hold'): 'a square was held for half a second; `row` is which', ('drawlist', 'hold'): 'a row was held for half a second; `row` is which', ('lyrics', 'hold'): 'a line was held for half a second; `row` is which', ('chat', 'click'): 'a message was tapped; `row` is which', ('chat', 'hold'): 'a message was held for half a second; `row` is which', ('bars', 'hold'): 'a bar was held for half a second; `row` is which', ('keypad', 'hold'): 'a key was held for half a second; `key` is which', ('media', 'hold'): 'one of its buttons was held for half a second; `key` is which', ('tabs', 'click'): 'a tab was tapped, even the one already chosen', ('textbox', 'changed'): 'a letter was typed or erased', ('seek', 'changed'): 'the finger let go', ('drawlist', 'paint'): 'one row has to be drawn',
             **{(k, 'changed'): 'it was switched on or off' for k in ('switch', 'check', 'toggle')}, **{(k, 'changed'): 'a row was tapped' for k in ('list', 'drawlist', 'radio', 'choice', 'lyrics')}, ('slider', 'changed'): 'a finger moves it', ('tabs', 'changed'): 'another tab was tapped',
             ('grid', 'changed'): 'a square was tapped', ('stepper', 'changed'): '- or + was tapped', ('blocks', 'changed'): 'a block was tapped', ('colour', 'changed'): 'another colour was chosen', ('bars', 'changed'): 'a bar was tapped', ('keypad', 'click'): 'a key was tapped', ('media', 'click'): 'one of its buttons was tapped', ('activity', 'click'): 'a button of it was tapped, wherever', ('activity', 'changed'): 'the bar was moved', ('call', 'changed'): 'the user answered, hung up, held or resumed', ('call', 'click'): 'mute or a digit was tapped'}


class Page:
    def __init__(self, title, section):
        self.title, self.section, self.kind, self.keys, self.blocks, self.use = title, section, '', [], [], ''

    def text(self):
        return ' '.join(' '.join(' '.join(r) for r in b[1]) if b[0] == 'table' else b[1] for b in self.blocks)


def read():
    """Every page, each a list of blocks: (p | li | note | h | code | table, what)."""
    pages = []
    for file, section in SECTIONS.items():
        lines, i = (P.HERE / 'help' / file).read_text().splitlines(), 0
        while i < len(lines):
            l, i = lines[i], i + 1
            if l.startswith('```'):
                j = next(j for j in range(i, len(lines)) if lines[j] == '```')
                pages[-1].blocks.append(('code', '\n'.join(lines[i:j]), l[3:]))
                i = j + 1
            elif l.startswith('## '):
                pages[-1].blocks.append(('h', l[3:]))
            elif l.startswith('# '):
                pages.append(Page(l[2:], section))
            elif m := re.match(r'(kind|keys|use): (.*)', l):
                if m[1] == 'use':
                    pages[-1].use = m[2].replace('\\n', '\n').replace('\\t', '\t')
                elif m[1] == 'kind':
                    pages[-1].kind = m[2]
                else:
                    pages[-1].keys = m[2].split()
            elif l == '@icons':
                pages[-1].blocks.append(('icons', '  '.join(P.ICONS)))
            elif l == '@header':
                pages[-1].blocks.append(('code', (P.RUNTIME / 'o2app.h').read_text().strip(), 'h'))
            elif l.startswith('| '):
                row = [c.strip() for c in re.split(r' \| ', l.strip('| '))]
                if pages[-1].blocks and pages[-1].blocks[-1][0] == 'table' and lines[i - 2].startswith('|'):
                    pages[-1].blocks[-1][1].append(row)
                else:
                    pages[-1].blocks.append(('table', [row]))
            elif l.strip():
                kind = 'li' if re.match(r'(-|\d\.) ', l) else 'note' if l.startswith('> ') else 'p'
                pages[-1].blocks.append((kind, re.sub(r'^(- |> )', '', l)))
    for p in pages:
        if p.kind:
            title, _, props, events = P.KINDS[p.kind]
            if events:
                p.blocks += [('h', 'Events'), ('table', [[P.EVENTS[e], WHEN_HERE.get((p.kind, e), WHEN[e])] for e in events])]
            rows = [(q[1], *MEANS_HERE.get((p.kind, q[0]), MEANS[q[0]])) for q in props]
            p.blocks += [('h', 'Properties'), ('table', [[n, what, f'`{code if "(" in code else p.kind + "1->" + code}`'.replace('(c,', f'({p.kind}1,') if code else ''] for n, what, code in rows])]
    return pages


def tip(page):
    """A control in short, for the toolbox: what it is, and a few lines that use it."""
    return next(b[1] for b in page.blocks if b[0] == 'p'), page.use or next(b[1] for b in page.blocks if b[0] == 'code')


def tables(pages=None):
    """What the tables "Every ..." say: functions, name -> (arguments, what it does, a line that uses it), and fields, name -> (what it is, a line)."""
    functions, fields = {}, {}
    for p in pages or read():
        if p.title.startswith('Every '):
            for row in (r for b in p.blocks if b[0] == 'table' for r in b[1] if len(r) == 3):
                names, lines = re.findall(r'`([^`]+)`', row[0]), re.findall(r'`([^`]+)`', row[2])
                for i, n in enumerate(names):
                    if m := re.match(r'(\w+)\((.*)\)$', n):
                        functions[m[1]] = m[2], row[1], lines[0]
                    else:
                        fields[n] = row[1], lines[i] if i < len(lines) else lines[0]
    return functions, fields


def used(page):
    """The fields the demos of a control use, in their order."""
    code = '\n'.join([page.use, *[b[1] for b in page.blocks if b[0] == 'code']])
    return list(dict.fromkeys(f for f in re.findall(rf'\b(?:{page.kind}1|sender)->(\w+)', code) if f not in ('w', 'h')))


def names(page, functions, fields, most=7):
    """What a control is called in the code: its events, the functions that take it, its fields. [(name, what it is)]"""
    k, (_, _, props, events) = page.kind + '1', P.KINDS[page.kind]
    out = [(f'{k}_{e}', 'runs when ' + WHEN_HERE.get((page.kind, e), WHEN[e])) for e in events]
    code = '\n'.join([page.use, *[b[1] for b in page.blocks if b[0] in ('code', 'p', 'li')]])
    use = [f for f in functions if re.search(rf'\b{f}\({k}\b', code) or f'`{f}()`' in code and functions[f][0].startswith('c,') or f in ('set_text', 'set_sub', 'list_add') and any(f in MEANS_HERE.get((page.kind, q[0]), MEANS[q[0]])[1] for q in props)]
    out += [(f"{f}({functions[f][0].replace('c', k, 1)})", functions[f][1]) for f in use if functions[f][0][:1] == 'c']
    says = {code: says for says, code in (MEANS_HERE.get((page.kind, q[0]), MEANS[q[0]]) for q in props) if code and '(' not in code}
    more = [f for f in says if f not in ('visible', 'enabled') and (f not in ('size', 'shade') or page.kind in ('label', 'icon', 'line'))]
    out += [(f'{k}->{f}', says.get(f) or fields[f][0]) for f in dict.fromkeys([*[f for f in used(page) if f in fields], *more])]
    return (out or [(f'{k}->visible', MEANS['visible'][0])])[:most]


def index(pages):
    """Word -> page, for F1: a control's kind and name, the keys, and every function of o2app.h."""
    out = {}
    for p in pages:
        for w in ([p.kind, P.KINDS[p.kind][0].lower()] if p.kind else []) + p.keys:
            out.setdefault(w.lower(), p)
    return out


def functions():
    text = re.sub(r'/\*.*?\*/', '', (P.RUNTIME / 'o2app.h').read_text(), flags=re.S)
    return re.findall(r'\b(?:void|int|double|char|Colour|Link) \*?(\w+)\(', text)


def search(pages, words):
    """Best first: in the title, in the keys, then anywhere."""
    words, found = words.lower().split(), []
    for n, p in enumerate(pages):
        title, keys, text = p.title.lower(), ' '.join([p.kind, *p.keys]).lower(), None
        score = 0
        for w in words:
            text = text or p.text().lower()
            s = 9 if title == w or w in keys.split() else 6 if title.startswith(w) else 4 if w in title else 3 if w in keys else 1 if w in text else 0
            if not s:
                score = 0
                break
            score += s
        if score:
            found.append((-score, n, p))
    return [p for _, _, p in sorted(found, key=lambda f: f[:2])]


def whole(code):
    """Functions of its own, or lines that belong inside one?"""
    return bool(re.search(r'^(static .*|void \w+\(.*\)|#include .*)$', code, re.M))


def marks(s, code, bold, link=None):
    """`code` and **bold** and *names*, for Pango or a web page."""
    s = html.escape(s, quote=False)
    parts = re.split(r'(`[^`]+`)', s)
    return ''.join(code % p[1:-1] if len(p) > 2 and p[0] == '`' else re.sub(r'(?<!\*)\*([^*\s][^*]*)\*', r'<i>\1</i>', re.sub(r'\*\*(.+?)\*\*', bold % r'\1', p)) for p in parts)


def web():
    left, pages = read(), []
    for part, of in PARTS:
        for p in [p for p in left if of(p)]:
            p.section = part
            left.remove(p), pages.append(p)
    put, side, section = [], [], ''
    m = lambda s: marks(s, '<code>%s</code>', '<b>%s</b>')
    for n, p in enumerate(pages):
        if p.section != section:
            section = p.section
            side.append(f'<h3>{section}</h3>')
            put.append(f'<h1 class="part">{section}</h1>')
        side.append(f'<a href="#p{n}">{html.escape(p.title)}</a>')
        put.append(f'<section id="p{n}"><h1>{html.escape(p.title)}</h1>')
        for b in p.blocks:
            if b[0] == 'code':
                put.append(f'<pre>{html.escape(b[1])}</pre>')
            elif b[0] == 'table':
                put.append('<div class="t"><table>' + ''.join('<tr>' + ''.join(f'<td>{m(c)}</td>' for c in r) + '</tr>' for r in b[1]) + '</table></div>')
            else:
                put.append({'p': '<p>%s</p>', 'li': '<p class="li">%s</p>', 'note': '<p class="note">%s</p>', 'h': '<h2>%s</h2>', 'icons': '<p>%s</p>'}[b[0]] % m(b[1]))
        put.append('</section>')
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>O²RCA Studio: everything</title><style>
body{{background:#000;color:#ddd;font:16px/1.55 "Exo 2",system-ui,sans-serif;margin:0;display:flex}}nav{{width:230px;flex:none;height:100vh;overflow:auto;position:sticky;top:0;background:#0b0b0b;padding:12px;box-sizing:border-box}}
nav a{{display:block;color:#bbb;text-decoration:none;padding:3px 0}}nav a:hover{{color:#fff}}h3{{color:#777;font-weight:400;margin:16px 0 4px}}main{{max-width:820px;padding:0 28px;min-width:0;box-sizing:border-box}}h1{{font-weight:300;color:#fff;margin:48px 0 12px}}h2{{font-weight:300;font-size:20px}}.part{{font-size:44px;margin-top:90px;border-bottom:2px solid #fff}}
pre{{background:#151515;padding:14px;overflow:auto;font-size:14px;tab-size:4}}code{{background:#1c1c1c;padding:1px 5px;color:#fff}}td{{padding:5px 16px 5px 0;vertical-align:top;border-bottom:1px solid #222}}.t{{overflow:auto}}.note{{border-left:3px solid #fff;padding:4px 14px;background:#111}}.li{{margin:6px 0 6px 18px}}
@media(max-width:700px){{body{{display:block}}nav{{width:auto;height:40vh;position:static}}main{{padding:0 16px}}}}</style></head><body><nav>{''.join(side)}</nav><main>{''.join(put)}</main></body></html>'''


if __name__ == '__main__':
    print(web())

"""What the code editor offers while you type: functions with their arguments, what they do and a line that uses them, controls, fields, your own functions.
Tab puts the chosen one in. Everything it knows comes from the tables "Every ..." in help/5-book.md, so a new function needs its line there and nothing here."""
import functools, re
import gi
gi.require_version('Gdk', '4.0'), gi.require_version('Gtk', '4.0'), gi.require_version('GtkSource', '5')
import cs, helptext as H, project as P, sharp
from gi.repository import Gdk, GLib, Gtk, GtkSource, Pango

FORM = {'name': ('what the form is called', 'toast("%s", form->name);'), 'title': ('its heading; change it with `set_title()`', 'toast("%s", form->title);'), 'w': ('1080', 'int wide = form->w;'), 'h': ('how high the form is', 'int high = form->h;'),
        'fullscreen': ('1: no heading and no status bar', 'form->fullscreen = 1;'), 'orientation': ('how it is held: PORTRAIT, LANDSCAPE, PORTRAIT_REVERSED, LANDSCAPE_REVERSED; 0 is any', 'form->orientation = LANDSCAPE;'), 'autorotate': ('0: it never turns by itself', 'form->autorotate = 0;'), 'keep_open': ('1 in the Back event: the form stays', 'form->keep_open = 1;'), 'tag': ('yours', 'form->tag = "red";'), 'controls': ('everything on it, one after another', 'form->controls[0]->visible = 0;'), 'count': ('how many controls there are', 'for (int i = 0; i < form->count; i++) form->controls[i]->shade = 200;')}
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


class Sharp(Known):
    """The same for C#. What a control has comes from cs.py, which translates it, so nothing is offered that does not work."""
    TEXT = {'Length': ('how many letters', None), 'ToUpper': ('all in capitals', ''), 'ToLower': ('all in small letters', ''), 'Trim': ('without the blanks at both ends', ''), 'Contains': ('whether it is in there', 'text'), 'IndexOf': ('where it is, from 0; -1: nowhere', 'text'), 'StartsWith': ('whether it begins so', 'text'), 'EndsWith': ('whether it ends so', 'text'),
            'Replace': ('one thing for another, everywhere', 'what, by'), 'Split': ('cut into an array', 'at'), 'Substring': ('a piece of it', 'from, letters'), 'PadLeft': ('filled up in front', 'letters, with'), 'PadRight': ('filled up behind', 'letters, with')}
    LIST = {'Count': ('how many', None), 'Add': ('one more at the end', 'item'), 'Insert': ('one more in between', 'at, item'), 'Remove': ('takes this one out', 'item'), 'RemoveAt': ('takes the one at this place out', 'at'), 'Clear': ('takes all out', ''), 'Contains': ('whether it is in there', 'item'), 'IndexOf': ('where it is; -1: nowhere', 'item'), 'Sort': ('numbers and strings, in order', ''), 'Reverse': ('turns it round', ''), 'ToArray': ('an array of it', '')}
    DICT = {'Count': ('how many', None), 'Add': ('one more', 'key, value'), 'ContainsKey': ('whether it is in there', 'key'), 'TryGetValue': ('gets it, if it is there', 'key, out var value'), 'Remove': ('takes it out', 'key'), 'Clear': ('takes all out', ''), 'Keys': ('all the keys', None), 'Values': ('all the values', None)}
    LINQ = {'Where': ('only those that fit', 'x => x > 3'), 'Select': ('something out of each', 'x => x.Name'), 'OrderBy': ('in order, by this', 'x => x.Name'), 'OrderByDescending': ('the biggest first', 'x => x.Name'), 'ThenBy': ('and where that is equal, by this', 'x => x.Name'), 'GroupBy': ('those with the same together: g.Key, g.Count()', 'x => x.Name'),
            'First': ('the first one that fits; throws when there is none', 'x => x > 3'), 'FirstOrDefault': ('the same, null or 0 when there is none', 'x => x > 3'), 'Last': ('the last one', ''), 'Any': ('whether one fits', 'x => x > 3'), 'All': ('whether all fit', 'x => x > 3'), 'Sum': ('all together', 'x => x.Price'), 'Average': ('in the middle', 'x => x.Price'), 'Min': ('the smallest', 'x => x.Price'), 'Max': ('the biggest', 'x => x.Price'), 'MinBy': ('the one with the smallest', 'x => x.Price'), 'MaxBy': ('the one with the biggest', 'x => x.Price'),
            'Take': ('the first ones', 'how many'), 'Skip': ('all but the first ones', 'how many'), 'Distinct': ('each only once', ''), 'Concat': ('both, one after the other', 'list'), 'ToList': ('a List of it', ''), 'ToDictionary': ('found by a key', 'x => x.Name'), 'Zip': ('two lists side by side', 'list, (a, b) => a + b'), 'SelectMany': ('all of them in one row', 'x => x.Songs'), 'ToArray': ('an array of it', ''), 'Reverse': ('from the back', ''), 'Chunk': ('packets of so many', 'how many'), 'Contains': ('whether it is in there', 'item'), 'Aggregate': ('one out of all, step by step', '(a, b) => a + b'), 'TakeWhile': ('as long as they fit', 'x => x > 3'), 'ToHashSet': ('each once, quick to look up', '')}
    MORE = {'AddRange': ('all of another list', 'list'), 'Find': ('the first one that fits, or null', 'x => x > 3'), 'FindIndex': ('where it is; -1: nowhere', 'x => x > 3'), 'RemoveAll': ('takes all out that fit', 'x => x > 3'), 'ForEach': ('does this with each', 'x => Console.WriteLine(x)')}
    STACK = {'Push': ('one more on top', 'item'), 'Pop': ('takes the top one', ''), 'Peek': ('looks at the next one', ''), 'Count': ('how many', None), 'Clear': ('takes all out', '')}
    QUEUE = {'Enqueue': ('one more at the end', 'item'), 'Dequeue': ('takes the first one', ''), 'Peek': ('looks at the next one', ''), 'Count': ('how many', None), 'Clear': ('takes all out', '')}
    SET = {'Add': ('puts it in; false when it is there already', 'item'), 'Contains': ('whether it is in there', 'item'), 'Remove': ('takes it out', 'item'), 'Count': ('how many', None), 'Clear': ('takes all out', '')}
    ERROR = {'Message': ('what went wrong', None), 'InnerException': ('what it came from', None)}
    DATE = {'Year': ('', None), 'Month': ('', None), 'Day': ('', None), 'Hour': ('', None), 'Minute': ('', None), 'Second': ('', None), 'DayOfWeek': ('DayOfWeek.Monday ...', None), 'AddDays': ('later by so many', 'days'), 'AddHours': ('later by so many', 'hours'), 'AddMinutes': ('later by so many', 'minutes'), 'AddSeconds': ('later by so many', 'seconds')}
    SPAN = {n: ('all of it, in these', None) for n in ('TotalSeconds', 'TotalMinutes', 'TotalHours', 'TotalDays')}
    STATIC = {'HttpMethod': {n: ('', None) for n in ('Get', 'Post', 'Put', 'Patch', 'Delete', 'Head', 'Options')}, 'Encoding': {'UTF8': ('every text here is that', None)}, 'Environment': {'NewLine': ('a new line', None), 'GetEnvironmentVariable': ('null when there is none', 'name')}, 'Task': {'Delay': ('await it: goes on after so many ms, and the app stays alive', 'ms'), 'WhenAll': ('await it: when all of them are done', 'a, b'), 'Yield': ('await it: lets the screen have a turn', ''), 'Run': ('await it: long work beside the window', '() => Count()'), 'WhenAny': ('await it: the first one that is done', 'a, b'), 'CompletedTask': ('done already', None), 'FromResult': ('done already, with this', 'value')}, 'Thread': {'Sleep': ('only inside Task.Run; elsewhere await Task.Delay', 'ms')}, 'Stopwatch': {'StartNew': ('how long something takes: .ElapsedMilliseconds', '')}, 'Enumerable': {'Range': ('numbers in a row', 'from, how many'), 'Repeat': ('the same again and again', 'what, how often')}, 'HttpCompletionOption': {'ResponseHeadersRead': ('do not wait for the whole answer: it comes piece by piece', None), 'ResponseContentRead': ('wait for all of it', None)}, 'CancellationToken': {'None': ('nobody calls it off', None)}, 'TimeSpan': {n: ('', 'how many') for n in ('FromSeconds', 'FromMinutes', 'FromHours', 'FromDays', 'FromMilliseconds')}, 'Math': {**{n: ('', 'a, b' if n in ('Pow', 'Atan2', 'Min', 'Max') else 'x') for n in cs.Unit.MATH}, 'PI': ('3.14159...', None)}, 'Console': {'WriteLine': ('goes to Output in Studio', 'text'), 'Write': ('the same, without a new line', 'text')}, 'DateTime': {'Now': ('the time right now', None), 'Today': ('today, 0:00', None)},
              'Mood': {f.title(): ("one of Orcinus' moods", None) for f in P.FACES}, 'string': {'Join': ('puts a list together', 'between, list'), 'IsNullOrEmpty': ('nothing in it', 'text')}, 'int': {'Parse': ('makes a number of a text', 'text'), 'TryParse': ('the same, and says whether it worked', 'text, out int n')}, 'double': {'Parse': ('makes a number of a text', 'text'), 'TryParse': ('the same, and says whether it worked', 'text, out double d')}}
    SAYS = {'SendAsync': 'await it: sends the request, and brings the answer', 'GetAsync': 'await it: asks for an address, and brings the answer', 'GetStringAsync': 'await it: the text at an address; throws when there is none', 'PostAsync': 'await it: sends something there, and brings the answer', 'Timeout': 'how long it may take: TimeSpan.FromSeconds(30)', 'DefaultRequestHeaders': 'what goes with every request',
            'BaseAddress': 'new Uri("https://.../"): what every address starts with', 'IsSuccessStatusCode': 'whether it worked: 200 to 299', 'StatusCode': '(int) makes the number of it', 'ReadAsStringAsync': 'await it: the text that came', 'EnsureSuccessStatusCode': 'throws when it did not work', 'Authorization': 'new AuthenticationHeaderValue("Bearer", key)', 'TryAddWithoutValidation': 'one more header',
            'Append': 'puts it at the end', 'AppendLine': 'puts it at the end, and a new line', 'Insert': 'puts it in between', 'Dispose': 'closes it; using does it by itself', 'Task': 'what the others await', 'SetResult': 'now it is done, and this came out', 'SetException': 'now it is done, and it went wrong', 'Cancel': 'calls it off', 'CancelAfter': 'calls it off after so many ms', 'Token': 'what the others look at: give it to them', 'IsCancellationRequested': 'whether it was called off', 'ThrowIfCancellationRequested': 'throws when it was called off', 'ReadLineAsync': 'await it: the next line, null at the end', 'ReadToEndAsync': 'await it: all the rest', 'ReadAsStreamAsync': 'await it: what comes piece by piece', 'Headers': 'what is said about it', 'EndOfStream': 'whether there is nothing more', 'WaitAsync': 'await it: when it is your turn', 'Release': 'lets the next one in'}
    WORDS = {'yield': 'yield return x: one more for the foreach outside', 'struct': 'a few values together; b = a makes a copy', 'lock': 'lock (door) { }: only one at a time', 'goto': 'goes on at name:', 'from': 'from x in list where ... orderby ... select ...', 'CancellationTokenSource': 'calls long work off: new CancellationTokenSource()', 'StreamReader': 'reads a file or an answer line by line', 'StreamWriter': 'writes a file: using var f = new StreamWriter(path)', 'Stopwatch': 'how long something takes', 'Thread': 'Thread.Sleep; Task.Run is easier', 'long': 'a big whole number', 'float': 'a small number with a point', 'using': 'using (var x = ...) { }: at the end x is closed, whatever happens', 'StringBuilder': 'a long text, put together piece by piece', 'HttpClient': 'the internet, as in .NET: await client.GetStringAsync("https://...")', 'HttpRequestMessage': 'new HttpRequestMessage(HttpMethod.Post, "https://...")', 'HttpResponseMessage': 'what came back', 'StringContent': 'new StringContent(json, Encoding.UTF8, "application/json")', 'IDisposable': 'what using can close: void Dispose()',
             'if': 'only when it is so', 'else': 'otherwise', 'for': 'again and again, counting', 'foreach': 'once for each: foreach (var x in list)', 'while': 'as long as it is so', 'return': 'ends the method, with its answer', 'switch': 'one of many cases', 'break': 'out of the loop or switch', 'continue': 'the next round', 'new': 'makes one', 'null': 'nothing', 'true': 'yes', 'false': 'no', 'class': 'a thing of your own', 'enum': 'a few names for numbers', 'const': 'never changes',
             'string': 'a text', 'int': 'a whole number', 'double': 'a number with a point', 'bool': 'true or false', 'char': 'one letter', 'var': 'the type of what comes after =', 'void': 'gives nothing back', 'List<>': 'many of one type', 'Dictionary<>': 'finds a value by its key', 'Mood': "how Orcinus feels", 'Math': 'Math.Sqrt, Math.Max ...', 'Console': 'Console.WriteLine goes to Output', 'DateTime': 'DateTime.Now', 'Random': 'new Random().Next(1, 7)',
             'try': 'if something in here goes wrong, catch gets it', 'catch': 'catch (Exception e): e.Message says what', 'finally': 'in any case, at the end', 'throw': 'throw new Exception("...")', 'async': 'a method that can await', 'await': 'waits, and the app stays alive', 'Task': 'what an async method gives back', 'interface': 'what a class has to have', 'abstract': 'the classes made from it write it', 'virtual': 'classes made from it may write it anew', 'override': 'writes it anew', 'base': 'the class this one is made from',
             'is': 'if (x is Song s)', 'as': 'null when it is something else', 'event': 'others can += their methods', 'delegate': 'a kind of method', 'Action': 'a => that gives nothing back', 'Func<>': 'a => ; the last type is what it gives back', 'static': 'belongs to the class, not to one of it', 'extern': 'static extern int f(int a); your own C', 'Exception': 'what is thrown and caught', 'Stack<>': 'last in, first out', 'Queue<>': 'first in, first out', 'HashSet<>': 'each only once', 'byte': '0 to 255', 'TimeSpan': 'how long', 'ref': 'the method may change it', 'params': 'as many as you like'}

    def __init__(self, project):
        super().__init__(project)
        self.bases = {}
        self.functions = {}   # by their names in C#
        for n, (c, gives, takes, many) in cs.functions().items():
            if c in Known.functions and takes[:1] not in (['Control'], ['Form'], ['Link']) and c not in ('close_form', 'format_text'):
                h = Known.functions[c]
                self.functions[sharp.pascal(c)] = Hint(sharp.pascal(c), h.says, sharp.in_sharp(h.example) or '', h.args.replace('...', 'text'))

    def of_control(self, kind):
        out = {}
        for key, label, typ, _ in P.KINDS[kind][2]:
            if (p := cs.property_of(kind, label)) and p[0]:
                out[label] = Hint(label, H.MEANS_HERE.get((kind, key), H.MEANS[key])[0])
            elif key == 'rows':
                out['Items'] = Hint('Items', 'its rows: Items.Add("..."), Items[0], Items.Count, Items.Clear()')
        if kind == 'orcinus':
            out = {'Say': Hint('Say', 'he says it, letter by letter', '', 'text'), 'SetMood': Hint('SetMood', ', '.join(P.FACES), '', 'mood'), 'Mood': Hint('Mood', 'how he feels right now')} | out
        for n, (c, gives, takes, many) in cs.functions().items():
            if takes[:1] != ['Control'] or c in ('set_text', 'set_sub', 'set_picture', 'set_face', 'list_add', 'list_clear', 'list_text') or c not in Known.functions:
                continue
            first = c.split('_')[0]
            fits = first == cs.PREFIX.get(kind, 0) or c == 'chart_clear' and kind == 'bars' or kind == 'activity' and c in ('set_buttons', 'set_mark', 'mark_of', 'set_album', 'set_words') or kind == 'call' and c == 'set_buttons' or c == 'set_count' and kind == 'drawlist' or c == 'scroll_to' and kind in ('list', 'drawlist', 'lyrics', 'chat', 'log')
            if fits:
                m = sharp.pascal(c.removeprefix(first + '_') if first in cs.PREFIX.values() else c)
                out[m] = Hint(m, Known.functions[c].says, '', ', '.join(Known.functions[c].args.replace('...', 'text').split(', ')[1:]))
        for e in P.KINDS[kind][3]:
            out[P.EVENTS[e]] = Hint(P.EVENTS[e], H.WHEN_HERE.get((kind, e), H.WHEN[e]) + ': += a method of yours')
        for f, says in ({'TouchX': 'where the finger is', 'TouchY': 'where the finger is', 'TouchDown': 'a finger is on it', 'Row': 'the row to draw', 'Key': 'which key'}).items():
            if f == 'Row' and kind in ('list', 'grid', 'lyrics', 'chat', 'bars'):
                out[f] = Hint(f, 'the row held or tapped; in Scrolled the first one seen')
            if kind in ('canvas', 'drawlist') and f != 'Key' or kind in ('keypad', 'media', 'activity', 'call') and f == 'Key':
                out[f] = Hint(f, says)
        if kind == 'call':
            out['State'] = Hint('State', 'what it is now: CallState.Incoming, Calling, Ringing, Active, Held or None')
            out['Muted'] = Hint('Muted', 'the microphone is off')
        return [*out.values(), Hint('X', 'from the left'), Hint('Y', 'from the top'), Hint('Width', 'how wide'), Hint('Height', 'how high'), Hint('Name', 'its name'), Hint('Tag', 'yours: put anything there')]

    def classes(self, text):
        """name -> the text between its braces, of every class in the project."""
        out = {}
        for t in [text, *(p.read_text() for n, p in (self.project.sharps() if self.project else {}).items())]:
            for m in re.finditer(r'\b(?:class|interface|struct)\s+(\w+)([^{;]*)\{', t):
                i, deep = m.end(), 1
                while i < len(t) and deep:
                    deep += (t[i] == '{') - (t[i] == '}')
                    i += 1
                out.setdefault(m[1], t[m.end():i - 1])
                self.bases[m[1]] = re.findall(r'\w+', m[2].split(' where ')[0].split(':')[1])  if ':' in m[2] else []
        return out

    def all_of(self, t, cl):
        """What a class has, and what it has from the ones it is made from."""
        out, left = {}, [t.split('<')[0]]
        while left and len(out) < 200:
            n = left.pop(0)
            if n not in cl and n in (ours := self.ours()):
                out |= {k: h for k, h in ours[n][0].items() if k not in out}
                left += ours[n][1]
            elif n in cl:
                for h in self.members(cl.pop(n)):
                    out.setdefault(h.name if hasattr(h, 'name') else h[0], h)
                left += self.bases.get(n, [])
            elif n.endswith('Exception'):
                out |= {k: Hint(k, says, '', args) for k, (says, args) in self.ERROR.items()}
        return list(out.values())

    @staticmethod
    @functools.lru_cache(None)
    def ours():
        """What the classes in own.cs have, HttpClient for one: name -> (its hints, what it is made from)."""
        def said(t):
            return t if isinstance(t, str) else said(t[1]) + '[]' if t[0] == 'arr' else said(t[1]) + '?' if t[0] == 'opt' else f'({", ".join(map(said, t[2:]))})' if t[0] == 'tup' else f'{t[1]}<{", ".join(map(said, t[2:]))}>' if t[0] == 'gen' else {'list': 'List', 'dict': 'Dictionary'}.get(t[0], t[0]) + f'<{", ".join(map(said, t[1:]))}>'
        out = {}
        for m in cs.own():
            if m[0] == 'class' and not m[2].endswith('Exception'):
                have = out[m[2]] = {}, [b if isinstance(b, str) else b[1] for b in m[3]]
                for k in m[4]:
                    if k[0] not in ('field', 'func', 'prop') or k[2][:3] == 'op_':
                        continue
                    static, words = (k[4], k[5]) if k[0] == 'field' else (k[6], k[7])
                    if static or not ('public' in words or 'abstract' in words) or 'makes' in words:
                        continue
                    for n, t, args in [(n, k[2], None) for n, _ in k[3]] if k[0] == 'field' else [(k[2], k[3], ', '.join(p[0] for p in k[4]) if k[0] == 'func' else None)]:
                        have[0].setdefault(n, Hint(n, Sharp.SAYS.get(n, said(t)), '', args))
        return out

    def brings(self, call):
        """What comes out of await x.SendAsync(...)."""
        return next((f[3][2] for m in cs.own() if m[0] == 'class' and not m[6] for f in m[4] if f[0] == 'func' and f[2] == call and f[3][0] == 'gen' and isinstance(f[3][2], str)), '')

    def members(self, body):
        flat, deep = '', 0
        for c in body:
            deep -= c == '}'
            flat += c if not deep else ''
            deep += c == '{'
        for m in re.finditer(r'(?:^|[;{}\s])(static )?([\w<>\[\], ]*?[\w>\]]) (\w+)\s*(?:\(([^()]*)\)|(?=[;=,{]))', flat):
            if m[2].split()[-1] not in ('return', 'new', 'class', 'public'):
                yield Hint(m[3], f'{m[2].split()[-1]}, yours', '', m[4])

    def type_of(self, name, text):
        m = list(re.finditer(rf'\b((?:List|Dictionary|Stack|Queue|HashSet)<[^;=()]*>|\w+(?:<\w+>)?)((?:\[\])?)\s+{name}\b(?=\s*(?:=|;|,|\)|in\b))', text))
        if not m:
            return ''
        t = m[-1][1] + m[-1][2]
        if t == 'var' and (n := re.match(r'\s*=\s*await\s+[\w.]+\.(\w+)\(', text[m[-1].end():])):
            return self.brings(n[1]) or t
        return n[1] if t == 'var' and (n := re.match(r'\s*=\s*new\s+(?:\w+\.)*([\w<>, ]+)', text[m[-1].end():])) else t

    def at(self, before, after='', all=False):
        line = before[before.rfind('\n') + 1:]
        if m := re.search(r'\b[Ss]et(?:_?[Mm]ood)\("(\w*)$', line):
            return len(m[1]), self.best(m[1], [Hint(f, "one of Orcinus' moods") for f in P.FACES], True)
        if m := re.search(r'\bDrawIcon\("([\w-]*)$', line):
            return len(m[1]), self.best(m[1], [Hint(i, 'an icon') for i in P.ICONS], True)
        if self.inside(line) or before.rfind('/*') > before.rfind('*/'):
            return 0, []
        controls = self.controls()
        if m := re.search(r'(?:\b(\w+)\.)?\b(\w+)(?:\[[^]]*\])?\.(\w*)$', line):
            form, who, word = m[1], m[2], m[3]
            fs = re.findall(r'^void (\w+?)_\w+\((?:Control|object|control) \*?(\w+)', before, re.M)
            hs = lambda d: [Hint(n, says, '', args) for n, (says, args) in d.items()]
            mine = self.project.forms if self.project else {}
            if who in controls and (not form or form in mine) or who == 'orcinus':
                of = self.of_control(controls.get(who, ('orcinus',))[0])
            elif fs and fs[-1][1] == who and fs[-1][0] in controls:
                of = self.of_control(controls[fs[-1][0]][0])
            elif who in mine:
                of = [Hint('Show', 'on top of this one; the back arrow returns', '', ''), Hint('Close', 'back to the form before', '', ''), Hint('Title', 'its heading'), Hint('Fullscreen', 'no heading and no status bar'), Hint('Orientation', 'how it is held: = Orientation.L, .P, .LR or .PR; .Auto is any'), Hint('Autorotate', 'false: it never turns by itself'), Hint('KeepOpen', 'true in the Back event: the form stays')] + [Hint(P.EVENTS[e], H.WHEN[e] + ': += a method of yours') for e in P.FORM_EVENTS] + [Hint(c['name'], P.KINDS[c['kind']][0]) for c in mine[who].controls]
            elif who == 'Items':
                of = [Hint('Add', 'one more row at the end', '', 'text'), Hint('Clear', 'takes all rows out', '', ''), Hint('Count', 'how many rows')]
            elif who in ('Text', 'SmallText', 'Title', 'Says'):
                of = hs(self.TEXT)
            elif who in self.STATIC:
                of = hs(self.STATIC[who])
            else:
                t, cl = self.type_of(who, before), self.classes(before + after)
                row = re.search(rf'\b{who}\[[^]]*\]\.\w*$', line)
                if row:
                    t = m2[1] if (m2 := re.match(r'List<(.*)>$', t)) else t.removesuffix('[]')
                of = hs(self.TEXT) if t == 'string' else hs(self.LIST | self.MORE | self.LINQ) if t.startswith('List<') else hs(self.DICT) if t.startswith('Dictionary<') else hs({'Length': ('how many', None)} | self.LINQ) if t.endswith('[]') else self.all_of(t, cl) if t.split('<')[0] in cl else hs(self.STACK) if t.startswith('Stack<') else hs(self.QUEUE) if t.startswith('Queue<') else hs(self.SET) if t.startswith('HashSet<') else hs(self.ERROR) if t.endswith('Exception') else hs(self.DATE) if t == 'DateTime' else hs(self.SPAN) if t == 'TimeSpan' else hs({'Next': ('a whole number, the second one is never reached', 'from, to'), 'NextDouble': ('0 to 1', '')}) if t == 'Random' else self.all_of(t, cl) if t.split('<')[0] in self.ours() else []
            return len(word), self.best(word, [*of, *([Hint('ToString', 'a text of it', '', '')] if of else [])], True)
        word = re.search(r'\w*$', line)[0]
        if word[:1].isdigit() or len(word) < 2 and not all:
            return 0, []
        text = before[:len(before) - len(word)] + ' ' + after
        every = {n: Hint(n, f'{P.KINDS[k][0]} on {f}') for n, (k, f) in controls.items()}
        every |= {f: Hint(f, 'a form', f'{f}.Show();') for f in (self.project.forms if self.project else [])}
        every |= {n: h for n, h in self.own(text).items() if n not in every} | self.functions | {'Close': Hint('Close', 'back to the form before', 'Close();', '')} | {n: Hint(n, 'a class, yours') for n in self.classes(text)} | {n: Hint(n, says) for n, says in self.WORDS.items()}
        if len(word) > 2:
            for w in re.findall(r'\b[A-Za-z_]\w{3,}', re.sub(r'"(?:\\.|[^"\\\n])*"|/\*.*?\*/|//[^\n]*', ' ', text, flags=re.S)):
                every.setdefault(w, Hint(w))
        return len(word), self.best(word, list(every.values()), all)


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
        b = GtkSource.Buffer(language=GtkSource.LanguageManager.get_default().get_language('c-sharp' if isinstance(self.known, Sharp) else 'c'), style_scheme=self.studio.scheme(), highlight_matching_brackets=False)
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

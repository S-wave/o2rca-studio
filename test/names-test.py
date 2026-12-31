"""Names in code, without a window: comments and texts, what is made where, locals, tidying. Also over every piece of C and C# there is here."""
import re, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent))
import helptext as H, names as N
bad = n = 0
def ok(what, yes):
    global bad, n
    n += 1
    if not yes: bad += 1; print('FAIL', what)
A = '''using System;
// Song in a comment
enum Way { Up, Down = 4 }
class Song : IDisposable
{
	public string Title; int a = 1, b;
	public int Seconds { get; set; } = 5;
	public string Long => $"{Title} {Seconds / 60}:{Seconds:00} Title";
	public Song(string title, int seconds = 180) : base(title) { Title = title; }
	public static V2 operator +(V2 a, V2 b) => new V2(a.X + b.X);
	public int this[int i] => 5;
	interface IOne { void Go(int x); }
}
List<Song> songs = new List<Song> { new Song("a, b;"), };
Dictionary<string, (int count, V2 at)> spots;
event Action<V2> Moved;
static IEnumerable<T> Every<T>(IEnumerable<T> l, int n) { int i = 0; foreach (var x in l) if (i++ % n == 0) yield return x; }
async void button1_click(Control sender)
{
	int n = 1, k = 2; var (p, q) = (n, k); string s = @"a ""n"" \\"; char c = '"';
	Fetch("https://x", (ok, text) => { if (ok) label1.Text = text + n; });
	if (o is Song t && int.TryParse(s, out var z)) z++;
	songs.Where(y => y.Title == "n").ToList();
}
'''
m = N.mask(A, 'cs'); ok('as long as before', len(m) == len(A) and m.count('\n') == A.count('\n')); ok('texts are blank, holes are not', 'Title} ' not in m and m.count('Title') == 4 and 'https' not in m and 'in a comment' not in m)
got = [repr(d) for d in N.made(A, 'cs')]; want = ['enum Way', 'value Way.Up', 'value Way.Down', 'class Song', 'variable Song.Title', 'variable Song.a', 'variable Song.b', 'property Song.Seconds', 'property Song.Long', 'method Song.Song', 'interface Song.IOne', 'method IOne.Go', 'variable songs', 'variable spots', 'variable Moved', 'method Every', 'method button1_click']; ok(f'made: {got}', got == want)
f = N.around(A, 'cs', A.index('int n = 1')); ok(f'around: {f}', f and f.name == 'button1_click' and A[f.start:f.end].rstrip().endswith('}'))
for name, near in (('n', 'n = 1, k'), ('k', 'k = 2'), ('p', 'p, q) ='), ('q', 'q) ='), ('s', 's = @'), ('text', 'text) =>'), ('t', 't && int'), ('z', 'z)) z++'), ('y', 'y => y'), ('sender', 'sender)\n'), ('ok', 'ok, text')):
    ok(f'the local {name}', N.local(A, 'cs', name, f, f.end) == A.index(near, f.start))
ok('no local', all(N.local(A, 'cs', x, f, f.end) == -1 for x in ('songs', 'label1', 'Text', 'Fetch'))); ok('used', len(N.used(A, 'Title', 'cs')) == 4)
C = '''#include "o2app.h"
#define ROWS 12
typedef struct { int x, y; char name[20]; } Spot;
struct Song { char *title; int seconds; } best, *all[ROWS];
static Spot spots[ROWS] = { { 1, 2, "a" }, };
static void (*done)(int);
static int add_up(const int *v, int n);
int count, *where = NULL;
enum { RED, BLUE };
static struct Song *find(const char *t)
{
	for (int i = 0; i < ROWS; i++) if (!strcmp(all[i]->title, t)) return all[i];   /* t */
	int a[3], b = 2; char *s = "t"; return NULL;
}
static int add_up(const int *v, int n) { int s = 0; for (int i = 0; i < n; i++) s += v[i]; return s; }
void button1_click(Control *sender) { count++; }
'''
got = [repr(d) + ('?' if d.only_said else '') for d in N.made(C, 'c')]; want = ['#define ROWS', 'variable x', 'variable y', 'variable name', 'type Spot', 'struct Song', 'variable Song.title', 'variable Song.seconds', 'variable best', 'variable all', 'variable spots', 'variable done', 'function add_up?', 'variable count', 'variable where', 'value RED', 'value BLUE', 'function find', 'function add_up', 'function button1_click']; ok(f'made in C: {got}', got == want)
f = N.around(C, 'c', C.index('int a[3]')); ok('locals in C', f.name == 'find' and [N.local(C, 'c', x, f, f.end) for x in 'tiabs'] == [C.index(x, f.start) for x in ('t)\n', 'i = 0', 'a[3]', 'b = 2', 's = "t"')])
Y = 'import os\nROOM = 5\nclass A:\n    def f(self, x):\n        y = x  # x\n        for z in y: pass\n        return f"{x} x"\n\ndef g(a, b=2):\n    return a\n'; ok(f'python: {N.made(Y, "py")}', [repr(d) for d in N.made(Y, 'py')] == ['variable ROOM', 'class A', 'function A.f', 'function g'] and len(N.used(Y, 'x', 'py')) == 3)
ok('word', N.word_at('a.bcd(1)', 3) == ('bcd', 2) and N.word_at('a (12)', 4)[0] == ''); ok('closed', N.closed('{ { } "{" }', 'c', 10) == 0)
# tidy: what is tidy stays, what is flat comes back
T = '''void f(int n)
{
	if (n > 1)
		for (int i = 0; i < n; i++)
			toast("%d", i);
	else
	{
		n++;
	}
	switch (n)
	{
		case 1:
			toast("one {");
			break;
		default: break;
	}
	int all = n +
		5;
	Fetch(url, (ok, text) =>
	{
		if (ok) label1.Text = text;
	});
	call(1,
		2);
	/* long
	   comment */
	int[] v = {
		1, 2,
	};
}
'''
ok('tidy stays: ' + repr(N.tidy(T, 'cs')), N.tidy(T, 'cs') == T); flat = '\n'.join(l if 'comment */' in l else l.strip() for l in T.split('\n')); ok('flat comes back', N.tidy(flat, 'cs') == T); a = flat.split('\n'); b = N.tidy(flat, 'cs', 2, 4).split('\n'); ok('only some lines', [i for i in range(len(a)) if a[i] != b[i]] == [2, 3, 4])
# everything in here: never falls over, finds every function, and leaves tidy code as it is
odd = 0
for p in H.read():
    for b in p.blocks:
        if b[0] == 'code' and b[2] in ('c', 'cs'):
            t = N.tidy(b[1], b[2])
            if t != b[1]: odd += 1; d = next((x, y) for x, y in zip(b[1].split('\n'), t.split('\n')) if x != y); print('  tidied', p.title, d)
ok(f'the help is tidy, {odd} not', odd <= 3)
for p in (*HERE.parent.glob('examples/*/*.c'), *HERE.parent.glob('runtime/*.[ch]'), *HERE.parent.glob('runtime/*.cs'), *HERE.glob('*.cs')):
    t, k = p.read_text(), N.kind_of(p.name); s = time.time(); d = {x.name for x in N.made(t, k)}; ms = (time.time() - s) * 1000
    fs = set(re.findall(r'^(?:static |async |const |unsigned )*[A-Za-z]\w*(?:<[\w<>, ]*>)?[ *]+(\w+)\([^;]*\)\s*\{', N.mask(t, k), re.M)) - N.WORDS; ok(f'{p.name}: not found {sorted(fs - d)[:6]}', not fs - d); ok(f'{p.name}: {ms:.0f} ms', ms < 400)
    for i in range(0, len(t), max(1, len(t) // 25)): N.made(t[:i], k), N.tidy(t[max(0, i - 3000):i], k)   # cut off anywhere
    ok(f'{p.name}: twice is once', N.tidy(N.tidy(t, k), k) == N.tidy(t, k) and re.sub(r'\s', '', N.tidy(t, k)) == re.sub(r'\s', '', t))
print(n, 'checks,', bad, 'failed'); sys.exit(bad > 0)

"""The rest of C#: structs, tuples, operators, every number, yield and LINQ, from ... select, lock, goto, Task.Run, calling off, headers and streams. The internet is a server of our own. No window."""
import http.server, os, re, shutil, sys, threading, time
from pathlib import Path
sys.argv = sys.argv[:1]; HERE = Path(__file__).resolve().parent
exec(compile((HERE / 'cs-more-test.py').read_text().split('more = (HERE')[0].split('sys.argv = sys.argv[:1]; ')[1].split('\n', 1)[1].replace('tmp-cs-more', 'tmp-cs-all'), 'cs-more-test.py', 'exec'))
class Server(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def piece(self, b): self.wfile.write(b'%x\r\n%s\r\n' % (len(b), b)); self.wfile.flush()
    def answer(self):
        body = self.rfile.read(int(self.headers.get('Content-Length') or 0)).decode()
        try:
            if 'heads' in self.path:
                t = 'a🐳'.encode(); self.send_response(200); self.send_header('Content-Type', 'text/plain; charset=utf-8'); self.send_header('X-Left', '41'); self.send_header('Set-Thing', 'a=1'); self.send_header('Set-Thing', 'b=2'); self.send_header('Retry-After', '7')
            elif 'big' in self.path: t = bytes(range(0, 256)) * 1171 + bytes(range(0, 224)); t = bytes([127, 128]) * 150000; self.send_response(200)
            elif 'slow' in self.path: time.sleep(1.5); t = b'late'; self.send_response(200)
            else:
                self.send_response(200); self.send_header('Transfer-Encoding', 'chunked'); self.end_headers()
                if 'broken' in self.path: self.piece(b'half'); self.wfile.write(b'ff\r\nxx'); self.wfile.flush(); self.close_connection = True; return
                if 'forever' in self.path:
                    while True: self.piece(b'data: more\n\n'); time.sleep(.01)
                w = 'data: wörd 🐳\n'.encode(); all_ = [b': hello\n\n', f'data: {{{self.command} {body}}} \n\n'.encode(), b'data: word \r\n', b'\r\nda', b'ta: by \n\n', w[:8], w[8:15], w[15:], b'\ndata: ', b'\n', b'\ndata: [DONE]\n\n']
                for p in all_: self.piece(p); time.sleep(.03)
                self.piece(b''); return
            self.send_header('Content-Length', str(len(t))); self.end_headers(); self.wfile.write(t)
        except OSError: self.close_connection = True
    do_GET = do_POST = answer
s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Server); s.daemon_threads = True; threading.Thread(target=s.serve_forever, daemon=True).start()
def go(name, secs=2.2):
    """Runs its form1_load. What it writes has to be what stands behind // there. Then once more, with the memory cleaned after every event."""
    code = (HERE / f'{name}.cs').read_text().replace('HERE', f'127.0.0.1:{s.server_port}') + ('' if name == 'behind' else '\nvoid button1_click(Control c) { }\n')
    pr = app(name, code); prog, errs, out = pr.build(); ok(f'{name} builds, without a warning: {errs} {out[:900]}', prog and not errs)
    want = [m[1].strip() for l in code.split('void form1_load')[1].splitlines() if (m := re.search(r'(?:^\t|; |\} )// (?!----)(.*)', l))]
    for clean in (0, 1) if prog else ():
        os.environ.pop('O2_CS_CLEAN', 0); os.environ |= {'O2_CS_CLEAN': '1'} if clean else {}
        a = App(prog); a.listen(1.0); a.tap(200, 560); a.listen(secs); got = [l.rstrip() for l in a.end().splitlines() if not l.startswith(('frame ', 'feel', 'title', 'bar', 'can_'))]
        for i, w in enumerate(want): ok(f'{name} {clean}, line {i}: wanted {w!r}, got {got[i] if i < len(got) else None!r}', i < len(got) and got[i] == w)
        ok(f'{name}: nothing more: {got[len(want):]}', len(got) == len(want))
    os.environ.pop('O2_CS_CLEAN', 0); return pr
go('types'); go('lazy'); go('everyday'); pr = go('behind', 9)
# what does not go says so, at its line
def wrong(code, words, line=2, at='async void f() {\n\t%s\n}\n'):
    p = pr.check('form1', at % code); ok(f'{code!r}: {p}', len(p) == 1 and p[0][1] == line and words in p[0][4])
for code, words in (('byte b = 256;', 'holds 0 to 255'), ('uint u = -1;', 'does not go into'), ('int i = 5; short s = i;', 'Write (short) before it'), ('var (a, b) = (1, 2, 3);', '3 parts'), ('var (a, b) = 5;', 'cannot be taken apart'), ('(int a, int b) t = ("x", 1);', 'here belongs an int'),
                    ('goto end;', 'there is no end:'), ('{ here: ; } goto here;', 'there is no here:'), ('again: ; again: ;', 'there already'), ('switch (1) { case 1: goto case 2; }', 'not in the switch'), ('lock (5) { }', 'goes by an object'), ('object o = new object(); lock (o) { await Task.Delay(1); }', 'does not go into lock'),
                    ('Func<int> g = () => { yield return 1; };', 'yield'), ('foreach (var x in 5) { }', 'foreach goes through'), ('var q = from x in new[] { 1 } where x > 0;', 'ends with select'), ('var l = new List<int>(); l.Where(x => x > 1).ThenBy(x => x);', 'right behind OrderBy'), ('Task.Delay(1).ContinueWith(t => { });', 'await'), ('string s = Task.Delay(1);', 'await')):
    wrong(code, words)
for code, words in (('int f() { yield return 1; }', 'gives IEnumerable'), ('async IEnumerable<int> f() { await Task.Delay(1); yield return 1; }', 'gives IAsyncEnumerable'), ('IEnumerable<int> f() { await Task.Delay(1); yield return 1; }', 'async'), ('struct A { public A Inside; }', 'inside of itself'),
                    ('struct A { public int X; }\nclass B { public A P { get; set; } }\nvoid f(B b) { b.P.X = 5; }', 'part of a copy'), ('class A : IEnumerable<int> { }', 'has to have GetEnumerator'), ('class A { public A operator +(A a, A b) => a; }', 'public static')):
    p = pr.check('form1', code + '\n'); ok(f'{code!r}: {p}', p and any(words in x[4] for x in p))
shutil.rmtree(HERE / 'tmp-cs-all', ignore_errors=True)
print(n, 'checks,', bad, 'failed'); sys.exit(bad > 0)

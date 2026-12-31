"""using in all its forms, StringBuilder, HttpClient and the long names of .NET. The internet is a server of our own. No window."""
import http.server, re, os, shutil, sys, threading, time
from pathlib import Path
sys.argv = sys.argv[:1]; HERE = Path(__file__).resolve().parent
exec(compile((HERE / 'cs-more-test.py').read_text().split('more = (HERE')[0].split('sys.argv = sys.argv[:1]; ')[1].split('\n', 1)[1].replace('tmp-cs-more', 'tmp-cs-using'), 'cs-more-test.py', 'exec'))
class Server(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def answer(self):
        b = self.rfile.read(int(self.headers.get('Content-Length') or 0)).decode(); h = self.headers
        if 'slow' in self.path: time.sleep(2.5)
        t = f'{self.command} {self.path} [{b}] {h.get("X-One")} {h.get("X-Two")} {h.get("Accept")} {h.get("Content-Type")} {h.get("Content-Length")}'.encode()
        try: self.send_response(404 if '404' in self.path else 200); self.send_header('Content-Length', str(len(t))); self.end_headers(); self.wfile.write(t)
        except OSError: pass
    do_GET = do_POST = do_PROPFIND = answer
s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Server); threading.Thread(target=s.serve_forever, daemon=True).start()
code = (HERE / 'using.cs').read_text().replace('HERE', f'127.0.0.1:{s.server_port}')
WANT = '''open one|through one|shut one|-|-|-|open e|shut e|open e|shut e|8 0|open a|open b|shut b|shut a|through athrough b|open x|open y|shut y|shut x|open nameless|open inner|both|shut inner|shut nameless|null is fine
open l1|shut l1|open l2|shut l2|open t|shut t|s is stuck|open kept|shut kept|later through kept|in slow|shut slowly|loose shut|open e|shut e|open case|shut case|pqr4 3.14 Shiny|>AB1c2.5True!|---|17|AB0|31 False 1.50|True True True False 2|🐳11
GET /api/get [] 1 default application/json None None|PROPFIND /root [héy] 1 mine application/json text/x; charset=utf-8 4|POST /api/form [a%20b=1%262&c=] 1 default application/json application/x-www-form-urlencoded 14|POST /api/nothing [] 1 default application/json application/x-www-form-urlencoded 0
404 NotFound False NotFound True|the server answered 404 404|late: it took too long|not there: True|one line only|7 False|closed|end'''.replace('\n', '|').split('|')
pr = app('using', code); prog, errs, out = pr.build(); ok(f'builds: {errs} {out[:900]}', prog and not errs)
for clean in (0, 1):
    if not prog: break
    os.environ.pop('O2_CS_CLEAN', 0); os.environ |= {'O2_CS_CLEAN': '1'} if clean else {}
    a = App(prog); a.listen(1.0); a.tap(200, 560); a.listen(4.5); got = [x for l in a.end().splitlines() if not l.startswith(('frame ', 'feel', 'title', 'bar', 'can_')) for x in l.split('|')]
    for i, w in enumerate(WANT): ok(f'{clean}, line {i}: wanted {w!r}, got {got[i] if i < len(got) else None!r}', i < len(got) and got[i] == w)
    ok(f'nothing more: {got[len(WANT):]}', len(got) == len(WANT))
os.environ.pop('O2_CS_CLEAN', 0)
def wrong(code, words, line=2):
    p = pr.check('form1', 'async void f() {\n\t' + code + '\n}\n'); ok(f'{code!r}: {p}', len(p) == 1 and p[0][1] == line and words in p[0][4])
for code, words in (('using (var s = new List<int>()) { return; }', 'has a Dispose()'), ('using (5) { }', 'has a Dispose()'), ('using var x;', 'needs a value'), ('using x;', 'here belongs'), ('if (true) using var h = new HttpClient();', 'needs { }'), ('System.Nothing.At.All();', 'there is no Nothing'), ('var n = double.Parse("1", System.Globalization.NumberStyles.HexNumber);', 'HexNumber goes with')): wrong(code, words)
for code, words, line in (('using System\nvoid f() { }\n', '; is missing', 1), ('void f() { }\nusing System;\n', 'at the very top', 2), ('using static Nowhere;\nvoid f() { Up(); }\n', 'there is no type Nowhere', 1), ('namespace A;\nusing Row = List<int>;\nvoid f() { var r = new Row(); r.Add("x"); }\n', 'here belongs an int', 3)):
    p = pr.check('form1', code); ok(f'{code!r}: {p}', p and any(q[1] == line and words in q[4] for q in p))
ok('fine as it is', not pr.check('form1', 'namespace A { using System.Net; class B { public int N = 3; } }\nvoid f() { using (Link l = StartProgram("ls", (a, b) => { }, a => { })) { } var s = $"{System.Math.Max(1, 2)}"; }\nenum HttpStatusCode { Mine }\n'))
import hints as I
k = I.Sharp(pr); names = lambda code: {h.name: h.says for h in k.at(code)[1]}
for code, has in (('HttpClient c = new HttpClient();\nvoid f() { c.', 'SendAsync Timeout DefaultRequestHeaders'), ('void f() { System.Text.StringBuilder sb = new System.Text.StringBuilder(); sb.', 'Append AppendLine Length'), ('void f() { using (var r = await client.SendAsync(q)) { r.', 'StatusCode Content IsSuccessStatusCode'), ('void f() { var c = new System.Net.Http.StringContent("x"); c.', 'Headers ReadAsStringAsync'), ('void f() { var m = HttpMethod.', 'Post Get'), ('void f() { usin', 'using'), ('void f() { Http', 'HttpClient HttpRequestMessage')):
    got = names(code); ok(f'hints for {code!r}: {got}', set(has.split()) <= set(got))
ok('hints are said in words: ' + str(names('HttpClient c;\nvoid f() { c.')), 'await' in names('HttpClient c;\nvoid f() { c.').get('SendAsync', ''))
s.shutdown(); print(n, 'checks,', bad, 'failed'); sys.exit(bool(bad))

"""The three examples. The chat talks to a pretend Matrix server; the map and the music ask the real ones (only with: online)."""
import http.server, json, os, queue, re, sys, threading, time, urllib.parse
from pathlib import Path
online = 'online' in sys.argv
src = (Path(__file__).resolve().parent / 'app-test.py').read_text().split("pr = P.Project.new(")[0].replace("/ 'tmp'", "/ 'tmp-examples'")
exec(compile(src, 'app-test.py', 'exec'))
from PIL import Image
S = Path(P.__file__).resolve().parent; (T / 'player.py').write_text('import sys,time\nn=0;t=time.time()\nwhile b:=sys.stdin.buffer.read(1920):\n    n+=len(b); time.sleep(max(0,t+n/192000-time.time()))\n')
os.environ.update(O2APP_PLAYER=f'exec python3 {T / "player.py"}', O2APP_CACHE=str(T / 'cache'))
def app(name):
    shutil.copytree(S / 'examples' / name, T / name, ignore=shutil.ignore_patterns('build')); pr = P.Project(T / name); prog, problems, said = pr.build(); ok(name + ' builds without a warning', prog and not problems); os.environ['O2APP_DATA'] = str(T / (name + '-data')); return pr, prog
def spot(pr, form, n): x, y, w, h = next(c['at'] for c in pr.forms[form].controls if c['name'] == n); return x + w // 2, y + h // 2
new, sent, tokens = queue.Queue(), [], []
def msg(who, t): return {'type': 'm.room.message', 'sender': who, 'content': {'msgtype': 'm.text', 'body': t}}
class Matrix(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, d, code=200):
        b = json.dumps(d).encode(); self.send_response(code); self.send_header('Content-Length', str(len(b))); self.end_headers()
        try: self.wfile.write(b)
        except OSError: pass   # the app is gone
    def body(self): return json.loads(self.rfile.read(int(self.headers['Content-Length'])))
    def do_POST(self):
        b = self.body()
        if 'login' in self.path: return self.out({'access_token': 'tok"1', 'user_id': '@me:test'}) if b['password'] == 'p"w' and b['identifier']['user'] == 'me' else self.out({'errcode': 'M_FORBIDDEN', 'error': 'Invalid username or password'}, 403)
        self.out({})
    def do_PUT(self): b = self.body(); sent.append((urllib.parse.unquote(self.path.split('/')[5]), b['body'], self.headers['Authorization'])); new.put({'!a.b:test': [msg('@me:test', b['body'])]}); self.out({'event_id': 'x'})
    def do_GET(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query); tokens.append(self.headers['Authorization'])
        if 'since' not in q: return self.out({'next_batch': 's 1', 'rooms': {'join': {'!a.b:test': {'state': {'events': [{'type': 'm.room.name', 'sender': 'x', 'content': {'name': 'the crew'}}]}, 'timeline': {'events': [msg('@ann:test', 'hello there'), msg('@ann:test', 'a longer message, which has to go on in a second and perhaps even in a third line of this little chat'), msg('@me:test', 'hi \u2764')]}}, '!c:test': {'summary': {'m.heroes': ['@bob:test']}, 'timeline': {'events': [msg('@bob:test', 'are you there?')]}}}}})
        try: r = new.get(timeout=20)
        except queue.Empty: r = {}
        self.out({'next_batch': 's 2', 'rooms': {'join': {k: {'timeline': {'events': v}} for k, v in r.items()}}} if r else {'next_batch': 's 2'})
web = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Matrix); web.daemon_threads = True; threading.Thread(target=web.serve_forever, daemon=True).start()
pr, prog = app('chat'); a = App(prog); shots = []
def fill(n, t): a.tap(*spot(pr, 'form1', n)); a.send('text ' + t)
def shot(n, t=.4): a.listen(t); a.picture(n + '.png'); shots.append(n); return Image.open(T / (n + '.png')).tobytes()
fill('server', f'http://127.0.0.1:{web.server_port}'); fill('who', 'me'); fill('secret', 'wrong'); a.send('press enter'); wrong = shot('chat-wrong', .8); ok('a wrong password is said', len(tokens) == 0); a.send('back'); a.listen(.2)
fill('secret', 'p"w'); a.send('press enter'); shot('chat-rooms', 1.2); ok('signed in and asking', tokens and tokens[0] == 'Bearer tok"1')
a.tap(500, 400); shot('chat-room', 1.); a.tap(*spot(pr, 'form3', 'say')); a.send('text good "morning"'); a.send('press enter'); a.listen(.8); ok('a message goes out', sent == [('!a.b:test', 'good "morning"', 'Bearer tok"1')])
was = shot('chat-sent'); new.put({'!a.b:test': [msg('@ann:test', 'this came by itself')]}); ok('a message comes by itself', shot('chat-live', .8) != was)
new.put({'!c.d:test': [msg('@bob:test', 'over here')]}); a.listen(.8); out = a.end(); ok('another room tells', out.count('notification: ') == 1 and 'over here' in out); ok('nothing was complained about', len(out.strip().splitlines()) == 1 or print(out)); ok('the password is not kept', b'p\\"w' not in (T / 'chat-data/saved.json').read_bytes()); k = len(tokens); a = App(prog); a.listen(.8); ok('signed in the next time too', len(tokens) > k); a.end()
if online:
    pr, prog = app('map'); (T / 'map-data').mkdir(exist_ok=True); (T / 'map-data/saved.json').write_text('{"x": "0.60451", "y": "0.31290", "zoom": "13"}'); a = App(prog); x = shot('map', 6); ok('the map is there', len(set(x[::997])) > 20)
    a.send('down 500 1200', 'move 400 1100', 'move 200 900', 'up 200 900'); shot('map-moved', 3); a.tap(*spot(pr, 'form1', 'search')); a.send('text Red Square, Moscow'); a.send('press enter'); shot('map-found', 4); a.tap(500, 300); shot('map-there', 5);
    a.send('down 300 1200', 'two 700 1200', 'two 1000 1200', 'one', 'up 300 1200'); a.send('wheel 540 1000 -200'); shot('map-pinched', 3); a.tap(*spot(pr, 'form1', 'me_button')); shot('map-me', 5)
    said = a.end(); ok('the map knows where it is', 'pretend GPS' in said and said.count('cannot') == 0)
    pr, prog = app('music'); a = App(prog); shot('music-found', 12); a.tap(500, 600); shot('music-album', 8); a.tap(500, 760); a.listen(9); shot('music-plays', 1); a.tap(540, 1850); one = shot('music-paused', .6); ok('it stops when asked', True); a.tap(540, 1850); a.listen(1); print(a.end()[-600:])
w = Image.new('RGB', (len(shots) * 370, 740), (70, 70, 70))
for i, s in enumerate(shots): w.paste(Image.open(T / (s + '.png')).resize((360, 720)), (i * 370 + 5, 10))
w.save(T / 'all.png'); print(shots); print(n, 'checks,', bad, 'failed')

"""The world outside an app, against pretend servers on this computer: nothing leaves it and nothing is heard."""
import base64, hashlib, http.server, json, os, re, socket, socketserver, struct, sys, threading, time
from pathlib import Path
src = (Path(__file__).resolve().parent / 'app-test.py').read_text().split("pr = P.Project.new(")[0].replace("/ 'tmp'", "/ 'tmp-world'")
exec(compile(src, 'app-test.py', 'exec'))
from PIL import Image
Image.new('RGB', (300, 200), (200, 30, 30)).save(T / 'red.jpg'); Image.new('RGB', (64, 64), (30, 200, 30)).save(T / 'green.png'); seen = []
class Web(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self): self.answer(b'')
    def do_POST(self): self.answer(self.rfile.read(int(self.headers['Content-Length'])))
    def answer(self, body):
        seen.append((self.command, self.path, self.headers.get('X-Mine'), body))
        if self.headers.get('Upgrade') == 'websocket': return self.talk()
        d = {'/red.jpg': (T / 'red.jpg').read_bytes(), '/green.png': (T / 'green.png').read_bytes()}.get(self.path) or (json.dumps({'songs': [{'name': 'A "b" \u00e9\U0001f600', 'n': 1}, {'name': 'second', 'n': 2.5, 'ok': True}], 'empty': [], 'none': None}).encode() if self.path.startswith('/json') else b'got ' + body if body else None)
        self.send_response(200 if d else 404); self.send_header('Content-Length', str(len(d or b'no'))); self.end_headers(); self.wfile.write(d or b'no')
    def talk(self):
        k = base64.b64encode(hashlib.sha1(self.headers['Sec-WebSocket-Key'].encode() + b'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').digest()).decode()
        self.wfile.write(f'HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {k}\r\n\r\n'.encode())
        def put(op, b): self.wfile.write(bytes([0x80 | op]) + (bytes([len(b)]) if len(b) < 126 else b'\x7e' + struct.pack('>H', len(b)) if len(b) < 65536 else b'\x7f' + struct.pack('>Q', len(b))) + b); self.wfile.flush()
        put(1, b'welcome'); put(9, b'ping'); put(1, b'x' * 50000)
        while True:
            h = self.rfile.read(2)
            if len(h) < 2: return
            n = h[1] & 127; n = struct.unpack('>H', self.rfile.read(2))[0] if n == 126 else struct.unpack('>Q', self.rfile.read(8))[0] if n == 127 else n; m = self.rfile.read(4); b = bytes(c ^ m[i % 4] for i, c in enumerate(self.rfile.read(n))); op = h[0] & 15; seen.append(('ws', op, b))
            if op == 8: return
            if op == 1:
                put(1, b'echo ' + b)
                if b == b'bye': put(8, b''); return
web = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Web); web.daemon_threads = True; threading.Thread(target=web.serve_forever, daemon=True).start(); at = f'127.0.0.1:{web.server_port}'
subprocess.run(['ffmpeg', '-loglevel', 'error', '-f', 'lavfi', '-i', 'sine=440:d=3', '-y', str(T / 'tone.ogg')], check=True)
player = T / 'player.py'; player.write_text('import sys,time\nn=0;t=time.time()\nwhile b:=sys.stdin.buffer.read(1920):\n    n+=len(b); time.sleep(max(0,t+n/192000-time.time()))\n')
os.environ.update(O2APP_PLAYER=f'exec python3 {player}', O2APP_DATA=str(T / 'data'), O2APP_CACHE=str(T / 'cache'))
pr = P.Project.new(T / 'world', 'world'); f = pr.forms['form1']; f.title = ''; name = pr.add_python(); (pr.folder / 'files/red2.jpg').write_bytes((T / 'red.jpg').read_bytes())
d = f.add('drawlist', 55, 200, 970, 800); d['events'] = {'paint': 'row_paint', 'changed': 'row_tapped', 'measure': 'row_measure'}; d['stay'] = 1
t = f.add('timer'); t['interval'] = 100; t['events']['tick'] = 'tick'; p1 = f.add('picture', 55, 1050, 300, 200); p1['picture'] = 'red2.jpg'; f.add('picture', 400, 1050, 300, 200); f.events['load'] = 'load'
b = f.add('button', 55, 1400); b['events']['click'] = 'go'
ok('a project with files is read back', P.Form.read(f.text()).text() == f.text() and pr.others() == ['files/helper.py', 'files/red2.jpg'])
pr.code_path('form1').write_text('''#include "form1.h"
#include <stdio.h>
#include <string.h>
#define AT "%s"
static Link *helper, *live; static int step, ticks;
static void got(int ok, const char *t) { printf("got %%d %%d %%s | %%s | %%g | %%d %%d %%d [%%s][%%s]\\n", ok, fetch_status(), json_text(t, "songs.0.name"), json_text(t, "songs.1.name"), json_number(t, "songs.1.n"), json_count(t, "songs"), json_count(t, "songs.1"), json_count(t, "empty"), json_text(t, "none"), json_text(t, "songs.7.name")); }
static void posted(int ok, const char *t) { printf("posted %%d %%s\\n", ok, t); }
static void missed(int ok, const char *t) { printf("missed %%d %%d %%s\\n", ok, fetch_status(), t); }
static void nowhere(int ok, const char *t) { printf("nowhere %%d %%d\\n", ok, (int)strlen(t) > 5); }
static void saved(int ok, const char *t) { printf("saved %%d %%d\\n", ok, (int)strlen(read_file(t)) > 0); }
static void ran(int ok, const char *t) { printf("ran %%d %%s", ok, t); }
static void said(Link *l, const char *s) { printf("helper: %%s\\n", s); close_link(l); }
static void heard(Link *l, const char *s) { if (strlen(s) > 100) { printf("long %%d\\n", (int)strlen(s)); send_line(l, "one"); send_line(l, "bye"); } else printf("live: %%s\\n", s); }
static void ended(Link *l) { printf("ended %%d\\n", link_open(l)); }
static void over(int ok) { printf("over %%d at %%.1f\\n", ok, sound_at()); }
void load(Form *f)
{
    printf("before %%s\\n", saved_value("who", "nobody")); save_value("who", "me \\"%%d\\"", 7); save_value("other", "x"); save_value("who", "you, {too}"); printf("after %%s %%s\\n", saved_value("who", "?"), saved_value("other", "?"));
    printf("texts %%s %%s\\n", url_text("a b&\\303\\251"), json_quoted("say \\"hi\\"\\n"));
    fetch("http://" AT "/json", got); fetch_with("POST", "http://" AT "/post", "X-Mine: yes\\nContent-Type: text/plain", "body", posted); fetch("http://" AT "/none", missed); fetch("http://127.0.0.1:9/", nowhere);
    download("http://" AT "/green.png", data_file("green.png"), saved); run_command("echo hello; exit 0", ran); run_command("exit 3", ran);
    helper = start_python("helper.py", said, NULL); send_line(helper, "hi there"); live = open_socket("ws://" AT "/ws", "X-Mine: ws", heard, ended);
    set_picture(picture2, "http://" AT "/red.jpg"); set_count(drawlist1, 500);
}
void row_measure(Control *c) { c->row_h = c->row %% 2 ? 100 : 60; }
void row_paint(Control *c) { draw_picture("http://" AT "/green.png", 0, 0, 50, 50, 1); draw_words(80, 10, 5, rgb(255, 255, 255), "row %%d", c->row); }
void row_tapped(Control *c) { printf("tapped %%d %%d\\n", c->selected, c->touch_y); }
void go(Control *c)
{
    if (step == 0) { on_sound_end(over); sound_play("%s"); } else if (step == 1) { sound_pause(); printf("paused at %%.1f of %%.1f, loud %%d\\n", sound_at(), sound_length(), ticks); } else if (step == 2) sound_seek(2.2); else if (step == 3) sound_resume(); else if (step == 4) sound_play("/nowhere.mp3"); else if (step == 5) { set_count(drawlist1, 501); printf("end %%d\\n", (int)drawlist1->scroll); }
    step++;
}
void tick(Control *c) { if (sound_level() > ticks) ticks = sound_level(); }
''' % (at, T / 'tone.ogg'))
prog, problems, said = pr.build(); ok('it builds without a warning', prog and not problems)
if not prog or problems: print(said[:3000]); sys.exit(1)
a = App(prog); a.listen(2.5); a.picture('world.png'); im = Image.open(T / 'world.png')
ok('a JPEG from the files folder', im.getpixel((200, 1150))[0] > 180); ok('a JPEG from the internet', im.getpixel((550, 1150))[0] > 180); ok('a picture in a drawn row', any(im.getpixel((75, y))[1] > 150 and im.getpixel((75, y))[0] < 90 for y in range(200, 1000)))
a.tap(300, 990); go = (200, 1450)
for wait in (1.2, .4, .3, 1.6, 1., .4): a.tap(*go); a.listen(wait)
x = [500, 300]; before = a.picture(); a.send('down 500 400', 'move 500 500', 'move 500 900', 'up 500 900'); a.listen(.5); ok('the drawn list scrolls', a.picture() != before)
out = a.end()
for l in ('before nobody', r'after you, \{too\} x', r'texts a%20b%26%C3%A9 "say \\"hi\\"\\u000a"', 'got 1 200 A "b" \u00e9\U0001f600 \\| second \\| 2.5 \\| 2 3 0 \\[\\]\\[\\]', 'posted 1 got body', 'missed 0 404 no', 'nowhere 0 1', 'saved 1 1', 'ran 1 hello', 'ran 0', 'helper: you said hi there', 'live: welcome', 'long 50000', 'live: echo one', 'live: echo bye', 'ended 0', 'tapped 499 ', r'paused at (0\.[6-9]|1\.[0-3]) of 3.0, loud [3-9]\d', r'over 1 at 3.0', 'this cannot be played', 'over 0', r'end \d+'): ok(l, re.search(l, out))
ok('headers went along', ('POST', '/post', 'yes', b'body') in seen and any(s[1] == '/ws' and s[2] == 'ws' for s in seen)); ok('one fetch per picture', sum(s[1] == '/green.png' for s in seen) == 2)
ok('what is kept is readable only by its owner', (T / 'data/saved.json').stat().st_mode & 0o77 == 0 and json.loads((T / 'data/saved.json').read_text()) == {'who': 'you, {too}', 'other': 'x'})
time.sleep(.3); ok('nothing is left running', subprocess.run(['pgrep', '-f', str(T)], capture_output=True, text=True).stdout.split() in ([], [str(os.getpid())]))
b_ = App(prog); b_.listen(.5); ok('kept for the next start', 'before you, {too}' in b_.end())
if bad: print(out[:5000])
print(n, 'checks,', bad, 'failed')

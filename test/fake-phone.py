#!/usr/bin/env python3
"""In ssh's place: runs the words here, in a home of its own. With --shell: the shell's side of an app's socket, nothing drawn."""
import os, socket, subprocess, sys, threading, time
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tmp-phone'); os.makedirs(H + '/o2rca', exist_ok=True)
if sys.argv[1:] != ['--shell']:
    os.environ.update(HOME=H, O2_SOCK=H + '/sock', O2_FONTS=os.path.join(os.path.dirname(H), '..', 'fonts')); os.chdir(H); os.execvp('sh', ['sh', '-c', sys.argv[-1]])
try: os.unlink(H + '/sock')
except FileNotFoundError: pass
s = socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET); s.bind(H + '/sock'); s.listen(4); log = open(H + '/log', 'a', buffering=1)
def serve(c):
    while True:
        try: d, fds, _, _ = socket.recv_fds(c, 999, 8)
        except OSError: d = b''
        if d[:4] == b'try ':
            i, name = d[4:].decode().split('\t'); b = f'{H}/.cache/o2rca-studio/{i}/app'; os.makedirs(f'{H}/o2rca/apps/{i}', exist_ok=True)
            tried.append(subprocess.Popen(['sh', '-c', '"$0"; echo o2-exit $?', b], cwd=f'{H}/o2rca/apps/{i}', stdin=subprocess.DEVNULL, stdout=fds[0], stderr=fds[0], start_new_session=True, env={**os.environ, 'HOME': H, 'O2APP_SOCK': H + '/sock', 'O2APP_ID': i, 'O2APP_TRY': '1', 'O2APP_NAME': name, 'O2RCA_FONTDIR': H + '/../../fonts'})); c.send(b'ok')
        for f in fds if d else []: os.close(f)
        if not d: log.write('gone\n'); return
        if d[:1] == b'L':
            if d[1:2] == b'1': log.write('frame\n'); c.send(b'drawn')
            continue
        t = d.decode(); log.write(t + '\n'); w = t.split()
        if w[0] == 'state': c.send(open(H + '/state').read().encode() if os.path.exists(H + '/state') else b'ok')
        elif w[0] == 'tiles': c.send(b'ok')
        elif w[0] == 'draws': c.send(b'1')
        elif w[0] == 'delete': c.send(b'no')
        elif w[0] == 'untry':
            try: os.killpg(tried[-1].pid, 15)
            except OSError: pass
            c.send(b'ok')
        elif w[0] == 'hello': c.send(b'size 1440 2882 1333'); c.send(b'seen 1'); apps.append(c); 
apps = []; tried = []
def taps():   # lines written to "do" go to the app
    while True:
        try: t = open(H + '/do').read(); os.unlink(H + '/do')
        except FileNotFoundError: time.sleep(.02); continue
        for l in t.splitlines(): apps[-1].send(l.encode()); time.sleep(.02)
threading.Thread(target=taps, daemon=True).start()
while True: threading.Thread(target=serve, args=(s.accept()[0],), daemon=True).start()

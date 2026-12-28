"""Runs an app against a stand-in for the shell: says hello back, looks, and tells when things came. Nothing is shown anywhere."""
import os, select, socket, subprocess, sys, time
p = f'/tmp/stand-in-{os.getpid()}'; s = socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET); s.bind(p); s.listen(1); t = time.time()
a = subprocess.Popen([sys.argv[1]], env={**os.environ, 'O2APP_SOCK': p, 'O2APP_ID': os.environ.get('O2_ID', 'try'), 'O2APP_NAME': 'try', 'O2RCA_FONTDIR': '/home/soundwave/o2rca/share'}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
c, _ = s.accept(); at = lambda: '%.2f s' % (time.time() - t); print('came', at()); c.send(b'seen 1'); n = 0
while time.time() < t + float(sys.argv[2]) and a.poll() is None:
    if not select.select([c], [], [], .1)[0]: continue
    b = c.recv(1 << 19)
    if not b: break
    n += 1
    if n <= 6: print(at(), b[:70])
print('ended by itself' if a.poll() is not None else 'still running', a.poll(), n, 'messages,', at()); a.poll() is None and a.terminate(); print(a.communicate(timeout=30)[0].decode(errors='replace')[-600:])

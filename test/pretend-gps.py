"""A GPS receiver for the tests: nothing yet, then Red Square."""
import socket, time
s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(('127.0.0.1', 10987)); s.listen(4); s.settimeout(60)
c, _ = s.accept()
for f in ['GNGGA,1,,,,,0,3,,,M,,M,,', 'GNRMC,1,V,,,,,,,1,,,N'] + ['GNGGA,1,5545.2340,N,03737.2480,E,1,9,0.8,150.0,M,,M,,', 'GNRMC,1,A,5545.2340,N,03737.2480,E,3.0,90.0,1,,,A'] * 40:
    x = 0
    for k in f: x ^= ord(k)
    try: c.sendall(f'${f}*{x:02X}\r\n'.encode())
    except OSError: break
    time.sleep(.1)

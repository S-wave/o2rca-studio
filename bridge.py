"""The PC's end of the phone's debug bridge (Settings > Developer on the phone).

It finds a way to the phone by itself: the bridge's own line in the USB cable, the cable's network,
Wi-Fi, the old ssh, Bluetooth. Whatever it finds stays open for a while, so the next command starts
at once. Studio uses the same connection.

The first time the two are paired: this computer says what it is called, the phone asks its user, and
both show the same number. That is done with the cable (or Bluetooth), never over Wi-Fi.
"""
import base64, glob, json, os, re, select, shlex, socket, subprocess, sys, termios, time, tty
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOME = Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config')) / 'o2rca-bridge'
KEY, HOSTS, STATE = HOME / 'key', HOME / 'known_hosts', HOME / 'ways.json'
ROOM = os.environ.get('XDG_RUNTIME_DIR', '/tmp')
OLD_WAYS = HOME.parent / 'o2rca-studio-phone'
PORT, CHANNEL, CABLE_NET = int(os.environ.get('O2DEV_PORT', 4747)), 22, os.environ.get('O2DEV_AT', '172.16.42.1')
REMOTE = os.environ.get('O2DEV_REMOTE', '/usr/local/sbin/o2rca-dev')


class Away(Exception):
    pass


def called():
    """What the phone calls this computer: its own name, or whose it is when that name says nothing."""
    n = state().get('called') or socket.gethostname().split('.')[0]
    if n.isdigit():
        n = ''   # the beginning of an address
    if n.lower() in ('', 'localhost', 'fedora', 'ubuntu', 'debian', 'archlinux', 'arch', 'linux', 'mint', 'manjaro', 'pc', 'desktop'):
        n = f"{os.environ.get('USER', 'somebody')}'s {n.capitalize() or 'computer'}"
    return ' '.join(n.split())[:40]


def my_name():
    """The line before ssh begins, for a phone that is about to ask its user."""
    return f'o2rca-name {called()}\n'.encode()


# ---- the serial line in the cable: packets, as the phone's o2rca-dev.c describes them ----

def cable():
    """The bridge's own serial port, when a phone that has one is plugged in."""
    if fake := os.environ.get('O2DEV_PC_TTY'):   # tests; 'none': never the real phone that happens to be plugged in
        return None if fake == 'none' else fake
    for d in glob.glob('/sys/bus/usb/devices/*/configuration'):
        try:
            if 'dev' not in Path(d).read_text() or Path(d).with_name('idVendor').read_text().strip() != '1d6b':
                continue
        except OSError:
            continue
        ports = sorted((int(Path(t).parents[1].joinpath('bInterfaceNumber').read_text(), 16), Path(t).name) for t in glob.glob(str(Path(d).parent) + '/*/tty/ttyACM*'))
        if len(ports) > 1:
            port = '/dev/' + ports[-1][1]
            return port if os.access(port, os.R_OK | os.W_OK) else None   # most computers keep serial lines from normal users: the cable's network does it, too
    return None


def packet(what, session, words=b''):
    return b'O2' + bytes((ord(what), session)) + len(words).to_bytes(2, 'little') + words


def packets(have):
    """The whole ones, and what is left. Anything between them is somebody else's."""
    out, at = [], 0
    while len(have) - at >= 6:
        n = have[at + 4] | have[at + 5] << 8
        if have[at:at + 2] != b'O2' or have[at + 2] not in b'hDCp' or n > 4096:
            at = have.find(b'O', at + 1)
            if at < 0:
                at = len(have)
            continue
        if len(have) - at < 6 + n:
            break
        out.append((chr(have[at + 2]), have[at + 3], bytes(have[at + 6:at + 6 + n])))
        at += 6 + n
    del have[:at]
    return out


def link_cable(port, first=b''):
    """Between ssh (stdin, stdout) and the phone's end of the serial line."""
    import fcntl, signal
    signal.signal(signal.SIGHUP, signal.SIG_IGN)   # ssh hangs up on its helper: the phone still has to be told goodbye
    fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)   # one at a time: the second would end the first
    tty.setraw(fd)
    termios.tcflush(fd, termios.TCIOFLUSH)
    nonce, me = os.urandom(8), os.urandom(1)[0]
    out, have, back = bytearray(packet('H', me, nonce)), bytearray(), bytearray()
    begun, heard, told, up = time.monotonic(), time.monotonic(), 0, False
    os.set_blocking(1, False)
    end = False
    while not (end and not back):
        now = time.monotonic()
        if now - heard > (4 if not up else 12):
            return 1
        if now - told > 3 and up:
            out += packet('P', me)
            told = now
        r, w, _ = select.select([fd] * (len(back) < 1 << 20 and not end) + [0] * (up and len(out) < 1 << 17 and not end), [fd] * bool(out) + [1] * bool(back), [], 1)
        if fd in r:
            piece = os.read(fd, 65536)
            if not piece:
                return 1
            have += piece
            for what, session, words in packets(have):
                if session != me:
                    continue
                heard = now
                if what == 'h' and words == nonce:
                    up = True
                    if first:
                        out += packet('D', me, first)
                elif what == 'D' and up:
                    back += words
                elif what == 'C':
                    end = True
        if 0 in r:
            piece = os.read(0, 49152)
            if not piece:
                os.set_blocking(fd, True)
                os.write(fd, bytes(out) + packet('C', me))
                return 0
            for i in range(0, len(piece), 4096):
                out += packet('D', me, piece[i:i + 4096])
        try:
            if fd in w:
                del out[:os.write(fd, out[:65536])]
            if 1 in w:
                del back[:os.write(1, back[:65536])]
        except BlockingIOError:
            pass
        except BrokenPipeError:
            return 0
    return 0


def link_bluetooth(address, first=b''):
    s = socket.socket(socket.AF_BLUETOOTH, socket.SOCK_STREAM, socket.BTPROTO_RFCOMM)
    s.settimeout(12)
    s.connect((address, CHANNEL))
    return pump(s, first)


def pump(s, first):
    s.settimeout(None)
    s.sendall(first)
    while True:
        r, _, _ = select.select([0, s], [], [])
        for one in r:
            piece = os.read(0, 16384) if one == 0 else s.recv(16384)
            if not piece:
                return 0
            if one == 0:
                s.sendall(piece)
            else:
                while piece:
                    piece = piece[os.write(1, piece):]


# ---- finding the phone ----

def state(**new):
    try:
        s = json.loads(STATE.read_text())
    except (OSError, ValueError):
        s = {}
    if new:
        s.update(new)
        HOME.mkdir(parents=True, exist_ok=True)
        STATE.write_text(json.dumps(s))
    return s


def key():
    if not KEY.exists():
        HOME.mkdir(parents=True, exist_ok=True, mode=0o700)
        subprocess.run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-C', 'o2rca-bridge', '-f', str(KEY)], check=True)
    return KEY


def code():
    """The four numbers the phone shows next to its question about this computer."""
    h = 2166136261
    for c in Path(str(key()) + '.pub').read_text().split()[1].encode():
        h = (h ^ c) * 16777619 & 0xffffffff
    return f'{h % 10000:04d}'


def user():
    """The owner's name on the phone. The phone says it itself (whose)."""
    return os.environ.get('O2DEV_USER') or state().get('user') or 'o2rca'


def usual(who):
    return ['-F', 'none', '-i', str(key()), '-o', 'IdentitiesOnly=yes', '-o', f'UserKnownHostsFile={HOSTS}', '-o', 'HostKeyAlias=o2rca-phone', '-o', 'StrictHostKeyChecking=accept-new', '-o', 'LogLevel=ERROR',
            '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=5', '-o', 'ServerAliveInterval=4', '-o', 'ServerAliveCountMax=3', '-o', 'ControlMaster=auto', '-o', 'ControlPersist=600', '-o', f'ControlPath={ROOM}/o2rca-bridge-{who}']


def ways():
    """Every way there may be, the best first: its name, how long it may take, ssh's words for it."""
    s, me, out = state(), shlex.join([sys.executable, '-I', str(HERE / 'bridge.py')]), []
    if port := cable():
        out.append(('cable', ['-o', f'ProxyCommand={me} link cable {port}', f'{user()}@phone']))
    if os.environ.get('O2DEV_ONLY') != 'cable':
        out.append(('cable network', ['-p', str(PORT), f'{user()}@{CABLE_NET}']))
        out += [('wi-fi', ['-p', str(PORT), f'{user()}@{a}']) for a in s.get('wifi', [])]
        if s.get('bt'):
            out.append(('bluetooth', ['-o', f'ProxyCommand={me} link bluetooth {s["bt"]}', '-o', 'ConnectTimeout=20', f'{user()}@phone']))
    return out


def naming(way, words):
    """The same words, but this computer says its name first."""
    if not state().get('pairing'):
        return words
    me = shlex.join([sys.executable, '-I', str(HERE / 'bridge.py')])
    if way == 'cable network':
        return ['-o', f'ProxyCommand={me} link net {CABLE_NET} name', words[-1]]
    return [w + ' name' if w.startswith('ProxyCommand=') else w for w in words]


def reachable(name, words):
    """Quick no's, so that a phone that is not there does not take half a minute."""
    if name not in ('cable network', 'wi-fi'):
        return True
    try:
        socket.create_connection((words[-1].split('@')[1], int(words[1])), 1.2).close()
        return True
    except OSError:
        return False


def alive():
    return subprocess.run(['ssh', *usual('phone'), '-O', 'check', 'phone'], capture_output=True).returncode == 0


def open_way():
    """ssh and its words for the connection that is open. If it has just died, ssh would go looking for a computer called "phone" in
    the network by itself; this way it ends at once."""
    return ['ssh', *usual('phone'), '-o', 'ProxyCommand=false', f'{user()}@phone']


def connect(tell=lambda s: None, only=None):
    """ssh and its words for the phone. Raises Away with what to do about it."""
    if fake := os.environ.get('O2_PHONE'):   # Studio's tests: a program in ssh's place
        return [fake]
    ssh = ['ssh', *usual('phone')]
    if alive():
        if not only or state().get('last') == only:
            return open_way()
        subprocess.run([*ssh, '-O', 'exit', 'phone'], capture_output=True)
    why, there, older = '', False, False
    for name, _ in ways():
        for again in range(3):
            words = dict(ways()).get(name)
            if not words or (only and name != only) or not reachable(name, words):
                break
            there = there or name != 'bluetooth'   # its address is only remembered, that does not mean it is near
            if not state().get('known') and name != 'wi-fi':
                if not whose([*ssh, *words[:-1]], words[-1].split('@')[1]):
                    older = True   # it cannot tell its owner's name, so it would turn us away without asking anybody
                    break
                new = state().get('pairing')
                words = naming(name, dict(ways()).get(name, words))   # now with the right names, its owner's and this computer's
                tell(f'Look at your phone: it asks whether to pair with "{called()}". Tap Pair if the number there is {code()}.' if new else f'Look at your phone: it asks whether to let this computer in. Tap Allow if the number there is {code()}.')
            # its long-lived half must not hold on to whoever asked: a pipe would never end
            r = subprocess.run([*ssh, *words, 'true'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=(log := open(f'{ROOM}/o2rca-bridge.log', 'w+')))
            log.seek(0)
            if r.returncode == 0:
                state(known=True, last=name)
                learn(open_way())
                return open_way()
            why = log.read().strip()
            if 'host key' in why.lower() or 'HOST IDENTIFICATION' in why:   # another phone, or the same one after a reset
                if name == 'wi-fi':
                    raise Away('This is not the phone from last time, or it was reset. Connect it with the cable once.')
                HOSTS.unlink(missing_ok=True)   # at the other end of the cable is what the user plugged in, and it will ask them
                state(known=False, user=None)
                continue
            if 'Permission denied' in why:
                if state().get('known'):   # it does not know us any more: ask it like the first time
                    state(known=False)
                    if name != 'wi-fi':
                        continue
                    raise Away('The phone does not know this computer any more. Connect it with the cable once.')
                raise Away('The phone did not let this computer in. Unlock it, try again and tap ' + ('Pair' if state().get('pairing') else 'Allow') + ' there.')
            break
    if not only:
        for w in OLD_WAYS.read_text().splitlines() if OLD_WAYS.exists() else [f'{user()}@{CABLE_NET}']:   # a phone without the bridge, or with it switched off
            old = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=3', '-o', 'ServerAliveInterval=5', '-o', 'ServerAliveCountMax=2', '-o', 'ControlMaster=auto', '-o', 'ControlPersist=90', '-o', f'ControlPath={ROOM}/o2rca-studio-%C', *w.split()]
            if w.strip() and subprocess.run([*old, 'true'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
                state(last='old ssh')
                return old
    if older:
        raise Away('The O²RCA on this phone is older than this Studio and cannot let it in. Install the newest O²RCA zip on the phone.')
    if there:
        raise Away('The phone broke off: ' + (why.splitlines() or ['no answer'])[-1])
    if here():
        raise Away('The phone is connected, but lets no computer in. On the phone: Settings > Developer > Let computers debug.')
    raise Away('No phone found. Connect it to this computer with a USB cable and unlock it.')


def here():
    """Is there a phone on the cable at all, whatever it allows? A door that is shut says so at once; without a phone nobody says anything."""
    try:
        socket.create_connection((CABLE_NET, PORT), 1.5).close()
    except ConnectionRefusedError:
        return True
    except OSError:
        return False
    return True


def whose(ssh, at):
    """Asks the phone for its owner's name. It says it before anybody is let in, but only over the cable or Bluetooth."""
    if os.environ.get('O2DEV_USER'):
        return True
    r = subprocess.run(['ssh', '-o', 'LogLevel=INFO', '-o', 'ControlMaster=no', '-o', 'ControlPath=none', '-o', 'PreferredAuthentications=none', *ssh[1:], f'o2rca-who@{at}', 'true'], stdin=subprocess.DEVNULL, capture_output=True, text=True, errors='replace')
    # for ssh the first word on a thing counts, so these stand before the usual ones
    if found := re.search(r'^o2rca-owner ([a-z][a-z0-9_-]{0,30})\s*$', r.stderr, re.M):
        state(user=found[1], pairing=bool(re.search(r'^o2rca-pairing ', r.stderr, re.M)))
    return bool(found)


def learn(ssh):
    """Where it is without the cable, for next time."""
    r = subprocess.run([*ssh, "ip -4 -o addr show scope global 2>/dev/null | awk '$2 ~ /^wl/ {split($4, a, \"/\"); print \"wifi\", a[1]}'; timeout 3 bluetoothctl show 2>/dev/null | awk '$1 == \"Controller\" {print \"bt\", $2}'"], stdin=subprocess.DEVNULL, capture_output=True, text=True)
    new = {}
    for line in r.stdout.splitlines():
        what, _, where = line.partition(' ')
        if what == 'wifi':
            new['wifi'] = [where, *(a for a in state().get('wifi', []) if a != where)][:4]
        elif what == 'bt' and len(where) == 17:
            new['bt'] = where
    if new:
        state(**new)


def paired():
    """Has the phone let this computer in, as far as it knows?"""
    return bool(state().get('known'))


def unpair():
    """Off the phone's list, if it can be reached, and forgotten here. False: the phone still has it on its list."""
    gone = False
    if paired():
        try:
            gone = subprocess.run([*connect(), f'{REMOTE} do forget {code()}'], stdin=subprocess.DEVNULL, capture_output=True).returncode in (0, 255)   # 255: it threw us out before it could say so
        except Away:
            pass
    subprocess.run(['ssh', *usual('phone'), '-O', 'exit', 'phone'], capture_output=True)
    for f in (STATE, HOSTS):
        f.unlink(missing_ok=True)
    return gone


def as_root(ssh):
    """A second connection inside the one there is. The phone decides whether root may (Settings > Developer)."""
    inside = shlex.join([*ssh, REMOTE + ' in'])
    return ['ssh', *usual('root'), '-o', f'ProxyCommand={inside}', 'root@phone']


if __name__ == '__main__' and sys.argv[1:2] == ['link']:
    try:
        first = my_name() if sys.argv[-1] == 'name' else b''
        if sys.argv[2] == 'net':
            sys.exit(pump(socket.create_connection((sys.argv[3], PORT), 5), first))
        sys.exit(link_cable(sys.argv[3], first) if sys.argv[2] == 'cable' else link_bluetooth(sys.argv[3], first))
    except (OSError, termios.error) as e:
        print(e.strerror if isinstance(e, OSError) and e.strerror else e, file=sys.stderr)
        sys.exit(1)

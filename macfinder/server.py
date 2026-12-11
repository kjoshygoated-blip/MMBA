#!/usr/bin/env python3
"""MacFinder OS backend for Linux (replaces server.ps1). Real files, real terminal, real system info."""
import os, sys, re, json, time, glob, shutil, socket, getpass, platform, subprocess, mimetypes
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
ROOT = os.path.dirname(os.path.abspath(__file__)); APPS = os.path.join(ROOT, 'apps')
PORT = int(os.environ.get('MF_PORT', '48217')); ISO = os.environ.get('MACFINDER_ISO') == '1'; HOME = os.path.expanduser('~')
for d in ('Desktop', 'Documents', 'Downloads', 'Pictures', 'Music', 'Videos'): os.makedirs(os.path.join(HOME, d), exist_ok=True)
def real(p):  # the OS shows Windows-style paths (C:\home\me); map them to Linux paths
    if not p: return HOME
    if re.match(r'^[A-Za-z]:', p): p = '/' + p[2:].replace('\\', '/').lstrip('/')
    return os.path.normpath(p)
def virt(p):
    p = os.path.abspath(p); return 'C:\\' if p == '/' else 'C:' + p.replace('/', '\\')
def item(p):
    try: st = os.stat(p)
    except OSError: st = None
    d = os.path.isdir(p)
    return {'name': os.path.basename(p) or p, 'full': virt(p), 'dir': d, 'size': 0 if d or not st else st.st_size, 'mod': time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(st.st_mtime)) if st else ''}
def uniq(d, name, word=''):
    c = os.path.join(d, name)
    if not os.path.exists(c): return c
    b, e = os.path.splitext(name) if not os.path.isdir(c) else (name, '')
    i = 1
    while True:
        c = os.path.join(d, b + (' ' + word if word else '') + (' %d' % i if i > 1 else '') + e)
        if not os.path.exists(c): return c
        i += 1
def size_of(p):
    if os.path.isfile(p): return os.path.getsize(p), 1
    t = n = 0
    for r, _, fs in os.walk(p):
        for f in fs:
            try: t += os.path.getsize(os.path.join(r, f)); n += 1
            except OSError: pass
        if n > 20000: break
    return t, n
def sh(cmd, cwd, t=30):
    return subprocess.run(['bash', '-c', cmd], cwd=cwd, capture_output=True, text=True, timeout=t)
def tr(c):  # the Terminal app sends PowerShell-style text for some commands; map them back to bash
    m = re.match(r'^Get-ChildItem( -Force)? ?(.*?) ?\| ?ForEach-Object', c)
    if m: return 'ls -1p%s %s' % (' -A' if m.group(1) else '', m.group(2))
    if c == '(Get-Location).Path': return 'pwd'
    m = re.match(r'^New-Item -ItemType File -Force (.*?) \| Out-Null$', c)
    if m: return 'touch ' + m.group(1)
    m = re.match(r'^Start-Process ?(.*)$', c)
    if m: return 'xdg-open %s >/dev/null 2>&1 &' % (m.group(1) or '.')
    if c == '$env:USERNAME.ToLower()': return 'whoami'
    if c == "'Darwin'": return 'echo Darwin'
    if c.startswith('Get-Date'): return 'date "+%a %b %-d %H:%M:%S %Y"'
    m = re.match(r'^\(Get-Command (.*)\)\.Source$', c)
    if m: return 'which ' + m.group(1)
    m = re.match(r'^Remove-Item (-Recurse )?-Force (.*)$', c)
    if m: return 'rm -rf ' + m.group(2)
    m = re.match(r'^Copy-Item (-Recurse )?(.*)$', c)
    if m: return 'cp %s%s' % ('-r ' if m.group(1) else '', m.group(2))
    m = re.match(r'^Move-Item (.*)$', c)
    if m: return 'mv ' + m.group(1)
    if c.startswith("'ProductName"): return "printf 'ProductName:    macOS\\nProductVersion: 15.1\\nBuildVersion:   24B83\\n'"
    return c
def run(cmd, cwd_v):
    cwd = real(cwd_v) if cwd_v else HOME
    if not os.path.isdir(cwd): cwd = HOME
    try:
        r = sh(tr(cmd.strip()) + '\n__rc=$?; printf "\\n__CWD__%s" "$(pwd)"', cwd)
        out = r.stdout; nc = cwd
        if '\n__CWD__' in out: out, nc = out.rsplit('\n__CWD__', 1)
        return {'out': out, 'err': r.stderr, 'cwd': virt(nc)}
    except subprocess.TimeoutExpired: return {'out': '', 'err': 'Command timed out.', 'cwd': virt(cwd)}
def sysinfo():
    def rd(p, d=''):
        try: return open(p).read().strip()
        except Exception: return d
    cpu = next((l.split(':', 1)[1].strip() for l in rd('/proc/cpuinfo').splitlines() if l.startswith('model name')), platform.processor() or 'CPU')
    ram = next((int(l.split()[1]) * 1024 for l in rd('/proc/meminfo').splitlines() if l.startswith('MemTotal')), 0)
    gpu = ''
    try: gpu = next((l.split(': ', 2)[-1] for l in sh('lspci', HOME, 5).stdout.splitlines() if 'VGA' in l or '3D' in l), '')
    except Exception: pass
    bat, ch = -1, False
    b = glob.glob('/sys/class/power_supply/BAT*')
    if b:
        try: bat = int(rd(b[0] + '/capacity', '-1')); ch = rd(b[0] + '/status') in ('Charging', 'Full')
        except Exception: pass
    osr = dict(l.split('=', 1) for l in rd('/etc/os-release').splitlines() if '=' in l)
    th = os.cpu_count() or 1
    return {'cpu': cpu, 'cores': th, 'threads': th, 'ram': ram, 'model': rd('/sys/class/dmi/id/product_name', 'PC'), 'maker': rd('/sys/class/dmi/id/sys_vendor'), 'os': osr.get('PRETTY_NAME', 'Linux').strip('"'), 'build': platform.release(), 'gpu': gpu or 'Graphics', 'user': getpass.getuser(), 'computer': socket.gethostname(), 'battery': bat, 'charging': ch, 'iso': ISO}
def wifi():
    nets, cur, sig = [], '', 0
    try:
        for l in sh('nmcli -t -f ACTIVE,SSID,SIGNAL,SECURITY dev wifi', HOME, 8).stdout.splitlines():
            p = l.split(':')
            if len(p) >= 4 and p[1]:
                nets.append({'name': p[1], 'secure': bool(p[3].strip()), 'signal': int(p[2] or 0)})
                if p[0] == 'yes': cur, sig = p[1], int(p[2] or 0)
    except Exception: pass
    ip = ''
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(('10.255.255.255', 1)); ip = s.getsockname()[0]; s.close()
    except Exception: pass
    return {'current': cur, 'signal': sig, 'networks': nets, 'ip': ip}
def api(cmd, q):
    g = lambda k, d=None: q.get(k, [d])[0]
    p = real(g('path')) if g('path') else None
    if cmd in ('ping', 'shell'): return {'ok': True}
    if cmd == 'quit':
        if ISO:
            subprocess.call(['sync'])
            if subprocess.call(['systemctl', 'poweroff']) != 0: subprocess.call(['sudo', '-n', 'poweroff'])
        else: os._exit(0)
        return {'ok': True}
    if cmd == 'places':
        pl = [('Home', HOME, 'home'), ('Desktop', 'Desktop', 'desktop'), ('Documents', 'Documents', 'doc'), ('Downloads', 'Downloads', 'download'), ('Pictures', 'Pictures', 'image'), ('Music', 'Music', 'music'), ('Videos', 'Videos', 'video')]
        du = shutil.disk_usage('/')
        return {'home': virt(HOME), 'places': [{'n': a, 'p': virt(b if os.path.isabs(b) else os.path.join(HOME, b)), 'i': i} for a, b, i in pl], 'drives': [{'name': 'C:\\', 'label': 'Macintosh HD', 'total': du.total, 'free': du.free}]}
    if cmd == 'list':
        if not p or not os.path.isdir(p): raise ValueError('That folder could not be found.')
        its = [item(os.path.join(p, n)) for n in sorted(os.listdir(p), key=str.lower) if not n.startswith('.')]
        return {'path': virt(p), 'parent': '' if p == '/' else virt(os.path.dirname(p)), 'items': its}
    if cmd == 'search':
        t = (g('q') or '').lower(); out = []
        for r, ds, fs in os.walk(p or HOME):
            ds[:] = [d for d in ds if not d.startswith('.')]
            for n in ds + fs:
                if t in n.lower():
                    i = item(os.path.join(r, n)); i['loc'] = virt(r); out.append(i)
                if len(out) >= 300: return {'items': out}
        return {'items': out}
    if cmd == 'open':
        w = g('what')
        if p and os.path.exists(p) and w != 'trash': subprocess.Popen(['xdg-open', p], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return {'ok': True}
    if cmd == 'mkdir':
        t = uniq(p, 'untitled folder'); os.makedirs(t); return {'ok': True, 'full': virt(t)}
    if cmd == 'rename':
        n = g('name')
        if not n or re.search(r'[\\/:*?"<>|]', n): raise ValueError('That name is not allowed. Names cannot contain \\ / : * ? " < > |')
        d = os.path.join(os.path.dirname(p), n)
        if os.path.exists(d) and d.lower() != p.lower(): raise ValueError('The name "%s" is already taken.' % n)
        os.rename(p, d); return {'ok': True, 'full': virt(d)}
    if cmd == 'trash':
        tdir = os.path.join(HOME, '.local/share/Trash/files'); os.makedirs(tdir, exist_ok=True)
        for x in q.get('path', []): shutil.move(real(x), uniq(tdir, os.path.basename(real(x))))
        return {'ok': True}
    if cmd == 'paste':
        dest = real(g('dest')); mv = g('mode') == 'move'
        for s in q.get('src', []):
            s = real(s)
            if dest == s or dest.startswith(s + '/'): raise ValueError("You can't put a folder inside itself.")
            if mv and os.path.dirname(s) == dest: continue
            t = uniq(dest, os.path.basename(s), '' if mv else 'copy')
            (shutil.move if mv else (shutil.copytree if os.path.isdir(s) else shutil.copy2))(s, t)
        return {'ok': True}
    if cmd == 'info':
        if not os.path.exists(p): raise ValueError('Not found')
        st = os.stat(p); sz, n = size_of(p); f = lambda t: time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(t))
        return {'name': os.path.basename(p) or p, 'full': virt(p), 'dir': os.path.isdir(p), 'size': sz, 'items': n, 'approx': False, 'created': f(st.st_ctime), 'mod': f(st.st_mtime), 'where': virt(os.path.dirname(p))}
    if cmd == 'text':
        d = open(p, 'rb').read(30001).decode('utf-8', 'replace'); return {'text': d[:30000], 'truncated': len(d) > 30000}
    if cmd == 'volume':
        v = max(0, min(100, int(g('v', '60'))))
        if subprocess.call(['pactl', 'set-sink-mute', '@DEFAULT_SINK@', '1' if v == 0 else '0'], stderr=subprocess.DEVNULL) != 0:
            subprocess.call(['amixer', 'set', 'Master', '%d%%' % v], stderr=subprocess.DEVNULL)
        else: subprocess.call(['pactl', 'set-sink-volume', '@DEFAULT_SINK@', '%d%%' % v], stderr=subprocess.DEVNULL)
        return {'ok': True}
    if cmd == 'power':
        subprocess.call(['sync'])
        if g('mode') == 'reboot' and (subprocess.call(['systemctl', 'reboot']) != 0): subprocess.call(['sudo', '-n', 'reboot'])
        return {'ok': True}
    if cmd == 'wificonnect':
        a = ['nmcli', 'dev', 'wifi', 'connect', g('ssid', '')] + (['password', g('pw')] if g('pw') else [])
        r = subprocess.run(a, capture_output=True, text=True, timeout=45)
        if r.returncode != 0: raise ValueError((r.stderr or r.stdout).strip() or 'Could not join the network.')
        return {'ok': True}
    if cmd == 'wifi': return wifi()
    if cmd == 'sysinfo': return sysinfo()
    if cmd == 'exec': return run(g('cmd', ''), g('cwd'))
    raise ValueError('Unknown command: ' + cmd)
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, code, body, ctype='application/json', extra=None):
        self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(body))); self.send_header('Cache-Control', 'no-store')
        for k, v in (extra or {}).items(): self.send_header(k, v)
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        try:
            if u.path.startswith('/api/file'):
                p = real(q.get('path', [''])[0])
                if not os.path.isfile(p): return self.send(404, b'{"error":"Not found"}')
                size = os.path.getsize(p); a, b = 0, size - 1; code = 200; extra = {'Accept-Ranges': 'bytes'}
                m = re.match(r'bytes=(\d*)-(\d*)', self.headers.get('Range', ''))
                if m and (m.group(1) or m.group(2)):
                    a = int(m.group(1) or 0); b = int(m.group(2)) if m.group(2) else size - 1; code = 206; extra['Content-Range'] = 'bytes %d-%d/%d' % (a, b, size)
                with open(p, 'rb') as f: f.seek(a); data = f.read(b - a + 1)
                return self.send(code, data, mimetypes.guess_type(p)[0] or 'application/octet-stream', extra)
            if u.path.startswith('/api/'): return self.send(200, json.dumps(api(u.path[5:], q)).encode())
            f = os.path.join(ROOT, 'index.html') if u.path == '/' else os.path.join(APPS, u.path[len('/apps/'):]) if u.path.startswith('/apps/') else None
            if f and os.path.isfile(os.path.normpath(f)) and os.path.normpath(f).startswith(ROOT):
                return self.send(200, open(f, 'rb').read(), mimetypes.guess_type(f)[0] or 'application/octet-stream')
            self.send(404, b'Not found', 'text/plain')
        except Exception as e:
            self.send(400, json.dumps({'error': str(e)}).encode())
if __name__ == '__main__':
    srv = ThreadingHTTPServer(('127.0.0.1', PORT), H)
    print('MacFinder OS running at http://localhost:%d/?t=local' % PORT); srv.serve_forever()

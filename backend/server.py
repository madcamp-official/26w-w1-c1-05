# 강남 초록불 길찾기 서버 (파이썬 3.9 이상. 로그인을 켤 때만 requirements.txt 설치)
# 실행: python backend/server.py  →  http://localhost:5173
# 서울시 API는 서버만 부른다. 한 번 받은 신호와 열차 정보를 저장해 두고 접속한 모두에게 나눠 준다.
import calendar, gzip, json, os, re, sys, threading, time, webbrowser
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, quote, urlencode, urlsplit
from urllib.request import Request, urlopen
import accounts                                          # 로그인과 계정별 즐겨찾기 (DATABASE_URL이 없으면 꺼져 있다)

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(os.path.dirname(HERE), 'frontend')    # 화면 파일이 있는 곳
PORT, HOST = int(os.environ.get('PORT', 5173)), os.environ.get('HOST', '127.0.0.1')   # 배포 서비스에서는 HOST=0.0.0.0
TDATA = os.environ.get('TDATA_URL', 'https://t-data.seoul.go.kr/apig/apiman-gateway/tapi/v2xSignalPhaseTimingFusionCurrentInfo/1.0')
# 인증키와 호출 횟수는 프로젝트 폴더가 아니라 사용자 폴더(~/.gangnam-walk)에 둔다. 폴더째 GitHub에 올려도 키가 딸려 가지 않게 하려는 것이다
KEEP = os.environ.get('KEEP_DIR') or os.path.join(os.path.expanduser('~'), '.gangnam-walk')
KEY_FILE, USE_FILE = os.path.join(KEEP, 'tdata-key'), os.path.join(KEEP, 'tdata-usage.json')
SUBWAY = os.environ.get('SUBWAY_URL', 'http://swopenAPI.seoul.go.kr/api/subway')      # 서울 열린데이터광장 지하철 실시간 도착정보 (하루 1,000건)
SUB_KEY_FILE, SUB_USE_FILE = os.path.join(KEEP, 'subway-key'), os.path.join(KEEP, 'subway-usage.json')
SUB_DAILY, SUB_TTL = int(os.environ.get('SUBWAY_DAILY', 950)), 45
STATIONS = ('논현', '신논현', '강남')
TIMEOUT, DAILY = 8, int(os.environ.get('DAILY', 980))   # T-Data 이용정책: 1일 1,000회
# 저장한 신호를 다시 쓰는 시간(초). now: 안내 중 건너기 직전, slow: 시간표가 맞는 교차로, fast: 시간표가 없거나 안 맞는 교차로, empty: 보행신호가 없는 교차로, bulk: 한꺼번에 받을 때
TTL = {'now': 4, 'slow': 240, 'fast': 60, 'empty': 1800, 'fail': 60, 'bulk': 90}
# 하루 호출을 시간대별로 나눈다(0시~23시의 비중). 아낀 몫은 그날 뒤 시간으로 넘어간다
WEIGHT = [.2] * 6 + [1] + [1.5] * 3 + [1] * 7 + [1.5] * 3 + [1] * 2 + [.5] * 2
SPARE = 30                                             # 시간대 몫보다 먼저 당겨 쓸 수 있는 횟수
DIRS = ('nt', 'ne', 'et', 'se', 'st', 'sw', 'wt', 'nw')
try: os.makedirs(KEEP, exist_ok=True)
except OSError: pass                                   # 파일을 쓸 수 없는 배포 서비스: 키는 환경 변수로 넣고, 횟수는 켜져 있는 동안만 센다

key = os.environ.get('TDATA_KEY', '')
if not key and os.path.exists(KEY_FILE):
    with open(KEY_FILE, encoding='utf-8') as f: key = f.read().strip()
sub_key = os.environ.get('SUBWAY_KEY', '')
if not sub_key and os.path.exists(SUB_KEY_FILE):
    with open(SUB_KEY_FILE, encoding='utf-8') as f: sub_key = f.read().strip()
clock, blocked, cache = 0.0, 0.0, {}                   # cache: {교차로: (받은 시각, 신호, 성공했는지)}
bulk, bulk_at = None, 0.0                              # bulk: 한 번에 여러 교차로를 받을 수 있는지 (None = 아직 모름)
lock, bulk_lock = threading.Lock(), threading.Lock()
id_locks = {}
pool = ThreadPoolExecutor(6)


class ApiError(Exception):
    def __init__(self, code, msg): super().__init__(msg); self.code = code


def kst(): return time.gmtime(time.time() + 9 * 3600)      # 배포 서버의 시간대와 상관없이 한국 시각


def today(): return time.strftime('%Y-%m-%d', kst())


class Meter:
    """API 하나의 하루 호출 수를 세고 시간대별로 나눈다"""
    def __init__(self, path, daily, name):
        self.path, self.daily, self.name = path, daily, name
        try:
            with open(path, encoding='utf-8') as f: self.used = json.load(f)
        except (OSError, ValueError): self.used = {}

    def today(self): return self.used.get(today(), 0)

    def allowance(self):
        """지금까지 써도 되는 호출 수"""
        t = kst(); part = (sum(WEIGHT[:t.tm_hour]) + WEIGHT[t.tm_hour] * (t.tm_min * 60 + t.tm_sec) / 3600) / sum(WEIGHT)
        return int(self.daily * part + SPARE * (1 - part))

    def stretch(self):
        """남은 몫이 적을수록 저장한 값을 오래 쓴다 (1배~10배). 몇 곳이 호출을 독차지하지 않고 고르게 나뉜다"""
        return 10 ** (1 - max(0, min(1, (self.allowance() - self.today()) / SPARE)))

    def count(self):
        with lock:
            n = self.today()
            if n >= self.daily: raise ApiError('limit', f'오늘 쓸 수 있는 {self.name} 호출을 다 썼습니다.')
            if n >= self.allowance(): raise ApiError('limit', f'이 시간대에 쓸 {self.name} 호출을 다 썼습니다.')
            self.used = {today(): n + 1}
            try:
                with open(self.path, 'w', encoding='utf-8') as f: json.dump(self.used, f)
            except OSError: pass


tdata, subway = Meter(USE_FILE, DAILY, 'T-Data'), Meter(SUB_USE_FILE, SUB_DAILY, '지하철')


def fetch(k, i=None):
    """교차로 하나(i), 또는 i 없이 가능한 만큼 한꺼번에 받아 {번호: 신호}로 돌려준다"""
    global clock, blocked
    tdata.count()
    url = TDATA + '?' + urlencode({'apikey': k, 'type': 'json', 'pageNo': 1, **({'itstId': i, 'numOfRows': 1} if i else {'numOfRows': 5000})})
    try:
        try: r = urlopen(Request(url, headers={'User-Agent': 'gangnam-walk-demo/1.0', 'Accept': 'application/json'}), timeout=TIMEOUT)
        except HTTPError as e: r = e
        with r: status, head, text = r.status, r.headers, r.read().decode('utf-8', 'replace')
    except (URLError, OSError) as e:
        cert = 'CERTIFICATE' in str(e)
        raise ApiError('network', 'T-Data 보안 인증서를 확인하지 못했습니다.' if cert else 'T-Data에 연결하지 못했거나 응답이 늦습니다.')
    try:
        d = parsedate_to_datetime(head.get('Date')).timestamp() + .5 - time.time(); clock = d if abs(d) > 1.5 else 0.0
    except (TypeError, ValueError): pass
    if status == 429:
        blocked = time.time() + 900; raise ApiError('limit', 'T-Data 호출 한도(하루 1,000회)에 걸렸습니다. 15분 뒤 다시 확인합니다.')
    try: j = json.loads(text)
    except ValueError: raise ApiError('format', f'T-Data가 JSON이 아닌 응답을 보냈습니다. (HTTP {status})')
    msg = str(j.get('message') or j.get('responseMessage') or '')[:120] if isinstance(j, dict) else ''
    if 'No client found' in (head.get('X-Gateway-Error') or ''): raise ApiError('key', 'T-Data 서버에 등록되지 않은 인증키입니다. (오류 404)')
    if status >= 400: raise ApiError('key' if status in (401, 403) else 'upstream', f'T-Data 오류 {status}: {msg}')
    if isinstance(j, list): rows = j
    else:
        if str(j.get('responseCode') or '').startswith(('4', '5')): raise ApiError('upstream', f'T-Data 오류: {msg}')
        body = j.get('body') if isinstance(j.get('body'), dict) else {}
        rows = (body.get('items') or {}).get('item') if isinstance(body.get('items'), dict) else j.get('data')
        rows = [rows] if isinstance(rows, dict) else rows or []
    best = {}
    for o in rows:
        if isinstance(o, dict) and o.get('trsmUtcTime') and o.get('itstId'):
            n = str(o['itstId'])
            if n not in best or float(o['trsmUtcTime']) > float(best[n]['trsmUtcTime']): best[n] = o
    return {n: parse(o) for n, o in best.items()}


def parse(o):
    dirs = {}
    for d in DIRS:
        s, c = o.get(d + 'PdsgStatNm'), o.get(d + 'PdsgRmdrCs')
        if not s or str(s).lower() == 'null': continue
        try: c = float(c)
        except (TypeError, ValueError): c = -1
        dirs[d] = {'s': str(s), 'cs': c if 0 <= c < 36000 else None}   # 36000 이상은 '모름'을 뜻하는 값
    return {'t': float(o['trsmUtcTime']), 'dirs': dirs}


def get(i, fast):
    """저장한 값이 쓸 만하면 그대로, 아니면 한 번만 받아 온다. 여럿이 동시에 물어도 호출은 한 번이다"""
    def usable():
        c = cache.get(i)
        if not c: return False
        kind = 'fail' if not c[2] else 'empty' if not (c[1] and c[1]['dirs']) else 'now' if fast == 2 else 'fast' if fast else 'slow'
        return time.time() - c[0] < TTL[kind] * (tdata.stretch() if kind in ('slow', 'fast') else 1)
    if usable(): return cache[i][1]
    with lock: one = id_locks.setdefault(i, threading.Lock())
    with one:
        if usable(): return cache[i][1]
        old = cache.get(i)
        try: v = fetch(key, i).get(i)
        except ApiError as e:
            if e.code not in ('limit', 'key'): cache[i] = (time.time(), old and old[1], False)   # 실패하면 1분 쉬었다가 다시
            raise
        cache[i] = (time.time(), v, True); return v


def get_all():
    """한 번 호출로 모든 교차로를 받을 수 있으면 그 방법을 쓴다. 안 되면 False"""
    global bulk, bulk_at
    if bulk is False: return False
    with bulk_lock:
        if bulk is False: return False
        if bulk and time.time() - bulk_at < TTL['bulk']: return True
        try: got = fetch(key)
        except ApiError as e:
            if e.code in ('key', 'limit', 'network'): raise
            bulk = False; return False
        bulk, bulk_at = len(got) > 50, time.time()
        if bulk: cache.update({n: (bulk_at, v, True) for n, v in got.items() if n in ZONE_IDS})
        return bulk


def signals(ids):
    """ids: {교차로: 자주 받아야 하는지}"""
    if not key: return {'error': {'code': 'nokey', 'message': '서버에 인증키가 없습니다.'}}
    def saved(): return {i: cache[i][1] for i in ids if i in cache}
    if time.time() < blocked: return reply(saved(), [ApiError('limit', 'T-Data 호출 제한으로 잠시 쉬는 중입니다.')])
    try:
        if get_all(): return reply({i: cache.get(i, (0, None))[1] for i in ids}, [])
    except ApiError as e: return reply(saved(), [e])
    items, errs = {}, []
    def one(i):
        try: items[i] = get(i, ids[i])
        except ApiError as e:
            errs.append(e)
            if i in cache: items[i] = cache[i][1]       # 새로 못 받으면 저장해 둔 값이라도 준다
    list(pool.map(one, ids))
    return reply(items, errs)


def reply(items, errs):
    fatal = next((e for e in errs if e.code in ('key', 'limit')), errs[0] if errs and not items else None)
    return {'now': (time.time() + clock) * 1000, 'calls': tdata.today(), 'daily': DAILY, 'bulk': bool(bulk), 'items': items, 'failed': len(errs), 'error': fatal and {'code': fatal.code, 'message': str(fatal)}}


# ---------- 지하철 ----------
trains, sub_blocked = {}, 0.0                          # trains: {역: (받은 시각, 열차들, 성공했는지)}


def wait_of(o):
    """도착까지 남은 초와 추정인지. barvlDt가 비어 있으면 안내 문구로 어림한다"""
    try: n = int(float(o.get('barvlDt') or 0))
    except ValueError: n = 0
    if n > 0: return n, False
    m, code = str(o.get('arvlMsg2') or ''), str(o.get('arvlCd') or '')
    if code == '2': return None, False                 # 이미 떠남
    if code in ('0', '1'): return (15 if code == '0' else 0), False
    t = re.search(r'(\d+)분(?:\s*(\d+)초)?', m)
    if t: return int(t[1]) * 60 + int(t[2] or 0), False
    if code in ('3', '4', '5'): return {'3': 90, '4': 130, '5': 115}[code], True
    t = re.search(r'\[(\d+)\]번째', m)                # 몇 번째 전역: 한 역에 2분으로 어림
    return (int(t[1]) * 120, True) if t else (None, True)


def fetch_trains(st, k=None):
    global sub_blocked
    subway.count()
    try:
        with urlopen(Request(f'{SUBWAY}/{quote(k or sub_key, safe="")}/json/realtimeStationArrival/0/30/{quote(st)}', headers={'User-Agent': 'gangnam-walk-demo/1.0'}), timeout=TIMEOUT) as r: text = r.read().decode('utf-8', 'replace')
        if 'INFO-100' in text[:600]: raise ApiError('key', '지하철 인증키가 맞지 않습니다. (INFO-100)')   # 이 오류만 JSON이 아닐 수도 있다
        j = json.loads(text)
    except HTTPError as e: raise ApiError('upstream', f'지하철 정보 오류 {e.code}')
    except (URLError, OSError): raise ApiError('network', '지하철 정보 서버에 연결하지 못했습니다.')
    except ValueError: raise ApiError('format', '지하철 정보가 JSON이 아닙니다.')
    e = j.get('errorMessage') or j; code, msg = str(e.get('code') or ''), str(e.get('message') or '')
    if code == 'INFO-200': return []
    if code and code != 'INFO-000':
        if '초과' in msg or code == 'ERROR-337': sub_blocked = time.time() + 900; raise ApiError('limit', '지하철 호출 한도에 걸렸습니다.')
        raise ApiError('key' if '인증키' in msg else 'upstream', f'지하철 정보 오류 {code}: {msg[:100]}')
    out = []
    for o in j.get('realtimeArrivalList') or []:
        try: made = calendar.timegm(time.strptime(str(o.get('recptnDt'))[:19], '%Y-%m-%d %H:%M:%S')) - 9 * 3600   # 한국 시각
        except ValueError: continue
        left, rough = wait_of(o)
        if left is None: continue
        out.append({'line': str(o.get('subwayId') or ''), 'ud': str(o.get('updnLine') or ''), 'to': str(o.get('trainLineNm') or '')[:60], 'no': str(o.get('btrainNo') or ''), 'kind': str(o.get('btrainSttus') or ''), 'loc': str(o.get('arvlMsg3') or '')[:20], 'last': str(o.get('lstcarAt')) == '1', 'at': (made + left) * 1000, 'made': made * 1000, 'rough': rough})
    return sorted(out, key=lambda x: x['at'])


def station(st):
    """신호와 같은 방식: 저장한 도착정보를 모두가 함께 쓴다"""
    if not sub_key: return {'error': {'code': 'nokey', 'message': '서버에 지하철 인증키가 없습니다.'}}
    def fresh(): c = trains.get(st); return c and time.time() - c[0] < (SUB_TTL * subway.stretch() if c[2] else 60)
    err = None
    if not fresh():
        with lock: one = id_locks.setdefault('sub:' + st, threading.Lock())
        with one:
            if not fresh():
                try:
                    if time.time() < sub_blocked: raise ApiError('limit', '지하철 호출 한도로 잠시 쉬는 중입니다.')
                    trains[st] = (time.time(), fetch_trains(st), True)
                except ApiError as e:
                    err = {'code': e.code, 'message': str(e)}
                    if e.code not in ('limit', 'key'): trains[st] = (time.time(), (trains.get(st) or (0, []))[1], False)
    return {'now': time.time() * 1000, 'trains': (trains.get(st) or (0, []))[1], 'calls': subway.today(), 'daily': SUB_DAILY, 'error': err}


# ---------- 인증키 넣기 ----------
def clean(name, v):
    """주소째 붙여넣어도 키만 꺼낸다"""
    v = str(v or '').strip().strip('"\'')
    m = re.search(r'[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}', v) if name == 'tdata' else re.search(r'/subway/([^/\s]+)/', v)
    return (m.group(m.lastindex or 0) if m else v)


def ask(name, label, path, test):
    """서버를 켠 사람에게 이 창에서 키를 묻는다. 실제로 한 번 불러 보고 맞는 키만 저장한다"""
    print(f'\n{label} 인증키가 없습니다. 붙여넣고 Enter를 누르세요. (없이 시작하려면 그냥 Enter)')
    while True:
        try: k = clean(name, input('> '))
        except EOFError: return ''
        if not k: return ''
        if not re.fullmatch(r'[A-Za-z0-9+/=_.%-]{10,100}', k): print('인증키 모양이 아닙니다. 키만 다시 복사하세요.'); continue
        if name == 'subway' and k == key: print('신호등 키와 같은 키입니다. 지하철 키는 data.seoul.go.kr에서 따로 발급받아야 합니다.'); continue
        try: test(k); msg = f'확인했습니다. 이 PC의 {KEEP} 폴더에 저장합니다.'
        except ApiError as e:
            if e.code not in ('network', 'limit'): print(f'{e} 다시 넣어 주세요.'); continue
            msg = f'맞는 키인지 확인하지 못했습니다. ({e})'
        try:
            with open(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w', encoding='utf-8') as f: f.write(k)
        except OSError: msg += ' 파일로 저장하지 못해 다음에 켤 때 다시 넣어야 합니다.'
        print(msg); return k


# ---------- 화면 파일 ----------
packed = {}                                            # 압축한 파일: {경로: (수정 시각, 내용)}


def pack(path):
    m = os.path.getmtime(path); p = packed.get(path)
    if not p or p[0] != m:
        with open(path, 'rb') as f: p = packed[path] = (m, gzip.compress(f.read(), 6))
    return p[1]


def zone_ids():
    """화면이 쓰는 교차로 번호만 받는다. 아무 번호나 물어 호출을 낭비하지 못하게 한다"""
    with open(os.path.join(WEB, 'index.html'), encoding='utf-8') as f: t = f.read()
    z = {k: float(v) for k, v in re.findall(r'\b([swne]): ([0-9.]+)', re.search(r'const ZONE = \{([^}]*)\}', t).group(1))}
    la0, lo0 = (float(re.search(n + r' = ([0-9.]+)', t).group(1)) for n in ('LA0', 'LO0')); out = set()
    for m in re.finditer(r'(\d+) [^;]+? a(\d+) o(\d+)(?=[;\'])', re.search(r"const ITST = '(.*?)';", t).group(1) + ';'):
        la, lo = la0 + int(m[2]) / 1e5, lo0 + int(m[3]) / 1e5
        if z['s'] < la < z['n'] and z['w'] < lo < z['e']: out.add(m[1])
    return out


# 적어 둔 파일만 보낸다
HTML, JS = 'text/html; charset=utf-8', 'text/javascript; charset=utf-8'
FILES = {'/': ('index.html', HTML), '/index.html': ('index.html', HTML), '/data.js': ('data.js', JS), '/leaflet.js': ('leaflet.js', JS), '/stores.json': ('stores.json', 'application/json; charset=utf-8')}
ZONE_IDS = zone_ids()


class Web(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    timeout = 30

    def out(self, code, body, kind='application/json; charset=utf-8', gz=False, extra=()):
        b = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        if gz and 'gzip' not in (self.headers.get('Accept-Encoding') or ''): b, gz = gzip.decompress(b), False
        self.send_response(code)
        for k, v in (('Content-Type', kind), ('Content-Length', len(b)), ('Cache-Control', 'no-store'), ('X-Content-Type-Options', 'nosniff'), ('Referrer-Policy', 'strict-origin-when-cross-origin'), *([('Content-Encoding', 'gzip')] if gz else []), *extra): self.send_header(k, str(v))
        self.end_headers()
        if self.command != 'HEAD': self.wfile.write(b)

    def do_GET(self):
        u = urlsplit(self.path)
        try:
            if u.path in FILES:
                f, kind = FILES[u.path]; return self.out(200, pack(os.path.join(WEB, f)), kind, True)
            if u.path == '/api/status': return self.out(200, {'app': 'gangnam-walk', 'key': bool(key), 'calls': tdata.today(), 'allowed': tdata.allowance(), 'daily': DAILY, 'subway': bool(sub_key), 'subwayCalls': subway.today()})
            if u.path == '/api/signals':                 # 번호 뒤의 ! 는 시간표가 없거나 안 맞아 자주 받아야 하는 곳, !! 는 건너기 직전이라 바로 받아야 하는 곳
                q = [i for i in parse_qs(u.query).get('ids', [''])[0].split(',')[:150]]
                return self.out(200, signals({i.rstrip('!'): min(2, i.count('!')) for i in q if i.rstrip('!') in ZONE_IDS}))
            if u.path == '/api/subway':
                st = parse_qs(u.query).get('station', [''])[0]
                return self.out(200, station(st)) if st in STATIONS else self.out(400, {'error': 'station'})
            self.raw = b''
            if self.command == 'GET' and accounts.handle(self, 'GET', u.path): return
            self.out(404, {'error': 'not found'})
        except (ConnectionError, TimeoutError): pass
        except Exception as e: print('오류:', repr(e), flush=True); self.out(500, {'error': 'server'})

    do_HEAD = do_GET

    def change(self):
        """POST, PATCH, DELETE: 계정 기능에서만 쓴다"""
        try:
            try: n = int(self.headers.get('Content-Length') or 0)
            except ValueError: n = -1
            if not 0 <= n <= accounts.BODY: self.close_connection = True; return self.out(413, {'error': 'size'})
            self.raw = self.rfile.read(n); u = urlsplit(self.path)
            if not accounts.handle(self, self.command, u.path): self.out(404, {'error': 'not found'})
        except (ConnectionError, TimeoutError): pass
        except Exception as e: print('오류:', type(e).__name__, flush=True); self.out(500, {'error': 'server'})

    do_POST = do_PATCH = do_DELETE = change


if __name__ == '__main__':
    if sub_key and sub_key == key: print('지하철 키가 신호등(T-Data) 키와 같아서 쓰지 않습니다.'); sub_key = ''
    if sys.stdin and sys.stdin.isatty():
        if not key: key = ask('tdata', '신호등(T-Data)', KEY_FILE, lambda k: fetch(k, min(ZONE_IDS)))
        if not sub_key: sub_key = ask('subway', '지하철 실시간 도착정보(data.seoul.go.kr)', SUB_KEY_FILE, lambda k: fetch_trains('강남', k))
    ThreadingHTTPServer.request_queue_size = 256            # 한꺼번에 접속해도 연결이 밀리지 않게
    ThreadingHTTPServer.allow_reuse_address = os.name != 'nt'
    try: s = ThreadingHTTPServer((HOST, PORT), Web)
    except OSError: sys.exit(f'{PORT}번 포트를 이미 쓰고 있습니다. 먼저 켜 둔 창을 닫으세요.')
    s.daemon_threads = True
    print(f'강남 초록불 길찾기: http://localhost:{PORT}\n끄려면 이 창을 닫으세요.', flush=True)
    if HOST == '0.0.0.0':                                   # 휴대폰 앱에 넣을 주소를 알려 준다
        import socket
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as q:
            try: q.connect(('10.255.255.255', 1)); ip = q.getsockname()[0]
            except OSError: ip = '(ipconfig의 IPv4 주소)'
        print(f'휴대폰 앱에 넣을 주소: {ip}:{PORT}   (휴대폰과 PC가 같은 와이파이여야 합니다)', flush=True)
    print('신호등 인증키: ' + ('있음' if key else '없음 (저장된 주기로만 계산)') + ' / 지하철 인증키: ' + ('있음' if sub_key else '없음 (실시간 열차가 나오지 않음)') + ' / 로그인: ' + ('켜짐' if accounts.ON else '꺼짐'), flush=True)
    if HOST == '127.0.0.1' and not os.environ.get('NO_OPEN'): webbrowser.open(f'http://localhost:{PORT}')
    try: s.serve_forever()
    except KeyboardInterrupt: pass

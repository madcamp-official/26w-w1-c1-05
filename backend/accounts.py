# 계정과 즐겨찾기: 아이디로 로그인하고, 즐겨찾기(목적지)를 PostgreSQL(Supabase)에 계정별로 저장한다
# 환경 변수 DATABASE_URL이 있을 때만 켜진다. 없으면 즐겨찾기는 브라우저에만 저장된다
import base64, hashlib, hmac, json, os, re, secrets, threading, time
from contextlib import contextmanager
from http.cookies import CookieError, SimpleCookie

DB_URL = os.environ.get('DATABASE_URL', '')
DB_PW = {'password': os.environ['DB_PASSWORD']} if os.environ.get('DB_PASSWORD') else {}      # 따로 넣으면 주소 안의 비밀번호 자리 대신 쓴다. 특수문자를 바꿔 적지 않아도 된다
TEST = ('user', '1234') if os.environ.get('TEST_USER') != '0' else None     # 테스트 계정. 누구나 아는 비밀번호라 개인 정보를 넣지 말 것. TEST_USER=0이면 만들지 않는다
DAYS, MAX, BODY = 30, 30, 32000                        # 로그인 유지 기간(일), 계정마다 즐겨찾기 수, 요청 크기(바이트)
ROUNDS = 210_000                                       # 비밀번호를 섞는 횟수 (PBKDF2-SHA512)
TRIES, WAIT, JOINS = 10, 300, 200                      # 한 아이디로 10번 틀리면 5분 쉰다. 가입은 사이트 전체에서 1시간에 200번까지
PSY = None
if DB_URL:
    try: import psycopg as PSY; from psycopg.types.json import Jsonb
    except ImportError: print('계정 기능을 끕니다. 먼저 pip install -r backend/requirements.txt 를 실행하세요.', flush=True)
ON = PSY is not None
ready, ready_lock, slots = False, threading.Lock(), threading.BoundedSemaphore(8)      # slots: DB에 동시에 여는 연결 수
mixing, guard, fails, joins = threading.Semaphore(2), threading.Lock(), {}, []         # mixing: 비밀번호 계산은 한 번에 둘까지 (서버가 느려지지 않게)


class Bad(Exception):
    def __init__(self, status, code): super().__init__(code); self.status, self.code = status, code


@contextmanager
def db():
    """DB에 연결한다. with를 벗어나면 저장(commit)하고, 오류가 나면 되돌린다
    연결을 모아 두지 않고 그때그때 연다. DB 서비스가 쉬는 연결을 끊으면, 모아 둔 연결은 그 뒤 첫 요청에서 실패했다
    prepare_threshold=None은 Supabase의 Pooler(6543 포트)에서 필요하다"""
    global ready
    if not slots.acquire(timeout=10): raise PSY.OperationalError('busy')
    try:
        with PSY.connect(DB_URL, **DB_PW, connect_timeout=10, prepare_threshold=None) as c:
            if not ready:
                with ready_lock:
                    if not ready:
                        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'schema.sql'), encoding='utf-8') as f: c.execute(f.read())
                        if TEST and not find(c, TEST[0]): c.execute('INSERT INTO users (login_id, password) VALUES (%s, %s) ON CONFLICT DO NOTHING', (TEST[0], mix(TEST[1])))
                        c.commit(); ready = True
            yield c
    finally: slots.release()


# ---------- 비밀번호와 로그인 ----------
def mix(pw, salt=None, rounds=ROUNDS):
    salt = salt or secrets.token_bytes(16)
    with mixing: h = hashlib.pbkdf2_hmac('sha512', pw.encode('utf-8', 'replace'), salt, rounds)
    return '$'.join(('pbkdf2_sha512', str(rounds), base64.b64encode(salt).decode(), base64.b64encode(h).decode()))


NOBODY = mix(secrets.token_hex(8)) if ON else ''       # 없는 아이디도 똑같이 계산해, 걸리는 시간으로 아이디가 있는지 알아채지 못하게 한다


def same(pw, saved):
    _, rounds, salt, _ = saved.split('$')
    return hmac.compare_digest(mix(pw, base64.b64decode(salt), int(rounds)), saved)


def find(c, name): return c.execute('SELECT id, login_id, password FROM users WHERE lower(login_id) = lower(%s)', (name,)).fetchone()


def digest(t): return hashlib.sha256(t.encode('utf-8', 'replace')).digest()


def https(h): return (h.headers.get('Origin') or '').startswith('https://') or h.headers.get('X-Forwarded-Proto', '').split(',')[0].strip() == 'https'


def cookie(h, value, age):
    s = https(h); return ('Set-Cookie', f'{"__Host-walk" if s else "walk"}={value}; Path=/; Max-Age={age}; HttpOnly; SameSite=Lax' + ('; Secure' if s else ''))


def token(h):
    try: m = SimpleCookie(h.headers.get('Cookie') or '').get('__Host-walk' if https(h) else 'walk')
    except CookieError: return ''
    return m.value if m else ''


def enter(c, h, uid, name):
    """로그인시킨다: 쿠키를 새로 만들고, DB에는 그 해시만 남긴다"""
    t = secrets.token_urlsafe(32); c.execute('DELETE FROM sessions WHERE expires_at < now()')
    c.execute('INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (%s, %s, now() + make_interval(days => %s))', (digest(t), uid, DAYS))
    return mine(c, uid, name), (cookie(h, t, DAYS * 86400),)


def signup(h, d):
    name, pw, now = word(d.get('id')), d.get('pw'), time.time()
    if not re.fullmatch(r'[A-Za-z0-9가-힣_-]{2,20}', name): raise Bad(400, 'id')
    if not isinstance(pw, str) or not 8 <= len(pw) <= 100: raise Bad(400, 'pw')
    with guard:
        joins[:] = [t for t in joins if now - t < 3600]
        if len(joins) >= JOINS: raise Bad(429, 'wait')
        joins.append(now)
    with db() as c:
        if find(c, name): raise Bad(409, 'taken')
    p = mix(pw)
    with db() as c:
        r = c.execute('INSERT INTO users (login_id, password) VALUES (%s, %s) ON CONFLICT DO NOTHING RETURNING id', (name, p)).fetchone()
        if not r: raise Bad(409, 'taken')
        return enter(c, h, r[0], name)


def login(h, d):
    name, pw, now = word(d.get('id'))[:60], d.get('pw') if isinstance(d.get('pw'), str) else '', time.time(); who = name.lower()
    limit = not TEST or who != TEST[0]                  # 테스트 계정은 비밀번호가 공개돼 있어 막을 이유가 없다. 막으면 누군가 일부러 틀려 모두 못 쓰게 할 수 있다
    if limit:
        with guard:                                    # 먼저 세어 두고, 맞으면 지운다 (동시에 여러 번 찍어 보지 못하게)
            if len(fails) > 5000:
                for k in [k for k, v in fails.items() if now - v[1] > WAIT]: del fails[k]
            n, at = fails.get(who, (0, now))
            if now - at > WAIT: n, at = 0, now
            if n >= TRIES: raise Bad(429, 'wait')
            fails[who] = (n + 1, at)
    with db() as c: u = find(c, name)
    if not same(pw[:100], u[2] if u else NOBODY) or not u: raise Bad(401, 'wrong')
    with guard: fails.pop(who, None)
    with db() as c: return enter(c, h, u[0], u[1])


# ---------- 즐겨찾기 ----------
def word(v): return v.strip() if isinstance(v, str) else ''


def text(v, n=40):
    v = re.sub(r'[\x00-\x1f\x7f]', ' ', word(v)).strip()
    if not v or len(v) > n: raise Bad(400, 'name')
    return v


def num(v, lo, hi):
    if type(v) not in (int, float) or not lo <= v <= hi: raise Bad(400, 'place')
    return int(v)


def place(o):
    """목적지. 아는 값만 남긴다"""
    if not isinstance(o, dict): raise Bad(400, 'place')
    if 'st' in o: return {'st': text(o['st'], 20), 'ln': text(o.get('ln'), 20), 'k': num(o.get('k'), 0, 9)}      # 지하철역, 노선, 방면
    return {'nm': text(o.get('nm'), 60), 'x': num(o.get('x'), -1e5, 1e5), 'y': num(o.get('y'), -1e5, 1e5)}


def clean(f):
    if not isinstance(f, dict): raise Bad(400, 'place')
    return text(f.get('nm')), place(f.get('to'))


def mine(c, uid, name):
    rows = c.execute('SELECT id, name, place, uses, extract(epoch FROM last_used)::bigint FROM favorites WHERE user_id = %s ORDER BY id DESC', (uid,)).fetchall()
    return {'on': True, 'test': bool(TEST), 'me': {'id': name, 'test': bool(TEST) and name == TEST[0]}, 'items': [{'id': i, 'nm': n, 'to': p, 'uses': u, 'last': t or 0} for i, n, p, u, t in rows]}


def add(c, uid, favs, strict):
    c.execute('SELECT 1 FROM users WHERE id = %s FOR UPDATE', (uid,))     # 동시에 눌러도 개수 제한을 넘지 않게 한 명씩 처리한다
    n = c.execute('SELECT count(*) FROM favorites WHERE user_id = %s', (uid,)).fetchone()[0]
    for nm, to in favs:
        if n >= MAX:
            if strict: raise Bad(409, 'full')
            break
        n += c.execute('INSERT INTO favorites (user_id, name, place) VALUES (%s, %s, %s) ON CONFLICT (user_id, place) DO NOTHING', (uid, nm, Jsonb(to))).rowcount


# ---------- 주소 ----------
def route(h, method, path):
    """(답, 더 보낼 헤더). 맡지 않는 주소면 404"""
    d = {}
    if method != 'GET':
        # 바꾸는 요청은 우리 화면에서 보낸 것만 받는다 (다른 사이트가 몰래 보내는 CSRF 막기)
        o = re.fullmatch(r'https?://([^/]+)', h.headers.get('Origin') or '')
        if not o or o[1].lower() != (h.headers.get('Host') or '').lower(): raise Bad(403, 'origin')
        if h.raw:
            if (h.headers.get('Content-Type') or '').split(';')[0].strip() != 'application/json': raise Bad(415, 'type')
            try: d = json.loads(h.raw)
            except ValueError: d = None
            if not isinstance(d, dict): raise Bad(400, 'json')
    what = (method, path); t = token(h)
    if what == ('POST', '/api/signup'): return signup(h, d)
    if what == ('POST', '/api/login'): return login(h, d)
    if what == ('GET', '/api/me') and not t: return {'on': True, 'test': bool(TEST), 'me': None}, ()       # 로그인하지 않은 사람은 DB를 쓰지 않는다
    with db() as c:
        me = c.execute('SELECT u.id, u.login_id FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token_hash = %s AND s.expires_at > now()', (digest(t),)).fetchone() if t else None
        if what == ('POST', '/api/logout'): c.execute('DELETE FROM sessions WHERE token_hash = %s', (digest(t),)); return {'ok': True}, (cookie(h, '', 0),)
        if not me:
            if what == ('GET', '/api/me'): return {'on': True, 'test': bool(TEST), 'me': None}, (cookie(h, '', 0),)
            raise Bad(401, 'login')
        uid, f = me[0], re.fullmatch(r'/api/favorites/(\d{1,18})(/use)?', path); i = int(f[1]) if f else 0
        if what in (('GET', '/api/me'), ('GET', '/api/favorites')): pass
        elif what == ('DELETE', '/api/me'):
            if TEST and me[1] == TEST[0]: raise Bad(403, 'test')                                            # 여럿이 쓰는 계정이라 지우지 못한다
            c.execute('DELETE FROM users WHERE id = %s', (uid,)); return {'ok': True}, (cookie(h, '', 0),)   # 로그인 기록과 즐겨찾기도 함께 지워진다
        elif what == ('POST', '/api/favorites'): add(c, uid, [clean(d)], True)
        elif what == ('POST', '/api/favorites/import'):                                                     # 로그인하기 전에 브라우저에 모은 것을 옮긴다. 오래된 것부터 넣어 순서를 지킨다
            l = d.get('items')
            if not isinstance(l, list) or len(l) > MAX: raise Bad(400, 'items')
            add(c, uid, [clean(x) for x in reversed(l)], False)
        elif method == 'POST' and f and f[2]: c.execute('UPDATE favorites SET uses = uses + 1, last_used = now() WHERE id = %s AND user_id = %s', (i, uid))
        elif method == 'PATCH' and f and not f[2]:
            if not c.execute('UPDATE favorites SET name = %s WHERE id = %s AND user_id = %s', (text(d.get('nm')), i, uid)).rowcount: raise Bad(404, 'favorite')
        elif method == 'DELETE' and f and not f[2]: c.execute('DELETE FROM favorites WHERE id = %s AND user_id = %s', (i, uid))
        else: raise Bad(404, 'not found')
        return mine(c, *me), ()


def handle(h, method, path):
    """계정 기능의 주소면 답하고 True. 아니면 False"""
    if path not in ('/api/me', '/api/signup', '/api/login', '/api/logout') and not re.match(r'/api/favorites(/|$)', path): return False
    if not ON: h.out(200, {'on': False}) if (method, path) == ('GET', '/api/me') else h.out(404, {'error': 'off'}); return True
    try: r, extra = route(h, method, path); h.out(200, r, extra=extra)
    except Bad as e: h.out(e.status, {'error': e.code})
    except PSY.Error as e: print('DB 오류:', type(e).__name__, flush=True); h.out(503, {'error': 'db'})
    return True

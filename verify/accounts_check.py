# 계정과 즐겨찾기 시험: 시험용 PostgreSQL로 가입, 로그인, 즐겨찾기, 보안, 화면을 확인한다
# 준비: pip install -r backend/requirements.txt playwright, Chrome, 비어 있는 시험용 DB
# 실행: TEST_DATABASE_URL=postgresql://... python verify/accounts_check.py [화면 사진 폴더]
# 주의: 시험용 DB의 users, sessions, favorites 테이블을 지우고 시작한다. 실제 서비스의 DB 주소를 넣지 말 것
import asyncio, hashlib, http.client, json, os, subprocess, sys, tempfile, threading, time
import psycopg

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB, SHOTS, PORT = os.environ['TEST_DATABASE_URL'], sys.argv[1] if len(sys.argv) > 1 else '', 5198
SITE = f'http://localhost:{PORT}'; fails = []


def check(name, ok, *more):
    print('통과' if ok else '실패', name, *(more if not ok else ())); ok or fails.append(name)


def call(method, path, body=None, jar=None, origin=SITE, ctype='application/json', raw=None, head=None):
    c = http.client.HTTPConnection('localhost', PORT, timeout=30); h = dict(head or {})
    if jar: h['Cookie'] = '; '.join(f'{k}={v}' for k, v in jar.items())
    if origin and method != 'GET': h['Origin'] = origin
    b = raw if raw is not None else json.dumps(body).encode() if body is not None else None
    if b is not None and ctype: h['Content-Type'] = ctype
    c.request(method, path, b, h); r = c.getresponse(); t = r.read()
    for v in r.headers.get_all('Set-Cookie') or []:
        k, x = v.split(';')[0].split('=', 1)
        if jar is not None: jar.pop(k, None) if 'Max-Age=0' in v else jar.__setitem__(k, x)
    try: d = json.loads(t)
    except ValueError: d = None
    return r.status, d, r.headers


def enter(path, i, pw): jar = {}; s, d, h = call('POST', path, {'id': i, 'pw': pw}, jar); return jar, s, d, h
def sql(q, *a):
    with psycopg.connect(DB) as c: r = c.execute(q, a); return r.fetchone()[0] if r.description else None


F = lambda i, **k: {'nm': f'곳{i}', 'to': {'nm': f'곳{i}', 'x': i, 'y': 0}, **k}
SUB = {'st': '강남', 'ln': '2호선', 'k': 1}


def api_tests():
    check('로그인 전에는 me가 비어 있음', call('GET', '/api/me')[1] == {'on': True, 'test': True, 'me': None})
    check('로그인 전에는 저장할 수 없음', call('POST', '/api/favorites', F(1))[:2] == (401, {'error': 'login'}))
    t, s, d, _ = enter('/api/login', 'user', '1234'); check('테스트 계정 user / 1234로 로그인', s == 200 and d['me'] == {'id': 'user', 'test': True} and d['items'] == [])
    check('테스트 계정은 지울 수 없음', call('DELETE', '/api/me', jar=t)[:2] == (403, {'error': 'test'}))
    a, s, d, h = enter('/api/signup', '민수', 'password-a'); b = enter('/api/signup', 'bob', 'password-b')[0]; check('가입하면 바로 로그인', s == 200 and d['me'] == {'id': '민수', 'test': False})
    ck = h['Set-Cookie']; check('쿠키에 HttpOnly, SameSite', 'HttpOnly' in ck and 'SameSite=Lax' in ck and 'Secure' not in ck)
    h = call('POST', '/api/login', {'id': 'bob', 'pw': 'password-b'}, origin=f'https://localhost:{PORT}')[2]; check('https에서는 Secure 쿠키', h['Set-Cookie'].startswith('__Host-walk=') and '; Secure' in h['Set-Cookie'])
    check('이미 있는 아이디는 거부 (대소문자 무시)', enter('/api/signup', 'BOB', 'password-c')[1:3] == (409, {'error': 'taken'}) and enter('/api/signup', 'User', 'password-c')[1] == 409)
    check('짧은 비밀번호와 이상한 아이디는 거부', enter('/api/signup', 'carol', '1234567')[2] == {'error': 'pw'} and all(enter('/api/signup', x, 'password-c')[2] == {'error': 'id'} for x in ('a', 'a b', '<b>x', 'x' * 21, None)))
    check('틀린 비밀번호와 없는 아이디는 같은 답', enter('/api/login', 'bob', 'nope')[1:3] == enter('/api/login', 'nobody', 'nope')[1:3] == (401, {'error': 'wrong'}))
    check('DB에는 비밀번호와 쿠키 값이 그대로 없음', sql("SELECT password LIKE 'pbkdf2_sha512$%%' AND password NOT LIKE '%%password-a%%' FROM users WHERE login_id = '민수'") and sql('SELECT count(*) FROM sessions WHERE token_hash = %s', hashlib.sha256(a['walk'].encode()).digest()) == 1)
    s, d, _ = call('POST', '/api/favorites', F(1), a); fid = d['items'][0]['id']; check('목적지 저장', s == 200 and d['items'][0]['to'] == {'nm': '곳1', 'x': 1, 'y': 0})
    check('같은 목적지는 한 번만', len(call('POST', '/api/favorites', F(1, nm='다른 이름'), a)[1]['items']) == 1)
    d = call('POST', '/api/favorites', {'nm': '회사', 'to': SUB}, a)[1]['items']; check('지하철 목적지, 새것이 위', d[0]['to'] == SUB and d[1]['id'] == fid)
    d = call('POST', f'/api/favorites/{fid}/use', jar=a)[1]['items']; check('안내를 시작한 횟수를 셈', d[1]['uses'] == 1 and d[1]['last'] > 0 and d[0]['uses'] == 0)
    call('POST', f'/api/favorites/{fid}/use', jar=b); call('DELETE', f'/api/favorites/{fid}', jar=b); d = call('GET', '/api/favorites', jar=a)[1]['items']
    check('다른 계정은 보거나 고치거나 지울 수 없음', call('GET', '/api/favorites', jar=b)[1]['items'] == [] and call('PATCH', f'/api/favorites/{fid}', {'nm': 'X'}, b)[0] == 404 and len(d) == 2 and d[1]['uses'] == 1)
    check('이름 바꾸기', call('PATCH', f'/api/favorites/{fid}', {'nm': "집'; DROP TABLE users;--"}, a)[1]['items'][1]['nm'] == "집'; DROP TABLE users;--")
    check('다른 사이트의 요청은 거부', call('POST', '/api/favorites', F(9), a, origin='https://evil.example')[0] == 403 and call('DELETE', '/api/me', jar=a, origin=None)[0] == 403 and call('POST', '/api/login', {'id': 'user', 'pw': '1234'}, origin='null')[0] == 403)
    check('JSON이 아닌 형식은 거부', call('POST', '/api/favorites', F(9), a, ctype='text/plain')[0] == 415)
    bad = [F(1, to={}), F(1, to=None), F(1, to={'st': '강남'}), F(1, to={'nm': 'x', 'x': True, 'y': 0}), F(1, to={'nm': '', 'x': 1, 'y': 1}), F(1, to={'nm': 'x', 'x': 1e9, 'y': 0}), F(1, nm='가' * 41), F(1, nm=5), []]
    check('잘못된 값은 거부', all(call('POST', '/api/favorites', x, a)[0] == 400 for x in bad) and call('POST', '/api/favorites', jar=a, raw=b'{')[0] == 400)
    check('너무 큰 요청은 거부', call('POST', '/api/favorites', jar=a, raw=b'x' * 40000)[0] == 413)
    d = call('POST', '/api/favorites/import', {'items': [F(1), *[F(i) for i in range(10, 13)]]}, a)[1]['items']; check('옮기기: 겹치는 것은 빼고 순서는 그대로', [x['nm'] for x in d[:3]] == ['곳10', '곳11', '곳12'] and len(d) == 5)
    T = [threading.Thread(target=call, args=('POST', '/api/favorites', F(100 + i), a)) for i in range(40)]; [x.start() for x in T]; [x.join() for x in T]
    check('동시에 40개를 넣어도 30개까지', len(call('GET', '/api/favorites', jar=a)[1]['items']) == 30 and call('POST', '/api/favorites', F(999), a)[:2] == (409, {'error': 'full'}))
    old = dict(a); call('POST', '/api/logout', jar=a); check('로그아웃하면 예전 쿠키도 못 씀', 'walk' not in a and call('GET', '/api/favorites', jar=old)[0] == 401)
    a = enter('/api/login', '민수', 'password-a')[0]; check('다시 로그인하면 그대로 있음', len(call('GET', '/api/favorites', jar=a)[1]['items']) == 30)
    sql("UPDATE sessions SET expires_at = now() - interval '1 second' WHERE token_hash = %s", hashlib.sha256(b['walk'].encode()).digest()); check('기한이 지난 로그인은 거부', call('GET', '/api/favorites', jar=b)[0] == 401)
    R = [enter('/api/login', 'bob', f'x{i}')[1] for i in range(11)]; check('여러 번 틀리면 잠시 막힘', R[-1] == 429 and enter('/api/login', 'bob', 'password-b')[1] == 429, R)
    [enter('/api/login', 'user', f'x{i}') for i in range(12)]; check('테스트 계정은 막히지 않음', enter('/api/login', 'user', '1234')[1] == 200)
    call('DELETE', '/api/me', jar=a); check('계정을 지우면 즐겨찾기와 로그인도 지워짐', sql("SELECT (SELECT count(*) FROM favorites) + (SELECT count(*) FROM users WHERE login_id = '민수')") == 0)
    with psycopg.connect(DB, autocommit=True) as c: c.execute('SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = current_database() AND pid <> pg_backend_pid()')
    check('DB가 연결을 끊은 뒤에도 됨', enter('/api/login', 'user', '1234')[1] == 200)
    check('원래 기능은 그대로', call('GET', '/api/status')[1]['app'] == 'gangnam-walk' and call('POST', '/api/status', {})[0] == 404 and call('GET', '/accounts.py')[0] == 404)


async def screen_tests():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('CHROME'), channel=None if os.environ.get('CHROME') else 'chrome', args=['--no-sandbox'])
        async def device(geo=None, w=390, h=844):
            c = await b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul', **({'geolocation': {'latitude': geo[0], 'longitude': geo[1], 'accuracy': 8}, 'permissions': ['geolocation']} if geo else {})); g = await c.new_page()
            g.on('pageerror', lambda e: check('화면 오류 없음', False, str(e)[:300])); await g.goto(SITE); await g.wait_for_timeout(900); return g
        async def shot(g, n):
            if SHOTS: os.makedirs(SHOTS, exist_ok=True); await g.wait_for_timeout(300); await g.screenshot(path=os.path.join(SHOTS, n + '.png'))
        stars = lambda g: g.locator('#panel .gold').count()
        async def star(g, s): await g.click(f'#sug [data-s={s}]'); await g.wait_for_timeout(700); await g.click('#star'); await g.wait_for_timeout(500); r = await g.get_attribute('#star', 'aria-pressed'); await g.click('#end'); await g.wait_for_timeout(300); return r
        async def login(g, i, pw, join=False):
            await g.click('#favs'); await g.click('#panel [data-a=login]')
            if join: await g.click('#box button:has-text("처음이면 가입하기")'); await g.wait_for_timeout(150)
            await g.fill('#lid', i); await g.fill('#lpw', pw)
        # 예전 방식(출발지와 도착지)으로 저장된 즐겨찾기가 있는 기기
        g = await device(); await g.evaluate("localStorage.setItem('gn-fav', JSON.stringify([{a:{p:2},b:{l:0,k:1},nm:'회사',fr:'x'},{a:{p:5},b:{l:0,k:1},nm:'겹침',fr:'y'},{a:{p:2},b:{p:4},nm:'영동시장',fr:'x'}]))"); await g.reload(); await g.wait_for_timeout(900)
        check('화면: 로그인 전에는 홈 바로가기가 없음', await g.is_hidden('#hot')); await g.click('#favs'); check('화면: 예전 즐겨찾기에서 목적지만 꺼냄', await stars(g) == 2 and '교대·사당 방면' in await g.inner_text('#panel')); await shot(g, '1_메뉴')
        await g.click('#panel [data-a=home]'); await login(g, 'minsu', 'short', True); await g.click('#box .pri'); await g.wait_for_timeout(500); check('화면: 짧은 비밀번호 안내', '8자 이상' in await g.inner_text('#ler')); await shot(g, '2_가입')
        await g.fill('#lpw', 'password-m'); await g.press('#lpw', 'Enter'); await g.wait_for_selector('#box h3:has-text("옮길까요")'); await g.click('#box .pri'); await g.wait_for_timeout(600)
        check('화면: 가입하고 옮기기', await stars(g) == 2 and await g.evaluate("localStorage.getItem('gn-fav')") == '[]' and 'minsu' in await g.inner_text('#panel')); await shot(g, '3_로그인한_메뉴')
        await g.click('#panel [data-a=home]'); check('화면: 홈 바로가기 2개', await g.locator('#hot button').count() == 2); check('화면: 별 누르기', await star(g, '논현') == 'true')
        # 위치를 쓸 수 있는 다른 기기
        h = await device((37.5045, 127.0249)); await login(h, 'minsu', 'password-m'); await h.click('#box .pri'); await h.wait_for_timeout(900); check('화면: 다른 기기에서도 보임', await stars(h) == 3)
        await h.click('#panel .item:has-text("영동시장") >> button >> nth=0'); await h.wait_for_timeout(1500); check('화면: 누르면 목적지와 현재 위치로 경로 설정', await h.evaluate('[SCREEN, S.from.nm, S.to.nm].join()') == 'setup,내 위치,영동시장'); await shot(h, '5_경로_설정')
        await h.click('#start'); await h.wait_for_timeout(700); await h.click('#end'); await h.click('#box button'); await h.wait_for_timeout(300); check('화면: 안내를 시작한 곳이 바로가기 첫째', await h.inner_text('#hot button >> nth=0') == '영동시장'); await shot(h, '4_홈_바로가기')
        # 위치를 쓸 수 없는 기기: 출발지를 고르면 바로 경로 설정
        await g.reload(); await g.wait_for_timeout(900); await g.click('#hot button >> nth=0'); await g.wait_for_timeout(500); await g.click('#res button:has-text("국기원입구")'); await g.wait_for_timeout(600); check('화면: 위치가 없으면 출발지만 골라 경로 설정', await g.evaluate('[SCREEN, S.from.nm, S.to.nm].join()') == 'setup,국기원입구,영동시장')
        await h.click('#favs'); await h.click('#panel [data-a=name] >> nth=0'); await h.fill('#fn', '<b>집</b>'); await h.click('#box .pri'); await h.wait_for_timeout(500); check('화면: 이름 바꾸기', '<b>집</b>' in await h.inner_text('#panel'))
        await h.click('#panel [data-a=del] >> nth=0'); await h.wait_for_timeout(500); check('화면: 지우기', await stars(h) == 2)
        await h.click('#panel [data-a=acc]'); await shot(h, '6_내_계정'); await h.click('#box button:has-text("로그아웃")'); await h.wait_for_timeout(500); check('화면: 로그아웃', await stars(h) == 0 and await h.evaluate("$('hot').hidden"))
        await g.click('#end'); await g.click('#favs'); await g.click('#panel [data-a=acc]'); await g.click('#box button:has-text("계정 삭제")'); await g.wait_for_timeout(200); await g.click('#box .bad'); await g.wait_for_timeout(600); check('화면: 계정 삭제', await stars(g) == 0 and sql("SELECT count(*) FROM users WHERE login_id = 'minsu'") == 0)
        for w, hh in ((360, 640), (375, 667), (1280, 800)):       # 작은 화면에서도 빈 바로가기가 들어가는지
            k = await device(None, w, hh); await login(k, 'user', '1234'); await k.click('#box .pri'); await k.wait_for_timeout(700); await k.click('#panel [data-a=home]'); await k.wait_for_timeout(200)
            r = await k.evaluate("(() => { const m = document.querySelector('main').getBoundingClientRect(), b = [...document.querySelectorAll('#hot > *, #find')].map(e => e.getBoundingClientRect()); return b.length === 3 && b.every(x => x.left >= m.left && x.right <= m.right + 1 && x.bottom <= m.bottom && x.height > 33); })()"); check(f'화면 {w}x{hh}: 바로가기 안내 문구', r and '별을 누르면' in await k.inner_text('#hot')); await shot(k, f'7_{w}')
        await b.close()


if __name__ == '__main__':
    with psycopg.connect(DB) as c: c.execute('DROP TABLE IF EXISTS favorites, sessions, users')
    srv = subprocess.Popen([sys.executable, os.path.join(ROOT, 'backend', 'server.py')], env={**os.environ, 'PORT': str(PORT), 'NO_OPEN': '1', 'KEEP_DIR': tempfile.mkdtemp(), 'DATABASE_URL': DB, 'TDATA_KEY': '', 'SUBWAY_KEY': ''}, stdin=subprocess.DEVNULL); time.sleep(2)
    try: api_tests(); asyncio.run(screen_tests())
    finally: srv.terminate()
    print('모두 통과' if not fails else f'실패 {len(fails)}개: ' + ', '.join(fails)); sys.exit(bool(fails))

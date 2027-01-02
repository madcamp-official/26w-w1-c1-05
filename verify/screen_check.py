# 화면 시험: 서버를 켜고 네 가지 화면 크기에서 눌러 보며, 오류나 밖으로 삐져나온 버튼이 없는지 본다. 그다음 가상으로 120번 걸어 본다
# 준비: Chrome, pip install playwright
# 실행: python verify/screen_check.py            (1분쯤)
#       python verify/screen_check.py 폴더      화면 사진도 그 폴더에 저장한다
# 신호와 열차는 시험용 가짜 값을 쓴다. 인증키도, 서울시 API 호출도 쓰지 않는다
import asyncio, os, subprocess, sys, tempfile, time
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT, SHOTS = '5199', sys.argv[1] if len(sys.argv) > 1 else ''
now = lambda: int(time.time() * 1000)

LAYOUT = """() => {                                  // 가로로 넘치거나, 화면 밖으로 나갔거나, 누르기에 너무 작은 것
  const m = document.querySelector('main'), R = m.getBoundingClientRect(), o = []; if (document.documentElement.scrollWidth > innerWidth) o.push('가로로 넘침');
  for (const e of m.querySelectorAll('button,nav,section p,section b,header b,#gin')) {
    if (e.closest('#map') || e.closest('[hidden]')) continue; const r = e.getBoundingClientRect(), nm = e.id || e.textContent.slice(0, 15); if (!r.width) continue;
    if (r.right > R.right + 1 || r.left < R.left - 1) o.push('밖으로 나감: ' + nm); if (e.tagName === 'BUTTON' && r.height < 33 && !e.matches('.grab')) o.push('너무 작음: ' + nm);
  }
  return o;
}"""
WALK = """async () => {                               // 아무 데서나 아무 데로 120번 안내를 켜고 끝까지 걸어 본다
  const bad = [], all = [...PLACES, ...P2.filter(p => g.snap(p.x, p.y).d <= 80)], any = () => all[Math.random() * all.length | 0]; let n = 0;
  for (let i = 0; i < 120; i++) {
    S.from = any(); if (Math.random() < .5) setRide(Math.random() * 6 | 0, Math.random() * 2 | 0); else { dropRide(); S.to = any(); } best = null; show('setup');
    if (!best) { bad.push('길 없음: ' + S.from.nm + ' > ' + S.to.nm); continue; } if (g.snap(S.from.x, S.from.y).v === g.snap(S.to.x, S.to.y).v) continue;
    show('trip'); navStop(); walk(30); if (!W.on) { bad.push('출발 못 함: ' + S.from.nm + ' > ' + S.to.nm); continue; }
    for (let k = 0; !W.me.done && k < 20000; k++) { V.t += 500; memo = new Map(); step(W.me, .5); simFix(.5); if (k % 8 === 0) tick(); }
    if (!W.me.done) bad.push('도착 못 함: ' + S.from.nm + ' > ' + S.to.nm); n++; stopWalk();
  }
  show('home'); return [n, bad];
}"""


async def main():
    env = {**os.environ, 'PORT': PORT, 'NO_OPEN': '1', 'KEEP_DIR': tempfile.mkdtemp()}; ok = True
    srv = subprocess.Popen([sys.executable, os.path.join(ROOT, 'backend', 'server.py')], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL); time.sleep(1.5)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path=os.environ.get('CHROME'), channel=None if os.environ.get('CHROME') else 'chrome', args=['--no-sandbox'])
            for w, h in ((390, 844), (360, 640), (375, 667), (1280, 800)):
                c = await b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul'); pg = await c.new_page(); errs, bad = [], []
                pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
                async def api(r):
                    u = r.request.url
                    await r.fulfill(json={'app': 'gangnam-walk', 'key': True} if 'status' in u else {'now': now(), 'items': {}} if 'signals' in u else
                                    {'now': now(), 'trains': [{'line': '1002', 'ud': '외선', 'to': '성수행 - 역삼방면', 'at': now() + 1000 * k, 'made': now(), 'kind': '일반', 'no': str(k), 'loc': '교대'} for k in (240, 640, 930)]})
                await pg.route('**/api/**', api)
                async def look(name):
                    bad.extend(f'{name}: {x}' for x in await pg.evaluate(LAYOUT))
                    if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, f'{w}_{name}.png'))
                await pg.goto(f'http://127.0.0.1:{PORT}/'); await pg.wait_for_timeout(900); await look('home')
                await pg.click('#sug [data-s=강남]'); await pg.wait_for_timeout(1300); await look('setup')
                await pg.click('#det'); await pg.wait_for_timeout(200); await look('detail'); await pg.click('#det'); await pg.wait_for_timeout(400)
                await pg.click('#star'); await pg.click('#start'); await pg.wait_for_timeout(1500); await look('trip')
                await pg.click('#end'); await pg.click('#box button'); await pg.click('#favs'); await pg.wait_for_timeout(200); await look('favorites')
                print(f'{w}x{h}', '통과' if not (bad or errs) else '문제 있음', *bad, *errs); ok &= not (bad or errs)
                if w == 390:
                    n, x = await pg.evaluate(WALK); print(f'가상으로 {n}번 걸음:', '모두 도착' if not (x or errs) else '문제 있음', *x[:10], *errs); ok &= not (x or errs)
                await c.close()
            await b.close()
    finally: srv.terminate()
    return ok

sys.exit(0 if asyncio.run(main()) else 1)

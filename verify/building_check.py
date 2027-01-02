# 건물 정보 시험: 지도에서 건물을 눌러 이름, 층별 가게, 네이버 지도 링크, 가게 검색이 되는지 본다
# 준비: Chrome, pip install playwright       실행: python verify/building_check.py [화면 사진 폴더]
import asyncio, json, os, subprocess, sys, tempfile, time
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PORT, SHOTS, fails = '5196', sys.argv[1] if len(sys.argv) > 1 else '', []
def check(n, ok, *m): print('통과' if ok else '실패', n, *(m if not ok else ())); ok or fails.append(n)
TAP = """nm => { const b = BD.find(b => b.nm === nm), ll = L.latLng(toLL(b.x, b.y)); map.setView(ll, 18, { animate: false }); map.fire('click', { latlng: ll }); return [b.ad, b.s.length]; }"""


async def main():
    srv = subprocess.Popen([sys.executable, os.path.join(ROOT, 'backend', 'server.py')], env={**os.environ, 'PORT': PORT, 'NO_OPEN': '1', 'KEEP_DIR': tempfile.mkdtemp(), 'TDATA_KEY': '', 'SUBWAY_KEY': '', 'DATABASE_URL': ''}, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL); time.sleep(1.5)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path=os.environ.get('CHROME'), channel=None if os.environ.get('CHROME') else 'chrome', args=['--no-sandbox'])
            for w, h in ((390, 844), (360, 640), (1280, 800)):
                c = await b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, locale='ko-KR'); g = await c.new_page(); errs = []; g.on('pageerror', lambda e: errs.append(str(e)[:300]))
                async def shot(n):
                    if SHOTS: os.makedirs(SHOTS, exist_ok=True); await g.wait_for_timeout(250); await g.screenshot(path=os.path.join(SHOTS, f'{w}_{n}.png'))
                await g.goto(f'http://localhost:{PORT}/'); await g.wait_for_function('BD !== null', timeout=9000); T = f'{w}x{h} '
                ad, n = await g.evaluate(TAP, '교보타워'); await g.wait_for_timeout(300); t = await g.inner_text('.leaflet-popup-content'); check(T + '건물을 누르면 이름이 나옴', '교보타워' in t and '병원' in t and '건물 정보' in t, t)
                r = await g.evaluate("(() => { const m = document.querySelector('#map').getBoundingClientRect(), r = document.querySelector('.leaflet-popup').getBoundingClientRect(); return r.left >= m.left && r.right <= m.right; })()"); check(T + '말풍선이 화면 안에 있음', r); await shot('1_누르기')
                await g.click('[data-p=info]'); await g.wait_for_timeout(200); t = await g.inner_text('#panel'); check(T + '층별 가게 목록', ad in t and '2층' in t and '15층' in t and await g.locator('#panel .item').count() == n, t[:200]); await shot('2_건물_정보')
                check(T + '가로로 넘치지 않음', await g.evaluate("$('panel').scrollWidth <= $('panel').clientWidth + 1")); href = await g.get_attribute('#panel .nv a', 'href'); check(T + '네이버 지도 링크', href.startswith('https://map.naver.com/p/search/%EC%84%9C'), href)
                await g.click('#panel .bar button'); check(T + '뒤로 가면 지도', await g.is_hidden('#panel'))
                await g.evaluate(TAP, '교보타워'); await g.click('[data-p=info]'); await g.click('#panel .item:has-text("밝은눈안과") button'); await g.wait_for_timeout(900); check(T + '가게를 누르면 길찾기', await g.evaluate("[SCREEN, S.to.nm].join()") == 'setup,밝은눈안과의원' and await g.evaluate('!!best')); await shot('3_가게로_길찾기')
                await g.click('#end'); await g.click('#find'); await g.fill('#q', '스타벅스'); await g.wait_for_timeout(300); k = await g.locator('#res .item').count(); check(T + '가게 이름으로 검색', k >= 5, k); await shot('4_검색')
                await g.click('#res .item button >> nth=0'); await g.wait_for_timeout(900); check(T + '검색한 가게로 길찾기', (await g.evaluate("[SCREEN, S.to.nm, !!best].join()")).startswith('setup,스타벅스') , await g.evaluate("[SCREEN, S.to.nm, !!best].join()"))
                if w == 390:
                    x = await g.evaluate("""() => { const bad = [], own = BD.filter(b => b.s.length && inZone(...toLL(b.x, b.y)) && g.snap(b.x, b.y).d <= 80); let n = 0; for (const b of own.filter((_, i) => i % 7 === 0)) { set('to', { nm: b.nm, x: b.x, y: b.y, own: true }); best = null; show('setup'); n++; if (!best) bad.push(b.nm); } const e = []; for (const b of BD) { bldPage(b); if (!$('panel').innerText.includes(b.nm)) e.push(b.nm); } show('home'); return [n, bad, e.slice(0, 5), BD.filter(b => b.s.length).length, own.length]; }""")
                    check(f'건물 {x[0]}곳까지 모두 길이 있음, 건물 {x[3]}곳 정보 화면이 모두 열림', not x[1] and not x[2], x[1][:8], x[2]); print('   길에서 80m 안의 건물', x[4], '/', x[3])
                check(T + '화면 오류 없음', not errs, *errs); await c.close()
            # 이름이 없던 곳: 어디를 눌러도 건물 이름이나 도로명주소가 나온다
            g = await b.new_page(viewport={'width': 390, 'height': 844}); await g.goto(f'http://localhost:{PORT}/'); await g.wait_for_function('BD !== null', timeout=9000)
            x = await g.evaluate("""async () => { const bad = []; let n = 0, r = 5; const rnd = () => (r = r * 16807 % 2147483647) / 2147483647; while (n < 400) { const la = ZONE.s + rnd() * (ZONE.n - ZONE.s), lo = ZONE.w + rnd() * (ZONE.e - ZONE.w); if (g.snap(px(lo), py(la)).d > 80) continue; n++; map.fire('click', { latlng: L.latLng(la, lo) }); await 0; await 0; const t = document.querySelector('.leaflet-popup-content b')?.textContent || ''; if (!t || t !== tapped.nm || t.includes('고른 곳') || !(bldAt(la, lo) || /(로|길|대로)\\d* ?\\d+(-\\d+)?( 근처|에서 \\d+m)$/.test(t))) bad.push(t); } map.closePopup(); return [n, bad]; }"""); check(f'아무 데나 {x[0]}번 눌러도 이름이나 주소가 나옴', not x[1], x[1][:8])
            x = await g.evaluate("""() => { const o = []; for (const z of [16, 17, 18, 19]) { map.setView([37.5040, 127.0235], z, { animate: false }); const s = [...document.querySelectorAll('.nm.b span,.nm.a span')].map(e => e.getBoundingClientRect()); let c = 0; s.forEach((a, i) => s.slice(i + 1).forEach(b => { if (a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 3 && b.top < a.bottom - 3) c++; })); o.push([z, s.length, c]); } return o; }"""); print('   확대 단계, 이름표 수, 겹침', x); check('이름표가 보이고 서로 겹치지 않음', all(a[1] >= 5 and a[2] == 0 for a in x), x)
            await g.evaluate("localStorage.setItem('gn-fav', JSON.stringify([{ nm: '지도에서 고른 곳', to: { nm: '지도에서 고른 곳', x: 400, y: 1500 } }]))"); await g.reload(); await g.wait_for_function('BD !== null', timeout=9000); await g.click('#favs'); t = await g.inner_text('#panel'); await g.click('#panel .item button >> nth=0') if await g.locator('#panel .badge.gold').count() else None
            await g.click('#panel .item:has(.badge.gold) button >> nth=0') if await g.locator('#panel .badge.gold').count() else None; await g.wait_for_timeout(200); u = await g.evaluate("[S.to.nm, $('star').getAttribute('aria-pressed'), favs().some(f => sameF(f, { to: dest() }))]"); check('예전 이름의 즐겨찾기도 주소로 보임', '고른 곳' not in t and '고른 곳' not in u[0] and u[2], t[:120], u); await g.evaluate("show('home')")
            await g.click('#find'); await g.fill('#q', '강남대로 465'); await g.wait_for_timeout(300); t = await g.inner_text('#res .item >> nth=0'); check('도로명주소로 검색', '교보타워' in t, t); await g.close()
            # 자료를 못 받아도 지도는 그대로 된다
            g = await b.new_page(); await g.route('**/stores.json', lambda r: r.abort()); await g.goto(f'http://localhost:{PORT}/'); await g.wait_for_timeout(1500); await g.evaluate("(() => { const ll = L.latLng(37.5036, 127.0245); map.fire('click', { latlng: ll }); })()"); check('가게 자료가 없어도 출발, 도착은 됨', await g.locator('[data-p=to]').count() == 1 and await g.locator('[data-p=info]').count() == 0 and '근처' in await g.inner_text('.leaflet-popup-content b'))
            await b.close()
    finally: srv.terminate()

asyncio.run(main()); print('모두 통과' if not fails else f'실패 {len(fails)}개: ' + ', '.join(fails)); sys.exit(bool(fails))

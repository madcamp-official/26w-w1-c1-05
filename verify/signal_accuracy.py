# 신호 정확도 시험
#   2026년 12월 실제 신호 기록(data/signal_log.json)을 정답으로 놓고, 화면(frontend/index.html)의 계산이 "횡단보도에서 기다릴 시간"을 얼마나 맞히는지 잰다
# 준비: Chrome, pip install playwright
# 실행: python verify/signal_accuracy.py      (10초쯤)
#
# 방법
#   1) 날짜, 교차로, 도착 시각(오전 6시 30분~밤 10시)을 무작위로 고른다. 늘 같은 난수를 써서 돌릴 때마다 같은 결과가 나온다
#   2) 도착 10분 전부터 1초씩 시간을 돌리면서, 앱이 서버에 신호를 묻는 순간마다 그때의 실제 기록을 돌려준다
#   3) 도착 5분 전, 3분 전, ... 도착 순간에 앱이 예상한 대기 시간과 실제 대기 시간을 견준다
# 맞음: 오차 3초 이내. 초록불이 3초 이하로 남았을 때 "다음 초록불까지 기다리세요"라고 한 것도, 그 시각이 맞으면 맞음으로 본다(3초로는 건널 수 없으므로)
# 한계: 기록이 이어진 때만 시험한다. 서울시 기록이 맞다고 본다. 신호 주기(signal_plan.json)를 만든 기록과 같은 6일이다
import asyncio, json, os
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = 'file://' + os.path.join(ROOT, 'frontend', 'index.html')
LOG = json.load(open(os.path.join(ROOT, 'data', 'signal_log.json'), encoding='utf-8'))
WHEN = [300, 180, 90, 60, 30, 0]                       # 도착 몇 초 전에 본 예상인가

JS = r"""([LOG, WHEN, NET]) => {
  const day0 = d => Date.UTC(+d.slice(0, 4), +d.slice(4, 6) - 1, +d.slice(6)) - 324e5;   // 그날 0시(한국 시각)
  let NOW = 0; Date.now = () => NOW; skew = 0; mode = 'on'; bulk = false;                // 앱의 시계를 기록 속 시각으로 바꾼다
  let seed = 7; const R = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const by = {}; for (const d in LOG) for (const k in LOG[d]) { const [id, dir] = k.split('_'); (by[d + '|' + id] ??= {})[dir] = LOG[d][k]; }
  const real = (v, s) => { let r = null; for (let i = 0; i < v.length; i += 3) { if (v[i + 1] > s) break; if (v[i + 2] >= s) r = [v[i], v[i + 2] - s]; } return r; };   // 그 순간의 [초록이면 1, 남은 초]
  const cross = {}; for (const x of g.C || []) if (x.j && x.sig !== false) (cross[x.j.id] ??= []).push(x);
  const keys = Object.keys(by), rows = [], calls = [];
  for (let tries = 0; rows.length < 1500 && tries < 60000; tries++) {
    const [d, id] = keys[R() * keys.length | 0].split('|'), T = 23400 + R() * 55800, rec = by[d + '|' + id], cs = cross[id]; if (!cs) continue;
    const c = cs[R() * cs.length | 0], pl = planAt(id, day0(d) + T * 1000); if (!pl) continue;
    const dir = pickDir(c, pl.dirs); if (!dir || !rec[dir]) continue;
    let known = 0; for (let s = -600; s <= 150; s += 15) if (real(rec[dir], T + s)) known++; if (known < 34) continue;      // 기록이 드문드문한 때는 뺀다
    let truth = null; for (let t = T, k = 0; k < 4; k++) { const r = real(rec[dir], t); if (!r) break; if (r[0]) { truth = t - T; break; } t += r[1] + .3; } if (truth == null) continue;

    for (const m of [live, CAL, IRR, ENDS, CHK, URG, TOLD]) m.clear(); NAV.on = true; need = new Set([id]); S.from = S.to = { x: -9e6, y: -9e6, nm: '' }; touched = 1e18;
    const cache = {}, wait = {}, out = []; let n = 0;
    const answer = (i, s) => { const dirs = {}; for (const q in by[d + '|' + i] || {}) { const r = real(by[d + '|' + i][q], T + s); if (r) dirs[q] = { s: r[0] ? 'permissive-Movement-Allowed' : 'stop-And-Remain', cs: Math.round(r[1] * 10) }; } return dirs; };
    for (let s = -600; s <= 0; s++) {
      NOW = day0(d) + (T + s) * 1000; memo = new Map(); lastX = [{ c, at: -s, w: 0 }];
      for (const i of NET ? due() : []) {                                                 // 앱이 지금 받고 싶어 하는 교차로. 서버처럼 저장한 값을 다시 쓴다
        const f = askAs(i), keep = f === '!!' ? 4 : f === '!' ? 60 : 240;
        if (!cache[i] || NOW - cache[i].at >= keep * 1000) { if (!wait[i]) n++; const dirs = answer(i, s); if (!dirs[dir]) { wait[i] = 1; continue; } wait[i] = 0; cache[i] = { at: NOW, v: { t: NOW, dirs } }; }
        ingest(i, cache[i].v, NOW); memo = new Map();
      }
      if (wait[id]) { const dirs = answer(id, s); if (dirs[dir]) { wait[id] = 0; cache[id] = { at: NOW, v: { t: NOW, dirs } }; ingest(id, cache[id].v, NOW); memo = new Map(); } }
      if (!WHEN.includes(-s)) continue;
      const w = waitAt(model(id, dir), -s, 0).w, err = Math.abs(w - truth), now = real(rec[dir], T); let late = false;
      if (err > 3 && now?.[0] && now[1] <= 3 && w > 3) {                                  // 초록불이 3초 이하로 남음: 그다음 초록불 시각이 맞는지 본다
        for (let t = T + now[1] + .3, k = 0; k < 4; k++) { let r = null, z = 0; for (; z < 120 && !r; z += .5) r = real(rec[dir], t + z); if (!r) break; z -= .5; if (r[0]) { late = z < 3 && Math.abs(t + z - T - w) <= 3; break; } t += z + r[1] + .3; }
      }
      out.push([err, late, w < .5 && truth > 3]);
    }
    rows.push(out); calls.push(n);
  }
  return { rows, calls: calls.reduce((a, b) => a + b, 0) / calls.length };
}"""


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('CHROME'), channel=None if os.environ.get('CHROME') else 'chrome', args=['--no-sandbox'])
        res = {}
        for name, net in (('서버 연결', True), ('서버 없음', False)):
            pg = await b.new_page(); pg.set_default_timeout(600000); await pg.goto(PAGE); await pg.wait_for_timeout(800)
            res[name] = await pg.evaluate(JS, [LOG, WHEN, net]); await pg.close()
        await b.close()
    n = len(res['서버 연결']['rows'])
    print(f'{n}번 시험. 서버에 연결했을 때 신호를 받은 횟수는 횡단보도 하나에 평균 {res["서버 연결"]["calls"]:.1f}번\n')
    print('| 언제 본 예상인가 | 서버 연결: 맞음 | 오차 3초 이내만 | 앱은 초록, 실제는 빨강 | 서버 없음: 맞음 | 오차 3초 이내만 | 앱은 초록, 실제는 빨강 |\n|---|---|---|---|---|---|---|')
    for k, h in enumerate(WHEN):
        cells = []
        for name in res:
            c = [r[k] for r in res[name]['rows']]
            cells += [f'{sum(e <= 3 or late for e, late, _ in c) / n:.1%}', f'{sum(e <= 3 for e, _, _ in c) / n:.1%}', f'{sum(bad for _, _, bad in c)}번']
        print('| ' + ('도착 순간' if not h else f'도착 {h // 60}분 전' if h >= 120 else f'도착 {h}초 전') + ' | ' + ' | '.join(cells) + ' |')

asyncio.run(main())

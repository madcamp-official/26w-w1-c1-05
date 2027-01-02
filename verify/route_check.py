# 길 찾기 검산: 앱이 고른 길(다익스트라, Dijkstra)보다 더 빠른 길이 있는지, 가능한 길을 모두 따져 보는 다른 방법으로 확인한다
# 준비: Chrome, pip install playwright
# 실행: python verify/route_check.py      (1분쯤)
#
# 1) 늦게 닿았는데 더 일찍 건너는 일이 없는지 본다. 이 조건(선입선출, FIFO)이 지켜져야 다익스트라가 가장 빠른 길을 보장한다
# 2) 무작위로 고른 길 300개에서, 지금까지 찾은 가장 빠른 시간보다 늦을 수밖에 없는 길만 빼고 전부 따져 본다
# 신호는 저장된 주기(signal_plan.json)를 쓴다
import asyncio, os
from playwright.async_api import async_playwright

PAGE = 'file://' + os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'frontend', 'index.html')

JS = r"""() => {
  let T = 0, seed = 11; Date.now = () => T; skew = 0; live.clear(); CAL.clear(); const R = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const exits = Object.values(EXITS).flat(), out = {}; for (const p of [...PLACES, ...exits]) g.snap(p.x, p.y).v;
  // 1) 선입선출
  const cross = g.A.flatMap(l => l.filter(e => e.x?.sig && !e.go)); let n = 0, bad = 0;
  for (let k = 0; k < 6; k++) { T = Date.UTC(2026, 11, 24 + k % 4) - 324e5 + (7 + R() * 14) * 36e5; memo = new Map();
    for (const e of cross) for (const v of [.86, 1.03, 1.28]) { let before = -1; for (let t = 0; t < 900; t += .5) { const done = t + legTime(e, t, v, sigOf).t; n++; if (done < before - 1e-6) bad++; before = done; } } }
  out.fifo = [n, bad];
  // 2) 모두 따져 보기
  const back = g.A.map(() => []); g.A.forEach((l, u) => l.forEach(e => back[e.v].push([u, e])));
  const least = (to, sp) => {                          // 신호를 한 번도 기다리지 않을 때 도착지까지 걸리는 시간. 이보다 빠를 수는 없다
    const D = new Float64Array(g.V.length).fill(Infinity), q = [[0, to]]; D[to] = 0;
    while (q.length) { let m = 0; for (let i = 1; i < q.length; i++) if (q[i][0] < q[m][0]) m = i; const [d, v] = q.splice(m, 1)[0]; if (d > D[v]) continue;
      for (const [u, e] of back[v]) { const c = e.L / vOn(e, sp) + (e.x && !e.go ? (e.x.sig ? 0 : LOOK.cross) : (e.look || 0)); if (d + c < D[u] - 1e-9) { D[u] = d + c; q.push([d + c, u]); } } }
    return D; };
  let checked = 0, cut = 0, faster = 0, shorter = 0; const save = [];
  for (let i = 0; i < 300; i++) {
    const a = PLACES[R() * PLACES.length | 0], b = R() < .5 ? PLACES[R() * PLACES.length | 0] : exits[R() * exits.length | 0], v = (2.5 + R() * 3) / 3.6; T = Date.UTC(2026, 11, [24, 25, 27, 29][i % 4]) - 324e5 + Math.round((7 + R() * 13) * 3600) * 1000; memo = new Map();
    const s = g.snap(a.x, a.y).v, t = g.snap(b.x, b.y).v; if (s === t) continue; const P = search(g, s, t, v, sigOf, false, 0); if (!P) continue;
    const app = cost(P, v, sigOf, 0).t, H = least(t, v), todo = [[s, 0]], seen = new Set(); let best = app, k = 0, full = true;
    while (todo.length) { const [u, at] = todo.pop(); if (++k > 3e6) { full = false; break; }
      for (const e of g.A[u]) { if (e.x?.syn && !sigOf(e.x)) continue; const z = at + legTime(e, at, v, sigOf).t; if (z + H[e.v] >= best - 1e-6) continue; if (e.v === t) { best = z; continue; } const id = e.v * 1e7 + Math.round(z * 100); if (!seen.has(id)) { seen.add(id); todo.push([e.v, z]); } } }
    full ? checked++ : cut++; if (best < app - 1e-3) faster++;
    const d = cost(search(g, s, t, v, sigOf, true, 0), v, sigOf, 0).t; if (d > app + 1) { shorter++; save.push(d - app); }
  }
  save.sort((x, y) => x - y); out.route = [checked, cut, faster, shorter, save[save.length >> 1], save.at(-1)]; return out;
}"""


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('CHROME'), channel=None if os.environ.get('CHROME') else 'chrome', args=['--no-sandbox'])
        pg = await b.new_page(); pg.set_default_timeout(600000); await pg.goto(PAGE); await pg.wait_for_timeout(700); r = await pg.evaluate(JS); await b.close()
    n, bad = r['fifo']; ok, cut, faster, shorter, mid, top = r['route']
    print(f'늦게 닿았는데 더 일찍 건넌 경우: {n:,}번 가운데 {bad}번')
    print(f'모든 길을 따져 본 비교: {ok}건 가운데 더 빠른 길이 있던 것 {faster}건 (길이 너무 많아 끝까지 따지지 못한 {cut}건은 뺌)')
    print(f'거리가 가장 짧은 길보다 빨랐던 것: {ok + cut}건 가운데 {shorter}건. 보통 {mid:.0f}초, 많게는 {top:.0f}초 빠름')

asyncio.run(main())

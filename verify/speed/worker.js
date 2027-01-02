/* 가상 보행자 계산(웹 워커, Web Worker). 위쪽은 앱의 계산 코드를 그대로 가져온 것이고, 여기부터가 시험용 코드다
   실제 쪽: 신호는 기록된 값(GREENS), 걷는 속도는 사람마다 다르고 걷는 중에도 변한다.  앱 쪽: 앱과 같은 길 찾기(search)와 시간 계산(cost) */
g = sealEnds(buildGraph(unpack(OSM)));
const GRID = []; for (let v = 16; v <= 62; v++) GRID.push(v / 10);          // 앱에 넣어 볼 속도 1.6~6.2km/h
const D0 = d => Date.UTC(+d.slice(0, 4), +d.slice(4, 6) - 1, +d.slice(6)) - 324e5, SEG = {};
for (const d in GREENS) { SEG[d] = {}; for (const k in GREENS[d]) { const v = GREENS[d][k], a = []; for (let i = 0; i < v.length; i += 3) a.push([v[i], v[i + 1], v[i + 2]]); SEG[d][k] = a; } }
const DAYS = { w: ['20261224', '20261229'], h: ['20261225', '20261227'] }; DAYS.a = [...DAYS.w, ...DAYS.h];
const at0 = (a, s) => { let lo = 0, hi = a.length - 1, r = -1; while (lo <= hi) { const m = lo + hi >> 1; if (a[m][1] <= s) { r = m; lo = m + 1; } else hi = m - 1; } for (let i = r; i >= Math.max(0, r - 2); i--) if (a[i][2] >= s) return [a[i][0], a[i][2] - s]; return null; };
function truth(day, id, d, s) {                    // 그 순간의 기록된 신호 [초록인지, 남은 초]. 기록이 끊긴 순간은 앞뒤 주기 기록으로, 그것도 없으면 시간표로 채운다(사람을 버리지 않게)
  const a = SEG[day][id + '_' + d]; if (a) { const r = at0(a, s); if (r) { SRCN[0]++; return r; } } const p = planAt(id, D0(day) + s * 1000); if (!p) return null;
  if (a) for (let k = 1; k <= 6; k++) for (const q of [-k, k]) { const t = s + q * p.C, p2 = planAt(id, D0(day) + t * 1000); if (p2?.seg === p.seg) { const r = at0(a, t); if (r) { SRCN[1]++; return r; } } }
  const gr = p.dirs[d]; if (!gr) return null; SRCN[2]++; const m = ttState(p.C, gr, p.sec); return [m.s === 'go' ? 1 : 0, Math.max(.1, m.left)];
}
const SRCN = [0, 0, 0];
/* 횡단보도에서 기다린 시간: 초록이고 시간이 넉넉하면 바로, 아니면 다음 초록이 켜질 때까지. 알 수 없으면 NaN */
function hold(day, m, t, w) { let h = 0; for (let k = 0; k < 12; k++) { const r = truth(day, m.id, m.d, t + h); if (!r) return NaN; if (r[0] && (h > 0 && k > 0 && last0 === 0 || r[1] >= Math.min(w, 20))) { last0 = 1; return h; } last0 = r[0]; h += r[1] + .3; } return NaN; }
let last0 = 1;
const PT = [...PLACES.map(p => ({ nm: p.nm, v: g.snap(p.x, p.y).v, k: 0 })), ...Object.entries(EXITS).flatMap(([st, l]) => l.map(e => ({ nm: `${st}역 ${e.n}번 출구`, v: g.snap(e.x, e.y).v, k: 1 })))], BL = PLACES2.map(([nm, la, lo]) => { const q = g.snap(px(lo), py(la)); return q.d <= 60 ? { nm, v: q.v, k: 0 } : null; }).filter(Boolean), P0 = [...PT.filter(p => !p.k), ...BL], P1 = PT.filter(p => p.k);
/* 인파와 속도: 임수연·추상호·최성택(2016), 강남구 7곳 실측. 큰길 보도 S = 66.738 - 12.450D, 골목(보차혼용로) S = 85.733 - 55.074D (m/분, D는 ㎡당 명). 한산할 때(D=0)에 견준 비율로 쓴다
   골목 밀도는 같은 조사에서 역삼동 큰길과 골목의 교통류율(45.64, 12.91인/분/m)로 구한 밀도의 비 0.21을 쓴다 */
/* 0.8명은 역삼동 퇴근 시간 실측이라 모든 길에 쓰고, 그보다 붐비는 것은 강남대로에만 쓴다 */
const slow = (G, big, e) => { const d = !e || e.nm === '강남대로' ? G.den : Math.min(G.den, .8); return big ? Math.max(.5, 1 - .1866 * d) * G.base : Math.max(.5, 1 - .6424 * .21 * d); };
const seeded = n => { const u = rng(n); for (let i = 0; i < 3; i++) u(); return { u, nz: () => Math.sqrt(-2 * Math.log(u() || 1e-9)) * Math.cos(6.2831853 * u()) }; };

function person(G, gi, i) {                        // 같은 번호면 언제나 같은 사람
  const { u, nz } = seeded((gi + 1) * 1000003 + i * 7919), pick = a => a[u() * a.length | 0];
  for (let tr = 0; tr < 40; tr++) {
    const day = pick(DAYS[G.day]), a = pick(P0), b = u() < .5 ? pick(P0) : pick(P1), s0 = Math.round((G.h0 + u() * (G.h1 - G.h0)) * 3600);
    const usual = Math.min(2.2, Math.max(.45, G.v + nz() * G.sd)), today = usual * G.ratio * (1 + nz() * .05), off = 1 + nz() * .05, Z = Array.from({ length: 8 }, () => 1 + nz() * .2), cut = v => Math.min(1.94, Math.max(.5, v)), detour = 1 + Math.abs(nz()) * (G.den > 1.13 ? .1 : G.den > .5 ? .07 : .04), seed2 = u() * 1e9 | 0;
    if (a.v === b.v) continue; enter(day, s0); const P = search(g, a.v, b.v, MID, sigOf, false, 0); if (!P || cost(P, MID, sigOf, 0).len < 250) continue;
    /* 잰 값: 평소에 보통 인파(0.3명)인 큰길에서 잰 것. 그래서 그 보도의 느림이 들어 있다. 마지막은 지금 안내를 켜고 이 길을 걸으며 잰 것으로, 오늘의 인파와 일행까지 들어 있다 */
    const R = usual * off * slow({ den: .3, base: G.base }, true), LT = P.reduce((s, { e }) => s + e.L, 0), C = today * P.reduce((s, { e }) => s + e.L * slow(G, !e.al && !e.ug && !e.st, e), 0) / LT;
    const med = (n, v) => { const q = Z.slice(0, n).map(z => cut(v * z)).sort((x, y) => x - y); return (q[n - 1 >> 1] + q[n >> 1]) / 2; };
    return { day, s0, a, b, usual, today, detour, seed2, med: [0, med(1, R), med(3, R), med(8, R), med(8, C)] };
  }
  return null;
}
function enter(day, s0) {                          // 출발 순간의 실제 신호로 시간표를 맞춘다(앱이 서버와 연결됐을 때와 같음)
  NOW = D0(day) + s0 * 1000; live.clear(); CAL.clear(); memo = new Map();
  for (const id of Object.keys(TT[dayOf(NOW).t])) { const dirs = {}; for (const d of DIRS) { const r = SEG[day][id + '_' + d] && at0(SEG[day][id + '_' + d], s0); if (r) dirs[d] = { s: r[0] ? 'permissive-Movement-Allowed' : 'stop-And-Remain', cs: Math.round(r[1] * 10) }; } if (Object.keys(dirs).length) ingest(id, { t: NOW, dirs }, NOW); }
  memo = new Map();
}
function walkIt(G, p, path) {                      // 실제로 걸린 시간(초). 못 구하면 NaN
  const { u, nz } = seeded(p.seed2); let t = p.s0, drift = 0;
  for (const { e } of path) {
    drift = drift * .9 + nz() * .03; const big = !e.al && !e.ug && !e.st, cr = slow(G, big, e), v = Math.max(.35, p.today * cr * (1 + drift)) * (e.st ? .5 : 1), w = e.L * p.detour / v;
    if (e.x && !e.go) {
      if (e.x.sig) { const m = sigOf(e.x); let held = 0;
        if (m && m.tt) { last0 = 1; held = hold(p.day, m, t, w); if (held !== held) return NaN; }
        else { const C = 160, gr = 25 + u() * 15, q = u() * C; held = q < gr - Math.min(w, 20) ? 0 : C - q; }
        if (held > 0) held += Math.max(.5, G.start + nz() * .4); t += held;
      } else t += -Math.log(u() || 1e-9) * 6 * (G.den > .5 ? 1.3 : 1);
    } else if (e.look) t += -Math.log(u() || 1e-9) * 2.5;
    if (G.stop && u() < e.L / 1000 * G.stop) t += 5 + u() * 15; t += w;
  }
  return t - p.s0;
}
/* 요인 비교: 같은 사람, 같은 길, 같은 출발 시각에서 요인 하나만 바꿨을 때 도착이 몇 초 달라지나 */
const SB = { v: 1.29, den: .3, start: 2.64, stop: 0, det: 1, base: 1 };
function plain(p, path, o) {
  const { u } = seeded(p.seed2), G = { den: o.den, base: o.base }; let t = p.s0;
  for (const { e } of path) {
    const w = e.L * o.det / (o.v * slow(G, !e.al && !e.ug && !e.st, e) * (e.st ? .5 : 1)), a = u(), b = u(), c = u(), d = u();
    if (e.x && !e.go) {
      if (e.x.sig) { const m = sigOf(e.x); let held = 0;
        if (m && m.tt) { last0 = 1; held = hold(p.day, m, t, w); if (held !== held) return NaN; }
        else { const C = 160, q = ((a * C + t - p.s0) % C); held = q < Math.max(4, 32 - w) ? 0 : C - q; }
        if (held > 0) held += o.start; t += held;
      } else t += LOOK.cross;
    } else if (e.look) t += e.look;
    if (o.stop && c < e.L / 1000 * o.stop) t += 5 + d * 15; t += w;
  }
  return t - p.s0;
}
onmessage = ({ data: m }) => {
  const G = m.G, N = GRID.length;
  if (m.job === 'sense') {
    const out = []; for (let i = m.from; i < m.to; i++) { const p = person(G, 77, i); if (!p) continue; const v = SB.v * slow(SB, true), P = search(g, p.a.v, p.b.v, v, sigOf, false, 0), T = plain(p, P, SB); if (!(T > 0)) continue;
      const c = cost(P, v, sigOf, 0), blind = cost(P, v, x => sigOf(x) && {}, 0); if (!c.xs.length) { out.push([T, 0, ...m.F.map(l => l.map(o => plain(p, P, { ...SB, ...o }) - T)), [0], [0]]); continue; }
      out.push([T, c.xs.length, ...m.F.map(l => l.map(o => plain(p, P, { ...SB, ...o }) - T)), [blind.t - c.t], [c.wait]]); }
    return postMessage({ id: m.id, out });
  }
  if (m.job === 'table') {                         // 사람마다, 앱 속도마다 예상 시간과 실제 시간
    const n = m.to - m.from, pred = new Float32Array(n * N).fill(NaN), act = new Float32Array(n * N).fill(NaN), med = new Float32Array(n * 5), info = [];
    for (let i = 0; i < n; i++) { const p = person(G, m.gi, m.from + i); if (!p) { info.push(null); continue; } med.set(p.med, i * 5); info.push([p.day, p.s0, p.a.nm, p.b.nm, +(p.usual * 3.6).toFixed(2), +(p.today * 3.6).toFixed(2)]);
      let last = null, key = ''; for (let j = 0; j < N; j++) { const v = GRID[j] / 3.6, P = search(g, p.a.v, p.b.v, v, sigOf, false, 0), k = P.map(x => x.e.v).join(); if (k !== key) { key = k; last = walkIt(G, p, P); } pred[i * N + j] = cost(P, v, sigOf, 0).t; act[i * N + j] = last; } }
    postMessage({ id: m.id, pred, act, med, info }, [pred.buffer, act.buffer, med.buffer]);
  } else {                                         // 확률: 속도가 흔들리는 정도(SPREAD)를 바꿔 가며, 말한 확률과 실제를 견준다
    const out = []; for (const [i, kind, j] of m.list) { const p = person(G, m.gi, i); if (!p) continue; const v = GRID[j] / 3.6, P = search(g, p.a.v, p.b.v, v, sigOf, false, 0), act = walkIt(G, p, P); if (!(act > 0)) continue;
      /* [실제가 400번 중 몇 번째쯤인가(0~1), 예상 분포와 실제의 거리(CRPS, 초)] */
      const r = m.S.map(s => { SPREAD = s; const A = arrivals(P, v, 0, 0, false).sort((x, y) => x - y); let k = 0, d = 0, w = 0; A.forEach((x, n) => { if (x <= act) k++; d += Math.abs(x - act); w += x * (2 * n - 399); }); return [(k + .5) / 401, d / 400 - w / 160000]; }); out.push([i, kind, r]); }
    postMessage({ id: m.id, out });
  }
};
postMessage({ ready: 1 });

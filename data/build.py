# 화면이 쓰는 자료(frontend/data.js) 만들기
#   signal_plan.json  저장된 신호 주기      map.json        길 (OpenStreetMap)
#   buildings.json    건물과 공원 (OpenStreetMap)
# 실행: python data/build.py   (위 세 파일을 고친 뒤 다시 실행)
import json, math, os, re

DATA = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(os.path.dirname(DATA), 'frontend')


def read(*p):
    with open(os.path.join(*p), encoding='utf-8') as f: return f.read()


# ---------- 구역: 화면(index.html)에 적힌 값을 그대로 쓴다 ----------
page = read(WEB, 'index.html')
zone = {k: float(v) for k, v in re.findall(r'\b([swne]): ([0-9.]+)', re.search(r'const ZONE = \{([^}]*)\}', page).group(1))}
la0, lo0 = (float(re.search(n + r' = ([0-9.]+)', page).group(1)) for n in ('LA0', 'LO0'))
def inside(la, lo): return zone['s'] < la < zone['n'] and zone['w'] < lo < zone['e']

# ---------- 신호 주기 ----------
plan = json.loads(read(DATA, 'signal_plan.json'))

# ---------- 계산용 길: 구역 안만 ----------
osm = json.loads(read(DATA, 'map.json'))['elements']
WAY = ('highway', 'oneway', 'lanes', 'tunnel', 'layer', 'level', 'footway', 'name', 'crossing', 'crossing:signals')
NODE = ('highway', 'crossing', 'crossing:signals')
pick = lambda t, ks: {k: t[k] for k in ks if k in (t or {})}
at, tags, every = {}, {}, {}
for e in osm:
    if e['type'] != 'node': continue
    every.setdefault(e['id'], (e['lat'], e['lon']))
    if not inside(e['lat'], e['lon']): continue
    at.setdefault(e['id'], (round(e['lat'] * 1e7), round(e['lon'] * 1e7)))
    if e.get('tags'): tags[e['id']] = pick(e['tags'], NODE)
runs = []
for e in osm:
    if e['type'] != 'way': continue
    run = []
    for n in [*e.get('nodes', []), None]:
        if n in at: run.append(n)
        else:
            if len(run) > 1: runs.append((pick(e.get('tags'), WAY), run))
            run = []
used = {n for _, r in runs for n in r}
order = [n for n in at if n in used]; no = {n: i for i, n in enumerate(order)}
kinds, kind_no, flat, la, lo = [], {}, [], round(la0 * 1e7), round(lo0 * 1e7)
def kind(t):
    k = json.dumps(t, ensure_ascii=False, sort_keys=True)
    if k not in kind_no: kind_no[k] = len(kinds); kinds.append(t)
    return kind_no[k]
for n in order: a, o = at[n]; flat += [a - la, o - lo]; la, lo = a, o
ways = []
for t, r in runs:
    p, d = 0, []
    for n in r: d.append(no[n] - p); p = no[n]
    ways.append([kind(t), *d])
walk = {'n': flat, 't': [[no[n], kind(t)] for n, t in tags.items() if n in no and t], 'k': kinds, 'w': ways}

# ---------- 그리기용 길: 지도 가장자리까지. 좌표는 (경도-127.02, 위도-37.49)를 20만 배 한 값의 차이 ----------
q = lambda la, lo: (round((lo - 127.02) * 2e5), round((la - 37.49) * 2e5))
def delta(P):
    x = y = 0; o = []
    for a, b in P: o += [a - x, b - y]; x, y = a, b
    return ' '.join(map(str, o))
roads, names = [], {}
for e in osm:
    if e['type'] != 'way': continue
    t = e.get('tags') or {}; h = t.get('highway'); P = [every[n] for n in e['nodes'] if n in every]
    if len(P) < 2 or t.get('tunnel') == 'yes' or h in (None, 'steps') and t.get('level'): continue
    if h in ('primary', 'secondary', 'tertiary', 'trunk'):
        try: n = int(t.get('lanes', ''))
        except ValueError: n = 4 if t.get('oneway') == 'yes' else 6 if h == 'primary' else 4
        k, w = 'A', round(max(7, n * 3.1))
    elif h in ('residential', 'unclassified', 'living_street', 'pedestrian'): k, w = 'B', 7
    elif h == 'service': k, w = 'C', 4
    elif t.get('footway') == 'crossing': k, w = 'X', 5
    elif h in ('footway', 'path', 'steps'): k, w = 'D', 2
    else: continue
    roads.append(f'{k}{w}|' + delta([q(*p) for p in P]))
    if t.get('name') and h in ('primary', 'secondary', 'tertiary', 'trunk'):
        for a, b in zip(P, P[1:]): names.setdefault(t['name'], []).append((a, b))

# ---------- 건물과 공원 ----------
bld = json.loads(read(DATA, 'buildings.json'))         # [종류, 이름, 넓이, 좌표]
shapes = [f'{k}|{v}' for k, _, area, v in bld if area >= 20]
def centre(v):
    n = list(map(int, v.split())); x = y = 0; P = []
    for i in range(0, len(n), 2): x += n[i]; y += n[i + 1]; P.append((x, y))
    X = [p[0] for p in P]; Y = [p[1] for p in P]; return (37.49 + (min(Y) + max(Y)) / 4e5, 127.02 + (min(X) + max(X)) / 4e5)
# 출발지나 도착지로 고를 수 있는 건물: 이름만으로 어디인지 알 수 없는 것은 뺀다
skip = re.compile(r'^\d+동?[~]?$|동$|놀이터|경비소|관리사무소|모델하우스|화장실|배드민턴|호그와트|상가$|아파트$|분수|^\d')
places, labels, seen = [], [], set()
for k, nm, area, v in sorted(bld, key=lambda b: -b[2]):
    if not nm or nm in seen or skip.search(nm): continue
    seen.add(nm); c = centre(v)
    if not inside(*c): continue
    places.append([nm, round(c[0], 6), round(c[1], 6)])
# 지도에 이름을 적을 건물
SHOW = ['교보타워', '삼성전자 서초사옥', 'GT타워', '메리츠타워', '국립어린이청소년도서관', '노보텔 앰배서더 서울 강남', '논현동성당', '에이프로스퀘어', '어반하이브', 'KI타워', '부띠크모나코', '플래티넘타워', '바바논현빌딩', '스타플렉스', '역삼공원', '논현까치공원', '언구비어린이공원', '논현목련공원', '대륭강남타워', '강남역센트럴푸르지오시티', 'W타워', '와일리타워']
for nm, a, o in places:
    if nm in SHOW: labels.append([nm.replace(' 앰배서더 서울 강남', ' 강남').replace('국립어린이청소년', '어린이청소년'), a, o, 0, 'p' if nm.endswith('공원') else 'b'])
for nm, rows in names.items():                       # 길 이름은 구역 안에서 가장 긴 곧은 부분에 길 방향대로 적는다
    rows = [(a, b) for a, b in rows if inside(*a) and inside(*b)]
    L = sum(math.dist(*[(p[0] * 110990, p[1] * 88312) for p in r]) for r in rows)
    if L < 150 or not re.fullmatch(r'[가-힣]+', nm): continue
    for f in ([.2, .55, .85] if nm == '강남대로' else [.5]):
        rows.sort(key=lambda r: -r[0][0] if nm == '강남대로' else r[0][1]); a, b = rows[min(len(rows) - 1, int(len(rows) * f))]
        ang = math.degrees(math.atan2(-(b[0] - a[0]) * 110990, (b[1] - a[1]) * 88312)); ang = (ang + 90) % 180 - 90
        labels.append([nm, round((a[0] + b[0]) / 2, 6), round((a[1] + b[1]) / 2, 6), round(ang), 'r'])

# ---------- 저장 ----------
dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
out = os.path.join(WEB, 'data.js')
with open(out, 'w', encoding='utf-8', newline='\n') as f:
    f.write('/* data/build.py가 만든 자료. 직접 고치지 말 것. 신호 주기(TT), 계산용 길(OSM), 그리기용 길과 건물(ROADS, SHAPES), 이름(LABELS, PLACES2) */\n')
    for k, v in (('TT', plan), ('OSM', walk), ('ROADS', ';'.join(roads)), ('SHAPES', ';'.join(shapes)), ('LABELS', labels), ('PLACES2', places)): f.write(f'const {k} = {dump(v)};\n')
print(f'frontend/data.js 완료 ({os.path.getsize(out) // 1024}KB): 신호 주기 {len(plan["w"])}곳, 길 {len(ways)}개, 건물·공원 {len(shapes)}개, 이름 있는 건물 {len(places)}곳')

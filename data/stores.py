# 건물 안의 가게 자료(frontend/stores.json) 만들기
# 자료: 소상공인시장진흥공단 상가(상권)정보 https://www.data.go.kr/data/15083033/fileData.do (서울 zip, 분기마다 바뀜. 이용허락범위 제한 없음)
# 실행: python data/stores.py 받은파일.zip   (data/build.py로 data.js를 다시 만들었으면 이것도 다시 실행한다. 건물 번호가 data.js의 SHAPES 순서이기 때문이다)
# 원본은 풀면 300MB라 저장소에 넣지 않는다
import collections, csv, io, json, math, os, re, sys, zipfile

DATA = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.join(os.path.dirname(DATA), 'frontend')
def read(*p):
    with open(os.path.join(*p), encoding='utf-8') as f: return f.read()

zone = {k: float(v) for k, v in re.findall(r'\b([swne]): ([0-9.]+)', re.search(r'const ZONE = \{([^}]*)\}', read(WEB, 'index.html')).group(1))}
Q = 2e5; q = lambda la, lo: ((lo - 127.02) * Q, (la - 37.49) * Q)         # data.js의 그리기용 좌표와 같다
MX, MY = 88312 / Q, 110990 / Q                                            # 그 좌표 1이 몇 미터인지

# ---------- 무엇을 넣을지: 길을 찾아갈 만한 곳만. 사무실과 무점포가 많은 업종은 뺀다 ----------
GROUP = {'음식': '음식점·카페', '소매': '상점', '보건의료': '병원', '교육': '학원', '수리·개인': '생활', '예술·스포츠': '여가', '숙박': '숙박'}
EXTRA = {'동물병원': '병원', '사진촬영업': '생활', '여행사': '생활', '만화방': '여가', '의류 대여업': '생활', '자동차 대여업': '생활', '복사업': '생활'}
SKIP = {'일반 유흥 주점', '무도 유흥 주점', '마사지/안마', '결혼 상담 서비스업', '기타 교육지원 서비스업', '교육컨설팅업', '직원 훈련기관', '펜션', '그 외 기타 숙박업', '기타 오락관련 서비스업', '유사 의료업'}
def label(s): return re.sub(r'^(그 외 기타|그 외|기타) ', '', re.sub(r'( 소매업| 서비스업)$', '', s)).replace('상품 전문', '전문점').strip() if s != '그 외 기타 종합 소매업' else '잡화점'

# ---------- 건물 모양과 이름 ----------
shapes = []
for s in re.search(r'^const SHAPES = "(.*)";$', read(WEB, 'data.js'), re.M).group(1).split(';'):
    n = list(map(int, s[2:].split())); x = y = 0; P = []
    for i in range(0, len(n), 2): x += n[i]; y += n[i + 1]; P.append((x, y))
    shapes.append((s[0], P, min(p[0] for p in P), min(p[1] for p in P), max(p[0] for p in P), max(p[1] for p in P)))
osm = [b for b in json.loads(read(DATA, 'buildings.json')) if b[2] >= 20]
assert len(osm) == len(shapes), 'data/build.py를 먼저 실행하세요'
def holds(P, x, y):
    c = False
    for (a, b), (d, e) in zip(P, P[-1:] + P[:-1]):
        if (b > y) != (e > y) and x < (d - a) * (y - b) / (e - b) + a: c = not c
    return c
def gap(P, x, y):
    o = 1e9
    for (a, b), (d, e) in zip(P, P[-1:] + P[:-1]):
        u, v = (d - a) * MX, (e - b) * MY; k = u * u + v * v; t = 0 if not k else max(0, min(1, ((x - a) * MX * u + (y - b) * MY * v) / k))
        o = min(o, math.hypot((x - a) * MX - t * u, (y - b) * MY - t * v))
    return o
def which(x, y):
    """좌표가 들어 있는 건물. 없으면 10m 안에서 가장 가까운 건물"""
    near = [(i, s) for i, s in enumerate(shapes) if s[0] == 'b' and s[2] - 30 < x < s[4] + 30 and s[3] - 30 < y < s[5] + 30]
    inn = [i for i, s in near if holds(s[1], x, y)]
    if inn: return min(inn, key=lambda i: osm[i][2])
    d = min(((gap(s[1], x, y), i) for i, s in near), default=(99, -1)); return d[1] if d[0] <= 10 else -1

# ---------- 가게 ----------
def bname(s):
    """건물명 칸에는 '전체', '지하2층역삼K빌딩', '출구외'처럼 잘못 적힌 값이 많다. 층은 떼고, 이름이 아닌 것은 버린다"""
    s = re.sub(r'^(지하|지상|비)?\d*(~\d+)?층(전체|일부|지상)?', '', re.sub(r'\s+', ' ', s).strip()).strip()
    s = re.sub(r'^지상(?=[가-힣])', '', s)
    return '' if len(s) < 2 or re.fullmatch(r'(건물|상가|.*중)?(전체|일부|전부|전층)|건물|상가|빌딩|타워|별관|본관|코너|우측|좌측|왼쪽|지상\d*|지하\d*|출구[외뒤앞옆]|내제|엘층|동번지|트강남|타사옥|RD|.*(남측|북측|동측|서측|왼쪽|우측|일부|좌측)호|(논현|역삼|반포|서초|잠원)\d?동|논현', s) else s
def floor(s):
    s = s.strip().upper(); m = re.fullmatch(r'(B|지하?)?\s*(\d{1,2})?층?', s)
    if not s or not m or not (m[1] or m[2]): return 0
    n = int(m[2] or 1); return (-n if m[1] else n) if 0 < n < 80 else 0
z = zipfile.ZipFile(sys.argv[1]); big = max(z.infolist(), key=lambda i: i.file_size); blds, total = {}, 0
for r in csv.DictReader(io.TextIOWrapper(z.open(big), encoding='utf-8-sig')):
    try: la, lo = float(r['위도']), float(r['경도'])
    except ValueError: continue
    if not (zone['s'] < la < zone['n'] and zone['w'] < lo < zone['e']): continue
    total += 1; kind = r['상권업종소분류명']; grp = EXTRA.get(kind) or GROUP.get(r['상권업종대분류명']); x, y = q(la, lo); i = which(x, y)
    road = re.sub(r'^서울특별시 ', '', r['도로명주소']).strip(); b = blds.setdefault(i if i >= 0 else 'x' + r['건물관리번호'], {'i': i, 'at': collections.Counter(), 'nm': collections.Counter(), 'ad': collections.Counter(), 's': {}})
    b['at'][(round(x), round(y))] += 1; b['ad'][road] += 1
    if bname(r['건물명']): b['nm'][bname(r['건물명'])] += 1
    if not grp or kind in SKIP: continue
    nm, br = re.sub(r'\s+', ' ', r['상호명']).strip(), r['지점명'].strip()
    if br and br not in nm: nm += ' ' + br
    if nm and nm != '업소명없음': b['s'].setdefault(nm.lower().replace(' ', ''), (nm[:40], label(kind), grp, floor(r['층정보'])))
named = re.compile(r'^\d+동?[~]?$|^\d|경비소|관리사무소|화장실|^상가$|^아파트$')
for i, (k, nm, area, v) in enumerate(osm):                                  # 가게가 없어도 이름이 있는 건물은 넣는다
    if k == 'b' and nm and not named.search(nm) and i not in blds:
        s = shapes[i]; c = (round((s[2] + s[4]) / 2), round((s[3] + s[5]) / 2)); la, lo = 37.49 + c[1] / Q, 127.02 + c[0] / Q
        if zone['s'] < la < zone['n'] and zone['w'] < lo < zone['e']: blds[i] = {'i': i, 'at': collections.Counter([c]), 'nm': collections.Counter(), 'ad': collections.Counter(), 's': {}}
# 한 건물이 여러 조각으로 그려진 경우(예: 교보타워): 80m 안의 같은 이름은 가게가 가장 많은 조각 하나로 모은다
same, by = {}, collections.defaultdict(list)
for i in [i for i in blds if isinstance(i, int) and osm[i][1] and not named.search(osm[i][1])]: by[osm[i][1]].append(i)
for l in by.values():
    l.sort(key=lambda i: -len(blds[i]['s'])); x, y = blds[l[0]]['at'].most_common(1)[0][0]
    for i in l[1:]:
        u, v = blds[i]['at'].most_common(1)[0][0]
        if math.hypot((u - x) * MX, (v - y) * MY) < 80:
            for k, s in blds[i]['s'].items(): blds[l[0]]['s'].setdefault(k, s)
            same[i] = l[0]; del blds[i]
groups = list(dict.fromkeys([*GROUP.values()])); cats, no, out = [], {}, []
for b in blds.values():
    top = lambda c: c.most_common(1)[0][0] if c else ''
    nm = osm[b['i']][1] if b['i'] >= 0 and osm[b['i']][1] and not named.search(osm[b['i']][1]) else top(b['nm']); ad = top(b['ad'])
    if not nm and not b['s']: continue
    l = []
    for s in sorted(b['s'].values(), key=lambda s: (s[3] == 0, s[3], s[0])):
        if s[1:3] not in no: no[s[1:3]] = len(cats); cats.append([s[1], groups.index(s[2])])
        l.append([s[0], no[s[1:3]], s[3]])
    out.append([b['i'], *top(b['at']), nm, ad, l])
out.sort(key=lambda b: (b[0] < 0, b[0])); p = os.path.join(WEB, 'stores.json')
with open(p, 'w', encoding='utf-8', newline='\n') as f: json.dump({'from': re.sub(r'\D', '', os.path.basename(sys.argv[1]))[-6:], 'groups': groups, 'cats': cats, 'same': same, 'b': out}, f, ensure_ascii=False, separators=(',', ':'))
n = sum(len(b[5]) for b in out); print(f'frontend/stores.json 완료 ({os.path.getsize(p) // 1024}KB): 구역 안 {total}곳 가운데 {n}곳, 건물 {len(out)}곳 (지도 모양과 맞은 건물 {sum(b[0] >= 0 for b in out)}곳)')

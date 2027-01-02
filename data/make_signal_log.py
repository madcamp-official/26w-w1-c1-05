# 실제 신호 기록(signal_log.json) 만들기: extract.sh로 뽑은 CSV에서 "언제부터 언제까지 무슨 색이었나"만 남긴다. 정확도를 시험할 때 쓴다
# 실행: python data/make_signal_log.py CSV폴더 [CSV폴더 ...]      (파일 이름이 _20261224.csv처럼 날짜로 끝나야 한다)
# 결과: {날짜: {교차로_방향: [색(1 초록, 0 빨강), 알기 시작한 시각, 끝나는 시각, ...]}}  시각은 그날 0시부터 잰 초
# 기록 한 줄에는 그 순간의 색과 남은 시간이 있다. 그래서 기록한 때부터 그 색이 끝날 때까지를 안다
import calendar, glob, json, os, re, statistics as st, sys

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, 'signal_plan.json'), encoding='utf-8') as f: KEEP = {i for day in json.load(f).values() for i in day}   # 신호 주기가 있는 교차로만
files = {}
for d in sys.argv[1:] or sys.exit('CSV가 있는 폴더를 적어 주세요'):
    for p in sorted(glob.glob(os.path.join(d, '*.csv'))):
        m = re.search(r'_(\d{8})\.csv$', p)
        if m: files.setdefault(m[1], []).append(p)
out = {}
for day in sorted(files):
    base = calendar.timegm((int(day[:4]), int(day[4:6]), int(day[6:]), 0, 0, 0)) - 32400      # 그날 0시(한국 시각)
    rows = {}
    for p in files[day]:
        with open(p, encoding='utf-8') as f:
            for line in f:
                c = line.rstrip('\n').split(',')                                              # 교차로, 시각(밀리초), 방향:색:남은 시간(0.1초), ...
                if c[0] not in KEEP: continue
                t = int(c[1]) / 1000 - base
                for x in c[2:]:
                    a = x.split(':')
                    if len(a) == 3 and a[1] in 'GR' and a[2].isdigit() and int(a[2]) < 3000: rows.setdefault(c[0] + '_' + a[0].lower(), set()).add((t, a[1], t + int(a[2]) / 10))
    res = {}
    for k, r in rows.items():
        seg = []                                                                              # 끝나는 시각이 4초 안으로 같으면 같은 신호로 본다
        for t, s, e in sorted(r):
            c = seg[-1] if seg else None
            if c and c[0] == s and abs(st.median(c[2]) - e) < 4: c[2].append(e)
            else: seg.append([s, t, [e]])
        o = []
        for s, t, e in seg:
            if len(e) >= 3: o += [1 if s == 'G' else 0, round(t, 1), round(st.median(e), 1)]  # 세 번 넘게 확인한 것만
        res[k] = o
    out[day] = res; print(day, '방향', len(res), '신호', sum(len(v) // 3 for v in res.values()))
with open(os.path.join(HERE, 'signal_log.json'), 'w', encoding='utf-8') as f: json.dump(out, f, separators=(',', ':'))

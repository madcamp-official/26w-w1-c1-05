# speed.html 만들기: 화면(frontend/index.html)의 계산 코드 + 이 폴더의 worker.js, page.html, sources.json + 실제 신호 기록(data/signal_log.json)
# 실행: python verify/speed/build.py   (화면의 계산 코드를 고친 뒤 다시 실행)
import json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(H)); OUT = os.path.join(H, 'speed.html')
def read(*p):
    with open(os.path.join(*p), encoding='utf-8') as f: return f.read()
app, data = read(ROOT, 'frontend', 'index.html'), read(ROOT, 'frontend', 'data.js')
def take(a, b):
    """화면 코드에서 a부터 b 앞까지를 그대로 가져온다. 못 찾으면 잘못 만들지 않고 멈춘다"""
    i = app.find(a); j = app.find(b, i + len(a))
    if i < 0 or j < 0: sys.exit(f'frontend/index.html에서 찾지 못했습니다: {a} / {b}')
    return app[i:j].rstrip() + '\n'
def line(a): return take('\n' + a, '\n').strip() + '\n'
def const(k): return f'const {k} = ' + re.search(rf'^const {k} = (.*);$', data, re.M)[1] + ';\n'
arr = take('function arrivals(', '\nconst DWELL')
if arr.count('nz() * swing()') != 1: sys.exit('arrivals의 속도 흔들림 부분이 바뀌었습니다')
arr = arr.replace('nz() * swing()', 'nz() * SPREAD')
core = ''.join(["'use strict'; let NOW = 0, SPREAD = .08, g = null; const V = { on: false }, nowMs = () => NOW;\n", const('TT'), const('OSM'), const('PLACES2'), 'const GREENS = ' + json.dumps(json.loads(read(ROOT, 'data', 'signal_log.json')), separators=(',', ':')) + ';\n',
    take('const ITST =', 'const $ = i =>'), line('const PLACES ='), line('const CAP ='), take('let live = new Map()', '\nconst has ='), take('/* ---------- 신호 보완 시작', '/* ---------- 신호 보완 끝'), take('const EXITS = {', '\nconst LINES'), line('const rng ='), arr, take('function unpack(', '\nasync function connect('), take('function sealEnds(', '\ng = sealEnds('), read(H, 'worker.js')])
page = read(H, 'page.html')
page = page.replace('/*SOURCES*/', json.dumps(json.loads(read(H, 'sources.json')), ensure_ascii=False))
if page.count('/*CORE*/') != 1: sys.exit('page.html에 /*CORE*/ 자리가 없습니다')
with open(OUT, 'w', encoding='utf-8', newline='\n') as f: f.write(page.replace('/*CORE*/', core.replace('</', '<\\/')))
print(f'verify/speed/speed.html 완료 ({os.path.getsize(OUT) // 1024}KB)')

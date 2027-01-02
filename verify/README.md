# 시험

`screen_check.py`, `signal_accuracy.py`, `route_check.py`는 Chrome과 Playwright가 필요합니다.

```bash
pip install playwright
```

| 명령 | 무엇을 확인하나 | 걸리는 시간 |
|---|---|---|
| `python verify/screen_check.py` | 네 가지 화면 크기에서 오류가 없는지, 가상으로 120번 걸어 모두 도착하는지 | 1~2분 |
| `python verify/signal_accuracy.py` | 신호 대기 시간을 얼마나 맞히는지 (12월 실제 기록) | 10초쯤 |
| `python verify/route_check.py` | 앱이 고른 길보다 더 빠른 길이 있는지 | 1분쯤 |

## 걷는 속도 최적화 (`speed/`)

`speed/speed.html`을 내려받아 더블클릭하면 Chrome에서 열립니다. 설치할 것도, 인터넷도 필요 없습니다.

1. "상황마다 몇 명"을 정하고 **시작**을 누릅니다. 처음에는 2000, 제대로 돌릴 때는 10000을 권합니다.
2. 끝나면 가장 잘 맞는 값이 표로 나옵니다.
3. 그 값을 `frontend/index.html`의 `BASE`(속도)와 `swing`(흔들림)에 넣으면 앱에 반영됩니다.

| 파일 | 내용 |
|---|---|
| `result.txt` | 2027-01-02에 돌린 결과 |
| `sources.txt` | 가상 보행자 값의 근거와 논문 출처 |
| `build.py` | `speed.html`을 만드는 스크립트. 앱의 계산 코드를 고친 뒤 다시 실행 |
| `worker.js`, `page.html`, `sources.json` | `speed.html`의 재료 |

알아 둘 점
- 24, 25일에 걷는 사람으로 값을 찾고, 27, 29일에 걷는 사람으로 시험합니다.
- 오차가 거의 같은 값이 여럿이면(1% 안) 지금 앱 값과 가장 가까운 것을 고릅니다.
- 역 안에서 승강장까지는 보지 않습니다.

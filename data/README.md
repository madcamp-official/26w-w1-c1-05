# 자료

| 파일 | 내용 | 어떻게 만들었나 |
|---|---|---|
| `signal_plan.json` | 저장된 신호 주기 (교차로 24곳) | 2026년 12월 기록 6일치에서 뽑음. 형식은 저장소 첫 화면의 "DB 스키마" 참고 |
| `signal_log.json` | 2026년 12월 24, 25, 26, 27, 29, 30일의 실제 신호 | 아래 2번 |
| `map.json` | 길과 횡단보도 | OpenStreetMap (2027-01-01) |
| `buildings.json` | 건물과 공원 `[종류, 이름, 넓이, 좌표]` | OpenStreetMap (2027-01-01) |

## 화면에 반영하기

`signal_plan.json`, `map.json`, `buildings.json`을 고친 뒤에는 이 명령으로 `frontend/data.js`를 다시 만듭니다.

```bash
python data/build.py
```

## 신호 기록 다시 만들기

1. 서울시 T-Data에서 받은 전날 신호 기록(zip)에서 필요한 교차로만 뽑습니다.
   `bash data/extract.sh 받은파일.zip data/ped_20261224.csv`
2. 하루치마다 하나씩 모은 CSV로 `signal_log.json`을 만듭니다.
   `python data/make_signal_log.py data`

원본 CSV는 합쳐서 수십 MB라 저장소에 넣지 않았습니다(`.gitignore`).

**아직 없는 것:** `signal_plan.json`(신호 주기)을 새 기록에서 자동으로 다시 뽑는 스크립트는 없습니다. 서울시가 신호를 바꾸면 필요합니다.

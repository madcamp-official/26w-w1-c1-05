# 자료

| 파일 | 내용 | 어떻게 만들었나 |
|---|---|---|
| `signal_plan.json` | 저장된 신호 주기 (교차로 24곳) | 2026년 12월 기록 6일치에서 뽑음. 형식은 저장소 첫 화면의 "DB 스키마" 참고 |
| `signal_log.json` | 2026년 12월 24, 25, 26, 27, 29, 30일의 실제 신호 | 아래 2번 |
| `map.json` | 길과 횡단보도 | OpenStreetMap (2027-01-01) |
| `buildings.json` | 건물과 공원 `[종류, 이름, 넓이, 좌표]` | OpenStreetMap (2027-01-01) |

건물 안의 가게(`frontend/stores.json`)는 크기 때문에 원본을 넣지 않고, 아래 "건물 안의 가게 다시 만들기"로 만듭니다.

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

## 건물 안의 가게 다시 만들기

소상공인시장진흥공단 [상가(상권)정보](https://www.data.go.kr/data/15083033/fileData.do)의 서울 zip을 받아 실행합니다. 분기마다 새로 나옵니다.

```bash
python data/stores.py 받은파일.zip
```

- 구역 안의 가게 가운데 길을 찾아갈 만한 업종만 넣습니다. 컨설팅, 광고, 세무, 부동산 같은 사무실과 유흥주점은 뺍니다.
- 좌표가 건물 모양 안에 있으면 그 건물로 봅니다. 밖이면 10m 안에서 아직 주인이 없는 가장 가까운 건물로 봅니다.
- OpenStreetMap에 모양이 없는 건물이 많습니다. 이런 건물은 모양을 지어내지 않고 작은 점과 이름, 주소만 보여 줍니다.
- 건물 이름으로 볼 수 없는 값(회사 이름, 줄임말)은 버리고 도로명주소로 보여 줍니다.
- 건물 번호가 `data.js`의 순서라서, `build.py`로 `data.js`를 바꾼 뒤에는 이것도 다시 실행해야 합니다.

**아직 없는 것:** `signal_plan.json`(신호 주기)을 새 기록에서 자동으로 다시 뽑는 스크립트는 없습니다. 서울시가 신호를 바꾸면 필요합니다.

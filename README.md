# 26w-w1-c1-05

## 공통과제 I : 웹 기반 프로젝트 (2인 1팀)

**목적:** 공통 과제를 함께 수행하며 웹 개발의 전체 흐름을 빠르게 익히고 협업에 적응하기

**결과물:** 기획부터 배포까지 완료된 웹 서비스와 관련 문서 일체

# 강남 초록불 길찾기

횡단보도 신호를 기다리는 시간까지 계산해서, **가장 빨리 도착하는 길**과 **제때 도착할 확률**을 알려 주는 보행자 길찾기입니다. 논현역, 신논현역, 강남역 주변(약 1.1km × 2.0km)에서 씁니다.

<p>
<img src="docs/img/home.jpg" width="240" alt="홈 화면. 지도 위에 횡단보도마다 남은 초가 보인다">
<img src="docs/img/setup.jpg" width="240" alt="경로 설정 화면. 이동 속도와 목표 도착 시간, 정시 도착 확률이 보인다">
<img src="docs/img/trip.jpg" width="240" alt="길 안내 화면. 다음 횡단보도와 도착 예정 시각이 보인다">
</p>

**바로 실행하기:** Python 3.9 이상을 설치하고 `start_walk.bat`을 더블클릭합니다. 자세한 방법은 [실행 방법](#실행-방법)에 있습니다.

| 더 읽기 | 내용 |
|---|---|
| [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md) | 어떻게 만들었나. 신호, 길 찾기, 확률의 계산 방법과 시험 결과 |
| [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) | 만들면서 겪은 문제와 해결 |
| [verify/README.md](verify/README.md) | 정확도를 직접 다시 재 보는 방법 |

---

## 팀원

| 이름 | 학교 | GitHub | 역할 |
|---|---|---|---|
| 팀원 1 |  |  |  |
| 팀원 2 |  |  |  |

---

## 기획안

- **주제:** 신호등을 계산하는 보행자 길찾기
- **목적:** 걸어가는 시간은 횡단보도에서 얼마나 기다리느냐에 따라 달라진다. 신호가 언제 바뀌는지까지 계산해서, 약속이나 열차에 늦지 않게 돕는다
- **핵심 기능:**
  - 신호 대기까지 넣어 가장 빨리 도착하는 길 찾기
  - 목표 시간까지 도착할 확률, 열차를 탈 확률
  - 횡단보도마다 남은 초를 보여 주는 지도와 길 안내
- **예상 사용자:** 강남역, 신논현역, 논현역 근처에서 시간에 맞춰 걷는 사람
- **팀원별 역할:**


### 개발 일정

| 날짜 | 목표 |
|---|---|
| Day 1 |  |
| Day 2 |  |
| Day 3 |  |
| Day 4 |  |
| Day 5 |  |
| Day 6 |  |
| Day 7 |  |

---

## 기능 명세서

| 기능 | 설명 | 우선순위 |
|---|---|---|
| 길 찾기 | 횡단보도에 닿는 시각의 신호까지 계산해 가장 빨리 도착하는 길을 찾는다 | 필수 |
| 신호 표시 | 지도에서 횡단보도마다 지금 색과 남은 초를 보여 준다 | 필수 |
| 도착 확률 | 목표 시간까지 도착할 확률을 보여 준다 | 필수 |
| 길 안내 | GPS로 따라가며 다음 횡단보도를 알려 준다. 신호를 놓치면 그 자리에서 다시 계산한다 | 필수 |
| 이동 속도 | 거북이, Auto, 빠른 걸음. Auto는 걷는 동안 내 속도를 재서 맞춘다 | 필수 |
| 지하철 | 가장 빠른 출구와, 다음 열차 두 대를 탈 확률 | 선택 |
| 후보 길 | 다른 횡단보도로 가는 길을 회색으로 보여 준다 | 선택 |
| 로그인 | 아이디와 비밀번호로 가입하고 로그인한다. 로그인하지 않아도 길찾기는 모두 쓸 수 있다 | 선택 |
| 즐겨찾기 | 목적지를 저장한다. 누르면 그 목적지와 현재 위치로 경로 설정을 연다. 로그인하면 계정에 저장해 다른 기기에서도 보고, 아니면 이 기기에만 저장한다 | 선택 |
| 건물 이름과 주소 | 지도에 건물 이름을 적고, 이름이 없는 건물은 도로명주소를 적는다. 확대할수록 많이 보인다 | 선택 |
| 건물 정보 | 지도에서 건물을 누르면 이름, 도로명주소, 층별 가게를 보여 준다. 건물이 없는 곳을 누르면 가장 가까운 도로명주소를 보여 준다. 가게를 누르면 도착지가 되고, 건물 이름, 도로명주소, 가게 이름으로 검색할 수 있다. 네이버 지도로도 이어진다 | 선택 |
| 홈 바로가기 | 로그인하면 안내를 많이 시작한 즐겨찾기 2곳을 홈에 보여 준다 | 선택 |
| 안드로이드 앱 | 같은 화면을 휴대폰 앱으로 쓴다 (`android/gangnam-walk.apk`) | 선택 |

---

## IA 및 화면 설계서

### 서비스 구조 (IA)

```
홈 (지도)
├─ 길찾기: 출발지와 도착지 고르기 (지하철역, 교차로, 건물 이름, 현재 위치, 지도에서 누르기)
├─ 메뉴
│  ├─ 로그인, 가입 / 내 계정 (즐겨찾기 옮기기, 로그아웃, 계정 삭제)
│  └─ 즐겨찾기 (이름 고치기, 지우기)
├─ 홈 바로가기 2곳 (로그인했을 때)
├─ 신호 정보: 지금 쓰는 신호 자료 안내, 휴대폰 앱에서는 PC 서버 연결
└─ 경로 설정: 지하철 노선과 방면, 이동 속도, 목표 시간, 확률
   ├─ 자세히: 출구별 시간, 길 순서와 횡단보도마다 기다리는 시간
   └─ 길 안내: 다음 횡단보도, 도착 예정 시각, 확률
      └─ 모의 이동: 실제로 걷지 않고 1, 10, 30배속으로 걸어 보기
```

### 페이지별 화면 설계

| 페이지 | 주요 UI 요소 | 사용자 행동 | 비고 |
|---|---|---|---|
| 홈 | 지도, 횡단보도별 남은 초, 지하철역 버튼 3개, 길찾기 버튼 | 도착지를 고른다 | 초록 ✓는 초록불이 남은 초, 빨강 ●은 초록불까지 남은 초 |
| 길찾기 | 출발지와 도착지 칸, 검색 결과 | 장소를 검색해 고른다 | 지도를 눌러 고를 수도 있다 |
| 경로 설정 | 파란 추천 길, 회색 후보 길, 속도 막대, 목표 시간, 확률 | 속도와 시간을 정하고 안내를 시작한다 | 속도 막대의 색은 그 속도로 제때 도착할 확률 (초록은 여유, 빨강은 늦음) |
| 길 안내 | 다음 횡단보도, 도착 예정 시각, 확률, 내 위치와 방향 | 안내를 보며 걷는다 | 위치는 이 기기에서만 쓰고 보내지 않는다 |

---

## DB 스키마

계정과 즐겨찾기는 **PostgreSQL(Supabase)**에 저장합니다. 바뀌지 않는 자료는 JSON 파일로, 걷는 속도와 로그인하지 않은 사람의 즐겨찾기는 그 사람의 기기(localStorage)에 저장합니다.

```mermaid
erDiagram
  users ||--o{ sessions : "로그인"
  users ||--o{ favorites : "저장"
  users {
    bigint id PK
    text login_id UK "아이디"
    text password "섞은 값 (PBKDF2)"
    timestamptz created_at
  }
  sessions {
    bytea token_hash PK "쿠키 값의 SHA-256"
    bigint user_id FK
    timestamptz expires_at "30일"
  }
  favorites {
    bigint id PK
    bigint user_id FK
    text name "화면에 보일 이름"
    jsonb place "목적지"
    integer uses "안내를 시작한 횟수"
    timestamptz last_used
    timestamptz created_at
  }
```

- 만드는 SQL은 `backend/schema.sql`에 있고, 서버가 처음 연결할 때 없는 테이블만 만듭니다.
- 같은 계정에 같은 목적지는 한 번만 저장됩니다(`UNIQUE (user_id, place)`). 계정마다 30개까지입니다.
- 계정을 삭제하면 로그인 기록과 즐겨찾기도 함께 지워집니다(`ON DELETE CASCADE`).
- 비밀번호는 되돌릴 수 없는 값(PBKDF2-SHA512, 21만 번)으로 바꿔 저장합니다. 로그인 쿠키도 해시만 저장합니다.

### 파일 목록

| 파일 | 설명 |
|---|---|
| `data/signal_plan.json` | 신호 주기. 교차로마다 "몇 시부터 몇 시까지, 한 바퀴 몇 초, 초록불은 언제 몇 초 동안" |
| `data/signal_log.json` | 2026년 12월 실제 신호 기록 6일치. 정확도를 시험할 때만 쓴다 |
| `data/map.json` | 길과 횡단보도 (OpenStreetMap) |
| `data/buildings.json` | 건물과 공원 (OpenStreetMap) |

신호 주기, 길, 건물 파일을 `data/build.py`가 `frontend/data.js` 하나로 합칩니다. 자료를 다시 만드는 방법은 [data/README.md](data/README.md)에 있습니다.

### 주요 파일 구조

`signal_plan.json`의 한 칸입니다.

```json
{ "w": { "1424": [ [25800, 38400, 160, { "nt": [[28.5, 33.3]] }] ] } }
```

| 값 | 뜻 |
|---|---|
| `"w"` | 평일. `"s"`는 토요일, `"h"`는 휴일 |
| `"1424"` | 교차로 번호 (교보타워사거리) |
| `25800, 38400` | 쓰는 시간. 0시부터 잰 초 (오전 7시 10분 ~ 10시 40분) |
| `160` | 한 바퀴 160초 |
| `"nt": [[28.5, 33.3]]` | 북쪽 횡단보도는 한 바퀴 중 28.5초째에 초록불이 켜져 33.3초 동안 |

---

## API 문서

서버(`backend/server.py`)가 서울시 API를 대신 부르고, 받은 값을 저장해 두었다가 여러 사람에게 나눠 줍니다.

| Method | Endpoint | 설명 | 요청 | 응답 | 인증 |
|---|---|---|---|---|---|
| GET | `/api/status` | 서버 상태 | 없음 | `key`, `subway`(인증키가 있는지), `calls`(오늘 부른 횟수), `daily`(하루 한도) | 없음 |
| GET | `/api/signals` | 보행신호의 지금 색과 남은 시간 | `ids=1424,2979!` 교차로 번호. 뒤에 `!`를 붙이면 더 새 값, `!!`는 가장 새 값 | `items[번호].dirs[방향]` = `s`(색), `cs`(남은 시간, 0.1초 단위) | 없음 |
| GET | `/api/subway` | 지하철 도착 정보 | `station=강남` (강남, 신논현, 논현) | `trains[]` = 노선, 방면, 도착 시각(`at`) | 없음 |
| GET | `/api/me` | 계정 기능이 켜져 있는지, 로그인한 계정과 즐겨찾기 | 없음 | `on`, `me.id`, `items[]` | 없음 |
| DELETE | `/api/me` | 계정 삭제. 테스트 계정은 403 | 없음 | `ok` | 로그인 |
| POST | `/api/signup` | 가입하고 로그인 | `id`(2~20자), `pw`(8자 이상) | `me`, `items[]`, 로그인 쿠키. 이미 있는 아이디는 409 | 없음 |
| POST | `/api/login` | 로그인 | `id`, `pw` | `me`, `items[]`, 로그인 쿠키. 틀리면 401, 10번 틀리면 429 | 없음 |
| POST | `/api/logout` | 로그아웃 | 없음 | `ok` | 없음 |
| GET | `/api/favorites` | 즐겨찾기 목록 | 없음 | `items[]` = `id`, `nm`(이름), `to`(목적지), `uses`(안내를 시작한 횟수), `last` | 로그인 |
| POST | `/api/favorites` | 저장. 30개가 넘으면 409 | `nm`, `to` | 바뀐 `items[]` | 로그인 |
| POST | `/api/favorites/import` | 브라우저의 즐겨찾기를 계정으로 옮기기 | `items[]` | 바뀐 `items[]` | 로그인 |
| POST | `/api/favorites/{id}/use` | 안내를 시작한 횟수 세기 | 없음 | 바뀐 `items[]` | 로그인 |
| PATCH | `/api/favorites/{id}` | 이름 바꾸기 | `nm` | 바뀐 `items[]` | 로그인 |
| DELETE | `/api/favorites/{id}` | 지우기 | 없음 | 바뀐 `items[]` | 로그인 |

서울시 API의 인증키는 서버에만 있고, 접속한 사람에게 보이지 않습니다. 로그인은 HttpOnly 쿠키로 확인하고, 바꾸는 요청(POST, PATCH, DELETE)은 우리 화면에서 보낸 것만 받습니다.

---

## 배포 결과물

- **서비스 URL:** https://gangnam-walk.onrender.com (무료 서버라 한동안 쉬었으면 처음 열 때 1분쯤 걸립니다)
- **시연 영상:** (선택)

### 실행 방법

필요한 것은 **Python 3.9 이상** 하나입니다. 로그인을 켤 때만 패키지를 설치합니다(아래 [로그인 켜기](#로그인-켜기)).

```bash
git clone https://github.com/madcamp-official/26w-w1-c1-05.git
cd 26w-w1-c1-05
python backend/server.py
```

- **윈도우:** `start_walk.bat`을 더블클릭해도 됩니다. 브라우저에서 http://localhost:5173 이 열립니다.
- **인증키:** 처음 켜면 검은 창에서 두 가지를 묻습니다. 없으면 그냥 Enter를 누르세요. 저장된 신호 주기로 계산합니다.

| 키 | 받는 곳 | 없으면 |
|---|---|---|
| 신호등 | [서울시 T-Data](https://t-data.seoul.go.kr) | 저장된 신호 주기로만 계산 |
| 지하철 | [서울 열린데이터광장](https://data.seoul.go.kr)의 "실시간 지하철 인증키" | 열차가 나오지 않음 |

- **휴대폰 앱:** `android/gangnam-walk.apk`를 설치합니다(안드로이드 8.0 이상). 실시간 신호를 받으려면 PC에서 `start_walk_phone.bat`을 켜고, 같은 와이파이에서 앱의 **신호 정보 → PC 서버와 연결하기**에 검은 창에 나온 주소를 넣습니다.
- **배포할 때:** 인증키는 환경 변수 `TDATA_KEY`, `SUBWAY_KEY`로 넣고 `HOST=0.0.0.0`으로 켭니다. 휴대폰에서 위치를 쓰려면 https 주소가 필요합니다.

> **인증키를 저장소에 올리지 마세요.** 키는 프로젝트 폴더가 아니라 사용자 폴더의 `.gangnam-walk`에 저장됩니다. 앱 서명 키(`release.jks`)도 올리지 마세요.

### 로그인 켜기

환경 변수 `DATABASE_URL`이 있을 때만 켜집니다. 없으면 로그인이 보이지 않고, 즐겨찾기는 브라우저에만 저장됩니다. 나머지는 똑같이 됩니다.

| 환경 변수 | 값 |
|---|---|
| `DATABASE_URL` | PostgreSQL 연결 주소. Supabase에서는 Connect 화면의 **Transaction pooler** 주소를 `[YOUR-PASSWORD]`까지 그대로 |
| `DB_PASSWORD` | DB 비밀번호. 주소에 직접 적었으면 없어도 된다 |
| `TEST_USER` | `0`이면 테스트 계정을 만들지 않는다 |

- **패키지:** `pip install -r backend/requirements.txt` (Render에서는 Build Command)
- **테스트 계정:** `user` / `1234`. 여럿이 함께 쓰는 계정이라 개인 정보를 저장하지 마세요.
- **시험:** `verify/accounts_check.py` (비어 있는 시험용 DB가 필요하다)
- 휴대폰 앱(APK)에는 아직 로그인이 없고, 즐겨찾기를 기기에만 저장합니다.

> **DB 비밀번호를 저장소에 올리지 마세요.**

### 기술 스택

| 분류 | 사용 기술 |
|---|---|
| Frontend | HTML, CSS, JavaScript (프레임워크 없음), Leaflet 1.9.4 (지도) |
| Backend | Python 표준 라이브러리 (`http.server`), psycopg 3 (DB 연결) |
| Database | PostgreSQL (Supabase). 로그인하지 않으면 브라우저 저장소(localStorage) |
| Deployment | Render (무료 웹 서비스) |
| 기타 | 안드로이드 앱: Java, WebView / 시험: Playwright, Chrome |

### 폴더

| 폴더 | 내용 |
|---|---|
| `backend/` | 서울시 API를 부르는 서버 |
| `frontend/` | 화면과 계산. `index.html` 하나에 모두 있다 |
| `android/` | 휴대폰 앱 |
| `data/` | 신호 주기, 지도 자료와 합치는 스크립트 |
| `verify/` | 정확도 시험과 걷는 속도 최적화 |
| `docs/` | 문서 |

### 출처

- 지도: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors (ODbL)
- 보행신호: 서울특별시 [T-Data](https://t-data.seoul.go.kr) (저작자 표시)
- 지하철 도착 정보: 서울특별시 [열린데이터광장](https://data.seoul.go.kr) (공공누리 제1유형)
- 교차로 위치: 공공데이터포털 '교차로 맵 정보'
- 건물 이름, 도로명주소, 가게: 소상공인시장진흥공단 [상가(상권)정보](https://www.data.go.kr/data/15083033/fileData.do) (2026년 9월)
- 지도 라이브러리: [Leaflet](https://leafletjs.com) (BSD 2-Clause)

---

## 회고 문서

> [KPT 방법론 참고](https://velog.io/@habwa/%EB%8B%A8%EA%B8%B0-%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8-%ED%9A%8C%EA%B3%A0-KPT-%EB%B0%A9%EB%B2%95%EB%A1%A0)

### Keep — 잘 된 점, 다음에도 유지할 것

-
-
-

### Problem — 아쉬웠던 점, 개선이 필요한 것

-
-
-

### Try — 다음번에 시도해볼 것

-
-
-

### 팀원별 소감

**팀원 1:**

> 

**팀원 2:**

> 

---

## 참고 자료

- [SDD(스펙 주도 개발) 이해하기](https://news.hada.io/topic?id=21338)
- [Software Design Document Best Practices](https://www.atlassian.com/work-management/project-management/design-document)
- [IA 정보구조도 작성 방법](https://brunch.co.kr/@nyonyo/7)
- [기획자 화면설계서 작성법](https://brunch.co.kr/@soup/10)
- [Figma 와이어프레임 가이드](https://www.figma.com/ko-kr/resource-library/what-is-wireframing/)
- [무료 Figma 와이어프레임 키트](https://www.figma.com/ko-kr/templates/wireframe-kits/)
- [와이어프레임 실전](https://www.elancer.co.kr/blog/view?seq=164)
- [ERD/DB 설계 총정리](https://inpa.tistory.com/entry/DB-%F0%9F%93%9A-%EB%8D%B0%EC%9D%B4%ED%84%B0-%EB%AA%A8%EB%8D%B8%EB%A7%81-%EA%B0%9C%EB%85%90-ERD-%EB%8B%A4%EC%9D%B4%EC%96%B4%EA%B7%B8%EB%9E%A8)
- [API 명세서 작성 가이드라인](https://velog.io/@sebinChu/BackEnd-API-%EB%AA%85%EC%84%B8%EC%84%9C-%EC%9E%91%EC%84%B1-%EA%B0%80%EC%9D%B4%EB%93%9C-%EB%9D%BC%EC%9D%B8)
- [좋은 README 작성하는 방법](https://velog.io/@sabo/good-readme)
- [단기 프로젝트 회고 KPT 방법론](https://velog.io/@habwa/%EB%8B%A8%EA%B8%B0-%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8-%ED%9A%8C%EA%B3%A0-KPT-%EB%B0%A9%EB%B2%95%EB%A1%A0)

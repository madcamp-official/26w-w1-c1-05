-- 계정과 즐겨찾기 (PostgreSQL, Supabase). 서버가 처음 DB에 연결할 때 없는 테이블만 만든다
CREATE TABLE IF NOT EXISTS users (
  id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  login_id   text NOT NULL,                       -- 아이디
  password   text NOT NULL,                       -- 비밀번호가 아니라, 되돌릴 수 없게 섞은 값 (PBKDF2)
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX IF NOT EXISTS users_login_id ON users (lower(login_id));   -- 대소문자만 다른 아이디는 같은 것으로 본다

CREATE TABLE IF NOT EXISTS sessions (
  token_hash bytea PRIMARY KEY,                   -- 쿠키 값이 아니라 그 SHA-256. DB가 새어 나가도 로그인에 쓸 수 없다
  user_id    bigint NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  expires_at timestamptz NOT NULL
);
CREATE INDEX IF NOT EXISTS sessions_user ON sessions (user_id);

CREATE TABLE IF NOT EXISTS favorites (
  id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id    bigint NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  name       text NOT NULL,                       -- 화면에 보일 이름 (바꿀 수 있다)
  place      jsonb NOT NULL,                      -- 목적지. 지하철 {"st", "ln", "k"} 또는 장소 {"nm", "x", "y"}
  uses       integer NOT NULL DEFAULT 0,          -- 안내를 시작한 횟수. 홈 바로가기 2개를 고르는 데 쓴다
  last_used  timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (user_id, place)                         -- 같은 목적지는 한 번만. user_id로 찾을 때의 색인도 겸한다
);

-- Supabase는 public 테이블을 자체 API로도 열 수 있다. 그 길은 막고, 테이블 주인인 우리 서버만 읽고 쓴다
ALTER TABLE users     ENABLE ROW LEVEL SECURITY;
ALTER TABLE sessions  ENABLE ROW LEVEL SECURITY;
ALTER TABLE favorites ENABLE ROW LEVEL SECURITY;

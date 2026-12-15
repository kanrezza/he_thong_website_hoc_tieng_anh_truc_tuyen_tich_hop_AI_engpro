#!/bin/zsh
# Dùng: tests/run-suite.sh e2e-xxx.js — reset DB test, khởi động lại server 8099, chạy suite
# Mặc định chạy máy chủ Python (engpro_py/). Chạy với bản Node cũ: SERVER=node tests/run-suite.sh e2e-xxx.js
# Cần sẵn container PostgreSQL thử nghiệm (dữ liệu bị xóa sạch mỗi lần chạy, KHÔNG trỏ vào CSDL thật):
#   docker run -d --name engpro-pg-test -e POSTGRES_PASSWORD=testpass -e POSTGRES_DB=engpro -p 127.0.0.1:55432:5432 postgres:16
# Bộ AI chạy với dữ liệu mẫu: AI_PROVIDER=mock AI_LIMIT_EXPLAIN=4 AI_LIMIT_INSIGHTS=2 AI_LIMIT_ASK=3 tests/run-suite.sh e2e-ai.js
SP="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$SP/.." && pwd)"
# Cấu hình riêng mà một số bộ cần, tự đặt nếu người chạy chưa truyền vào
case "$1" in
  e2e-security.js)
    export VNP_TMN_CODE="${VNP_TMN_CODE:-ENGPROTEST}" VNP_HASH_SECRET="${VNP_HASH_SECRET:-khoathunghiemengpro2026}" ;;
  e2e-regression.js)
    export AI_PROVIDER="${AI_PROVIDER:-mock}" ;;
  e2e-ai.js)
    export AI_PROVIDER="${AI_PROVIDER:-mock}" AI_LIMIT_EXPLAIN="${AI_LIMIT_EXPLAIN:-4}" AI_LIMIT_INSIGHTS="${AI_LIMIT_INSIGHTS:-2}" AI_LIMIT_ASK="${AI_LIMIT_ASK:-3}" ;;
esac
pkill -f "PORT=8099" 2>/dev/null
lsof -tiTCP:8099 -sTCP:LISTEN | xargs kill 2>/dev/null
sleep 1
docker exec -i engpro-pg-test psql -q -U postgres -d engpro -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;" >/dev/null 2>&1
docker exec -i engpro-pg-test psql -q -U postgres -d engpro -v ON_ERROR_STOP=1 < "$ROOT/db/engpro.sql" > $SP/schema.log 2>&1 || { echo SCHEMA_FAIL; tail $SP/schema.log; exit 1; }
cd "$ROOT"
# Mặc định máy chủ Python (engpro_py/); SERVER=node chạy bản Node cũ để đối chiếu
if [ "$SERVER" = "node" ]; then
  SERVER_CMD=(node server.js)
else
  SERVER_CMD=(uv run --project "$ROOT/engpro_py" --directory "$ROOT/engpro_py" uvicorn app.main:app --host 127.0.0.1 --port 8099)
fi
(env -u SMTP_USER -u SMTP_PASS -u SMTP_HOST -u CONTACT_EMAIL PORT=8099 PGHOST=127.0.0.1 PGPORT=55432 PGUSER=postgres PGPASSWORD=testpass PGDATABASE=engpro PYTHONUNBUFFERED=1 nohup "${SERVER_CMD[@]}" > $SP/server.log 2>&1 &)
for i in {1..30}; do curl -s -o /dev/null http://127.0.0.1:8099/api/auth/me && break; sleep 0.5; done
node $SP/$1 2>&1 | tee $SP/out-$1.log | grep -E "✗|Kết quả"

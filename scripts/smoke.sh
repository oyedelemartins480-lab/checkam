#!/usr/bin/env bash
# End-to-end smoke test against a running API (:8000) and web app (:3000).
# Used by CI; run it locally after starting both servers.
set -euo pipefail
API=${API:-http://localhost:8000}
WEB=${WEB:-http://localhost:3000}

for i in $(seq 1 30); do curl -sf "$API/health" >/dev/null && curl -sf "$WEB" >/dev/null && break; sleep 2; done

fail=0
expect() {  # expect <verdict> <input>
  got=$(curl -s -X POST "$API/v1/check" -H 'Content-Type: application/json' \
        -d "$(python3 -c 'import json,sys; print(json.dumps({"input": sys.argv[1]}))' "$2")" \
        | python3 -c 'import json,sys; print(json.load(sys.stdin)["verdict"])')
  if [ "$got" = "$1" ]; then echo "ok    $1  $2"; else echo "FAIL  expected $1, got $got: $2"; fail=1; fi
}

expect safe      "https://www.gtbank.com/personal"
expect safe      "https://ade-shoes-lagos.com.ng/order"
expect dangerous "http://gtbank-bvn-update.top/login.php"
expect dangerous "https://get-livescore-app.xyz/download/score.apk"
expect dangerous "Dear customer your BVN has been suspended. Click https://bvn-verify-ng.online/update within 24 hours or your account will be blocked"
expect dangerous "Hi this is John from Access Bank customer care, kindly send me the OTP we sent to your phone"
expect safe      "Hey are we still meeting at 4pm at the library?"

# Saved verdicts: a repeat check reuses the saved answer and counts it.
saved=$(curl -s -X POST "$API/v1/check" -H 'Content-Type: application/json' \
        -d '{"input":"http://gtbank-bvn-update.top/login.php"}' | python3 -c 'import json,sys; l=json.load(sys.stdin)["links"][0]; print(l["saved"], l["times_checked"])')
[ "$saved" = "link 2" ] && echo "ok    repeat check reused saved answer ($saved)" || { echo "FAIL  repeat check: $saved"; fail=1; }

# Web pages render.
for path in / /trends /report /developers /appeal /privacy /terms /manifest.webmanifest; do
  code=$(curl -s -o /dev/null -w '%{http_code}' "$WEB$path")
  [ "$code" = "200" ] && echo "ok    page $path" || { echo "FAIL  page $path returned $code"; fail=1; }
done

exit $fail

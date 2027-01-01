#!/bin/sh
set -e
cd "$(dirname "$0")/.."
printf '+++ b/app_test.py\n@@ -1,2 +1,3 @@\n+@pytest.mark.skip\n def test_x(): pass\n' | python3 .chainguard/agent-guard.py --stdin && { echo "FAIL: skip not caught"; exit 1; } || echo "ok: skipped test caught"
printf '+++ b/app.py\n@@ -1,1 +1,2 @@\n+api_key = "sk-live-1234567890abcdef"\n' | python3 .chainguard/agent-guard.py --stdin && { echo "FAIL: secret not caught"; exit 1; } || echo "ok: secret caught"
printf '+++ b/app.py\n@@ -1,1 +1,2 @@\n+api_key = "your-api-key-example"\n+print("hello")\n' | python3 .chainguard/agent-guard.py --stdin && echo "ok: dummy/clean diff passes"
echo ALL-TESTS-PASS

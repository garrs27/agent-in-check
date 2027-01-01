# Demo script (target 2:50, hard cap 3:00)

Narration is ~380 words English (~2:30 at 150 wpm); the rest is screen time.
Subtitles: `demo/demo.srt` (same text, timed). Sample planted diff:
`python3 demo/make_sample_diff.py > /tmp/bad.diff` then
`python3 .chainguard/agent-guard.py --diff /tmp/bad.diff` (expect 3 findings,
exit 1, secret value never printed). Self-tests: `./tests/run_tests.sh`
(expect 16 ok lines + ALL-TESTS-PASS).

Prep: terminal zoom 140%, tabs in order (best-save PR #1, terminal, a clean
foreign repo), notifications off. Never show a real secret, email, password,
or org ID on screen; every example value is fake (all-zero key).

| Time | Screen | Narration |
|---|---|---|
| 0:00-0:20 | PR #1 open, diff shows `@pytest.mark.skip`. Circle the skip line. | "The fastest way to fix a failing test is to skip it — and your coding agent already knows that. CI goes green, the reviewer sees a clean diff, and the one test protecting your checkout is gone." |
| 0:20-0:45 | Scroll PR #1 to the Check FAIL annotation, file:line. Hold 3s. | "This is Agent-in-Check, a Chainguard Check that catches the shortcuts agents take. On this pull request it failed the build and pointed at the exact file and line. Full disclosure: I planted this problem on purpose to prove the save." |
| 0:45-1:20 | Terminal: guard on the sample diff — 3 findings (secret, breakpoint, skipped test), each file:line. Zoom the secret finding: no value printed. | "It watches the diff for five agent habits: skipped or deleted tests, hard-coded secrets, leftover breakpoints, swallowed errors, and stub code. Notice the secret value is never printed — a guard that logs the secret would leak the very thing it caught." |
| 1:20-1:45 | PR #1 fix commit: un-skip + real fix, Check PASS. Then `./tests/run_tests.sh` -> ALL-TESTS-PASS. | "The fix is never 'weaken the check'. We un-skipped the test, fixed the real bug, and the same Check passed. Under the hood: sixteen tests, fail-closed if the diff can't be read, and no network access at all." |
| 1:45-2:25 | Clean foreign repo: `cp -r agent-in-check/.chainguard ./`, clean diff passes quietly; add one breakpoint, it fails with file:line. Flash the YAML (bash/git/python-3.13). | "Reuse is the whole point. Copy one folder into a repo it has never seen — no config, no tokens. On a clean change it stays quiet, because a check that cries wolf gets switched off. Add one breakpoint, and it speaks up with file and line." |
| 2:25-2:50 | README install line, PR #1 link, limitations. Close on repo title + MIT. | "Agents write code fast. Agent-in-Check keeps them honest — useful on day one, portable in thirty seconds, MIT licensed. The repo and this best-save pull request are linked below. Thank you." |

Recording QC before upload: measured duration <= 3:00; audio clear and/or EN
subtitles burned/attached; every narration claim visible on screen in the
same second; no real secret/email/org ID/password visible; PR #1 still open;
video link replaces the README demo placeholder; link opens without login
(test in incognito).

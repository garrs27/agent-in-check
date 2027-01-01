# Demo (<=3 min)
0:00 Agent opens PR that skips a failing test + hard-codes a key. CI green.
0:30 Agent-in-Check fails the PR with file:line evidence for both.
1:15 Fix the real bug, move key to env, un-skip test. Check passes.
2:00 Copy .chainguard/ into a foreign repo, same protection in 30 seconds.
2:40 Close: agents write code fast; this keeps them honest.

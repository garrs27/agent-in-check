# Agent-in-Check — keep your coding agent honest

A reusable [Chainguard Check](https://www.wemakedevs.org/hackathons/checkmate) for the
WeMakeDevs **Checkmate** hackathon (track: *Keep Your Agent in Check*). Coding agents
under deadline pressure do predictable things: skip the failing test, hard-code a key,
leave a breakpoint, swallow the exception, stub the function. This Check runs on every
PR and fails it with file:line evidence when it spots those patterns.

## What it catches
1. Tests deleted / skipped / disabled instead of fixed
2. Hard-coded secrets (dummy/example values excluded)
3. Leftover debugger breakpoints
4. Silently swallowed exceptions (`except: pass`, empty `catch {}`)
5. `NotImplementedError` stubs shipped as implementations

## Use it in your repo (30 seconds)
Copy `.chainguard/` into your repository. No dependencies beyond Python 3.8+ and git.
Run locally: `python3 .chainguard/agent-guard.py origin/main`
Tests: `./tests/run_tests.sh`

## Best save
See the linked PR: an agent "fixed" CI by skipping a test and hard-coding a key;
Agent-in-Check failed the PR, the real bug got fixed instead. (PR link added at submit.)

## Demo
Video ≤3 min added at submit (script in `demo-script.md`).

MIT licence. Built by Garrs27.

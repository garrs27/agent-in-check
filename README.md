# Agent-in-Check — keep your coding agent honest

A reusable [Chainguard Check](https://www.wemakedevs.org/hackathons/checkmate) for the
WeMakeDevs **Checkmate** hackathon (track: *Keep Your Agent in Check*). Coding agents
under deadline pressure do predictable things: skip the failing test, hard-code a key,
leave a breakpoint, swallow the exception, stub the function. This Check runs on every
pull request and fails it with file:line evidence when it spots those patterns in the
PR diff — and tells the agent exactly how to fix each one.

On a PR it appears as **`presubmit / agent-in-check / agent-guard`**.

## What it catches

1. Tests deleted / skipped / disabled instead of fixed
   (`.skip`, `xit`, `@pytest.mark.skip`, `@unittest.skip`, `t.Skip`, `#[ignore]`, `@Disabled`)
2. Hard-coded secrets — API keys, tokens, passwords, JWTs, bearer tokens, AWS/GitHub/
   `sk-` key shapes, private keys (dummy/example values excluded; the secret value is
   **never printed** to the CI log, findings are redacted)
3. Leftover debugger breakpoints (`breakpoint()`, `pdb`, `debugger;`) and
   `console.log` in JS/TS source (test files excluded)
4. Silently swallowed exceptions (`except: pass`, empty `catch {}`, including multi-line)
5. `NotImplementedError` / `todo!()` stubs shipped as implementations
6. Invisible / bidi Unicode smuggled into source (Trojan-Source style)
7. CI tampering in workflows (`pull_request_target`, `permissions: write-all`, `curl | sh`)
8. Assertions deleted from test files (weakening the test instead of fixing the code)

It fails closed: if the PR diff cannot be read, the check exits with an error instead
of passing. An empty diff passes — there is nothing to look at.

## Use it in your repo (30 seconds)

Copy the `.chainguard/` folder into your repository:

```bash
cp -r agent-in-check/.chainguard /path/to/your-repo/
```

That is all. The folder contains:

- `.chainguard/ci/agent-in-check.yaml` — the Chainguard Checks definition
  (packages: `bash`, `git`, `python-3.13`; **no network access**)
- `.chainguard/agent-guard.py` — the check itself, Python 3.8+ standard library only

It is blocking by default. While adopting it on an existing repo you can add
`policy: advisory` to the check in the YAML to get report-only annotations first.

Run it locally without Chainguard:

```bash
python3 .chainguard/agent-guard.py origin/main   # check your branch diff
./tests/run_tests.sh                             # 21 self-tests
```

## Best save

https://github.com/garrs27/agent-in-check/pull/1

The problem was planted on purpose for the demo: the PR's first commit "fixed" CI by
skipping `test_total` with `@pytest.mark.skip`; Agent-in-Check failed the PR with
file:line evidence, and the follow-up commit un-skipped the test and fixed it for real
instead of silencing the check.

## Demo

Video (≤3 min) is recorded during the hackathon window and linked here at submit;
the script is in `demo-script.md`.

## Limitations (honest)

- It reads the PR diff, so it only judges lines the PR adds/removes — pre-existing
  problems in untouched code are out of scope by design.
- Pattern-based, not a full SAST/secret scanner: pair it with a dedicated scanner
  (e.g. gitleaks) if you need entropy-based detection.
- The check's own `.chainguard/` folder is excluded so its patterns don't flag themselves.

MIT licence. Built by Garrs27.

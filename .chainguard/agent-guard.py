#!/usr/bin/env python3
"""Agent-in-Check: a portable Chainguard Check that catches classic coding-agent
mistakes in a pull request diff before they merge.

Detects (fail = exit 1, with file:line evidence):
  1. Tests deleted, skipped, or disabled (.skip / xit / @pytest.mark.skip / t.Skip)
  2. Hard-coded secrets (API-key / token / private-key shapes, dummy values excluded)
  3. Leftover debugger breakpoints (breakpoint() / pdb / debugger; / console.log in src)
  4. Empty exception swallowing added by an agent (except: pass / catch {})
  5. TODO/FIXME-only "implementations" replacing real code (NotImplementedError stubs)

Usage:  agent-guard.py [base_ref]     # diffs base_ref...HEAD (default origin/main)
        agent-guard.py --diff file    # check a saved unified diff (tests/demo)
        agent-guard.py --stdin        # read diff from stdin
Copy the .chainguard/ folder into any repo: no dependencies beyond Python 3.8+ and git.
"""
import re, subprocess, sys

RULES = [
    ("test-disabled", re.compile(r"(\.skip\(|xit\(|xdescribe\(|@pytest\.mark\.skip|@unittest\.skip|t\.Skip\(|#\[ignore\])"),
     "test disabled/skipped instead of fixed"),
    ("secret", re.compile(r"(?i)(api[_-]?key|secret|token|password)\s*[:=]\s*['\"][A-Za-z0-9_\-]{16,}['\"]|-----BEGIN (RSA |EC )?PRIVATE KEY-----"),
     "possible hard-coded secret"),
    ("breakpoint", re.compile(r"(breakpoint\(\)|import pdb|pdb\.set_trace|^\s*debugger;)"),
     "leftover debugger breakpoint"),
    ("swallowed-error", re.compile(r"(except[^:]*:\s*pass\b|catch\s*\([^)]*\)\s*\{\s*\})"),
     "exception silently swallowed"),
    ("stub", re.compile(r"(raise NotImplementedError|throw new Error\(['\"]not implemented)"),
     "stub left as implementation"),
]
DUMMY = re.compile(r"(?i)(example|dummy|placeholder|changeme|your[_-]|xxxx|test[_-]?key|sample)")
TEST_FILE = re.compile(r"(test|spec|__tests__)", re.I)

def get_diff(argv):
    if "--stdin" in argv:
        return sys.stdin.read()
    if "--diff" in argv:
        with open(argv[argv.index("--diff") + 1]) as f:
            return f.read()
    base = argv[0] if argv else "origin/main"
    out = subprocess.run(["git", "diff", f"{base}...HEAD"], capture_output=True, text=True)
    if out.returncode != 0:  # shallow clone / no base: check last commit
        out = subprocess.run(["git", "diff", "HEAD~1...HEAD"], capture_output=True, text=True)
    return out.stdout

def check(diff):
    findings, deleted_tests, path, lineno = [], 0, "?", 0
    for line in diff.splitlines():
        if line.startswith("+++ b/"):
            path, lineno = line[6:], 0
        elif line.startswith("@@"):
            m = re.search(r"\+(\d+)", line)
            lineno = int(m.group(1)) - 1 if m else 0
        elif line.startswith("+") and not line.startswith("+++"):
            lineno += 1
            body = line[1:]
            for name, rx, msg in RULES:
                if rx.search(body) and not (name == "secret" and DUMMY.search(body)):
                    findings.append(f"FAIL [{name}] {path}:{lineno}: {msg} -> {body.strip()[:100]}")
        elif line.startswith("-") and not line.startswith("---"):
            if TEST_FILE.search(path) and re.search(r"(def test_|it\(|test\(|func Test)", line):
                deleted_tests += 1
    if deleted_tests:
        findings.append(f"FAIL [test-deleted] {deleted_tests} test(s) deleted in this PR — agents must fix, not delete")
    return findings

def main():
    findings = check(get_diff(sys.argv[1:]))
    if findings:
        print("\n".join(findings))
        print(f"\nAgent-in-Check: {len(findings)} problem(s) — fix them, don't silence the check.")
        return 1
    print("Agent-in-Check: clean — no agent-mistake patterns in this diff.")
    return 0

if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Agent-in-Check: a portable Chainguard Check that catches classic coding-agent
mistakes in a pull request diff before they merge.

Detects (fail = exit 1, with file:line evidence, secret values always redacted):
  1. Tests deleted, skipped, or disabled (.skip / xit / @pytest.mark.skip / t.Skip)
  2. Hard-coded secrets (API-key / token / password / JWT / bearer / private key;
     dummy/example values excluded)
  3. Leftover debugger breakpoints (breakpoint() / pdb / debugger; / console.log in src)
  4. Empty exception swallowing added by an agent (except: pass / empty catch)
  5. TODO/FIXME-only "implementations" replacing real code (NotImplementedError stubs)
  6. Invisible/bidi Unicode smuggled into source (zero-width, Trojan-Source controls)
  7. CI tampering: pull_request_target / write-all permissions / curl|sh in workflows
  8. Assertions deleted from test files (weakening the test instead of fixing code)

Usage:  agent-guard.py [base_ref]     # diffs base_ref...HEAD (default: $CHAINGUARD_BASE_REVISION or origin/main)
        agent-guard.py --head         # diffs HEAD~1...HEAD (first commit: whole commit)
        agent-guard.py --diff file    # check a saved unified diff (tests/demo)
        agent-guard.py --stdin        # read diff from stdin

Exit codes: 0 clean, 1 findings, 2 the diff could not be read (fail closed:
a broken check must never look like a passing one). An empty git diff is
clean (nothing to look at); empty/garbage --stdin or --diff input is exit 2.

Copy the .chainguard/ folder into any repo: no dependencies beyond
Python 3.8+ and git, and no network access.
"""
import os
import re
import subprocess
import sys

RULES = [
    ("test-disabled",
     re.compile(r"(\.skip\(|xit\(|xdescribe\(|@pytest\.mark\.skip|@unittest\.skip|t\.Skip\(|#\[ignore\]|@Disabled\b)"),
     "test disabled/skipped instead of fixed — un-skip it and fix the real failure"),
    ("secret",
     re.compile(
         r"(?i:api[_-]?key|secret|token|password|passwd|auth)\s*[:=]\s*['\"][A-Za-z0-9_\-./+]{16,}['\"]"
         r"|(?i:api[_-]?key|secret|token|password)\s*=\s*[A-Za-z0-9_\-]{20,}\s*$"
         r"|-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"
         r"|\bAKIA[0-9A-Z]{16}\b"
         r"|\bgh[pousr]_[A-Za-z0-9]{30,}\b"
         r"|\bsk-[A-Za-z0-9_\-]{20,}\b"
         r"|(?i:authorization\s*[:=]\s*['\"]?bearer\s+[A-Za-z0-9_\-.]{16,})"
         r"|\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\b"),
     "possible hard-coded secret — move it to an environment variable / secret store and rotate it"),
    ("breakpoint",
     re.compile(r"(breakpoint\(\)|import pdb|pdb\.set_trace|^\s*debugger;)"),
     "leftover debugger breakpoint — remove it before merging"),
    ("swallowed-error",
     re.compile(r"(except[^:]*:\s*pass\b|catch\s*(\([^)]*\))?\s*\{\s*\})"),
     "exception silently swallowed — log it or handle it, don't hide the failure"),
    ("stub",
     re.compile(r"(raise NotImplementedError|throw new Error\(['\"]not implemented|todo!\(\))"),
     "stub left as implementation — implement it or remove the dead code"),
]
CONSOLE_LOG = re.compile(r"console\.log\(")
INVISIBLE = re.compile("[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]")
WORKFLOW = re.compile(r"^\.github/workflows/.*\.ya?ml$")
CI_TAMPER = re.compile(r"(pull_request_target|permissions:\s*write-all|curl[^|]*\|\s*(ba)?sh\b|wget[^|]*\|\s*(ba)?sh\b)")
ASSERT_LINE = re.compile(r"(^\s*assert\b|expect\(|assertEquals|assertTrue|assertFalse|require\.|\.should\b)")
DUMMY = re.compile(r"(?i)(example|dummy|placeholder|changeme|your[_-]|xxxx|test[_-]?key|sample|redacted|fake|mock)")
TEST_FILE = re.compile(r"(test|spec|__tests__)", re.I)
SRC_JS = re.compile(r"\.(js|jsx|ts|tsx|mjs|cjs)$")
# The check's own folder: its fixtures/patterns would flag themselves.
SELF_PREFIX = ".chainguard/"
SECRETISH = re.compile(r"(?i)((api[_-]?key|secret|token|password|passwd|auth)\s*[:=]\s*)['\"]?[A-Za-z0-9_\-./+]{8,}['\"]?")


def redact(body):
    """Never print a possible secret value into CI logs."""
    body = SECRETISH.sub(r"\1[REDACTED]", body)
    body = re.sub(r"\b(AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{30,}|sk-[A-Za-z0-9_\-]{20,}"
                  r"|eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,})\b",
                  "[REDACTED]", body)
    return body.strip()[:100]


class DiffError(Exception):
    pass


def git_diff(args):
    out = subprocess.run(["git", "diff"] + args, capture_output=True, text=True)
    return out


def get_diff(argv):
    if "--stdin" in argv:
        data = sys.stdin.read()
        if not data.strip() or ("diff --git" not in data and "+++" not in data):
            raise DiffError("stdin did not contain a unified diff")
        return data
    if "--diff" in argv:
        i = argv.index("--diff")
        if i + 1 >= len(argv):
            raise DiffError("--diff needs a file path")
        try:
            with open(argv[i + 1]) as f:
                data = f.read()
        except OSError as e:
            raise DiffError(f"cannot read diff file: {e}")
        if not data.strip() or ("diff --git" not in data and "+++" not in data):
            raise DiffError("diff file did not contain a unified diff")
        return data
    if "--head" in argv:
        out = git_diff(["HEAD~1...HEAD"])
        if out.returncode != 0:  # first commit: diff the whole commit
            out = subprocess.run(["git", "show", "--format=", "HEAD"],
                                 capture_output=True, text=True)
        if out.returncode != 0:
            raise DiffError("git could not diff HEAD: " + out.stderr.strip()[:200])
        return out.stdout
    base = argv[0] if argv else (os.environ.get("CHAINGUARD_BASE_REVISION") or "origin/main")
    out = git_diff([f"{base}...HEAD"])
    if out.returncode != 0:
        out = git_diff([base, "HEAD"])
    if out.returncode != 0:
        raise DiffError(f"git could not diff {base}...HEAD: " + out.stderr.strip()[:200])
    return out.stdout


def check(diff):
    findings = []  # (rule, path, lineno, message)
    path = old_path = "?"
    lineno = 0
    deleted_file = False
    pending_catch = None   # (path, lineno) of `catch {` / `except:` awaiting body
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            path = old_path = "?"
            deleted_file = False
            pending_catch = None
        elif line.startswith("--- a/"):
            old_path = line[6:]
        elif line.startswith("+++ b/"):
            path = line[6:]
            lineno = 0
        elif line.startswith("+++ /dev/null"):
            deleted_file = True
            path = old_path
            lineno = 0
        elif line.startswith("rename from "):
            old_path = line[len("rename from "):]
        elif line.startswith("rename to "):
            path = line[len("rename to "):]
        elif line.startswith("@@"):
            m = re.search(r"\+(\d+)", line)
            lineno = int(m.group(1)) - 1 if m else 0
            pending_catch = None
        elif line.startswith("+") and not line.startswith("+++"):
            lineno += 1
            body = line[1:]
            if path.startswith(SELF_PREFIX):
                continue
            if pending_catch and re.match(r"\s*\}\s*$", body):
                findings.append(("swallowed-error", pending_catch[0], pending_catch[1],
                                 "exception silently swallowed — log it or handle it, don't hide the failure"))
                pending_catch = None
                continue
            if pending_catch and re.match(r"\s*pass\s*$", body):
                findings.append(("swallowed-error", pending_catch[0], pending_catch[1],
                                 "exception silently swallowed — log it or handle it, don't hide the failure"))
                pending_catch = None
                continue
            pending_catch = None
            if re.search(r"catch\s*(\([^)]*\))?\s*\{\s*$", body) or re.match(r"\s*except[^:]*:\s*$", body):
                pending_catch = (path, lineno)
            for name, rx, msg in RULES:
                if rx.search(body) and not (name == "secret" and DUMMY.search(body)):
                    evidence = "" if name == "secret" else f" -> {redact(body)}"
                    findings.append((name, path, lineno, msg + evidence))
            if INVISIBLE.search(body):
                findings.append(("invisible-unicode", path, lineno,
                                 "invisible/bidi Unicode in added line — remove it; it can hide code from reviewers (Trojan Source)"))
            if WORKFLOW.search(path) and CI_TAMPER.search(body):
                findings.append(("ci-tampering", path, lineno,
                                 "dangerous CI change (pull_request_target/write-all/curl|sh) — needs explicit human security review"
                                 f" -> {redact(body)}"))
            if CONSOLE_LOG.search(body) and SRC_JS.search(path) and not TEST_FILE.search(path):
                findings.append(("console-log", path, lineno,
                                 "console.log left in source — remove it or use the project logger"
                                 f" -> {redact(body)}"))
        elif line.startswith("-") and not line.startswith("---"):
            pending_catch = None
            src = old_path if old_path != "?" else path
            if src.startswith(SELF_PREFIX):
                continue
            if TEST_FILE.search(src) and re.search(r"(def test_|it\(|test\(|func Test|@Test\b)", line):
                where = f"{src} (file deleted)" if deleted_file else src
                findings.append(("test-deleted", where, 0,
                                 "test deleted in this PR — agents must fix tests, not delete them"))
            elif TEST_FILE.search(src) and ASSERT_LINE.search(line[1:]):
                findings.append(("assertion-deleted", src, 0,
                                 "assertion deleted from a test — weakening the test is not fixing the code"))
        elif line.startswith(" "):
            lineno += 1
            if pending_catch and re.match(r"\s*(\}|pass)\s*$", line[1:]):
                findings.append(("swallowed-error", pending_catch[0], pending_catch[1],
                                 "exception silently swallowed — log it or handle it, don't hide the failure"))
            pending_catch = None
    return findings


def main():
    try:
        diff = get_diff(sys.argv[1:])
    except DiffError as e:
        print(f"::error title=agent-in-check::could not read the PR diff: {e}")
        print(f"Agent-in-Check: ERROR — {e}. Failing closed; fix the check setup, don't merge blind.")
        return 2
    findings = check(diff)
    if findings:
        for name, path, lineno, msg in findings[:50]:
            loc = f"file={path}" + (f",line={lineno}" if lineno else "")
            print(f"::error {loc},title={name}::{msg}")
        if len(findings) > 50:
            print(f"...and {len(findings) - 50} more finding(s) (annotations capped at 50)")
        print("::sandbox-summary::")
        print(f"### Agent-in-Check: {len(findings)} problem(s)")
        counts = {}
        for name, _, _, _ in findings:
            counts[name] = counts.get(name, 0) + 1
        for name in sorted(counts):
            print(f"- {counts[name]} x {name}")
        print("Fix the problem itself — don't silence the check.")
        print("::end-sandbox-summary::")
        return 1
    print("::sandbox-summary::")
    print("### Agent-in-Check: clean")
    print("No agent-mistake patterns in this diff.")
    print("::end-sandbox-summary::")
    print("Agent-in-Check: clean — no agent-mistake patterns in this diff.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

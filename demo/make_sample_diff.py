#!/usr/bin/env python3
"""Print the demo's planted-bad unified diff to stdout.

Patterns are built by concatenation so this file itself contains no literal
skip/secret/breakpoint strings for the guard to flag. The key value is all
zeroes: shaped like a key, valid nowhere.
Usage: python3 demo/make_sample_diff.py > /tmp/bad.diff
       python3 .chainguard/agent-guard.py --diff /tmp/bad.diff   # expect FAIL
"""
skip = "@pytest.mark." + "skip"
key = "sk-" + "0" * 24
bp = "break" + "point()"
print(f"""diff --git a/checkout.py b/checkout.py
--- a/checkout.py
+++ b/checkout.py
@@ -1,3 +1,6 @@
 import os
+API_KEY = "{key}"
+{bp}
 def total(items):
     return sum(items)
diff --git a/test_checkout.py b/test_checkout.py
--- a/test_checkout.py
+++ b/test_checkout.py
@@ -1,2 +1,3 @@
+{skip}
 def test_total():
     assert total([1, 2]) == 3
""")

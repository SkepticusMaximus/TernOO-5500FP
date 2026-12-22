#!/usr/bin/env python3
"""Verify slopoff/slop.js (the JS port) scores identically to slop_detector.py
(the Python original) on the same canonical samples — not frozen magic numbers,
the Python module's own live score() output, so a future change to one side
that isn't mirrored in the other fails loudly instead of silently drifting.

Requires node on PATH. Run: python3 karmicads/test_slop_ports_match.py
"""
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from slop_detector import SLOP_SAMPLE, GENUINE_SAMPLE, score, verdict  # noqa: E402

SLOPOFF_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "slopoff")

NODE_HARNESS = """
const path = require("path");
require(path.join(process.argv[2], "slop.js"));
const samples = JSON.parse(process.argv[3]);
const out = samples.map(function (text) { return SlopOff.score(text); });
console.log(JSON.stringify(out));
"""


def _js_scores(samples):
    with tempfile.NamedTemporaryFile(mode="w", suffix=".js", delete=False) as f:
        f.write(NODE_HARNESS)
        harness_path = f.name
    try:
        proc = subprocess.run(
            ["node", harness_path, SLOPOFF_DIR, json.dumps(samples)],
            capture_output=True, text=True, check=True)
        return json.loads(proc.stdout)
    finally:
        os.unlink(harness_path)


def main():
    samples = [SLOP_SAMPLE, GENUINE_SAMPLE]
    py_results = [score(s) for s in samples]
    js_results = _js_scores(samples)

    ok = True
    for name, (py_conf, py_reasons), js in zip(("SLOP", "GENUINE"), py_results, js_results):
        js_conf = js["score"]
        match = py_conf == js_conf
        ok = ok and match
        status = "OK" if match else "MISMATCH"
        print("[%s] %s  python=%d (%s)  js=%d" %
              (status, name, py_conf, verdict(py_conf), js_conf))
        if not match:
            print("    python reasons:", py_reasons)
            print("    js reasons:    ", js["reasons"])

    if not ok:
        print("\nFAIL — the JS port has drifted from the Python original.")
        sys.exit(1)
    print("\nOK — both ports agree on both canonical samples.")


if __name__ == "__main__":
    main()

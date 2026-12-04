#!/usr/bin/env python3
"""generate_fixtures.py — writes fixtures.json and step_fixture.json from the
REAL assembler (ternoo_bridge.py's own canonical programs + a tiny fixed-length
one for the step/halted check), so test_wasm_parity.js never hand-encodes a
word array itself. Re-run this if the assembler or the canonical programs
change; the two .json files are committed, not regenerated at test time, so a
WASM-only environment (no Python/native build) can still run the parity test.

    python3 wasm/generate_fixtures.py   (from c_emulator/)
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_NASM = os.path.dirname(os.path.dirname(HERE))  # .../NASM-TernOO-5500FP-Emulator
sys.path.insert(0, REPO_NASM)
import ternoo_bridge as B

fixtures = []
for name, reg, expected, src in B._CANON:
    words = B.assemble(src)
    fixtures.append({"name": name, "reg": reg, "expected": expected, "words": words})
json.dump(fixtures, open(os.path.join(HERE, "fixtures.json"), "w"), indent=1)
print("wrote fixtures.json:", len(fixtures), "canonical programs")

step_words = B.assemble("LI R10, 7\nLI R11, 5\nHALT\n")
json.dump({"words": step_words}, open(os.path.join(HERE, "step_fixture.json"), "w"), indent=1)
print("wrote step_fixture.json:", len(step_words), "words")

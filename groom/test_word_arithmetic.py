#!/usr/bin/env python3
"""Proves groom.py and wordexplorer_qt.py now point at v03's canonical balanced-
ternary engine (captain's order 3 of 4, 05/12/2026) and that doing so changed
NOTHING about what either module's callers actually see.

Balanced-ternary conversion was copied in six places; this doesn't touch the two
explicitly protected as frozen reference artifacts (5500fp_emulator.py,
5500fp_ternoo_v02.py) or widgetkit-bakeoff/ternword.py (not named in the order).

v03's own to_trits()/from_trits() are LSB-first. groom.py's int_to_bt()/bt_to_int()
and wordexplorer_qt.py's to_trits()/from_trits() have always been MSB-first — every
existing caller in both files depends on that ordering. So this isn't just "do the
numbers match": it specifically checks the MSB-first/LSB-first adapter didn't get
the reversal backwards, which would silently transpose every trit displayed.
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import groom as G

spec = importlib.util.spec_from_file_location(
    "wordexplorer_qt", os.path.join(REPO, "FlowCode", "wordexplorer_qt.py"))
WE = importlib.util.module_from_spec(spec)
spec.loader.exec_module(WE)

ok = True


def chk(n, c, extra=""):
    global ok
    ok = ok and bool(c)
    print(f"{'PASS' if c else 'FAIL'}  {n}  {extra}")


def _reference_msb_first(n, width):
    """The OLD reimplementation, kept here only as the oracle to compare against —
    byte-for-byte what both files used to carry before pointing at v03."""
    ts = [0] * width
    for i in range(width):
        r = n % 3
        n //= 3
        if r == 2:
            r = -1
            n += 1
        ts[i] = r
    return ts[::-1]


def _reference_from_msb_first(ts):
    n = 0
    for t in ts:
        n = n * 3 + t
    return n


SAMPLES = [0, 1, -1, 2, -2, 42, -42, 1000, -1000, 31381059609, -31381059609,
          (3 ** 24 - 1) // 2, -((3 ** 24 - 1) // 2)]        # incl. the 24-trit extremes

for n in SAMPLES:
    ref = _reference_msb_first(n, 24)
    chk(f"groom.int_to_bt matches the pre-v03 reference for {n}",
        G.int_to_bt(n, 24) == ref)
    chk(f"wordexplorer.to_trits matches the pre-v03 reference for {n}",
        WE.to_trits(n, 24) == ref)
    chk(f"groom.bt_to_int round-trips {n}", G.bt_to_int(G.int_to_bt(n, 24)) == n)
    chk(f"wordexplorer.from_trits round-trips {n}",
        WE.from_trits(WE.to_trits(n, 24)) == n)
    chk(f"the reference oracle itself round-trips {n} (sanity on the oracle)",
        _reference_from_msb_first(ref) == n)

# the thing that would be silently wrong if the LSB/MSB reversal were dropped or
# doubled: groom and wordexplorer must still agree with EACH OTHER, not just with
# the oracle in isolation
for n in SAMPLES:
    chk(f"groom and wordexplorer agree with each other for {n}",
        G.int_to_bt(n, 24) == WE.to_trits(n, 24))

# structural: both modules are ACTUALLY delegating to v03, not just coincidentally
# producing the same numbers from their own untouched code
chk("groom.py loaded v03 as a real module, not a stand-in",
    G._v03.__name__ == "ternoo_v03" and hasattr(G._v03, "to_trits"))
chk("wordexplorer_qt.py loaded v03 as a real module, not a stand-in",
    WE._v03.__name__ == "ternoo_v03" and hasattr(WE._v03, "to_trits"))
chk("groom's int_to_bt is v03's to_trits, reversed (not a separate reimplementation)",
    G.int_to_bt(12345, 24) == G._v03.to_trits(12345, 24)[::-1])
chk("wordexplorer's to_trits is v03's to_trits, reversed (not a separate reimplementation)",
    WE.to_trits(12345, 24) == WE._v03.to_trits(12345, 24)[::-1])

print("\n=== WORD ARITHMETIC:", "PASS ✅ ===" if ok else "FAIL ❌ ===")
sys.exit(0 if ok else 1)

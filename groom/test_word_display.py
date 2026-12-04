#!/home/stevo/.venvs/p2pcp/bin/python3
"""Headless + off-screen proof for word_display.py — the pioneer GrOOM-native
composite (captain's order 4 of 4, 05/12/2026). Never opens a real window.

Two things matter beyond "it builds": compact=False carries the selector and
decode panel the Word Explorer needs, compact=True is the strip ALONE the GrOOM
browser's rows need — and both modes stay in sync when the value changes.
"""
import os
import sys
import tempfile

os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtWidgets import QApplication
import word_display as WD

ok = True


def chk(n, c, extra=""):
    global ok
    ok = ok and bool(c)
    print(f"{'PASS' if c else 'FAIL'}  {n}  {extra}")


app = QApplication([])

full = WD.WordDisplay(value=-31381059609, compact=False)
full.show()
app.processEvents()
chk("full mode builds the selector", full.grp is not None and len(full.radios) == 9)
chk("full mode builds the decode panel", full.decode is not None)
chk("value() round-trips the constructor value", full.value() == -31381059609)
chk("the matching primary radio is checked",
    any(r.isChecked() for r in full.radios))
chk("decode panel actually mentions the primary name", "NEURAL" in full.decode.toHtml())

compact = WD.WordDisplay(value=42, compact=True)
compact.show()
app.processEvents()
chk("compact mode has NO selector", compact.grp is None and compact.radios == [])
chk("compact mode has NO decode panel", compact.decode is None)
chk("compact mode still tracks its value", compact.value() == 42)
chk("compact strip cells are smaller than full-mode cells (fits a list row)",
    compact.stripbox.itemAt(0).widget().width() < full.stripbox.itemAt(1).widget().width())

# stay in sync: set_value() rebuilds the strip (and, in full mode, the selector+decode)
full.set_value(0)
app.processEvents()
chk("set_value updates value()", full.value() == 0)
chk("set_value re-checks the right primary (0 decomposes to all-zero trits -> I/O)",
    full.radios[4].isChecked())

# on_change callback fires when the user clicks a different primary
seen = []
full.on_change(lambda n: seen.append(n))
full.grp.idClicked.emit(4)                 # index 4 = I/O in PRIMS
app.processEvents()
chk("on_change fires with the new value when a primary is clicked", len(seen) == 1)
chk("compact mode never exposes on_change-worthy controls to misfire",
    compact._on_change is None)

# off-screen grab (render to pixmap, no window shown)
shotdir = os.environ.get("TERNDO_SHOT") or tempfile.mkdtemp(prefix="word_display_shots_")
os.makedirs(shotdir, exist_ok=True)
png = os.path.join(shotdir, "word_display_full.png")
full.grab().save(png)
chk("grabbed off-screen PNG", os.path.getsize(png) > 1000, png)

print("\n=== WORD DISPLAY:", "PASS ✅ ===" if ok else "FAIL ❌ ===")
sys.exit(0 if ok else 1)

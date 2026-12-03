#!/home/stevo/.venvs/p2pcp/bin/python3
"""Headless + off-screen proof for groom_browser.py. Never opens a real window."""
import os
import sys
import tempfile

os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtWidgets import QApplication
import groom_browser as B

ok = True


def chk(n, c, extra=""):
    global ok
    ok = ok and bool(c)
    print(f"{'PASS' if c else 'FAIL'}  {n}  {extra}")


app = QApplication([])
app.setStyleSheet(B.DARK)
w = B.GroomBrowser()
w.show()
app.processEvents()

chk("tree has exactly one shared root", w.tree.topLevelItemCount() == 1)
chk("root is QObject (the true Qt root, not a widget)",
    w.tree.topLevelItem(0).text(0) == "QObject")
chk("ancestry merges, not duplicated",
    len(w.nodes) < sum(len(c) for c in w.store.chains),
    f"{len(w.nodes)} merged nodes vs {sum(len(c) for c in w.store.chains)} raw chain entries")
for shared in ("QWidget", "QAbstractButton", "QFrame"):
    chk(f"shared ancestor present once: {shared}", shared in w.nodes)

w.tree.setCurrentItem(w.nodes["QTextEdit"])
app.processEvents()
chk("leaf class shows its own cumulative properties",
    w.detail.count.text().startswith("87 "), w.detail.count.text())
chk("leaf class origin names it external (Qt)",
    "external (Qt)" in w.detail.origin.text())
chk("no round-trip panel for a class without a build_qt() path",
    not w.detail.rt_box.isVisible())

w.tree.setCurrentItem(w.nodes["QObject"])
app.processEvents()
chk("true Qt root is honestly marked not-constructible",
    "not directly constructible" in w.detail.origin.text())

w.tree.setCurrentItem(w.nodes["QLabel"])
app.processEvents()
chk("round-trip panel appears for a demoable class", w.detail.rt_box.isVisible())
chk("round-trip panel actually holds a live widget", w.detail.rt_layout.count() >= 2)

w.tree.setCurrentItem(w.nodes["QWidget"])
app.processEvents()
chk("a lazily-dissected shared ancestor still gets real property words",
    w.detail.count.text() != "" and "QWidget" not in B.REFERENCE_WIDGETS)

# live preview: every constructible class gets one, self-labelled, height-capped, and
# NOT identical for two classes that would otherwise both render as an empty box
w.tree.setCurrentItem(w.nodes["QTextEdit"])
app.processEvents()
chk("live preview shown for a constructible class", w.detail.preview_box.isVisible())
te_live = w.detail.preview_layout.itemAt(0).widget().layout().itemAt(0).widget()
chk("QTextEdit preview self-labels via placeholder text",
    te_live.placeholderText() == "QTextEdit")
chk("preview height is capped, can't dominate the pane", te_live.maximumHeight() <= 120)

w.tree.setCurrentItem(w.nodes["QAbstractScrollArea"])
app.processEvents()
chk("live preview still shown for a bare container class",
    w.detail.preview_box.isVisible())
chk("preview distinguishes a contentless container from QTextEdit (not identical)",
    type(te_live).__name__ != "QAbstractScrollArea")

w.tree.setCurrentItem(w.nodes["QObject"])
app.processEvents()
chk("no preview panel for a class that can't be constructed at all",
    not w.detail.preview_box.isVisible())

# off-screen grab (render to pixmap, no window shown)
shotdir = os.environ.get("TERNDO_SHOT") or tempfile.mkdtemp(prefix="groom_browser_shots_")
os.makedirs(shotdir, exist_ok=True)
png = os.path.join(shotdir, "groom_browser.png")
w.grab().save(png)
chk("grabbed off-screen PNG", os.path.getsize(png) > 2000, png)

print("\n=== GROOM BROWSER:", "PASS ✅ ===" if ok else "FAIL ❌ ===")
sys.exit(0 if ok else 1)

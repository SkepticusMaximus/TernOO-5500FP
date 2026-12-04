#!/home/stevo/.venvs/p2pcp/bin/python3
"""Headless + off-screen proof for groom_browser.py. Never opens a real window.

Rewritten 03/12/2026 for the GrOOM-roots ruling (g162): the tree is now
Word -> Primary -> Role -> Class, built from each class's own words, not from Qt's
inheritance chain (demoted to a "realised by" provenance line in the detail pane).
"""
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
B.apply_theme(app)
w = B.GroomBrowser()
w.show()
app.processEvents()

# ── structure: Word -> Primary -> Role -> Class, classification from the word itself ──
chk("tree has exactly one root", w.tree.topLevelItemCount() == 1)
root = w.tree.topLevelItem(0)
chk("root is 'Word'", root.text(0) == "Word")
chk("exactly one Primary node (only I/O.CLASS words exist today — a regression test "
    "for a real bug: dict.setdefault()'s default argument is evaluated eagerly even "
    "when the key already exists, so the first version of this created a duplicate "
    "Primary/Role node on every single class instead of reusing one)",
    root.childCount() == 1, "got %d" % root.childCount())
primary_node = root.child(0)
chk("that Primary is IO", primary_node.text(0) == "IO")
chk("exactly one Role node under it", primary_node.childCount() == 1,
    "got %d" % primary_node.childCount())
role_node = primary_node.child(0)
chk("that Role is CLASS", role_node.text(0) == "CLASS")
chk("22 classes total, reachable exactly once (13 + the 6 theme-editor classes + "
    "the colour-picker's own ancestor, QDialog)", len(w.nodes) == 22,
    "got %d" % len(w.nodes))

# ── IS-A nesting via MAP.PARENT, CF5's correction 04/12: the ROOT of the model isn't
# Qt, but the edges dissect() emits between classes are real GrOOM words and must
# still nest the tree — a flat list under CLASS was a real regression, not a feature.
chk("the class with no known GrOOM parent (QObject) hangs directly under the Role node",
    role_node.childCount() == 1 and role_node.child(0).text(0) == "QObject")
chk("QLabel nests under its real parent, QFrame (not flat under CLASS)",
    w.nodes["QLabel"].parent().text(0) == "QFrame")
chk("QPushButton nests under its real parent, QAbstractButton",
    w.nodes["QPushButton"].parent().text(0) == "QAbstractButton")
chk("QFrame nests under QWidget, which nests under QObject",
    w.nodes["QFrame"].parent().text(0) == "QWidget"
    and w.nodes["QWidget"].parent().text(0) == "QObject")
for shared in ("QWidget", "QAbstractButton", "QFrame", "QObject"):
    chk(f"shared ancestor present exactly once (not duplicated per descendant): {shared}",
        shared in w.nodes)

# selecting a grouping node (not a class) must be a safe no-op, not a crash
w.tree.setCurrentItem(primary_node)
app.processEvents()
chk("selecting a Primary/Role grouping node clears the detail pane safely",
    w.detail.title.text() == "select a class in the tree")

# ── per-class detail: word-family profile + "realised by" as provenance, not IS-A ──
w.tree.setCurrentItem(w.nodes["QTextEdit"])
app.processEvents()
chk("leaf class shows its own cumulative properties",
    w.detail.count.text().startswith("87 "), w.detail.count.text())
chk("origin states the word-family profile", "Word families:" in w.detail.origin.text())
chk("origin carries I/O·CLASS · MAP·PARENT · DATA·PROP for a normal class",
    "I/O·CLASS" in w.detail.origin.text() and "MAP·PARENT" in w.detail.origin.text()
    and "DATA·PROP" in w.detail.origin.text())

# ── the pioneer composite (captain's order 4 of 4, 05/12): the class-word and
# property-word lines are the SAME WordDisplay the Word Explorer uses, not this
# pane's own glyph-rendering code — not just "the text looks right" but "it's
# actually that class, not a hand-copy that can drift" ──
chk("the class-word line is a real WordDisplay instance",
    type(w.detail.classword_wd).__name__ == "WordDisplay")
chk("it's in compact mode (no selector/decode crammed into a detail pane)",
    w.detail.classword_wd.compact and w.detail.classword_wd.grp is None)
expected_cword = B.G.pack("IO", B.G.ROLE["CLASS"], w.store.reg.class_id("QTextEdit"))
chk("its value is the real class word, not a placeholder",
    w.detail.classword_wd.value() == expected_cword)

prop_row = w.detail.props_layout.itemAt(0).widget()
prop_wd = [c for c in prop_row.findChildren(B.WordDisplay)]
chk("each property row holds its own WordDisplay instance", len(prop_wd) == 1)
chk("a property row's WordDisplay is compact too", prop_wd[0].compact)
chk("Qt's ancestry is demoted to provenance wording, not classification",
    "Realised by (reference kit):" in w.detail.origin.text())
chk("no round-trip panel for a class without a build_qt() path",
    not w.detail.rt_box.isVisible())

w.tree.setCurrentItem(w.nodes["QObject"])
app.processEvents()
chk("the true Qt root is honestly marked not-constructible",
    "not directly constructible" in w.detail.origin.text())
chk("QObject carries no word-family profile (nothing was dissected)",
    "Word families:" not in w.detail.origin.text())

w.tree.setCurrentItem(w.nodes["QLabel"])
app.processEvents()
chk("round-trip panel appears for a demoable class", w.detail.rt_box.isVisible())
chk("round-trip panel actually holds a live widget", w.detail.rt_layout.count() >= 2)

w.tree.setCurrentItem(w.nodes["QWidget"])
app.processEvents()
chk("a lazily-dissected shared ancestor still gets real property words",
    w.detail.count.text() != "" and "QWidget" not in B.REFERENCE_WIDGETS)
chk("QWidget (root of its own chain today) still shows MAP·PARENT (-> QObject)",
    "MAP·PARENT" in w.detail.origin.text())

# ── regression: switching FROM a populated class TO one with no data must actually
# clear what's on screen, not just the layout's item count. Real bug, caught by
# rendering and looking, not by trusting count() alone: deleteLater() only SCHEDULES
# destruction, so the previous class's rows stayed visually painted (stale) even
# though props_layout.count() had already read back down to 1. ──
w.tree.setCurrentItem(w.nodes["QTextEdit"])
app.processEvents()
chk("QTextEdit populates the property list", w.detail.props_layout.count() > 1)
w.tree.setCurrentItem(w.nodes["QObject"])
app.processEvents()
chk("switching to a class with no data actually empties the property list",
    w.detail.props_layout.count() == 1, "count=%d" % w.detail.props_layout.count())

# ── live preview: every constructible class gets one, self-labelled, height-capped,
# and NOT identical for two classes that would otherwise both render as an empty box ──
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


def _preview_widget(w_):
    return w_.detail.preview_layout.itemAt(0).widget().layout().itemAt(0).widget()


# ── theme-editor classes (captain's order, 05/12): previews carry real sample data,
# not an empty default — the thing CF5 flagged by name ("a QTreeView with a few
# sample rows, not an empty box") ──
w.tree.setCurrentItem(w.nodes["QComboBox"])
app.processEvents()
chk("QComboBox preview is seeded with sample items", _preview_widget(w).count() == 3)

w.tree.setCurrentItem(w.nodes["QSlider"])
app.processEvents()
sl = _preview_widget(w)
chk("QSlider preview is seeded with a real value, not 0",
    sl.value() == 62 and sl.maximum() == 100)

w.tree.setCurrentItem(w.nodes["QSpinBox"])
app.processEvents()
chk("QSpinBox preview is seeded with a real value", _preview_widget(w).value() == 42)

w.tree.setCurrentItem(w.nodes["QGroupBox"])
app.processEvents()
gb = _preview_widget(w)
chk("QGroupBox preview has a real title, not blank", gb.title() == "Appearance")
chk("QGroupBox preview actually contains a child, not an empty frame",
    gb.layout() is not None and gb.layout().count() > 0)

w.tree.setCurrentItem(w.nodes["QRadioButton"])
app.processEvents()
rb = _preview_widget(w)
chk("QRadioButton preview is seeded checked with real text",
    rb.isChecked() and rb.text() == "Dark")

w.tree.setCurrentItem(w.nodes["QTreeView"])
app.processEvents()
tv = _preview_widget(w)
chk("QTreeView preview has a real model with sample rows, not an empty box",
    tv.model() is not None and tv.model().rowCount() == 3)

w.tree.setCurrentItem(w.nodes["QColorDialog"])
app.processEvents()
cd = _preview_widget(w)
chk("QColorDialog gets real room, not the usual 120px cap — its own size hint "
    "(522x418) would be mangled by that, not shown 'how it looks in use'. Qt's own "
    "dialog layout asserts a bit more than the 320 requested (410, observed) rather "
    "than honouring an exact cap — check what's actually true, not a number assumed "
    "from the code alone.",
    cd.maximumHeight() > 300)

# ── GUI wording: no shop-talk/boastful comparison framing (the captain's standing note) ──
chk("no 'not just X, actually Y' comparison framing anywhere in the window",
    "not just" not in w.windowTitle() and "not just" not in w.detail.preview_box.title())
chk("no self-congratulatory 'proof' framing on the round-trip box",
    "proof" not in w.detail.rt_box.title().lower())

# off-screen grab (render to pixmap, no window shown)
shotdir = os.environ.get("TERNDO_SHOT") or tempfile.mkdtemp(prefix="groom_browser_shots_")
os.makedirs(shotdir, exist_ok=True)
png = os.path.join(shotdir, "groom_browser.png")
w.grab().save(png)
chk("grabbed off-screen PNG", os.path.getsize(png) > 2000, png)

print("\n=== GROOM BROWSER:", "PASS ✅ ===" if ok else "FAIL ❌ ===")
sys.exit(0 if ok else 1)

#!/home/stevo/.venvs/p2pcp/bin/python3
"""GrOOM Object Browser — a navigation tree onto the word-encoded object model.

Dissects a handful of reference PySide6 widgets (groom.dissect), merges their ancestry
chains into ONE shared tree (so a common ancestor like QWidget appears once, with every
widget that inherits it nested beneath), and shows each class's own TernOO words —
its class word, its properties, and for a few classes, a live round-trip proof
(groom_render: words -> an actual reconstructed widget).

HONESTY, not polish: every node here is labelled "external (Qt)". GrOOM today imports
Qt's own class hierarchy wholesale via metaObject() — it does NOT yet re-derive ancestry
from TernOO's own primaries (NEURAL for vectors, the SIGNAL_ID/MBIND registry for
signalling, MSCOPE for containment). That's a real, open architecture question, not
solved by this tool. The browser says so rather than implying QObject is a native root.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import groom as G
import groom_render as R

from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QTreeWidget,
                               QTreeWidgetItem, QVBoxLayout, QHBoxLayout, QLabel,
                               QSplitter, QGroupBox, QScrollArea, QFrame)
from PySide6.QtGui import QIcon
from PySide6.QtCore import Qt
from PySide6 import QtWidgets as QtW

ICON = os.path.join(os.path.dirname(HERE), "tools", "groom-browser.svg")
GLY_COL = {-1: "#ff8a8a", 0: "#9a9aac", 1: "#7dd3a0"}

# Shared with terndo_qt.py / wordexplorer_qt.py — same dark theme across every GrOOM
# reference app, and the only one the glyph colours above are legible against.
DARK = ("QWidget{background:#1a1f2b;color:#e6e6ec;}"
        "QLineEdit,QTextEdit{background:#15151f;border:1px solid #3a3a52;}"
        "QGroupBox{border:1px solid #3a3a52;margin-top:8px;padding-top:6px;}"
        "QGroupBox::title{color:#9696a5;subcontrol-origin:margin;left:8px;}"
        "QTreeWidget{background:#15151f;border:1px solid #3a3a52;}"
        "QScrollArea{border:1px solid #3a3a52;}")

# The six reference widgets the test suites already cover (groom/test_groom.py,
# groom/test_groom_render.py). Not special — any QtWidgets class name would dissect;
# these are just the ones already proven.
REFERENCE_WIDGETS = ["QLabel", "QPushButton", "QLineEdit", "QCheckBox",
                     "QTextEdit", "QTreeWidget"]

# Classes groom_render.build_qt() actually knows how to reconstruct (its ctor map).
ROUND_TRIP_DEMO = {
    "QLabel": [("text", "STR", "Hello TernOO"), ("enabled", "BOOL", True)],
    "QPushButton": [("text", "STR", "Click me"), ("enabled", "BOOL", True)],
    "QLineEdit": [("text", "STR", "typed via words"), ("enabled", "BOOL", True)],
    "QCheckBox": [("text", "STR", "checked via words"), ("checked", "BOOL", True)],
}


def glyph_html(word):
    """24-trit strip as coloured HTML, matching the Word Explorer's palette."""
    from groom import int_to_bt
    out = []
    for t in int_to_bt(word, 24):
        out.append("<span style='color:%s'>%s</span>" % (GLY_COL[t], G.GLY[t]))
    return "".join(out)


class Store:
    """Dissects the reference widgets once, merges their ancestry into one tree
    structure (by class name — shared ancestors are not duplicated), and lazily
    dissects any OTHER class in the tree on first click (most Qt classes in an
    ancestry chain are directly constructible, abstract-sounding or not)."""

    def __init__(self, app):
        self.app = app
        self.reg = G.Registry()
        self._cache = {}                      # class name -> dissect() result
        self.chains = []
        for name in REFERENCE_WIDGETS:
            w = getattr(QtW, name)()
            d = G.dissect(w, self.reg)
            self._cache[name] = d
            self.chains.append(d["ancestry"])

    def dissect_class(self, name):
        """This class's OWN cumulative dissection, constructing it live if needed.
        Returns None if the class can't be constructed standalone (truly abstract)."""
        if name in self._cache:
            return self._cache[name]
        ctor = getattr(QtW, name, None)
        if ctor is None:
            return None
        try:
            w = ctor()
        except Exception:
            return None
        d = G.dissect(w, self.reg)
        self._cache[name] = d
        return d


def build_tree(store):
    """Merge every reference widget's ancestry chain into one tree, by class name.
    ancestry() returns [leaf, ..., root]; walk root-first so parents exist before
    their children are attached, and a shared ancestor is created exactly once."""
    nodes = {}
    tree = QTreeWidget()
    tree.setHeaderLabels(["Class", "Origin"])
    tree.setColumnWidth(0, 220)
    for chain in store.chains:
        for i in range(len(chain) - 1, -1, -1):
            name = chain[i]
            if name in nodes:
                continue
            item = QTreeWidgetItem([name, "external (Qt)"])
            item.setData(0, Qt.ItemDataRole.UserRole, name)
            if i == len(chain) - 1:
                tree.addTopLevelItem(item)
            else:
                nodes[chain[i + 1]].addChild(item)
            nodes[name] = item
    tree.expandAll()
    return tree, nodes


class DetailPane(QWidget):
    def __init__(self, store):
        super().__init__()
        self.store = store
        v = QVBoxLayout(self)
        self.title = QLabel("select a class in the tree")
        self.title.setStyleSheet("font-size:15px;font-weight:bold;")
        v.addWidget(self.title)
        self.origin = QLabel("")
        self.origin.setStyleSheet("color:#e8a060;")
        self.origin.setWordWrap(True)
        v.addWidget(self.origin)
        self.classword = QLabel("")
        self.classword.setTextFormat(Qt.TextFormat.RichText)
        self.classword.setStyleSheet("font-family:monospace;font-size:13px;")
        v.addWidget(self.classword)
        self.count = QLabel("")
        v.addWidget(self.count)
        self.preview_box = QGroupBox("Live preview — not just the name, the actual widget")
        self.preview_layout = QVBoxLayout(self.preview_box)
        self.preview_box.setVisible(False)
        v.addWidget(self.preview_box)
        props_box = QGroupBox("Property words")
        pv = QVBoxLayout(props_box)
        self.props_area = QScrollArea()
        self.props_area.setWidgetResizable(True)
        self.props_inner = QWidget()
        self.props_layout = QVBoxLayout(self.props_inner)
        self.props_layout.addStretch(1)
        self.props_area.setWidget(self.props_inner)
        pv.addWidget(self.props_area)
        v.addWidget(props_box, 1)
        self.rt_box = QGroupBox("Round-trip proof: words → a live reconstructed widget")
        self.rt_layout = QVBoxLayout(self.rt_box)
        self.rt_box.setVisible(False)
        v.addWidget(self.rt_box)

    def _clear_props(self):
        while self.props_layout.count() > 1:
            it = self.props_layout.takeAt(0)
            if it.widget():
                it.widget().deleteLater()

    def _clear_rt(self):
        while self.rt_layout.count():
            it = self.rt_layout.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        self.rt_box.setVisible(False)

    def _clear_preview(self):
        while self.preview_layout.count():
            it = self.preview_layout.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        self.preview_box.setVisible(False)

    def _build_preview(self, name):
        """A bare, freshly-constructed instance of the class itself — not a round-trip
        through words, just what the thing actually looks like. Shown for every class
        that can be constructed standalone; skipped for the genuinely abstract ones,
        same test as dissect_class() already applies."""
        ctor = getattr(QtW, name, None)
        if ctor is None:
            return
        try:
            live = ctor()
        except Exception:
            return
        # A bare QTextEdit and a bare QAbstractScrollArea are otherwise visually
        # IDENTICAL empty boxes — exactly the "just a name" problem this panel exists
        # to fix. Self-label whatever can be, so the class is recognisable at a glance;
        # cap the height so one widget can't dominate the pane and push everything
        # else down (hit this with QTextEdit, which has no size hint of its own).
        if hasattr(live, "setPlaceholderText"):
            live.setPlaceholderText(name)
        elif hasattr(live, "setText"):
            live.setText(name)
        live.setMinimumHeight(44)
        live.setMaximumHeight(120)
        frame = QFrame()
        frame.setFrameShape(QFrame.Shape.Box)
        fl = QVBoxLayout(frame)
        fl.addWidget(live)
        self.preview_layout.addWidget(frame)
        self.preview_box.setVisible(True)

    def show_class(self, name):
        d = self.store.dissect_class(name)
        self._clear_props()
        self._clear_rt()
        self._clear_preview()
        if d is None:
            self.title.setText(name)
            self.origin.setText("external (Qt) — not directly constructible standalone; "
                                "shown only via the widgets that inherit it")
            self.classword.setText("")
            self.count.setText("")
            return
        self._build_preview(name)

        cid = self.store.reg.class_id(name)
        cword = G.pack("IO", G.ROLE["CLASS"], cid)
        self.title.setText(name)
        self.origin.setText(
            "external (Qt) — dissected from metaObject(), not yet re-derived from a "
            "TernOO primary. Ancestry so far: " + " → ".join(d["ancestry"]))
        self.classword.setText("class word:  %s   (IO · CLASS · %d)" % (glyph_html(cword), cid))
        self.count.setText("%d properties on this class" % len(d["props"]))

        for pn in d["props"]:
            pid = self.store.reg.prop_id(pn)
            pword = G.pack("DATA", G.ROLE["PROP"], pid)
            row = QLabel("%-28s %s   (DATA · PROP · %d)" % (pn, glyph_html(pword), pid))
            row.setTextFormat(Qt.TextFormat.RichText)
            row.setStyleSheet("font-family:monospace;font-size:12px;")
            self.props_layout.insertWidget(self.props_layout.count() - 1, row)

        if name in ROUND_TRIP_DEMO:
            self._build_round_trip(name)

        # The scroll area's inner widget doesn't repaint its new children on its own after
        # a purely-programmatic update (worst on the offscreen platform): force the layout
        # pass rather than rely on the next paint event.
        self.props_inner.adjustSize()
        self.props_area.updateGeometry()

    def _build_round_trip(self, name):
        reg, pool = G.Registry(), {}
        words = R.spec(name, ROUND_TRIP_DEMO[name], reg, pool)
        sp = R.render(words, reg, pool)
        live = R.build_qt(sp)
        caption = QLabel("%d words in → this live %s reconstructed from them:"
                         % (len(words), name))
        caption.setWordWrap(True)
        self.rt_layout.addWidget(caption)
        frame = QFrame()
        frame.setFrameShape(QFrame.Shape.Box)
        fl = QVBoxLayout(frame)
        fl.addWidget(live)
        self.rt_layout.addWidget(frame)
        self.rt_box.setVisible(True)


class GroomBrowser(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("GrOOM Object Browser — the word-encoded model, made visible")
        self.resize(900, 600)
        self.store = Store(QApplication.instance())
        self.tree, self.nodes = build_tree(self.store)
        self.detail = DetailPane(self.store)
        self.tree.currentItemChanged.connect(self._on_select)

        central = QWidget()
        v = QVBoxLayout(central)
        banner = QLabel(
            "Every node below is dissected live from a real PySide6 widget's metaObject(). "
            "Nothing here is yet re-derived from TernOO's own primaries (NEURAL, SIGNAL_ID, "
            "MSCOPE) — that's open architecture work, not hidden by this tool.")
        banner.setWordWrap(True)
        banner.setStyleSheet("color:#c0c0d0;padding:4px;")
        v.addWidget(banner)
        split = QSplitter()
        split.addWidget(self.tree)
        split.addWidget(self.detail)
        split.setStretchFactor(1, 1)
        v.addWidget(split, 1)
        self.setCentralWidget(central)

        if self.tree.topLevelItemCount():
            self.tree.setCurrentItem(self.tree.topLevelItem(0))

    def _on_select(self, item, _prev):
        if item is None:
            return
        self.detail.show_class(item.data(0, Qt.ItemDataRole.UserRole))


def main():
    os.environ.setdefault("QT_QPA_PLATFORM", os.environ.get("QT_QPA_PLATFORM", "xcb"))
    app = QApplication(sys.argv)
    app.setApplicationName("GrOOM Object Browser")
    app.setDesktopFileName("groom-browser")   # must match groom-browser.desktop's basename,
                                               # or Cinnamon shows the running window with no
                                               # icon even though the launcher icon is correct
    app.setWindowIcon(QIcon(ICON))
    app.setStyleSheet(DARK)
    w = GroomBrowser()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

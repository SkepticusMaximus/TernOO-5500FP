#!/home/stevo/.venvs/p2pcp/bin/python3
"""GrOOM Object Browser — a navigation tree onto the word-encoded object model.

Ruled 03/12/2026 (CF5's GrOOM-roots memo, g162, both axes adopted by the captain):
classification (IS-A) is intrinsic to the word and has nothing to do with Qt's
inheritance chain. The tree below is Word -> Primary -> Role -> GrOOM class, built
from the actual words dissect() emits (I/O.CLASS, DATA.PROP, MAP.PARENT, ...) — not
from widget.metaObject()'s superclass chain. Qt's own ancestry still exists, but only
as PROVENANCE: a "realised by" note in the detail pane, never tree structure.
Containment (what contains what — Axis B) isn't drawn here; that's a second view, for
when there's a container to show.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
import groom as G
import groom_render as R
from ternoo_theme import apply_theme, theme_colors         # shared across every GrOOM/FlowCode app
from word_display import WordDisplay                      # the pioneer composite (order 4 of 4)

from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QTreeWidget,
                               QTreeWidgetItem, QVBoxLayout, QHBoxLayout, QLabel,
                               QSplitter, QGroupBox, QScrollArea, QFrame)
from PySide6.QtGui import QIcon, QStandardItemModel, QStandardItem
from PySide6.QtCore import Qt
from PySide6 import QtWidgets as QtW

ICON = os.path.join(os.path.dirname(HERE), "tools", "groom-browser.svg")

# Not special — any QtWidgets class name would dissect; these are just the ones
# already proven, plus (captain's order, 05/12) the classes a theme editor is built
# from: QComboBox, QSlider, QSpinBox, QGroupBox, QRadioButton, and the colour-picker
# approach. QColorDialog is the real Qt class, not a stand-in — see PREVIEW_MAX_HEIGHT
# below for why its preview needs more room than the rest.
REFERENCE_WIDGETS = ["QLabel", "QPushButton", "QLineEdit", "QCheckBox",
                     "QTextEdit", "QTreeWidget", "QComboBox", "QSlider", "QSpinBox",
                     "QGroupBox", "QRadioButton", "QColorDialog"]

# A bare instance of these doesn't look like the widget "in use" — captain's order,
# 05/12: previews must carry sample data, not an empty box. Each function mutates the
# just-constructed live widget in place.
def _seed_combo(w):
    w.addItems(["Dark", "Light", "High contrast"])


def _seed_slider(w):
    w.setOrientation(Qt.Orientation.Horizontal)
    w.setRange(0, 100)
    w.setValue(62)


def _seed_spin(w):
    w.setRange(0, 100)
    w.setValue(42)


def _seed_groupbox(w):
    w.setTitle("Appearance")
    lay = QVBoxLayout(w)
    lay.addWidget(QtW.QCheckBox("Match system theme"))


def _seed_radio(w):
    w.setText("Dark")
    w.setChecked(True)


def _seed_tree_widget(w):
    w.setHeaderLabels(["Name", "Status"])
    for row in (("alpha", "ready"), ("beta", "pending"), ("gamma", "done")):
        QTreeWidgetItem(w, list(row))


def _seed_tree_view(w):
    model = QStandardItemModel()
    model.setHorizontalHeaderLabels(["Name", "Status"])
    for row in (("alpha", "ready"), ("beta", "pending"), ("gamma", "done")):
        model.appendRow([QStandardItem(c) for c in row])
    w.setModel(model)


PREVIEW_SEED = {
    "QComboBox": _seed_combo,
    "QSlider": _seed_slider,
    "QSpinBox": _seed_spin,
    "QGroupBox": _seed_groupbox,
    "QRadioButton": _seed_radio,
    "QTreeWidget": _seed_tree_widget,
    "QTreeView": _seed_tree_view,
}

# QColorDialog's own size hint is 522x418 — the usual 120px cap would mangle it into
# something unrecognisable rather than "how it looks in use". Give it real room instead.
# Qt's own dialog layout ends up asserting a bit more than this (410px, observed) rather
# than honouring the cap exactly — checked by rendering, not assumed from the number here.
PREVIEW_MAX_HEIGHT = {"QColorDialog": 320}

# Classes groom_render.build_qt() actually knows how to reconstruct (its ctor map).
ROUND_TRIP_DEMO = {
    "QLabel": [("text", "STR", "Hello TernOO"), ("enabled", "BOOL", True)],
    "QPushButton": [("text", "STR", "Click me"), ("enabled", "BOOL", True)],
    "QLineEdit": [("text", "STR", "typed via words"), ("enabled", "BOOL", True)],
    "QCheckBox": [("text", "STR", "checked via words"), ("checked", "BOOL", True)],
}


class Store:
    """Dissects the reference widgets once (groom.dissect), and lazily dissects any
    OTHER class discovered in their ancestry on first click (most Qt classes are
    directly constructible, abstract-sounding or not). Qt's ancestry chains are kept
    (store.chains) only to seed the full set of known class NAMES — the tree itself
    no longer nests by that chain; see build_tree()."""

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
    """Word -> Primary -> Role -> GrOOM class — classification from the word itself,
    not from Qt's inheritance chain AS THE MODEL'S ROOT — Word/Primary/Role is the
    root, not QObject. CF5's correction, 04/12: that does NOT mean the IS-A edges
    between classes disappear. dissect() emits them as real MAP.PARENT words (a Label
    genuinely is-a Frame), and GrOOM's own words say so — only the ROOT was wrong to
    borrow from Qt, not the edges. So classes nest under the Role node by MAP.PARENT,
    same shape as before CF5's first memo, just one level deeper: a class with no
    known GrOOM parent (today: QObject, the top of every reference chain) hangs
    directly under the Role node; everything else nests under its actual parent.
    A subclass made in the browser later hangs under its base the same way — that's
    the point. Primary/Role nodes are pure grouping — only class leaves carry UserRole
    data, so selecting a group node is a safe no-op rather than a lookup on a name
    that isn't one."""
    tree = QTreeWidget()
    tree.setHeaderLabels(["Class", "Origin"])
    tree.setColumnWidth(0, 220)
    root = QTreeWidgetItem(["Word", ""])
    tree.addTopLevelItem(root)

    # NOT dict.setdefault() here: its default-value argument is a QTreeWidgetItem(...)
    # constructor call, which has the side effect of attaching a new node to the tree —
    # setdefault evaluates that argument EVERY call regardless of whether the key
    # already exists, so it was creating (and attaching) a duplicate node on every
    # single iteration, only throwing the duplicate away afterwards. Caught by printing
    # the actual tree shape rather than trusting the construction logic read correctly.
    nodes, primary_nodes, role_nodes = {}, {}, {}
    for chain in store.chains:
        # ancestry() returns [leaf, ..., root-of-chain]; walk root-first so a shared
        # ancestor's node exists before anything nests under it, and is created once.
        for i in range(len(chain) - 1, -1, -1):
            name = chain[i]
            if name in nodes:
                continue
            cid = store.reg.class_id(name)
            primary, role, _ = G.unpack(G.pack("IO", G.ROLE["CLASS"], cid))
            pnode = primary_nodes.get(primary)
            if pnode is None:
                pnode = QTreeWidgetItem(root, [primary, "primary"])
                primary_nodes[primary] = pnode
            rnode = role_nodes.get((primary, role))
            if rnode is None:
                rnode = QTreeWidgetItem(pnode, [str(role), "role"])
                role_nodes[(primary, role)] = rnode
            item = QTreeWidgetItem([name, "external (Qt)"])
            item.setData(0, Qt.ItemDataRole.UserRole, name)
            if i == len(chain) - 1:
                rnode.addChild(item)              # no known GrOOM parent — files under the Role
            else:
                nodes[chain[i + 1]].addChild(item)   # nests under its real MAP.PARENT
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
        # Theme-aware, not a hardcoded hex: a fixed light-on-dark colour here was
        # invisible the instant the shared theme (g163) picked up the captain's real
        # Paper (Light) choice instead of GrOOM's old always-dark default — caught by
        # actually rendering with his real theme, not assumed from how it looked under
        # the one theme this pane used to be stuck with.
        self.origin.setStyleSheet("color:%s;" % theme_colors()["accent"])
        self.origin.setWordWrap(True)
        v.addWidget(self.origin)
        # The class word, shown with the SAME composite the Word Explorer uses
        # (word_display.WordDisplay, compact strip) — captain's order 4 of 4, 05/12:
        # the pioneer GrOOM-native class, reused here rather than this pane's own
        # glyph-rendering QLabel.
        cw_row = QHBoxLayout()
        self.classword_wd = WordDisplay(value=0, compact=True)
        cw_row.addWidget(self.classword_wd)
        self.classword_label = QLabel("")
        self.classword_label.setStyleSheet("font-family:monospace;font-size:13px;")
        cw_row.addWidget(self.classword_label, 1)
        v.addLayout(cw_row)
        self.count = QLabel("")
        v.addWidget(self.count)
        self.preview_box = QGroupBox("Preview")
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
        self.rt_box = QGroupBox("From its word encoding")
        self.rt_layout = QVBoxLayout(self.rt_box)
        self.rt_box.setVisible(False)
        v.addWidget(self.rt_box)

    def _clear_props(self):
        while self.props_layout.count() > 1:
            it = self.props_layout.takeAt(0)
            widget = it.widget()
            if widget:
                # deleteLater() only SCHEDULES destruction — the widget stays a
                # painted child of props_inner at its last position until that
                # eventually runs. takeAt() alone isn't enough: the layout forgot
                # it, but nothing told Qt to stop drawing it, so switching to a
                # class with no properties still showed the PREVIOUS class's rows,
                # stale, even though props_layout.count() correctly read back to 1.
                # setParent(None) detaches it immediately, synchronously. (Calling
                # it.widget() a second time after reparenting is what raised —
                # grab the reference once, use it twice.)
                widget.setParent(None)
                widget.deleteLater()
        self.props_inner.adjustSize()
        self.props_area.updateGeometry()

    def _clear_rt(self):
        while self.rt_layout.count():
            it = self.rt_layout.takeAt(0)
            widget = it.widget()
            if widget:               # see _clear_props — belt and braces here too
                widget.setParent(None)
                widget.deleteLater()
        self.rt_box.setVisible(False)

    def _clear_preview(self):
        while self.preview_layout.count():
            it = self.preview_layout.takeAt(0)
            widget = it.widget()
            if widget:
                widget.setParent(None)
                widget.deleteLater()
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
        # to fix. Seed real sample content where that matters more than a label (a
        # tree view with no rows, a combo with no items) — captain's order, 05/12:
        # previews must look like the widget in use. Otherwise self-label whatever
        # can be, so the class is recognisable at a glance even with no seed.
        seed = PREVIEW_SEED.get(name)
        if seed is not None:
            seed(live)
        elif hasattr(live, "setPlaceholderText"):
            live.setPlaceholderText(name)
        elif hasattr(live, "setText"):
            live.setText(name)
        live.setMinimumHeight(44)
        live.setMaximumHeight(PREVIEW_MAX_HEIGHT.get(name, 120))
        frame = QFrame()
        frame.setFrameShape(QFrame.Shape.Box)
        fl = QVBoxLayout(frame)
        fl.addWidget(live)
        self.preview_layout.addWidget(frame)
        self.preview_box.setVisible(True)

    def clear(self):
        self._clear_props()
        self._clear_rt()
        self._clear_preview()
        self.title.setText("select a class in the tree")
        self.origin.setText("")
        self.classword_label.setText("")
        self.count.setText("")

    def show_class(self, name):
        d = self.store.dissect_class(name)
        self._clear_props()
        self._clear_rt()
        self._clear_preview()
        if d is None:
            self.title.setText(name)
            self.origin.setText("external (Qt) — not directly constructible standalone; "
                                "shown only via the classes that are realised from it")
            self.classword_label.setText("")
            self.count.setText("")
            return
        self._build_preview(name)

        cid = self.store.reg.class_id(name)
        cword = G.pack("IO", G.ROLE["CLASS"], cid)
        has_parent = len(d["ancestry"]) > 1
        profile = ["I/O·CLASS"]
        if has_parent:
            profile.append("MAP·PARENT")
        if d["props"]:
            profile.append("DATA·PROP")
        self.title.setText(name)
        self.origin.setText(
            "Word families: %s.  Realised by (reference kit): %s"
            % (" · ".join(profile), " → ".join(d["ancestry"])))
        self.classword_wd.set_value(cword)
        self.classword_label.setText("class word   (IO · CLASS · %d)" % cid)
        self.count.setText("%d properties on this class" % len(d["props"]))

        for pn in d["props"]:
            pid = self.store.reg.prop_id(pn)
            pword = G.pack("DATA", G.ROLE["PROP"], pid)
            row = QWidget()
            rl = QHBoxLayout(row)
            rl.setContentsMargins(0, 0, 0, 0)
            name_lbl = QLabel(pn)
            name_lbl.setStyleSheet("font-family:monospace;font-size:12px;")
            name_lbl.setFixedWidth(150)
            rl.addWidget(name_lbl)
            rl.addWidget(WordDisplay(value=pword, compact=True))
            tail = QLabel("(DATA · PROP · %d)" % pid)
            tail.setStyleSheet("font-family:monospace;font-size:12px;")
            rl.addWidget(tail, 1)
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
        caption = QLabel("%d words" % len(words))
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
        self.setWindowTitle("GrOOM Object Browser")
        self.resize(900, 600)
        self.store = Store(QApplication.instance())
        self.tree, self.nodes = build_tree(self.store)
        self.detail = DetailPane(self.store)
        self.tree.currentItemChanged.connect(self._on_select)

        central = QWidget()
        v = QVBoxLayout(central)
        banner = QLabel(
            "This tree is classification: Word → Primary → Role → Class, from each "
            "class's own words — not Qt's inheritance chain. Qt only shows how a class "
            "is realised today; see the detail pane. Containment (what holds what) "
            "isn't shown here yet.")
        banner.setWordWrap(True)
        banner.setStyleSheet("color:%s;padding:4px;" % theme_colors()["muted"])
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
        name = item.data(0, Qt.ItemDataRole.UserRole)
        if name is None:            # a Word/Primary/Role grouping node, not a class
            self.detail.clear()
            return
        self.detail.show_class(name)


def main():
    os.environ.setdefault("QT_QPA_PLATFORM", os.environ.get("QT_QPA_PLATFORM", "xcb"))
    app = QApplication(sys.argv)
    app.setApplicationName("GrOOM Object Browser")
    app.setDesktopFileName("groom-browser")   # must match groom-browser.desktop's basename,
                                               # or Cinnamon shows the running window with no
                                               # icon even though the launcher icon is correct
    app.setWindowIcon(QIcon(ICON))
    apply_theme(app)                          # shared with Tmail/TernDO/Word Explorer (g163)
    w = GroomBrowser()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

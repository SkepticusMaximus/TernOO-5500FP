#!/home/stevo/.venvs/p2pcp/bin/python3
"""WordDisplay — the pioneer GrOOM-native composite (captain's order 4 of 4, 05/12/2026).

The captain's original Tk word-display widget (the pre-ASPLOS Word Format Explorer)
was TernOO's own idea from the start, not a borrowed Qt class: a 24-trit strip, a
primary selector, and a decode panel, kept in sync. It's the first object that
belongs to GrOOM itself rather than to a reference kit's own class tree -- its
IS-A is "a GUI box that groups the three", its "realised by (reference kit)" line
happens to be Qt parts (QGridLayout, QButtonGroup, QTextEdit) today, same as any
other GrOOM class.

Extracted out of the Word Explorer (which used to build these three inline) so the
Word Explorer and the GrOOM browser's class-word / property-word lines are the SAME
widget, not two hand-copies that can drift. Two modes:

  compact=False (the Word Explorer)  -- the full strip + primary selector + decode
  compact=True  (GrOOM browser rows) -- the strip alone, small, no selector/decode

    from word_display import WordDisplay
    wd = WordDisplay(value=0, compact=True)
    wd.set_value(my_word)
"""
import importlib.util
import os

from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
                               QRadioButton, QButtonGroup, QTextEdit, QGroupBox, QFrame)
from PySide6.QtGui import QFont
from PySide6.QtCore import Qt

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)

# Shared word arithmetic (same v03 engine groom.py and wordexplorer_qt.py already
# point at) -- LSB-first underneath, reversed here so this class's own public
# to_trits/from_trits stay MSB-first, matching every caller's expectation.
_v03_spec = importlib.util.spec_from_file_location(
    "ternoo_v03", os.path.join(REPO, "5500fp", "5500fp_ternoo_v03.py"))
_v03 = importlib.util.module_from_spec(_v03_spec)
_v03_spec.loader.exec_module(_v03)


def to_trits(n, w=24):
    return _v03.to_trits(n, w)[::-1]


def from_trits(ts):
    return _v03.from_trits(ts[::-1])


PRIMS = [  # (glyphs, (T23,T22), name, blurb)
    ("−−", (-1, -1), "EXEC", "Executable / control flow."),
    ("−0", (-1, 0), "MAP", "Addressing · references · content-addresses."),
    ("−+", (-1, 1), "DATA", "Literal data · values · flags."),
    ("0−", (0, -1), "NEURAL", "Neural primitives — 9-level ternary weights (±4); "
                              "exceed BitNet {−1,0,+1}."),
    ("00", (0, 0), "I/O", "Input · output · devices · widgets."),
    ("0+", (0, 1), "CRYPTO", "Capability words · identity · grants (TernID)."),
    ("+−", (1, -1), "OPCODE", "Instruction opcodes."),
    ("+0", (1, 0), "OPEN_B", "Open block · reserved-B."),
    ("++", (1, 1), "POOL", "Dynamic allocation · pools."),
]
BYPAIR = {p[1]: p for p in PRIMS}
GLY = {-1: "−", 0: "0", 1: "+"}
COL = {-1: "#ff8a8a", 0: "#9a9aac", 1: "#7dd3a0"}


class WordDisplay(QWidget):
    """The 24-trit strip, always. The primary selector and decode panel only when
    compact=False -- a property-list row wants the strip alone, not a 9-radio
    group and a paragraph of prose repeated 80 times down the pane."""

    def __init__(self, value=0, compact=False, parent=None):
        super().__init__(parent)
        self.compact = compact
        self.trits = to_trits(value)
        self._on_change = None            # optional callback(value), set by the host

        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        self.stripbox = QGridLayout()
        self.stripbox.setHorizontalSpacing(1)
        sb = QWidget()
        sb.setLayout(self.stripbox)
        v.addWidget(sb)

        self.grp = None
        self.radios = []
        self.decode = None
        if not compact:
            seg = QLabel("T23–T22  type        T21–T18  qualifier        T17–T0  payload")
            seg.setStyleSheet("color:#9696a5;")
            seg.setFont(QFont("DejaVu Sans Mono", 9))
            v.addWidget(seg)
            hl = QFrame()
            hl.setFrameShape(QFrame.Shape.HLine)
            v.addWidget(hl)

            body = QHBoxLayout()
            gb = QGroupBox("primary type (click to set)")
            gl = QVBoxLayout(gb)
            self.grp = QButtonGroup(self)
            for i, (g, pair, name, blurb) in enumerate(PRIMS):
                rb = QRadioButton("%s  %s" % (g, name))
                self.grp.addButton(rb, i)
                gl.addWidget(rb)
                self.radios.append(rb)
            self.grp.idClicked.connect(self._from_primary)
            body.addWidget(gb)
            self.decode = QTextEdit()
            self.decode.setReadOnly(True)
            self.decode.setFont(QFont("DejaVu Sans Mono", 10))
            body.addWidget(self.decode, 1)
            v.addLayout(body, 1)

        self._render()

    def value(self):
        return from_trits(self.trits)

    def set_value(self, n):
        self.trits = to_trits(n)
        self._render()
        if self._on_change:
            self._on_change(n)

    def on_change(self, fn):
        """fn(value) called whenever the user picks a new primary (compact=False)."""
        self._on_change = fn

    def _from_primary(self, i):
        self.trits[0], self.trits[1] = PRIMS[i][1]
        self._render()
        if self._on_change:
            self._on_change(self.value())

    def _render(self):
        while self.stripbox.count():
            it = self.stripbox.takeAt(0)
            w = it.widget()
            if w:
                w.setParent(None)      # see groom_browser.py's _clear_* — deleteLater()
                w.deleteLater()        # alone leaves a stale widget painted until it runs
        size = 18 if self.compact else 26
        font_pt = 10 if self.compact else 14
        for idx, t in enumerate(self.trits):
            row = 0
            if not self.compact:
                num = QLabel(str(23 - idx))
                num.setStyleSheet("color:#6a6a7a;")
                num.setFont(QFont("DejaVu Sans Mono", 7))
                num.setAlignment(Qt.AlignmentFlag.AlignCenter)
                self.stripbox.addWidget(num, 0, idx)
                row = 1
            cell = QLabel(GLY[t])
            cell.setStyleSheet("color:%s;background:#15151f;border:1px solid #2a2a3a;" % COL[t])
            cell.setFont(QFont("DejaVu Sans Mono", font_pt))
            cell.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cell.setFixedWidth(size)
            self.stripbox.addWidget(cell, row, idx)

        if self.compact:
            return

        val = self.value()
        pair = (self.trits[0], self.trits[1])
        g, _, name, blurb = BYPAIR.get(pair, ("??", pair, "?", "unknown"))
        for i, (gg, pp, nn, bb) in enumerate(PRIMS):
            if pp == pair:
                self.radios[i].setChecked(True)
        qual = from_trits(self.trits[2:6])
        payload = from_trits(self.trits[6:24])
        self.decode.setHtml(
            "<div style='color:#3fd08f;font-size:15px'>%s &nbsp;"
            "<span style='color:#888'>(%s)</span></div>"
            "<div style='color:#e8c890'>T23,T22 = %s,%s</div>"
            "<p style='color:#cfcfe0'>%s</p>"
            "<div style='color:#9696a5'>qualifier (T21–T18) = "
            "<b style='color:#e6e6ec'>%d</b> of 0..80<br>"
            "payload (T17–T0) = <b style='color:#e6e6ec'>%d</b><br>"
            "word value = <b style='color:#e6e6ec'>%d</b></div>"
            % (name, g, GLY[pair[0]], GLY[pair[1]], blurb, qual, payload, val))

#!/home/stevo/.venvs/p2pcp/bin/python3
"""TernOO · 24-trit Word Format Explorer — PySide6 edition (GrOOM reference app).

Edit the word value or click a primary; the 24-trit strip, the primary selection
and the decode panel all stay in sync. Word = 2 trit PRIMARY · 4 trit QUALIFIER ·
18 trit PAYLOAD.

The strip/selector/decode themselves are groom/word_display.py's WordDisplay —
the pioneer GrOOM-native composite (captain's order 4 of 4, 05/12/2026), also used
by the GrOOM browser's class-word and property-word lines. This file is now just
the app chrome around it: the header, the editable value field, Sample/Zero.
"""
import os
import sys
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.path.insert(0, os.path.join(REPO, "groom"))
from ternoo_theme import apply_theme                       # shared across every GrOOM/FlowCode app
from word_display import WordDisplay

SAMPLE = -31381059609


class WordExplorer(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("TernOO · Word Format Explorer (PySide6)")
        self.resize(720, 560)
        v = QVBoxLayout(self)
        v.setContentsMargins(12, 10, 12, 10)
        v.setSpacing(8)
        hdr = QLabel("TernOO · 24-trit Word Format Explorer")
        hdr.setStyleSheet("color:#3fd08f;font-size:17px;")
        v.addWidget(hdr)
        sub = QLabel("2 + 4 + 18 trits  —  primary · qualifier · payload   (GrOOM reference)")
        sub.setStyleSheet("color:#9696a5;")
        v.addWidget(sub)

        row = QHBoxLayout()
        row.addWidget(QLabel("word ="))
        self.valedit = QLineEdit(str(SAMPLE))
        self.valedit.returnPressed.connect(self._from_value)
        row.addWidget(self.valedit, 1)
        for lbl, fn in (("Sample", lambda: self._set_value(SAMPLE)),
                        ("Zero", lambda: self._set_value(0))):
            b = QPushButton(lbl)
            b.clicked.connect(fn)
            row.addWidget(b)
        v.addLayout(row)

        self.word = WordDisplay(value=SAMPLE, compact=False)
        self.word.on_change(lambda n: self.valedit.setText(str(n)))
        v.addWidget(self.word, 1)

    def _set_value(self, n):
        self.word.set_value(n)
        self.valedit.setText(str(n))

    def _from_value(self):
        try:
            self._set_value(int(self.valedit.text()))
        except ValueError:
            pass


def main():
    app = QApplication(sys.argv)
    apply_theme(app)                                       # shared with Tmail/TernDO/GrOOM Browser (g163)
    w = WordExplorer()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

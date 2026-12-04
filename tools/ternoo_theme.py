#!/usr/bin/env python3
"""ternoo_theme — the one shared theme module.

Captain's order 2 of 4, 05/12/2026 (via CF5): theme code existed separately in
mailbox_qt.py (THEMES/theme_colors/apply_theme, six presets incl. light, settings-
persisted, per-element overrides) and as a single hardcoded DARK stylesheet string,
copy-pasted with small drift across terndo_qt.py, wordexplorer_qt.py and
groom_browser.py. Pulled into one module every app imports, so choosing a theme in
one place changes it everywhere, and a widget selector only has to be gotten right
once. build_qss() is the UNION of what all four apps actually needed — nothing any
of them relied on was dropped in the merge (TernDO/GrOOM's QGroupBox/QScrollArea
rules, Tmail's hover/pressed states and QHeaderView/QScrollBar rules).

Plain Python module for now, per the captain's order — becomes a GrOOM composite
once the class-definition format (V1-V6) is ruled. See g163/g168.

    from ternoo_theme import apply_theme
    apply_theme(app)                 # call once, after QApplication(...)
"""
import json
import os

SETTINGS = os.path.expanduser("~/.config/ternoo/theme.json")

THEMES = {
    "TernOO Dark":   dict(bg="#1a1f2b", surface="#15151f", text="#e6e6ec", muted="#9696a5",
                          accent="#3fd08f", sel="#2e466e", border="#3a3a52", link="#79b8ff"),
    "Paper (Light)": dict(bg="#f3f3ee", surface="#ffffff", text="#20232a", muted="#6b6f7a",
                          accent="#1f9d6b", sel="#d2e4ff", border="#d4d4dd", link="#1a66cc"),
    "Midnight":      dict(bg="#0d1017", surface="#151a24", text="#dbe2ee", muted="#7a8498",
                          accent="#6ea8fe", sel="#213a5c", border="#283040", link="#8fb8ff"),
    "Dusk":          dict(bg="#272230", surface="#322a3b", text="#ece6ef", muted="#a596aa",
                          accent="#e2a862", sel="#463a52", border="#463c52", link="#e2a862"),
    "Solar":         dict(bg="#002b36", surface="#073642", text="#eee8d5", muted="#93a1a1",
                          accent="#2aa198", sel="#0a4a56", border="#0f4b58", link="#268bd2"),
    "High Contrast": dict(bg="#000000", surface="#0b0b0b", text="#ffffff", muted="#c8c8c8",
                          accent="#ffd400", sel="#004a99", border="#555555", link="#66ccff"),
}
DEFAULT_THEME = "TernOO Dark"
COLOR_KEYS = [("Background", "bg"), ("Panels", "surface"), ("Text", "text"),
              ("Accent", "accent"), ("Links", "link")]


def load_settings():
    try:
        return json.load(open(SETTINGS))
    except Exception:
        return {}


def save_settings(s):
    os.makedirs(os.path.dirname(SETTINGS), exist_ok=True)
    json.dump(s, open(SETTINGS, "w"), indent=1)


def theme_colors():
    """Active palette: the chosen preset, with any per-element custom overrides on top."""
    s = load_settings()
    c = dict(THEMES.get(s.get("theme_name", DEFAULT_THEME), THEMES[DEFAULT_THEME]))
    c.update(s.get("theme_custom", {}) or {})
    return c


def set_theme(name, custom=None):
    """Persist a theme choice (+ optional per-element overrides) for every app to see."""
    s = load_settings()
    s["theme_name"] = name
    s["theme_custom"] = custom if custom is not None else {}
    save_settings(s)


def build_qss(c):
    """A full flat/modern stylesheet from the active palette. The union of every
    selector any of the four apps actually relied on — merged here once, rather than
    four slightly-different hand-copies drifting apart."""
    return ("QWidget{background:%(bg)s;color:%(text)s;}"
            "QListWidget,QTextEdit,QLineEdit,QComboBox,QTableWidget,QTreeWidget"
            "{background:%(surface)s;border:1px solid %(border)s;border-radius:4px;}"
            "QListWidget::item:selected,QTableWidget::item:selected,QTreeWidget::item:selected"
            "{background:%(sel)s;color:%(text)s;}"
            "QHeaderView::section{background:%(bg)s;color:%(muted)s;border:none;"
            "border-bottom:1px solid %(border)s;padding:4px;}"
            "QGroupBox{border:1px solid %(border)s;margin-top:8px;padding-top:6px;}"
            "QGroupBox::title{color:%(muted)s;subcontrol-origin:margin;left:8px;}"
            "QScrollArea{border:1px solid %(border)s;}"
            "QPushButton{background:%(sel)s;border:1px solid %(accent)s;border-radius:5px;padding:4px 12px;}"
            "QPushButton:hover{background:%(accent)s;color:%(bg)s;}"
            "QPushButton:pressed{background:%(border)s;}"
            "QMenuBar{background:%(bg)s;} QMenu{background:%(surface)s;border:1px solid %(border)s;}"
            "QMenu::item:selected,QMenuBar::item:selected{background:%(sel)s;}"
            "QScrollBar:vertical{background:%(bg)s;width:11px;margin:0;}"
            "QScrollBar::handle:vertical{background:%(border)s;border-radius:5px;min-height:24px;}"
            "QScrollBar::add-line,QScrollBar::sub-line{height:0;}" % c)


def apply_theme(app):
    app.setStyleSheet(build_qss(theme_colors()))

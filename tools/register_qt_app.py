#!/usr/bin/env python3
"""register_qt_app.py — the standard procedure for a new PySide6 app on this desktop,
so "the icon doesn't show up properly" stops being a thing to ask for after the fact.

The gap this closes: a PySide6 app that only gets a ~/Desktop/*.desktop file LOOKS
installed but isn't. Cinnamon's start menu groups apps through its OWN category file
(~/.config/menus/cinnamon-applications.menu), which only reads .desktop files out of
~/.local/share/applications/ — a Desktop-only shortcut never appears in a category no
matter how correct its Icon= line is. And the RUNNING window only shows the right
taskbar icon if the app itself calls app.setDesktopFileName() to match that .desktop
file's basename — Qt has no way to infer this on its own. Three apps shipped without
either half of this (Word Explorer, TernQR, GrOOM Browser) and hit the identical silent
gap three separate times before it was worth writing down.

Usage:
    tools/register_qt_app.py --id groom-browser --name "GrOOM Object Browser" \\
        --script groom/groom_browser.py --icon tools/groom-browser.svg \\
        --comment "..." --categories Education,Development --menu FlowCode

What it does, idempotently (safe to re-run; never duplicates an entry):
  1. ~/.local/bin/<id>                          — the launch wrapper.
  2. ~/.local/share/applications/<id>.desktop    — the REAL registration Cinnamon reads.
  3. ~/Desktop/<id>.desktop                      — the literal desktop icon, same content.
  4. Inserts <id>.desktop into the named Cinnamon menu category's <Include>/<Layout>
     blocks in ~/.config/menus/cinnamon-applications.menu. Backs the file up first
     (timestamped, alongside its existing .bak-* history), edits ONLY the named
     category's block by exact anchor, and validates the result still parses as XML
     before leaving it in place. --menu is optional; known categories: TernOO, FlowCode.

What it deliberately does NOT do: touch the app's own source. These three lines still
belong in the app's own main(), same as terndo_qt.py and mailbox_qt.py already have:

    app.setApplicationName(<Name>)
    app.setDesktopFileName(<id>)      # must match <id>.desktop's basename exactly
    app.setWindowIcon(QIcon(<icon>))
"""
import argparse
import datetime
import os
import shutil
import sys
import xml.dom.minidom as minidom

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENV_PY = os.path.expanduser("~/.venvs/p2pcp/bin/python3")
LD_PATH = os.path.expanduser("~/.local/lib/ternoo-qt")
BIN_DIR = os.path.expanduser("~/.local/bin")
APPS_DIR = os.path.expanduser("~/.local/share/applications")
DESKTOP_DIR = os.path.expanduser("~/Desktop")
MENU_FILE = os.path.expanduser("~/.config/menus/cinnamon-applications.menu")

# The two category directories already in use; add to this dict as new ones appear.
MENU_UUID = {
    "TernOO": "10c5064f-a81d-11f1-acec-0093379f9200",
    "FlowCode": "b30b52b8-c40d-11f1-9679-0093379f9200",
}


def write_wrapper(app_id, script_path):
    path = os.path.join(BIN_DIR, app_id)
    content = (
        "#!/bin/bash\n"
        'export LD_LIBRARY_PATH="%s:$LD_LIBRARY_PATH"\n'
        'exec %s %s "$@"\n' % (LD_PATH, VENV_PY, script_path))
    os.makedirs(BIN_DIR, exist_ok=True)
    open(path, "w").write(content)
    os.chmod(path, 0o755)
    return path


def desktop_entry(name, comment, exec_path, icon_path, categories):
    return (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=%s\n"
        "Comment=%s\n"
        "Exec=%s\n"
        "Icon=%s\n"
        "Terminal=false\n"
        "Categories=%s;\n"
        "StartupNotify=true\n" % (name, comment, exec_path, icon_path,
                                  ";".join(categories)))


def write_desktop_files(app_id, entry):
    paths = []
    for d in (APPS_DIR, DESKTOP_DIR):
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, app_id + ".desktop")
        open(p, "w").write(entry)
        os.chmod(p, 0o755)
        paths.append(p)
    return paths


def insert_into_menu(app_id, menu_name):
    uuid = MENU_UUID.get(menu_name)
    if uuid is None:
        raise SystemExit("unknown --menu %r (known: %s)" % (menu_name, ", ".join(MENU_UUID)))
    anchor = "alacarte-made-%s" % uuid
    text = open(MENU_FILE).read()

    name_tag = "<Name>%s</Name>" % anchor
    start = text.find(name_tag)
    if start == -1:
        raise SystemExit("menu anchor %r not found in %s" % (anchor, MENU_FILE))
    end = text.find("</Menu>", start)
    if end == -1:
        raise SystemExit("no closing </Menu> found after %r" % anchor)
    block = text[start:end]

    filename_line = "<Filename>%s.desktop</Filename>" % app_id
    if filename_line in block:
        return False, "already present in the %s menu — nothing to do" % menu_name

    def insert_before_close(block, open_tag, close_tag):
        """Insert a new <Filename> line matching a SIBLING line's own indent, right
        before the whitespace-only line that leads into the closing tag — not right
        before the tag's literal text, which swallows that whitespace into the new
        line and leaves the closing tag sitting at column 0. (Caught by actually
        reading the file back after the first version of this function ran.)"""
        tag_start = block.find(open_tag)
        if tag_start == -1:
            return block, False
        tag_close = block.find(close_tag, tag_start)
        if tag_close == -1:
            return block, False
        inner_start = tag_start + len(open_tag)
        inner = block[inner_start:tag_close]
        lines = inner.split("\n")
        indent = "\t\t\t"
        for ln in lines:
            if ln.strip().startswith("<Filename>"):
                indent = ln[:len(ln) - len(ln.lstrip("\t "))]
                break
        tail = lines[-1] if lines else ""
        new_inner = "\n".join(lines[:-1] + [indent + filename_line] + [tail])
        return block[:inner_start] + new_inner + block[tag_close:], True

    block, did_include = insert_before_close(block, "<Include>", "</Include>")
    block, did_layout = insert_before_close(block, "<Layout>", "</Layout>")
    if not did_include:
        raise SystemExit("no <Include> block found under %r — not touching it" % anchor)

    shutil.copy2(MENU_FILE, MENU_FILE + ".bak-cc-%s" % datetime.datetime.now().strftime("%Y%m%d%H%M%S"))
    new_text = text[:start] + block + text[end:]
    try:
        minidom.parseString(new_text)
    except Exception as e:
        raise SystemExit("refusing to write: the edited menu file would not parse as XML (%s)" % e)
    open(MENU_FILE, "w").write(new_text)
    return True, "added to Include%s" % (" + Layout" if did_layout else " (no Layout block present)")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--id", required=True, help="basename for the wrapper + .desktop files")
    ap.add_argument("--name", required=True)
    ap.add_argument("--comment", default="")
    ap.add_argument("--script", required=True, help="path to the app's .py, relative to the repo root")
    ap.add_argument("--icon", required=True, help="path to the icon, relative to the repo root")
    ap.add_argument("--categories", default="Education,Development",
                    help="comma-separated XDG categories")
    ap.add_argument("--menu", choices=sorted(MENU_UUID), default=None,
                    help="also register in this Cinnamon menu category")
    a = ap.parse_args()

    script_path = os.path.join(REPO, a.script)
    icon_path = os.path.join(REPO, a.icon)
    if not os.path.isfile(script_path):
        raise SystemExit("no such script: %s" % script_path)
    if not os.path.isfile(icon_path):
        raise SystemExit("no such icon: %s" % icon_path)

    wrapper = write_wrapper(a.id, script_path)
    entry = desktop_entry(a.name, a.comment, wrapper, icon_path, a.categories.split(","))
    desktop_paths = write_desktop_files(a.id, entry)

    print("wrapper:  %s" % wrapper)
    for p in desktop_paths:
        print("desktop:  %s" % p)

    if a.menu:
        changed, detail = insert_into_menu(a.id, a.menu)
        print("menu:     %s — %s" % (a.menu, detail))

    print("\nStill needed in %s's own main(), if not already there:" % a.script)
    print('    app.setApplicationName(%r)' % a.name)
    print('    app.setDesktopFileName(%r)' % a.id)
    print('    app.setWindowIcon(QIcon(ICON))')


if __name__ == "__main__":
    main()

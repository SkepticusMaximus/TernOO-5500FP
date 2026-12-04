#!/home/stevo/.venvs/p2pcp/bin/python3
"""Headless + OFF-SCREEN proof for terndo_qt.py. Tests on a COPY of the live data
(never touches ~/.config/ternoo/todo.json) and grabs PNGs without a live window."""
import os
import sys
import shutil
import tempfile
import importlib.util

LIVE = os.path.expanduser("~/.config/ternoo/todo.json")
LIVE_TL = os.path.expanduser("~/.config/ternoo/timeline.json")
tmp = tempfile.mkdtemp()
store = os.path.join(tmp, "todo.json")
tline = os.path.join(tmp, "timeline.json")
if os.path.exists(LIVE):
    shutil.copy(LIVE, store)
else:
    # A clean machine (CF5's gate re-run, caught 05/12) has no board at all yet —
    # a small fixture so this suite still proves the app works, not just that the
    # captain's own box happens to have data on it.
    import json
    json.dump({"version": 2, "seq": 2, "items": [
        {"id": "g1", "text": "FIXTURE objective one", "status": "pending", "parent": None,
         "history": [{"ts": "2026-01-01 00:00:00", "status": "pending", "note": "fixture"}],
         "notes": "", "staging": "", "assignees": [], "grants": [], "priority": 0, "area": ""},
        {"id": "g2", "text": "FIXTURE objective two", "status": "progress", "parent": None,
         "history": [{"ts": "2026-01-01 00:00:00", "status": "progress", "note": "fixture"}],
         "notes": "", "staging": "", "assignees": [], "grants": [], "priority": 0, "area": ""},
    ]}, open(store, "w"))
if os.path.exists(LIVE_TL):
    shutil.copy(LIVE_TL, tline)
os.environ["TERNDO_STORE"] = store
os.environ["TERNDO_TLINE"] = tline
os.environ["QT_QPA_PLATFORM"] = "offscreen"          # no live desktop, ever

import os as _os, tempfile as _tf
_shotdir = _os.environ.get("TERNDO_SHOT") or _tf.mkdtemp(prefix="terndo_shots_")
_os.makedirs(_shotdir, exist_ok=True)
SHOT = _shotdir + "/"

spec = importlib.util.spec_from_file_location(
    "terndo_qt", "/home/stevo/dev/SkepticusMaximus/TernOO-5500FP/FlowCode/terndo_qt.py")
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)

ok = True
def chk(n, c, extra=""):
    global ok; ok = ok and bool(c); print(f"{'PASS' if c else 'FAIL'}  {n}  {extra}")

app = M.QApplication([])
M.apply_theme(app)
st = M.Store()
n0 = len(st.db["items"])
chk("loaded live-copy data", n0 >= 1, f"{n0} records")
w = M.TernDO(st)
w.resize(560, 640)
chk("window builds", w.tree.topLevelItemCount() >= 1,
    f"{w.tree.topLevelItemCount()} top-level items")

st.add("HEADLESS-QT objective")
w.refresh()
chk("add", len(st.db["items"]) == n0 + 1)

first = st.db["items"][0]["id"]
tl0 = len(st.tl)
st.cycle(first)
chk("cycle -> progress", st.by_id(first)["status"] == "progress")
chk("status change timelined", len(st.tl) == tl0 + 1)

st.apply_props(first, "renamed via props", "complete", "qt notes here")
it = st.by_id(first)
chk("props: text+status+notes atomic",
    it["text"] == "renamed via props" and it["status"] == "complete"
    and it["notes"] == "qt notes here")
st.undo_last()
chk("undo reverts props", st.by_id(first)["text"] != "renamed via props")

st.undo_last()                                  # undo the cycle too, so the next check starts clean
row0 = w.tree.topLevelItem(0)
before_status = st.by_id(first)["status"]
w._clicked(row0, 1)                             # column 1 = Objective (the title) — read/select only
chk("clicking the title does NOT change status (g169/g171)",
    st.by_id(first)["status"] == before_status)
w._clicked(row0, 2)                             # column 2 = Status — this is the one that cycles
chk("clicking the Status glyph does cycle it",
    st.by_id(first)["status"] != before_status)
st.undo_last()

tgt = st.db["items"][-1]["id"]
before = len(st.db["items"])
st.delete(tgt)
chk("delete", len(st.db["items"]) == before - 1)
st.undo_last()
chk("undo restores deleted", len(st.db["items"]) == before
    and any(x["id"] == tgt for x in st.db["items"]))

# dialogs build (no exec — would block)
pd = M.PropsDialog(st, first, w)
chk("Properties dialog builds",
    pd.text.text() != "" and pd.notes is not None and pd.status.count() == 3)
dd = M.DeleteDialog(st, first, w)
chk("gated delete: button disabled until checked", dd.delbtn.isEnabled() is False)
dd.ok.setChecked(True)
chk("gated delete: enables on check", dd.delbtn.isEnabled() is True)
td = M.TimelineDialog(st, w)
chk("Timeline dialog builds", td is not None)

# g71/g129: refresh() must preserve the selected row (not jump to top)
def _node_by_id(tree, iid):
    root = tree.invisibleRootItem()
    stack = [root.child(i) for i in range(root.childCount())]
    while stack:
        node = stack.pop()
        if node.data(0, M.UID) == iid:
            return node
        for j in range(node.childCount()):
            stack.append(node.child(j))
    return None

def _visible(tree):
    root = tree.invisibleRootItem()
    n, stack = 0, [root.child(i) for i in range(root.childCount())]
    while stack:
        node = stack.pop()
        if not node.isHidden():
            n += 1
        for j in range(node.childCount()):
            stack.append(node.child(j))
    return n

def _total(tree):
    root = tree.invisibleRootItem()
    n, stack = 0, [root.child(i) for i in range(root.childCount())]
    while stack:
        node = stack.pop()
        n += 1
        for j in range(node.childCount()):
            stack.append(node.child(j))
    return n

w.find.clear(); w.refresh(); app.processEvents()
pick = st.db["items"][-1]["id"]
w.tree.setCurrentItem(_node_by_id(w.tree, pick))
chk("selection set", w._sel_id() == pick)
w.refresh()                                           # a rebuild-path action
chk("refresh preserves selection (g71/g129)", w._sel_id() == pick)

# g126: live find/filter over text + notes
st.add("ZZ-UNIQUE-FILTER-TOKEN objective")
w.refresh(); app.processEvents()
tot = _total(w.tree)
w.find.setText("zz-unique-filter-token"); app.processEvents()   # case-insensitive
chk("find narrows to the matching row", _visible(w.tree) == 1, f"{_visible(w.tree)} visible")
w.find.setText("no-such-token-anywhere-xyz"); app.processEvents()
chk("find with no match shows nothing", _visible(w.tree) == 0)
w.find.clear(); app.processEvents()
chk("clearing find restores all rows", _visible(w.tree) == tot, f"{_visible(w.tree)}/{tot}")

# find also matches the notes field
note_id = st.db["items"][0]["id"]
st.apply_props(note_id, st.by_id(note_id)["text"], st.by_id(note_id)["status"],
               "needle-in-the-notes-haystack")
w.refresh(); app.processEvents()
w.find.setText("needle-in-the-notes"); app.processEvents()
chk("find matches notes, not just title", _visible(w.tree) >= 1, f"{_visible(w.tree)} visible")
w.find.clear(); app.processEvents()

# OFF-SCREEN grabs (render to pixmap, no window shown)
w.show(); app.processEvents()
main_png = SHOT + "qt_terndo_main.png"
w.grab().save(main_png)
pd.show(); app.processEvents()
props_png = SHOT + "qt_terndo_props.png"
pd.grab().save(props_png)
chk("grabbed main PNG", os.path.getsize(main_png) > 2000, main_png)
chk("grabbed props PNG", os.path.getsize(props_png) > 2000, props_png)

# --- id high-water mark: a lagging seq must never mint a duplicate id ---------
# Regression for 02/12/2026: disk carried seq=154 with a live g155, so the next add
# would have handed out a second g155 — straight over an existing task. The merge
# that exists to protect externally-added items was what lost them.
import json

chk("_high_water clears the real ids, not just seq", M._high_water(154, [{"id": "g155"}]) == 155)
chk("_high_water survives non-numeric ids", M._high_water(3, [{"id": "x"}, {"id": "g9"}]) == 9)

lag = os.path.join(tmp, "lagging.json")
json.dump({"version": 2, "seq": 1,
           "items": [{"id": "g1", "text": "a"}, {"id": "g7", "text": "b"}]},
          open(lag, "w"))
_prev = os.environ["TERNDO_STORE"]
os.environ["TERNDO_STORE"] = lag
M.STORE = lag
st2 = M.Store()
new_id = st2.new_item("minted against a lagging seq")
ids2 = [i["id"] for i in st2.db["items"]]
chk("new id clears every existing id", new_id == "g8", new_id)
chk("no duplicate ids after the add", len(ids2) == len(set(ids2)), str(ids2))

# and again through the external-merge path, where the bug actually bit
st3 = M.Store()
st3.db["items"] = [i for i in st3.db["items"] if i["id"] != "g7"]   # GUI hasn't seen g7
st3.db["seq"] = 1
st3._merge_external()                                               # folds g7 back in
merged_id = st3.new_item("minted right after an external merge")
ids3 = [i["id"] for i in st3.db["items"]]
chk("merge raises the water mark past folded-in ids", merged_id == "g8", merged_id)
chk("no duplicate ids after merge+add", len(ids3) == len(set(ids3)), str(ids3))

os.environ["TERNDO_STORE"] = _prev
M.STORE = _prev

# confirm the LIVE file is untouched
if os.path.exists(LIVE):
    live_n = len(json.load(open(LIVE))["items"])
    chk("LIVE todo.json untouched", live_n == n0, f"live has {live_n}")
else:
    chk("no live todo.json to begin with — vacuously untouched (fixture board was used)",
        True)

print("\n=== TERNDO-QT:", "PASS ✅ ===" if ok else "FAIL ❌ ===")
sys.exit(0 if ok else 1)

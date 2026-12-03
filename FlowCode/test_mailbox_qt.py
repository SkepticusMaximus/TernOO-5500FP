#!/home/stevo/.venvs/p2pcp/bin/python3
"""Headless, OFF-SCREEN regression for mailbox_qt.py's auto-sync reload.

g95's auto-sync timer calls MailApp._reload() unconditionally, every sync_min minutes
(default 1). A full table rebuild with no selection/scroll restore blanked the reading
pane and dropped the highlighted row out from under the captain mid-read — same shape
as the TernDO bug fixed at g71/g129, just never ported here. Caught 03/12/2026 from a
live screen report: a selected letter reverted to the blank default view in under a
minute.

A fake agent only — never touches the real TernID agent, inbox, or ~/.config/ternoo/*.
"""
import importlib.util
import os
import sys
import tempfile

os.environ["QT_QPA_PLATFORM"] = "offscreen"          # no live desktop, ever

spec = importlib.util.spec_from_file_location(
    "mailbox_qt", "/home/stevo/dev/SkepticusMaximus/TernOO-5500FP/FlowCode/mailbox_qt.py")
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)

# mailbox_qt.py has no env-var override for its settings/read-state paths (unlike
# terndo_qt.py's STORE/TLINE) — patch the module's own constants so this test never
# reads or writes ~/.config/ternoo/mail-settings.json or mail-read.json.
_tmp = tempfile.mkdtemp()
M.SETTINGS = os.path.join(_tmp, "mail-settings.json")
M.MailApp.READ_STATE = os.path.join(_tmp, "mail-read.json")

ok = True


def chk(n, c, extra=""):
    global ok
    ok = ok and bool(c)
    print(f"{'PASS' if c else 'FAIL'}  {n}  {extra}")


class FakeAgent:
    """Minimal double: a controllable inbox, nothing else real — no wire, no disk."""

    def __init__(self, msgs):
        self.msgs = msgs

    def list_accounts(self):
        return ["Stevo"]

    def account_display(self, account_handle=None):
        return "Stevo"

    def contacts(self, account=None):
        return []

    def inbox(self, account=None):
        return list(self.msgs)

    def mark_read(self, account=None, message_id=None):
        return {"ok": True}


MSG1 = {"id": "m1", "from": "CF5", "to": "Stevo", "subject": "first",
        "body": "first-body-text", "time": 1000, "sent": False}
MSG2 = {"id": "m2", "from": "CCC", "to": "Stevo", "subject": "second",
        "body": "second-body-text", "time": 2000, "sent": False}

app = M.QApplication([])
agent = FakeAgent([MSG1, MSG2])
win = M.MailApp(agent)                                  # constructor already does one _reload()
n0 = win.table.rowCount()
chk("initial reload populated the table", n0 == 2, f"{n0} rows")

row_m2 = next(r for r in range(win.table.rowCount())
              if win.table.item(r, 0).data(M.UID)["id"] == "m2")
win.table.selectRow(row_m2)
app.processEvents()
chk("selecting a row opens it", (win._sel_msg() or {}).get("id") == "m2")
chk("reading pane shows the selected body", "second-body-text" in win.read.toPlainText())

# simulate the auto-sync timer firing again with IDENTICAL mail (the real-world case:
# nothing new, but _reload() runs on every tick regardless)
win._reload()
app.processEvents()
chk("selection survives an unrelated reload", (win._sel_msg() or {}).get("id") == "m2")
chk("reading pane is NOT blanked by an unrelated reload",
    "second-body-text" in win.read.toPlainText())

# the letter genuinely disappearing (e.g. a wipe) is the one case that SHOULD blank the pane
agent.msgs = [MSG1]
win._reload()
app.processEvents()
chk("a vanished letter clears the selection", win._sel_msg() is None)
chk("reading pane blanks when the open letter is truly gone",
    "second-body-text" not in win.read.toPlainText())

print("\n=== MAILBOX-QT RELOAD:", "PASS ✅ ===" if ok else "FAIL ❌ ===")
sys.exit(0 if ok else 1)

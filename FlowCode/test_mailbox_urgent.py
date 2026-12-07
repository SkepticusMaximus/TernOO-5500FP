#!/home/stevo/.venvs/p2pcp/bin/python3
"""Headless, OFF-SCREEN regression for mailbox_qt.py's g152 urgent-mail handling.

g152 (commit ae04d9d, 01-12-2026) added urgent-mail styling and sort, but shipped
with no test coverage at all -- the feature existed only as code + comments, never
verified. This closes that gap: confirms an urgent letter actually outranks a
newer non-urgent one in sort order, gets the red-dot subject marker, and is
counted in the status bar's URGENT indicator.

A fake agent only -- never touches the real TernID agent, inbox, or ~/.config/ternoo/*.
"""
import importlib.util
import os
import sys
import tempfile

os.environ["QT_QPA_PLATFORM"] = "offscreen"

spec = importlib.util.spec_from_file_location(
    "mailbox_qt", "/home/stevo/dev/SkepticusMaximus/TernOO-5500FP/FlowCode/mailbox_qt.py")
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)

_tmp = tempfile.mkdtemp()
M.SETTINGS = os.path.join(_tmp, "mail-settings.json")
M.MailApp.READ_STATE = os.path.join(_tmp, "mail-read.json")

ok = True


def chk(n, c, extra=""):
    global ok
    ok = ok and bool(c)
    print(f"{'PASS' if c else 'FAIL'}  {n}  {extra}")


class FakeAgent:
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


# OLDER but urgent, vs NEWER but ordinary -- urgency must win the sort regardless of date.
OLD_URGENT = {"id": "old-urgent", "from": "CF5", "to": "Stevo", "subject": "old but urgent",
              "body": "x", "time": 1000, "sent": False, "urgent": True}
NEW_PLAIN = {"id": "new-plain", "from": "CCC", "to": "Stevo", "subject": "new but ordinary",
             "body": "x", "time": 9000, "sent": False}

app = M.QApplication([])
agent = FakeAgent([OLD_URGENT, NEW_PLAIN])
win = M.MailApp(agent)
app.processEvents()

top_msg = win.table.item(0, 0).data(M.UID)
chk("an urgent letter sorts above a newer non-urgent one",
    top_msg.get("id") == "old-urgent", f"top row id={top_msg.get('id')}")

subj_cell = win.table.item(0, 3)
chk("the urgent row's subject gets the red-dot marker",
    subj_cell.text().startswith("●"), subj_cell.text())
chk("the urgent row's foreground is actually red (not left default)",
    subj_cell.foreground().color().name() == "#e5484d", subj_cell.foreground().color().name())

chk("status bar reports the URGENT count",
    "1 URGENT" in win.status.text(), win.status.text())

# the non-urgent row should carry none of this styling
other_cell = win.table.item(1, 3)
chk("the non-urgent row is untouched",
    not other_cell.text().startswith("●") and
    other_cell.foreground().color().name() != "#e5484d",
    other_cell.text())

print("\n=== MAILBOX-QT URGENT (g152):", "PASS ✅ ===" if ok else "FAIL ❌ ===")
sys.exit(0 if ok else 1)

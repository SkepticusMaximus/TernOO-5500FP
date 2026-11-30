#!/usr/bin/env python3
"""hread — read this seat's hermetic inbox with its own key. The other half of a sovereign seat:
hsend speaks, hread listens. For a crew seat, TERNOO_WIRE points at the crew inbox mirror
(/opt/ternoo/inbox) the bridge keeps fresh; hread opens the envelopes addressed to this seat.

  hread.py                 latest 10 incoming (from · subject)
  hread.py -n 3 --body     latest 3, with the text
  hread.py --from CF5      only letters from CF5
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from keyholder import Keyholder
from hermetic_mailbox import HermeticMailbox

KEYFILE = os.path.expanduser(os.environ.get("TERNOO_KEY", "~/.config/ternoo/keys/seat.key"))
WIRE = os.path.expanduser(os.environ.get("TERNOO_WIRE", "~/.local/state/ternoo/wire"))


def main(argv=None):
    ap = argparse.ArgumentParser(description="read this seat's hermetic inbox")
    ap.add_argument("-n", type=int, default=10, help="show the latest N incoming")
    ap.add_argument("--from", dest="frm", help="only letters from this display name")
    ap.add_argument("--body", action="store_true", help="include the body text")
    a = ap.parse_args(argv)

    kh = Keyholder.load(KEYFILE)
    mbx = HermeticMailbox(kh, WIRE)
    msgs = [m for m in mbx.inbox() if not m.get("sent")]      # incoming only, not our own Sent copies
    if a.frm:
        msgs = [m for m in msgs if m.get("from") == a.frm]
    msgs = sorted(msgs, key=lambda m: m.get("time") or 0, reverse=True)[:a.n]
    for m in msgs:
        flag = "" if m.get("verified") else "  (UNVERIFIED sender)"
        print("--- from %s%s" % (m.get("from"), flag))
        print("    subject: %s" % m.get("subject"))
        if a.body:
            print(m.get("body"))
    print("--- %d incoming letter(s) for %s" % (len(msgs), kh.display))


if __name__ == "__main__":
    main()

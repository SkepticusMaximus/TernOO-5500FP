#!/usr/bin/env python3
"""crew_bridge — the side-feed between the crew mail area (/opt/ternoo) and the captain's own
hermetic mailbox. Run by the CAPTAIN's user (the only account that can see both sides).

It does NOT touch the carrier (hermetic_syncd) and NEVER modifies the captain's existing mail.
It only feeds the carrier's spool and takes a read-only copy of the wire:

  OUT  /opt/ternoo/spool/{pool,directory}/*   ->  ~/.config/ternoo/mail-spool/{pool,directory}/
       (MOVE — a walled-off seat's sealed sends; the carrier then pushes them exactly as it
        pushes the captain's own)
  IN   ~/.local/state/ternoo/wire/{pool,directory}/*  ->  /opt/ternoo/inbox/{pool,directory}/
       (COPY — read-only, so the clone is never disturbed; lets a crew seat resolve cards and
        open the envelopes addressed to it)

Sealed bytes only; holds no key, reads no plaintext. Idempotent; safe on a timer.
"""
import glob
import os
import shutil

CREW = "/opt/ternoo"
SPOOL = os.path.expanduser("~/.config/ternoo/mail-spool")
CLONE = os.path.expanduser("~/.local/state/ternoo/wire")
_SEALED = (".age", ".card")


def _drain_out():
    """MOVE crew sends into the captain's spool for the carrier to push."""
    n = 0
    for sub in ("directory", "pool"):
        src, dst = os.path.join(CREW, "spool", sub), os.path.join(SPOOL, sub)
        if not os.path.isdir(src):
            continue
        os.makedirs(dst, exist_ok=True)
        for f in glob.glob(os.path.join(src, "*")):
            if f.endswith(_SEALED):
                shutil.move(f, os.path.join(dst, os.path.basename(f)))
                n += 1
    return n


def _mirror_in():
    """COPY new wire envelopes/cards into the crew inbox. Never touches the clone."""
    n = 0
    for sub in ("directory", "pool"):
        src, dst = os.path.join(CLONE, sub), os.path.join(CREW, "inbox", sub)
        if not os.path.isdir(src):
            continue
        os.makedirs(dst, exist_ok=True)
        have = set(os.listdir(dst))
        for f in glob.glob(os.path.join(src, "*")):
            b = os.path.basename(f)
            if b.endswith(_SEALED) and b not in have:
                shutil.copy2(f, os.path.join(dst, b))
                n += 1
    return n


def run():
    """One pass. Never raises — the bridge must not disrupt the captain's mail path."""
    out = {"out": 0, "in": 0}
    try:
        out["out"] = _drain_out()
    except Exception as e:
        out["out_err"] = str(e)[:80]
    try:
        out["in"] = _mirror_in()
    except Exception as e:
        out["in_err"] = str(e)[:80]
    return out


if __name__ == "__main__":
    print(run())

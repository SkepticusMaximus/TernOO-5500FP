#!/usr/bin/env python3
"""The hold list — a local, per-seat set of message ids kept off ordinary mail listings.

A held letter's subject still appears, marked [HOLD], but its body is never printed in a
bulk listing or in alarm/debug output. The body is only ever shown when that one id is
opened on purpose. Letters can be marked held two ways:

  sealed   — the sender set extra={"hold": True} when sealing (hermetic_mailbox.py)
  local    — this seat lists the id in its own hold.txt, independent of what was sealed

One id per line; blank lines and lines starting with '#' are ignored. Local only — never
synced, never sealed, never leaves this seat.
"""
import os

HOLD_FILE = os.path.expanduser(os.environ.get("TERNOO_HOLD", "~/.config/ternoo/hold.txt"))


def load_hold(path=None):
    # path=None reads the CURRENT module-level HOLD_FILE, not whatever it was at import time —
    # a frozen default would ignore a test (or a later TERNOO_HOLD-style override) that changes it.
    path = path if path is not None else HOLD_FILE
    try:
        lines = open(path).read().splitlines()
    except Exception:
        return set()
    return {ln.strip() for ln in lines if ln.strip() and not ln.strip().startswith("#")}


def is_held(message_id, path=None):
    return message_id in load_hold(path)


def add_hold(message_id, path=None):
    path = path if path is not None else HOLD_FILE
    ids = load_hold(path)
    if message_id in ids:
        return ids
    ids.add(message_id)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a") as f:
        f.write(message_id + "\n")
    return ids

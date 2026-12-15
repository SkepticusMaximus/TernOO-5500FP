#!/usr/bin/env python3
"""re-pin-seat — the one-command cross-trust re-pin (CF5 Identity-Mail-Audit-Plan.md, S5B).

    sudo /opt/ternoo/bin/re-pin-seat <SEAT> "<FINGERPRINT>"
    sudo /opt/ternoo/bin/re-pin-seat <SEAT>                 # look up only, writes nothing

Refuses to write unless the computed fingerprint of <SEAT>'s current live card on the wire
exactly matches the fingerprint the captain typed out of band — the TOFU check, folded into
one command so a wrong or forged card can never be pinned and no second round-trip is needed.

Updates every LOCAL seat's real pins.json at once (root can write them all) — the exact gap
that cost an hour on 15/12/2026: a per-seat hunt where one seat's trust file got missed or the
wrong file got edited. One run here means no seat is left trusting a dead key by omission.

Writes no secret, prints no key — only AIDs and fingerprints, which are public by design.
Logs every change (seat, old fingerprint, new fingerprint, files touched) so "how is this seat
pinned" is answerable by reading a log, not by re-deriving it from a chat transcript.
"""
import argparse
import datetime
import glob
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import keyholder as K                                   # noqa: F401 (imported for parity/availability)
from hermetic_wire import Wire
from ternid_pins import fingerprint, normalize_name

WIRE = os.environ.get("TERNOO_WIRE_CLONE", os.path.expanduser("~stevo/.local/state/ternoo/wire"))
# This tool runs as root (sudo), which has no GitHub credentials of its own -- root's git
# config/credential cache is a different environment entirely from the captain's own
# account. A plain `git pull` as root falls back to an interactive username/password
# prompt (found 16/12/2026, running the real tool for the first time). Empty string =
# don't drop privilege (for tests, where the fake wire repo has no remote to begin with).
WIRE_PULL_USER = os.environ.get("TERNOO_WIRE_PULL_USER", "stevo")
# every LOCAL seat's real trust store — root can read/write any of them regardless of owner
PINS_GLOB = os.environ.get("TERNOO_PINS_GLOB", "/home/ternid-*/.config/ternoo/keys/pins.json")
LOG = os.environ.get("TERNOO_REPIN_LOG", "/opt/ternoo/re-pin-seat.log")


def _norm_fp(s):
    return s.strip().lower().replace(" ", "")


def pull_wire(wire_path, pull_user=None):
    """git pull the wire clone, as pull_user if given (so root borrows the captain's own
    cached credentials instead of hitting an interactive username/password prompt that
    root's own, credential-less git config would otherwise fall back to)."""
    cmd = ["git", "-C", wire_path, "pull", "--quiet", "--no-edit", "--no-rebase"]
    if pull_user:
        cmd = ["sudo", "-u", pull_user] + cmd
    subprocess.run(cmd, capture_output=True, text=True)


def find_card(wire, seat):
    """The live (non-retired) card currently published for this display name, or None.
    More than one live card sharing the name is itself a finding — refuse rather than guess
    which one is real; that's a wire problem to fix by hand, not a one-command job."""
    name = normalize_name(seat)
    matches = [c for c in wire.directory().values()
               if normalize_name(c.get("display", "")) == name]
    if len(matches) > 1:
        raise SystemExit(f"refusing: {len(matches)} live cards claim display name {seat!r} "
                          "— that's ambiguous, not a one-command job. Fix the wire first.")
    return matches[0] if matches else None


def update_pins(seat, new_aid, pins_glob=None):
    """Write seat -> new_aid into every local seat's real pins.json. Idempotent: a file
    already correct is left untouched (and not logged). Returns [(path, old_aid_or_None), ...]
    for files actually changed, preserving each file's existing owner/mode.

    pins_glob defaults to the module-level PINS_GLOB read at CALL time, not def time -- a
    bare `pins_glob=PINS_GLOB` default would freeze whatever PINS_GLOB was when this module
    was first imported, silently ignoring any later override (a real bug caught by this
    tool's own test suite, not a hypothetical one)."""
    if pins_glob is None:
        pins_glob = PINS_GLOB
    touched = []
    for path in sorted(glob.glob(pins_glob)):
        try:
            d = json.load(open(path))
        except Exception:
            d = {}
        old = d.get(seat)
        if old == new_aid:
            continue
        d[seat] = new_aid
        st = os.stat(path)
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path))
        with os.fdopen(fd, "w") as f:
            json.dump(d, f, indent=1, sort_keys=True)
        os.chown(tmp, st.st_uid, st.st_gid)             # stays owned by the seat, not root
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
        touched.append((path, old))
    return touched


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("seat", help="display name, e.g. CF5")
    ap.add_argument("fingerprint", nargs="?", default=None,
                    help="the 80-bit fingerprint the seat reported out of band; "
                         "omit to just look up the current card, writes nothing")
    args = ap.parse_args(argv)

    w = Wire(WIRE)
    pull_wire(WIRE, WIRE_PULL_USER)                          # never act on a possibly-stale clone
    card = find_card(w, args.seat)
    if card is None:
        raise SystemExit(f"no live card on the wire for {args.seat!r}")
    fp = fingerprint(card["aid"])

    if args.fingerprint is None:
        print(f"{args.seat}'s current card fingerprint: {fp}")
        print("Re-run with that fingerprint (quoted) to actually pin it. Nothing written.")
        return 0

    if _norm_fp(args.fingerprint) != _norm_fp(fp):
        raise SystemExit(f"REFUSED: typed fingerprint does not match the wire's card for "
                         f"{args.seat!r} ({fp}). Nothing written — confirm the fingerprint "
                         f"with the seat out of band before retrying.")

    touched = update_pins(args.seat, card["aid"])
    ts = datetime.datetime.now().isoformat(timespec="seconds")
    if touched:
        with open(LOG, "a") as f:
            for path, old in touched:
                old_fp = fingerprint(old) if old else "(none)"
                f.write(f"{ts}  {args.seat}  {old_fp} -> {fp}  {path}\n")
        print(f"Pinned {args.seat} -> {fp} in {len(touched)} file(s):")
        for path, _ in touched:
            print(f"  {path}")
    else:
        print(f"{args.seat} was already pinned to this card everywhere. Nothing to do.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

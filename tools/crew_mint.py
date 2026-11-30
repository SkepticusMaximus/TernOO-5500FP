#!/usr/bin/env python3
"""crew_mint — a crew agent seat mints its OWN fresh key and publishes its card, entirely from its
own walled environment. Run AS the seat's user (e.g. `sudo -u ternid-cc …`).

  fresh keypair  ->  this user's keystore (0600 in the 0700 dir; the private key never leaves)
  signed card    ->  the crew spool/directory, so the bridge + carrier put it on the wire

It generates its own secret (B2 — no seed, no human chooses or derives the key), git-pushes
nothing, and reads no one else's key. Idempotent: an existing key is kept and its card re-published.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import keyholder as K
from ternid_pins import fingerprint

SEAT = os.environ.get("TERNOO_SEAT", "CC")
KEYS = os.path.expanduser(os.environ.get("TERNOO_KEYS", "~/.config/ternoo/keys"))
SPOOL = os.path.expanduser(os.environ.get("TERNOO_SPOOL", "/opt/ternoo/spool"))


def mint(keyfile=None, spool=SPOOL, seat=SEAT):
    keyfile = keyfile or os.path.join(KEYS, "seat.key")
    os.makedirs(os.path.dirname(keyfile), mode=0o700, exist_ok=True)
    fresh = not os.path.exists(keyfile)
    if fresh:
        kh = K.Keyholder(seat)                       # fresh secret — B2
        kh.save(keyfile)                             # unwrapped: an agent key, not the captain's
        try:
            os.chmod(keyfile, 0o600)
        except OSError:
            pass
    else:
        kh = K.Keyholder.load(keyfile)
    d = os.path.join(spool, "directory")
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, kh.aid + ".card"), "w").write(json.dumps(kh.card(), sort_keys=True))
    return kh, fresh


def main():
    kh, fresh = mint()
    print(("minted a FRESH key for %s" if fresh else "key already present for %s") % kh.display)
    print("  AID:          %s" % kh.aid)
    print("  fingerprint:  %s    <- the captain pins THIS to vouch for the seat" % fingerprint(kh.aid))
    print("  card dropped in %s/directory — the bridge + carrier put it on the wire." % SPOOL)


if __name__ == "__main__":
    main()

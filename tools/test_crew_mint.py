#!/usr/bin/env python3
"""Tests for crew_mint — a crew seat minting its own fresh key + publishing its card.

    ~/.venvs/p2pcp/bin/python3 -m unittest tools.test_crew_mint
"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import keyholder as K
from crew_mint import mint


class CrewMint(unittest.TestCase):
    def test_fresh_mint_writes_0600_key_and_valid_card(self):
        tmp = tempfile.mkdtemp()
        keyfile = os.path.join(tmp, "keys", "seat.key")
        spool = os.path.join(tmp, "spool")
        kh, fresh = mint(keyfile=keyfile, spool=spool, seat="CC")
        self.assertTrue(fresh)
        self.assertTrue(os.path.exists(keyfile))
        self.assertEqual(os.stat(keyfile).st_mode & 0o777, 0o600)     # private key locked down
        card = os.path.join(spool, "directory", kh.aid + ".card")
        self.assertTrue(os.path.exists(card))                         # card dropped for the bridge
        c = json.load(open(card))
        self.assertEqual(c["aid"], kh.aid)
        self.assertEqual(c["display"], "CC")
        self.assertTrue(K.verify_card(c))                             # a valid signed card

    def test_idempotent_keeps_the_same_key(self):
        tmp = tempfile.mkdtemp()
        keyfile = os.path.join(tmp, "keys", "seat.key")
        spool = os.path.join(tmp, "spool")
        kh1, f1 = mint(keyfile=keyfile, spool=spool)
        kh2, f2 = mint(keyfile=keyfile, spool=spool)
        self.assertTrue(f1)
        self.assertFalse(f2)
        self.assertEqual(kh1.aid, kh2.aid)                           # not re-minted, just re-published


if __name__ == "__main__":
    unittest.main(verbosity=2)

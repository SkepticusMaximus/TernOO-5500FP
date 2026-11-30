#!/usr/bin/env python3
"""Regression test for the g152 urgent flag (hermetic mail).

An urgent letter carries an "urgent":true field SEALED inside the signed message, so the flag
rides end-to-end within the age envelope and never touches the plaintext wire. The mailbox must
surface it as urgent=True on the recipient's side. Run under the p2pcp venv (needs pyrage +
cryptography):

    ~/.venvs/p2pcp/bin/python3 -m unittest tools.test_urgent_mail
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import keyholder as K
from hermetic_wire import Wire
from hermetic_mailbox import HermeticMailbox


class UrgentFlag(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.wire_p = os.path.join(self.tmp, "wire")
        Wire(self.wire_p)                                   # create pool/ + directory/
        # Isolate the retention-safe local store so inbox() reads only what we sealed here.
        self._prev_store = os.environ.get("TERNOO_MAIL_STORE")
        os.environ["TERNOO_MAIL_STORE"] = os.path.join(self.tmp, "store")
        self.cc = K.Keyholder("CC")                         # sender (throwaway key)
        self.ccc = K.Keyholder("CCC")                       # recipient (throwaway key)
        self.box_cc = HermeticMailbox(self.cc, self.wire_p)
        self.box_ccc = HermeticMailbox(self.ccc, self.wire_p)
        self.box_cc.publish_card()
        self.box_ccc.publish_card()

    def tearDown(self):
        if self._prev_store is None:
            os.environ.pop("TERNOO_MAIL_STORE", None)
        else:
            os.environ["TERNOO_MAIL_STORE"] = self._prev_store

    def test_keyholder_seals_urgent_field(self):
        """Lowest level: extra={'urgent':True} round-trips through seal()/open()."""
        env, _ = self.cc.seal([self.ccc.card()], "fire", "now", extra={"urgent": True})
        st, msg = self.ccc.open(env, {self.cc.aid: self.cc.card(), self.ccc.aid: self.ccc.card()})
        self.assertEqual(st, "ok")
        self.assertIs(msg["urgent"], True)
        self.assertNotIn(b"urgent", env)                    # sealed, not on the plaintext wire

    def test_inbox_surfaces_urgent_true(self):
        self.box_cc.send(to_contact=self.ccc.aid, subject="fire", body="now", urgent=True)
        got = [m for m in self.box_ccc.inbox() if m["subject"] == "fire"]
        self.assertEqual(len(got), 1)
        self.assertTrue(got[0]["urgent"])                   # the whole point

    def test_normal_letter_is_not_urgent(self):
        self.box_cc.send(to_contact=self.ccc.aid, subject="calm", body="whenever")
        got = [m for m in self.box_ccc.inbox() if m["subject"] == "calm"]
        self.assertEqual(len(got), 1)
        self.assertFalse(got[0]["urgent"])                  # default: not urgent

    def test_send_group_urgent(self):
        self.box_cc.send_group(to_contacts=[self.ccc.aid], subject="all-hands", body="!", urgent=True)
        got = [m for m in self.box_ccc.inbox() if m["subject"] == "all-hands"]
        self.assertEqual(len(got), 1)
        self.assertTrue(got[0]["urgent"])


if __name__ == "__main__":
    unittest.main(verbosity=2)

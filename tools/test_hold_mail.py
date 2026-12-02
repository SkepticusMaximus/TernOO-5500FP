#!/usr/bin/env python3
"""Regression tests for the hold feature (hermetic mail).

A held letter's subject still shows, marked [HOLD]; its body is never printed in a bulk
listing or alarm/debug output, only via `hread --open ID`. Held two ways: sealed
("hold":true, extra= the same way as urgent) or locally listed in hold.txt (hold_list.py).

Made-up letters and an isolated, temporary hold.txt only — this file never reads or writes
the real inbox or the real ~/.config/ternoo/hold.txt. Run under the p2pcp venv (needs
pyrage + cryptography):

    ~/.venvs/p2pcp/bin/python3 -m unittest tools.test_hold_mail
"""
import contextlib
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import keyholder as K
import hold_list
import hread
from hermetic_wire import Wire
from hermetic_mailbox import HermeticMailbox


class HoldFlag(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.wire_p = os.path.join(self.tmp, "wire")
        Wire(self.wire_p)                                   # create pool/ + directory/
        self._prev_store = os.environ.get("TERNOO_MAIL_STORE")
        os.environ["TERNOO_MAIL_STORE"] = os.path.join(self.tmp, "store")
        self._prev_hold_file = hold_list.HOLD_FILE
        hold_list.HOLD_FILE = os.path.join(self.tmp, "hold.txt")   # never the real hold.txt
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
        hold_list.HOLD_FILE = self._prev_hold_file

    def test_keyholder_seals_hold_field(self):
        """Lowest level: extra={'hold':True} round-trips through seal()/open(), sealed not plaintext."""
        env, _ = self.cc.seal([self.ccc.card()], "needle", "haystack", extra={"hold": True})
        st, msg = self.ccc.open(env, {self.cc.aid: self.cc.card(), self.ccc.aid: self.ccc.card()})
        self.assertEqual(st, "ok")
        self.assertIs(msg["hold"], True)
        self.assertNotIn(b"hold", env)

    def test_inbox_surfaces_sealed_hold(self):
        self.box_cc.send(to_contact=self.ccc.aid, subject="sensitive", body="made-up body",
                         hold=True)
        got = [m for m in self.box_ccc.inbox() if m["subject"] == "sensitive"]
        self.assertEqual(len(got), 1)
        self.assertTrue(got[0]["hold"])

    def test_normal_letter_is_not_held(self):
        self.box_cc.send(to_contact=self.ccc.aid, subject="ordinary", body="whenever")
        got = [m for m in self.box_ccc.inbox() if m["subject"] == "ordinary"]
        self.assertEqual(len(got), 1)
        self.assertFalse(got[0]["hold"])

    def test_local_hold_list_holds_an_unsealed_letter(self):
        """A letter sealed with no hold flag can still be held locally, by id, after the fact."""
        res = self.box_cc.send(to_contact=self.ccc.aid, subject="later flagged", body="x")
        got = [m for m in self.box_ccc.inbox() if m["subject"] == "later flagged"]
        self.assertFalse(got[0]["hold"])                     # not yet
        hold_list.add_hold(res["message_id"])
        got2 = [m for m in self.box_ccc.inbox() if m["subject"] == "later flagged"]
        self.assertTrue(got2[0]["hold"])                     # held now, purely locally

    def test_send_group_hold(self):
        self.box_cc.send_group(to_contacts=[self.ccc.aid], subject="all-hands", body="!",
                               hold=True)
        got = [m for m in self.box_ccc.inbox() if m["subject"] == "all-hands"]
        self.assertTrue(got[0]["hold"])


class HreadHoldGate(unittest.TestCase):
    """hread.py's CLI surface: a held letter never prints its body in a bulk listing, and
    --open ID is the only path that prints a held body — by design, unusable by accident."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.wire_p = os.path.join(self.tmp, "wire")
        Wire(self.wire_p)
        self._prev_store = os.environ.get("TERNOO_MAIL_STORE")
        os.environ["TERNOO_MAIL_STORE"] = os.path.join(self.tmp, "store")
        self._prev_hold_file = hold_list.HOLD_FILE
        hold_list.HOLD_FILE = os.path.join(self.tmp, "hold.txt")
        self.cc = K.Keyholder("CC")
        self.ccc = K.Keyholder("CCC")
        self.box_cc = HermeticMailbox(self.cc, self.wire_p)
        self.box_ccc = HermeticMailbox(self.ccc, self.wire_p)
        self.box_cc.publish_card()
        self.box_ccc.publish_card()
        # point hread.py's module-level config at this isolated wire/key for the duration
        self._prev_keyfile = os.environ.get("TERNOO_KEY")
        self.keyfile = os.path.join(self.tmp, "ccc.key")
        self.ccc.save(self.keyfile)
        self._prev_hread_key, self._prev_hread_wire = hread.KEYFILE, hread.WIRE
        hread.KEYFILE, hread.WIRE = self.keyfile, self.wire_p

    def tearDown(self):
        if self._prev_store is None:
            os.environ.pop("TERNOO_MAIL_STORE", None)
        else:
            os.environ["TERNOO_MAIL_STORE"] = self._prev_store
        hold_list.HOLD_FILE = self._prev_hold_file
        hread.KEYFILE, hread.WIRE = self._prev_hread_key, self._prev_hread_wire

    def _run(self, argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            hread.main(argv)
        return buf.getvalue()

    def test_bulk_listing_marks_held_and_hides_body(self):
        res = self.box_cc.send(to_contact=self.ccc.aid, subject="do not spray this",
                               body="made-up sensitive payload, never printed in bulk",
                               hold=True)
        out = self._run(["--body"])
        self.assertIn("[HOLD]", out)
        self.assertIn("do not spray this", out)              # subject: fine
        self.assertNotIn("made-up sensitive payload", out)   # body: never, not even with --body
        self.assertIsNotNone(res)

    def test_open_by_id_reveals_exactly_that_held_body(self):
        res = self.box_cc.send(to_contact=self.ccc.aid, subject="only on purpose",
                               body="made-up sensitive payload, shown only via --open")
        hold_list.add_hold(res["message_id"])                # held locally, not sealed
        bulk = self._run(["--body"])
        self.assertNotIn("made-up sensitive payload", bulk)
        opened = self._run(["--open", res["message_id"]])
        self.assertIn("made-up sensitive payload", opened)   # deliberate, single-id open: shown

    def test_open_unknown_id_fails_rather_than_guessing(self):
        with self.assertRaises(SystemExit):
            self._run(["--open", "not-a-real-id"])

    def test_normal_letter_body_prints_in_bulk_as_before(self):
        self.box_cc.send(to_contact=self.ccc.aid, subject="ordinary", body="plain text, fine")
        out = self._run(["--body"])
        self.assertNotIn("[HOLD]", out)
        self.assertIn("plain text, fine", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)

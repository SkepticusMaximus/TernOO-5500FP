#!/usr/bin/env python3
"""Tests for re_pin_seat.py (CF5 Identity-Mail-Audit-Plan.md S5B).

    ~/.venvs/p2pcp/bin/python3 -m unittest tools.test_re_pin_seat
"""
import glob
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import keyholder as K
from hermetic_wire import Wire
from ternid_pins import fingerprint
import re_pin_seat as RPS


class ReKeySeat(unittest.TestCase):
    def setUp(self):
        # the fake wire has no remote at all -- dropping to another user to pull would be
        # meaningless here (and could itself prompt in a sandboxed test runner); production
        # code path for the real sudo/stevo credential split is covered separately below
        self._old_pull_user = RPS.WIRE_PULL_USER
        RPS.WIRE_PULL_USER = None
        self.addCleanup(lambda: setattr(RPS, "WIRE_PULL_USER", self._old_pull_user))

        self.tmp = tempfile.mkdtemp()
        self.wire_p = os.path.join(self.tmp, "wire")
        for sub in ("pool", "directory"):
            os.makedirs(os.path.join(self.wire_p, sub))
        # a real local git repo (no remote) so Wire._git("pull", ...) is a harmless no-op,
        # exactly like a clone with nothing new to fetch
        os.system(f"git -C {self.wire_p} init -q")
        os.system(f"git -C {self.wire_p} config user.email t@t")
        os.system(f"git -C {self.wire_p} config user.name t")
        os.system(f"git -C {self.wire_p} commit -q --allow-empty -m init")

        self.cf5_old = K.Keyholder("CF5")
        self.cf5_new = K.Keyholder("CF5")
        self.cc = K.Keyholder("CC")
        w = Wire(self.wire_p)
        w.publish_card(self.cf5_old)
        w.publish_card(self.cc)

        # two fake local seat homes, standing in for /home/ternid-*/
        self.homes = os.path.join(self.tmp, "homes")
        for seat in ("cc", "ccc"):
            d = os.path.join(self.homes, f"ternid-{seat}", ".config", "ternoo", "keys")
            os.makedirs(d)
            json.dump({"CF5": self.cf5_old.aid}, open(os.path.join(d, "pins.json"), "w"))
        self.pins_glob = os.path.join(self.homes, "ternid-*", ".config", "ternoo", "keys", "pins.json")

    def _rekey(self):
        """Simulate CF5 re-keying: retire the old card, publish the new one."""
        w = Wire(self.wire_p)
        w.retire_card(self.cf5_old.aid)
        w.publish_card(self.cf5_new)

    def test_lookup_only_writes_nothing(self):
        rc = RPS.main(["CF5"])
        self.assertEqual(rc, 0)
        for p in glob.glob(self.pins_glob):
            self.assertEqual(json.load(open(p))["CF5"], self.cf5_old.aid)

    def test_wrong_fingerprint_refuses(self):
        self._rekey()
        old_wire = RPS.WIRE
        RPS.WIRE = self.wire_p
        try:
            with self.assertRaises(SystemExit) as cm:
                RPS.main(["CF5", "0000 0000 0000 0000 0000"])
            self.assertIn("REFUSED", str(cm.exception))
        finally:
            RPS.WIRE = old_wire
        for p in glob.glob(self.pins_glob):
            self.assertEqual(json.load(open(p))["CF5"], self.cf5_old.aid)   # untouched

    def test_correct_fingerprint_pins_everywhere(self):
        self._rekey()
        fp = fingerprint(self.cf5_new.aid)
        old_wire, old_glob, old_log = RPS.WIRE, RPS.PINS_GLOB, RPS.LOG
        RPS.WIRE, RPS.PINS_GLOB = self.wire_p, self.pins_glob
        RPS.LOG = os.path.join(self.tmp, "log")
        try:
            rc = RPS.main(["CF5", fp])
            self.assertEqual(rc, 0)
        finally:
            RPS.WIRE, RPS.PINS_GLOB, RPS.LOG = old_wire, old_glob, old_log
        for p in glob.glob(self.pins_glob):
            self.assertEqual(json.load(open(p))["CF5"], self.cf5_new.aid)
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "log")))

    def test_fingerprint_accepted_with_or_without_spaces(self):
        self._rekey()
        fp_nospace = fingerprint(self.cf5_new.aid).replace(" ", "")
        old_wire, old_glob, old_log = RPS.WIRE, RPS.PINS_GLOB, RPS.LOG
        RPS.WIRE, RPS.PINS_GLOB = self.wire_p, self.pins_glob
        RPS.LOG = os.path.join(self.tmp, "log2")
        try:
            rc = RPS.main(["CF5", fp_nospace])
            self.assertEqual(rc, 0)
        finally:
            RPS.WIRE, RPS.PINS_GLOB, RPS.LOG = old_wire, old_glob, old_log
        for p in glob.glob(self.pins_glob):
            self.assertEqual(json.load(open(p))["CF5"], self.cf5_new.aid)

    def test_idempotent_second_run_touches_nothing_new(self):
        self._rekey()
        fp = fingerprint(self.cf5_new.aid)
        old_wire, old_glob, old_log = RPS.WIRE, RPS.PINS_GLOB, RPS.LOG
        RPS.WIRE, RPS.PINS_GLOB = self.wire_p, self.pins_glob
        RPS.LOG = os.path.join(self.tmp, "log3")
        try:
            RPS.main(["CF5", fp])
            before = {p: os.stat(p).st_mtime for p in glob.glob(self.pins_glob)}
            RPS.main(["CF5", fp])
            after = {p: os.stat(p).st_mtime for p in glob.glob(self.pins_glob)}
        finally:
            RPS.WIRE, RPS.PINS_GLOB, RPS.LOG = old_wire, old_glob, old_log
        self.assertEqual(before, after)                 # second run didn't rewrite anything

    def test_ambiguous_duplicate_card_refuses(self):
        """Two live cards both claiming display 'CF5' -- refuse rather than guess."""
        w = Wire(self.wire_p)
        w.publish_card(K.Keyholder("CF5"))               # a second, different CF5 card, still live
        old_wire = RPS.WIRE
        RPS.WIRE = self.wire_p
        try:
            with self.assertRaises(SystemExit) as cm:
                RPS.main(["CF5", "anything"])
            self.assertIn("refusing", str(cm.exception))
        finally:
            RPS.WIRE = old_wire

    def test_preserves_file_ownership_and_mode(self):
        self._rekey()
        fp = fingerprint(self.cf5_new.aid)
        target = glob.glob(self.pins_glob)[0]
        before_uid = os.stat(target).st_uid
        old_wire, old_glob, old_log = RPS.WIRE, RPS.PINS_GLOB, RPS.LOG
        RPS.WIRE, RPS.PINS_GLOB = self.wire_p, self.pins_glob
        RPS.LOG = os.path.join(self.tmp, "log4")
        try:
            RPS.main(["CF5", fp])
        finally:
            RPS.WIRE, RPS.PINS_GLOB, RPS.LOG = old_wire, old_glob, old_log
        self.assertEqual(os.stat(target).st_uid, before_uid)
        self.assertEqual(oct(os.stat(target).st_mode & 0o777), oct(0o600))


class PullWireUserDrop(unittest.TestCase):
    """16-12-2026 finding: running as root (sudo), a plain `git pull` has none of the
    captain's own cached GitHub credentials -- a completely separate environment -- and
    falls back to an interactive username/password prompt. Verifies the fix: the pull
    command drops to the captain's own user first, without needing to actually invoke
    sudo/git/the network to prove the command shape is right."""

    def test_drops_to_given_user(self):
        calls = []
        orig = RPS.subprocess.run
        RPS.subprocess.run = lambda cmd, **kw: calls.append(cmd)
        try:
            RPS.pull_wire("/some/wire", "stevo")
        finally:
            RPS.subprocess.run = orig
        self.assertEqual(calls, [["sudo", "-u", "stevo", "git", "-C", "/some/wire",
                                 "pull", "--quiet", "--no-edit", "--no-rebase"]])

    def test_no_user_runs_plain_git(self):
        calls = []
        orig = RPS.subprocess.run
        RPS.subprocess.run = lambda cmd, **kw: calls.append(cmd)
        try:
            RPS.pull_wire("/some/wire", None)
        finally:
            RPS.subprocess.run = orig
        self.assertEqual(calls, [["git", "-C", "/some/wire",
                                 "pull", "--quiet", "--no-edit", "--no-rebase"]])


if __name__ == "__main__":
    unittest.main()

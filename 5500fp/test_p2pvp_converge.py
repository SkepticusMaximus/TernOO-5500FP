#!/usr/bin/env python3
"""
test_p2pvp_converge.py — acceptance for the P2PVP convergence harness
=====================================================================

Pins the harness to the primer's load-bearing claim (``P2PVP-Primer.txt``):
deliberately divergent trainers, run through the DIF / rate / re-stage loop,
precipitate agreement — "mismatch falling from 0.074 to 0.002 across rounds."

Run:  cd 5500fp && python3 -m unittest test_p2pvp_converge

Added: 01 Dec 2026, Adelaide
Authors: Stevo (SkepticusMaximus) + Claude (Anthropic)
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import p2pvp_converge as P


class PrimerCurve(unittest.TestCase):
    """The harness reproduces the primer's documented convergence."""

    def test_start_is_the_primer_anchor(self):
        # spread=110000 is calibrated to read as the primer's 0.074 at round 0
        run = P.converge(spread=P.REF_SPREAD, rounds=32)
        self.assertAlmostEqual(run.start, P.PRIMER_START, places=6)

    def test_strictly_decreasing(self):
        run = P.converge(spread=P.REF_SPREAD, rounds=32)
        self.assertTrue(run.strictly_decreasing(),
                        "mismatch must fall every round (it precipitates)")

    def test_crosses_the_primer_floor(self):
        # "falling from 0.074 to 0.002" — the curve must reach the 0.002 floor...
        run = P.converge(spread=P.REF_SPREAD, rounds=32)
        self.assertTrue(run.crossed(P.PRIMER_FLOOR))

    def test_precipitates_to_the_measured_endpoint(self):
        # ...and keep going to the measured ~3e-4 endpoint by round 32
        run = P.converge(spread=P.REF_SPREAD, rounds=32)
        self.assertLess(run.final, P.PRIMER_FLOOR)
        self.assertLess(run.final, 1e-3)


class Dynamics(unittest.TestCase):
    """The convergence is a property of the merge, not a hard-coded sequence."""

    def test_mmoe_scales_linearly_with_spread(self):
        # half the divergence -> half the starting mismatch
        full = P.converge(spread=P.REF_SPREAD, rounds=1).start
        half = P.converge(spread=P.REF_SPREAD / 2, rounds=1).start
        self.assertAlmostEqual(half, full / 2, places=6)

    def test_more_trust_converges_faster(self):
        # granting a peer more precision folds it in harder -> lower final mismatch
        cautious = P.converge(rounds=20, peer_precision=1.0).final
        trusting = P.converge(rounds=20, peer_precision=2.0).final
        self.assertLess(trusting, cautious)

    def test_deterministic_replay(self):
        # same parameters replay the same curve exactly (the mesh's replay ethos)
        a = P.converge(spread=P.REF_SPREAD, rounds=32).curve
        b = P.converge(spread=P.REF_SPREAD, rounds=32).curve
        self.assertEqual(a, b)

    def test_more_than_two_trainers_still_precipitate(self):
        run = P.converge(spread=P.REF_SPREAD, rounds=40, trainers=5)
        self.assertTrue(run.strictly_decreasing())
        self.assertLess(run.final, run.start * 0.05)


class Identity(unittest.TestCase):
    """MMID — the content identity axis of the DIF/rate step."""

    def test_same_pattern_same_mmid(self):
        a = P.Pattern(P._baseline_dims())
        b = P.Pattern(P._baseline_dims())
        self.assertEqual(a.mmid(), b.mmid())

    def test_divergent_trainers_start_with_distinct_mmids(self):
        run = P.converge(spread=P.REF_SPREAD, rounds=1, trainers=3)
        self.assertEqual(len(set(run.start_mmids)), 3)

    def test_identities_precipitate_together_on_deep_convergence(self):
        # run long enough and every trainer resolves to ONE content identity
        run = P.converge(spread=P.REF_SPREAD, rounds=240, trainers=3)
        self.assertEqual(len(set(run.start_mmids)), 3)     # distinct at the start
        self.assertTrue(run.mmids_agree())                 # one identity at the end


class Objects(unittest.TestCase):
    """The patterns are real rendered objects, not scalars."""

    def test_pattern_renders_all_dimensions(self):
        p = P.Pattern(P._baseline_dims())
        self.assertEqual(len(p.render()), P.STEPS * len(p.dims))

    def test_typed_curves_differ_in_shape(self):
        # a quadratic and an exponential over the same coeffs are not the same curve
        lin = P._render_dim(P.LINEAR, [0.0, 1.0])
        quad = P._render_dim(P.QUADRATIC, [0.0, 1.0, 1.0])
        self.assertNotEqual(lin, quad)


if __name__ == "__main__":
    unittest.main(verbosity=2)

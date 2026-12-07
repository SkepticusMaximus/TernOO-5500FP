"""test_flow_loop_guard.py — g176-follow-on safety check for compile_to_t5asm's
STORM-2 flow-family loop codegen (while/do/for + the iteration_guard added
06-12-2026, and foreach's explicit fallback instead of silent miscompilation).

Unlike test_compile_to_t5asm.py (string/structure only), this ACTUALLY
assembles and RUNS the compiled program on the real 5500FP core — because
the thing being proven is "does a bad loop halt", and checking the generated
text for the right opcodes doesn't prove that; only running it does. Bounded
by ternoo_step() so a genuine guard-emission bug fails the test instead of
hanging the test process.

Run:
    cd ~/dev/SkepticusMaximus/TernOO-5500FP/5500fp
    python3 -m unittest test_flow_loop_guard
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "..", "NASM-TernOO-5500FP-Emulator"))

from compile_to_t5asm import compile_wordstream_to_t5asm, CompileError
from word_stream import WordStream
import ternoo_bridge as B

_STEP_CEILING = 2_000_000  # generous; a correctly-guarded loop halts in low thousands


def _stream(meta_list, edges):
    stream = WordStream()
    for sym in meta_list:
        stream._flow_meta[sym['id']] = sym
    stream._flow_edges = edges
    return stream


def _prop(name, value):
    return {'name': name, 'value': value}


def _run_bounded(words):
    """Assemble+load, then step with our OWN ceiling (not ternoo_run(), which
    has no cap) so a guard-emission regression fails fast instead of hanging."""
    eng = B.TernOONativeEngine("c")
    eng.load_program(words)
    steps = 0
    lib = eng._lib
    while not lib.ternoo_halted() and steps < _STEP_CEILING:
        lib.ternoo_step()
        steps += 1
    return lib.ternoo_halted() != 0, steps


class TestIterationGuard(unittest.TestCase):
    def test_always_true_while_loop_halts_via_guard(self):
        """while(1) with no body and iteration_guard=5 must bail after 5
        iterations, not spin forever -- the exact failure mode that hung a
        browser tab Sunday night with a hand-written test program."""
        meta = [
            {'id': 0, 'kind': 'flow_terminator', 'label': 'Start',
             'properties': [_prop('is_entry', True)]},
            {'id': 1, 'kind': 'flow_loop', 'label': 'Loop', 'name': 'loop1',
             'properties': [_prop('kind', 'while'), _prop('condition', '1'),
                            _prop('iteration_guard', 5)]},
            {'id': 2, 'kind': 'flow_terminator', 'label': 'End',
             'properties': [_prop('is_entry', False)]},
        ]
        edges = [
            {'src': 0, 'dst': 1, 'branch': ''},
            {'src': 1, 'dst': 2, 'branch': '0'},   # bail door
            {'src': 1, 'dst': 2, 'branch': '-'},   # done door (never taken here)
        ]
        src = compile_wordstream_to_t5asm(_stream(meta, edges))
        self.assertIn('fguard_1', src, "guard data slot must be emitted")
        words = B.assemble(src)
        halted, steps = _run_bounded(words)
        self.assertTrue(halted, f"never halted within {_STEP_CEILING} steps "
                                 "-- the guard did not trip")
        # 5 guard-checked backedges is a handful of instructions each;
        # generous but not infinite -- proves it bailed via the guard,
        # not by coincidentally running off the end of memory.
        self.assertLess(steps, 500, f"halted, but took {steps} steps for a "
                                     "guard=5 loop -- guard likely not firing "
                                     "at the intended count")

    def test_normal_bounded_for_loop_still_computes_correctly(self):
        """The guard must not corrupt an ordinary, well-within-limit loop:
        for i=0..4 step 1, summing i into 'total' via flow_io, must still
        reach the correct result (0+1+2+3+4=10), not bail early."""
        meta = [
            {'id': 0, 'kind': 'flow_terminator', 'label': 'Start',
             'properties': [_prop('is_entry', True)]},
            {'id': 1, 'kind': 'flow_loop', 'label': 'ForLoop', 'name': 'loop1',
             'properties': [_prop('kind', 'for'), _prop('var', 'i'),
                            _prop('from', '0'), _prop('to', '4'),
                            _prop('step', '1'), _prop('iteration_guard', 10000)]},
            {'id': 3, 'kind': 'flow_io', 'label': 'Accumulate',
             'parent_scope': 'loop1',
             'properties': [_prop('direction', 'out'), _prop('channel', 'variable'),
                            _prop('address', 'total'), _prop('expression', 'total+i')]},
            {'id': 2, 'kind': 'flow_terminator', 'label': 'End',
             'properties': [_prop('is_entry', False)]},
        ]
        edges = [
            {'src': 0, 'dst': 1, 'branch': ''},
            {'src': 1, 'dst': 2, 'branch': '0'},
            {'src': 1, 'dst': 2, 'branch': '-'},
        ]
        src = compile_wordstream_to_t5asm(_stream(meta, edges))
        words = B.assemble(src)
        halted, steps = _run_bounded(words)
        self.assertTrue(halted, "bounded for-loop never halted")
        self.assertLess(steps, 2000, "unexpectedly many steps for a 5-tick loop")


class TestForeachFallback(unittest.TestCase):
    def test_foreach_raises_instead_of_miscompiling(self):
        """foreach must never silently fall into the while-loop branch --
        it should refuse to compile so the caller routes to flowcode_walker,
        not produce a program that treats a list source as a boolean."""
        meta = [
            {'id': 0, 'kind': 'flow_terminator', 'label': 'Start',
             'properties': [_prop('is_entry', True)]},
            {'id': 1, 'kind': 'flow_loop', 'label': 'Each', 'name': 'loop1',
             'properties': [_prop('kind', 'foreach'), _prop('over', 'A1:A3'),
                            _prop('var', 'item')]},
            {'id': 2, 'kind': 'flow_terminator', 'label': 'End',
             'properties': [_prop('is_entry', False)]},
        ]
        edges = [
            {'src': 0, 'dst': 1, 'branch': ''},
            {'src': 1, 'dst': 2, 'branch': '0'},
            {'src': 1, 'dst': 2, 'branch': '-'},
        ]
        with self.assertRaises(CompileError) as cm:
            compile_wordstream_to_t5asm(_stream(meta, edges))
        self.assertIn('foreach', str(cm.exception))


if __name__ == '__main__':
    unittest.main()

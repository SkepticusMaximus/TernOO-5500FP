"""test_flow_diff_harness.py — CF5's step (c): for designs both engines
handle, prove flowcode_walker and the compiled-and-run-on-the-real-core
path agree on final variable values. Per CF5's spec, this is the proof that
gates turning the client-side path on for real use -- "it ran once and
looked plausible" is not the same claim as "both engines agree."

flowcode_walker.walk() returns rep['vars'] directly. The compiled path has
no equivalent structured readback (the WASM/browser side gets it by
capturing printed "name=value" lines -- see ternoo-loader.js's
readOutput()); here on the native side the same printf/putchar calls go to
the process's REAL stdout, captured via fd-redirection around the ctypes
call, then parsed into the same {name: value} shape for a direct dict
comparison -- format-agnostic, value-exact.

Run:
    cd ~/dev/SkepticusMaximus/TernOO-5500FP/5500fp
    python3 -m unittest test_flow_diff_harness
"""
import importlib.util as _ilu
import os
import re
import sys
import tempfile
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, "..", "NASM-TernOO-5500FP-Emulator"))

from compile_to_t5asm import compile_wordstream_to_t5asm
from word_stream import WordStream
import ternoo_bridge as B

_wkspec = _ilu.spec_from_file_location("flowcode_walker",
                                       os.path.join(_HERE, "flowcode_walker.py"))
WALKER = _ilu.module_from_spec(_wkspec)
_wkspec.loader.exec_module(WALKER)


def _prop(name, value):
    return {'name': name, 'value': value}


def _stream(meta_list, edges):
    stream = WordStream()
    for sym in meta_list:
        stream._flow_meta[sym['id']] = sym
    stream._flow_edges = edges
    return stream


def _run_on_core(stream):
    """Compile + assemble + run natively; capture the HALT-time print
    trailer via real fd redirection (the C library's printf/putchar don't
    go through Python's sys.stdout, so only an OS-level fd swap sees them),
    then parse "name=value" lines into the same shape as rep['vars']."""
    source = compile_wordstream_to_t5asm(stream)
    words = B.assemble(source)
    eng = B.TernOONativeEngine("c")

    r, w = os.pipe()
    saved_fd1 = os.dup(1)
    os.dup2(w, 1)
    os.close(w)
    try:
        eng.run_program(words)
    finally:
        os.dup2(saved_fd1, 1)
        os.close(saved_fd1)
    out = b""
    os.set_blocking(r, False)
    try:
        while True:
            chunk = os.read(r, 65536)
            if not chunk:
                break
            out += chunk
    except BlockingIOError:
        pass
    os.close(r)
    text = out.decode("utf-8", errors="replace")
    result = {}
    for line in text.splitlines():
        m = re.match(r'^(\w+)=(-?\d+)$', line)
        if m:
            result[m.group(1)] = int(m.group(2))
    return result


class TestWalkerCoreAgreement(unittest.TestCase):
    def _compare(self, kind, loop_props, io_props, seed_props=None,
                 extra_core_only_vars=frozenset()):
        meta = [
            {'id': 0, 'kind': 'flow_terminator', 'label': 'Start',
             'properties': [_prop('is_entry', True)]},
            {'id': 1, 'kind': 'flow_loop', 'label': kind, 'name': 'loop1',
             'properties': loop_props},
            {'id': 3, 'kind': 'flow_io', 'label': 'Accumulate',
             'parent_scope': 'loop1', 'properties': io_props},
            {'id': 2, 'kind': 'flow_terminator', 'label': 'End',
             'properties': [_prop('is_entry', False)]},
        ]
        edges = [
            {'src': 0, 'dst': 1, 'branch': ''},
            {'src': 1, 'dst': 2, 'branch': '0'},
            {'src': 1, 'dst': 2, 'branch': '-'},
        ]
        if seed_props is not None:
            # while/do test a condition rather than owning a var/from the
            # way 'for' does -- seed the tested variable with its own
            # flow_io node ahead of the loop, same as a real design would.
            meta.insert(1, {'id': 4, 'kind': 'flow_io', 'label': 'Seed',
                            'properties': seed_props})
            edges[0] = {'src': 0, 'dst': 4, 'branch': ''}
            edges.insert(1, {'src': 4, 'dst': 1, 'branch': ''})
        syms = {s['id']: s for s in meta}
        walker_rep = WALKER.walk(syms, edges, resolver=None, variables={})
        core_vars = _run_on_core(_stream(meta, edges))
        # Compare only the keys the walker actually tracked -- the walker's
        # own namespace is the oracle here; the core must not disagree on
        # anything the walker claims, in either direction.
        for name, val in walker_rep['vars'].items():
            self.assertIn(name, core_vars,
                          f"{kind}: core produced no value for '{name}'")
            self.assertEqual(core_vars[name], val,
                             f"{kind}: walker says {name}={val}, "
                             f"core says {name}={core_vars[name]}")
        # The compiler gives every declared variable a real, persistent
        # memory slot (observable at HALT); the walker's for/foreach
        # induction variable is a per-tick RESOLVER OVERLAY only, never
        # promoted into rep['vars'] -- a real, accepted asymmetry (see the
        # for-loop test), not a harness bug. Anything beyond that
        # documented set is a genuine, unexpected discrepancy.
        unexpected = set(core_vars) - set(walker_rep['vars']) - extra_core_only_vars
        self.assertEqual(unexpected, set(),
                         f"{kind}: core has UNEXPLAINED extra variables "
                         f"{unexpected} -- walker={walker_rep['vars']} "
                         f"core={core_vars}")
        self.assertEqual(set(walker_rep['vars']) - set(core_vars), set(),
                         f"{kind}: walker tracked a variable the core "
                         f"didn't produce at all -- walker="
                         f"{walker_rep['vars']} core={core_vars}")

    def test_for_loop_accumulation_agrees(self):
        # 'total' MUST be seeded explicitly -- found via this harness
        # (08-12-2026): the walker has no auto-zero-init for variables,
        # unlike the compiler's data section (.word 0 for every var). An
        # unseeded 'total' is a genuine #NAME? on the walker's side (it was
        # silently eating the error and leaving total out of rep['vars']
        # entirely), while the compiler happily starts it at 0. Same design
        # source, two different default-initialization semantics -- a real
        # discrepancy, not a harness bug. Flagged to CF5/captain below.
        self._compare(
            'ForLoop',
            [_prop('kind', 'for'), _prop('var', 'i'), _prop('from', '0'),
             _prop('to', '4'), _prop('step', '1'), _prop('iteration_guard', 10000)],
            [_prop('direction', 'out'), _prop('channel', 'variable'),
             _prop('address', 'total'), _prop('expression', 'total+i')],
            seed_props=[_prop('direction', 'out'), _prop('channel', 'variable'),
                        _prop('address', 'total'), _prop('expression', '0')],
            # 'i' is the for-loop's induction variable -- the compiler gives
            # it a real slot, the walker binds it as a per-tick overlay only
            # (see flowcode_walker.py's docstring: "for/foreach are fully
            # alive: their variables bind per tick" -- "bind per tick"
            # means NOT persisted to self.vars). Documented asymmetry, not
            # a disagreement about the actual computation.
            extra_core_only_vars=frozenset({'i'}))

    def test_while_loop_agrees(self):
        # Seed remaining=5, then while remaining>0: remaining -= 1.
        # Positive=continue, zero=bail is the shared +/0/- door convention
        # on both engines, so this walks down to exactly 0 on both.
        self._compare(
            'WhileLoop',
            [_prop('kind', 'while'), _prop('condition', 'remaining'),
             _prop('iteration_guard', 10000)],
            [_prop('direction', 'out'), _prop('channel', 'variable'),
             _prop('address', 'remaining'), _prop('expression', 'remaining-1')],
            seed_props=[_prop('direction', 'out'), _prop('channel', 'variable'),
                        _prop('address', 'remaining'), _prop('expression', '5')])

    def test_do_loop_agrees(self):
        self._compare(
            'DoLoop',
            [_prop('kind', 'do'), _prop('condition', 'remaining'),
             _prop('iteration_guard', 10000)],
            [_prop('direction', 'out'), _prop('channel', 'variable'),
             _prop('address', 'remaining'), _prop('expression', 'remaining-1')],
            seed_props=[_prop('direction', 'out'), _prop('channel', 'variable'),
                        _prop('address', 'remaining'), _prop('expression', '5')])


if __name__ == '__main__':
    unittest.main()

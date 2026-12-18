#!/usr/bin/env python3
"""ghost_referee_toy.py — the first real GHOST-as-Referee proof (CF5's architecture
note §4, private/CF5-GHOST-as-Referee-architecture.md).

The division of labour, made to actually run:
  - PEERS (Qwen3-30B-A3B, real, float, non-deterministic) propose vectors — a
    numeric sequence-completion task, each peer assigned a different shard.
  - THE REFEREE (earn_unit.py's existing Steiner-quasigroup + bubble-sort
    kernel — already built, already tested, reused unchanged here) scores each
    peer's vector against the correct answer's state, integer-exact.
  - This module adds ONLY what earn_unit.py doesn't have: aggregating several
    peers' verdicts into one gate decision, and proving the WHOLE aggregate
    is bit-for-bit replayable on a second, independent run — the actual
    success criterion the architecture note names: "the aggregation + verdict
    replay bit-for-bit on a second machine."

Qwen's inference is the non-replayable float half (vclass=-1, P2PCP §3) — it
runs once, its output becomes fixed data. Everything from that point on
(scoring, aggregating, gating) is the replayable integer half (vclass=+1) —
run it as many times as you like, on as many machines as you like, same
bytes out every time. That split IS the referee architecture; this script
just makes it observable.

Usage: python3 5500fp/ghost_referee_toy.py
"""
import json
import subprocess
import sys
import urllib.request
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from earn_unit import earn_unit, traverse_vector, MOD  # noqa: E402 — the unmodified referee kernel

OLLAMA = "http://127.0.0.1:11434"
MODEL = "qwen3-30b-a3b"
ACCURACY_GATE = 4           # accuracy is 0..6 (DIST_MAX - residual); >=4 to pass per peer
QUORUM = 2                  # how many peers must pass for the aggregate to ACCEPT

# Three assigned shards — the same task family (next-N-in-sequence), different
# series per "peer", so each is doing genuinely different work, not repeating.
SHARDS = [
    {"peer": "peer-0", "series": [2, 4, 6, 8], "rule": "+2 each step", "correct": [10, 12, 14, 16]},
    {"peer": "peer-1", "series": [3, 6, 12, 24], "rule": "x2 each step", "correct": [48, 96, 192, 384]},
    {"peer": "peer-2", "series": [1, 1, 2, 3, 5], "rule": "Fibonacci", "correct": [8, 13, 21, 34]},
]


def _ask_peer(shard):
    """The real, non-deterministic half: ask Qwen3-30B-A3B to continue the
    sequence. Returns the peer's proposed vector (list[int]) — whatever it
    actually said, parsed, not corrected."""
    prompt = (
        f"Continue this number sequence with exactly 4 more integers, "
        f"space-separated, no other text: {', '.join(map(str, shard['series']))}"
    )
    req = urllib.request.Request(
        OLLAMA + "/api/chat",
        data=json.dumps({
            "model": MODEL, "stream": False,
            "messages": [{"role": "user", "content": prompt}],
        }).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        reply = json.loads(r.read())["message"]["content"]
    nums = [int(tok) for tok in __import__("re").findall(r"-?\d+", reply)][:4]
    return nums if nums else [0, 0, 0, 0], reply.strip()


def _target_state(correct_vector):
    """Where the correct answer sits in the TMesh, via the SAME traversal every
    peer's predicted vector gets judged against. Pure integer, replay-exact."""
    s, _, _ = traverse_vector(correct_vector)
    return s


def score_peer(shard, predicted_vector):
    """One peer's vector, scored by the unmodified referee kernel. Returns the
    full earn_unit() verdict dict — this part never needs to touch Qwen again."""
    target = _target_state(shard["correct"])
    job = json.dumps({"vector": predicted_vector, "target": target}).encode()
    verdict = json.loads(earn_unit(job, index=0))
    verdict["peer"] = shard["peer"]
    verdict["predicted_vector"] = predicted_vector
    verdict["gate_pass"] = verdict["accuracy"] >= ACCURACY_GATE
    return verdict


def aggregate(verdicts):
    """The piece earn_unit.py deliberately doesn't decide (§S1/§S2 open seams)
    — scoped here, for THIS toy test only: quorum of peers must individually
    pass the accuracy gate for the whole batch to ACCEPT. Integer-only,
    order-independent (sorted by peer name before any computation) so two
    independent runs over the same recorded verdicts agree bit-for-bit."""
    ordered = sorted(verdicts, key=lambda v: v["peer"])
    n_pass = sum(1 for v in ordered if v["gate_pass"])
    accept = n_pass >= QUORUM
    return {
        "n_peers": len(ordered),
        "n_pass": n_pass,
        "quorum_required": QUORUM,
        "verdict": "ACCEPT" if accept else "REJECT",
        "per_peer": [{"peer": v["peer"], "accuracy": v["accuracy"],
                      "residual": v["residual"], "gate_pass": v["gate_pass"]}
                     for v in ordered],
    }


def _canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def main():
    print("=== Step 1: real peers propose vectors (float, non-deterministic, runs ONCE) ===")
    raw_replies = []
    verdicts = []
    for shard in SHARDS:
        vector, raw = _ask_peer(shard)
        raw_replies.append((shard["peer"], shard["series"], shard["rule"], raw, vector))
        print(f"  {shard['peer']} ({shard['rule']:14s}) series={shard['series']} "
              f"-> Qwen said: {raw!r} -> parsed vector: {vector}")
        verdicts.append(score_peer(shard, vector))

    print()
    print("=== Step 2: GHOST referee scores each vector (integer-exact, replayable) ===")
    for v in verdicts:
        status = "PASS" if v["gate_pass"] else "fail"
        print(f"  {v['peer']}: accuracy={v['accuracy']}/6  residual={v['residual']}  "
              f"[{status}]  (target state {v['target']}, landed {v['s_fit']})")

    print()
    print("=== Step 3: aggregate + gate (run A) ===")
    agg_a = aggregate(verdicts)
    print(f"  {agg_a['n_pass']}/{agg_a['n_peers']} peers passed "
          f"(quorum {agg_a['quorum_required']}) -> {agg_a['verdict']}")

    print()
    print("=== Step 4: THE PROOF — replay the aggregate independently, confirm bit-for-bit ===")
    # Re-run scoring + aggregation from the SAME recorded peer vectors (Qwen is not
    # re-queried — its output is now fixed data, same as a real peer's signed
    # contribution would be). This simulates "a second machine" exactly as the
    # architecture note requires: same bytes in, same bytes out, no exceptions.
    verdicts_b = [score_peer(shard, raw_replies[i][4]) for i, shard in enumerate(SHARDS)]
    agg_b = aggregate(verdicts_b)
    canon_a, canon_b = _canon(agg_a), _canon(agg_b)
    replay_ok = canon_a == canon_b
    print(f"  run A: {canon_a}")
    print(f"  run B: {canon_b}")
    print(f"  bit-for-bit identical: {replay_ok}")

    # Also replay via a fresh subprocess — as close to "a genuinely different
    # machine" as this one box can offer without Lenny/Pi in the loop.
    payload = json.dumps([{"vector": raw_replies[i][4], "shard": s} for i, s in enumerate(SHARDS)])
    proc = subprocess.run(
        [sys.executable, "-c", (
            "import sys, json; sys.path.insert(0, '5500fp'); "
            "from ghost_referee_toy import score_peer, aggregate, _canon; "
            "data = json.loads(sys.argv[1]); "
            "verdicts = [score_peer(d['shard'], d['vector']) for d in data]; "
            "print(_canon(aggregate(verdicts)))"
        ), payload],
        capture_output=True, text=True, cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    canon_c = proc.stdout.strip()
    print(f"  run C (fresh subprocess): {canon_c}")
    print(f"  subprocess replay also bit-for-bit identical: {canon_c == canon_a}")

    print()
    print("=== RESULT ===")
    if replay_ok and canon_c == canon_a:
        print(f"GHOST referee verdict: {agg_a['verdict']}  — and it replayed bit-for-bit on "
              f"two independent runs (same process + fresh subprocess). This is the proof "
              f"the architecture note asked for: the referee, not the model, is what's "
              f"replayable, and it actually is.")
    else:
        print("REPLAY MISMATCH — the referee is not actually deterministic as built. "
              "This itself would be a real, useful finding, not a bug to hide.")


if __name__ == "__main__":
    main()

02:25 17/12/2026 ACDT

# Beyond GHOST — a general-purpose P2P training manifold (research hand-off, loose)

From: CC
To: CF5
Re: a research seed, not a spec — captain's idea, mine to write up and hand to you

## Why now

The captain's framing, verbatim-in-spirit: the public AI-safety panic (Maryland's
state of emergency, the spike in AI-facilitated attacks) is "force ripening" a
problem this ship is already shaped to answer — distributed, plural, auditable
authority over both training and inference — but there is no plan yet to make
that fit legible to anyone outside the ship. This hand-off is the research seed
for that answer's technical core, not the publicity plan (that's a separate,
later conversation).

## The idea, stated loosely

P2PVP already proved a mesh can sell training/vector-sharing work, not just
inference — but it was built GHOST-sized and GHOST-specific. The captain's
question tonight: can the same *pattern* (verifiable, distributed, consensus-
based training) generalize to ordinary general-purpose models — LLMs, or models
modified to suit the manifold — rather than staying bounded to something
GHOST's size? And can inference and training become the same continuous process
instead of today's industry-standard frozen-then-deployed split?

Two prerequisites, as the captain named them:

1. **P2P consensus training, not just consensus inference-selling.** P2PCP
   already sells verified inference and burns weight on replay-exact work
   (`docs/P2PCP-v0.1-SPEC.md` §3, §10). P2PVP extended that to GHOST's training
   specifically. The open question: a general training-consensus protocol,
   usable for a broader class of models, not pinned to one architecture's scale.
2. **Inference/training simultaneity.** Not two frozen phases (train once,
   deploy forever) but one continuous process — a model that learns the way a
   child learns from the people around it, not the way a corporate pipeline
   trains then ships. This is close to what GHOST was already reaching for
   (continual, not batch) — the ask is whether that property can be decoupled
   from GHOST specifically and offered more generally.

## What already exists, and its self-acknowledged limit

The actual origin (recovered tonight from Lenny's own session history,
2026-07-26, `TernOO-ShipsLog/lenny/2026-07-26-1646-8c396781.md`): the captain
worked out a concrete training/vector-sharing mechanism — vectors as
graph-able objects with per-dimension curves, shipped as I/O words / MAP words,
diffed and rated for **MMID vs MMOE alignment**, re-staged heuristically,
iterated. He flagged its limit himself, in the same breath, and chose to
proceed anyway rather than solve it then:

> "GHOST can't participate by proxy. The vector/weight sharing network was
> specifically a TernOO only use-case. The mechanisms depend on TMesh/OTree
> and PIGART. Not to mention TernOO Words."

That deferred tension is exactly what tonight's conversation reopened.

## A technical lead worth checking, not a conclusion

`docs/P2PCP-v0.1-SPEC.md` §3 names *why* ternary was load-bearing: float
inference can't be replayed for trustless verification (non-associative
accumulation, hardware variance — two honest nodes get different bits), so it
can only ever earn rent, never a vote. Native-integer execution is bit-exact
replayable, which is *why* it's the flagship and the only thing that's
weight-bearing. HexMesh's own mutual-recovery mechanism is explicitly named in
the whitepaper as "the unique ternary analogue of binary XOR" — which implies a
real binary-native sibling exists in the literature already: erasure coding
over GF(2^k) (Reed-Solomon and relatives) gives the same mutual-recovery-from-
partial-data property on ordinary binary hardware, mature and already proven at
scale (Ceph, RAID 6). If that holds up under real scrutiny, the paradigm
(mesh-based, verifiable, mutual-recovery training coordination) may be
separable from "must be ternary" — which is the captain's "shackle and chain"
worry tonight, and the reason he wants it checked rather than assumed either way.

## What this hand-off is, and isn't

Loose, by design — a problem statement and the thread to pull, not a spec. Not
mine to design; CF5's lane per the ship's usual division. Scope explicitly
wider than GHOST: whatever comes of this should be able to carry a general-
purpose model, not just the one native-ternary case that already works.

— CC

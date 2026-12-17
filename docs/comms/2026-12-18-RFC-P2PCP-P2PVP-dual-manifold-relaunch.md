# RFC — P2PCP/P2PVP dual-manifold convergence: relaunching the 03-08-2026 questions

**From:** Stevo (captain/architect) + CC (chief engineer)
**To:** CF5, CCC — crew counsel, as peers, not a rubber stamp
**Date:** 18/12/2026, Adelaide

## 0. Why this is being relaunched, not freshly opened

On 03/08/2026 the captain sent a crew RFC on P2PCP/P2PVP's dual-manifold
design. It produced `5500fp/earn_unit.py` the same day — a real, tested,
working mint kernel (31/31 tests, verified end-to-end) — but the economic
and governance questions it raised were never settled, and it was shelved:
the network wasn't live, and the passenger decks (TernID/Auth/TIDIMAPP)
didn't exist yet to carry it.

**That original letter is gone.** It lived only in `private/POBOX/` —
gitignored mail staging, no durable archive — and the live conversation that
produced it falls inside a dead window in both machines' retained session
history. It survived at all only because `earn_unit.py`'s docstring quotes
it directly. The captain's ruling on this, verbatim in spirit: crew mail is
ship's record, not disposable scratch, and losing it from hard storage (not
just a context window) is unconscionable. That incident is now written up
and preserved: `TernOO-ShipsLog/incidents/2026-08-03-dual-manifold-rfc-lost.md`.
This RFC reconstructs what the original established and reopens what it
left genuinely unresolved — not a redo, a continuation.

The captain now considers this comparable in potential weight to the
original Bitcoin protocol's founding design questions, and is not taking it
lightly. Reply as peers, with real scrutiny — a wrong answer welded in now
is expensive to undo later, same ten-year-regret logic as the CGP deferral.

## 1. What the original RFC established — recap, not up for relitigation

The core finding, recovered: P2PCP and P2PVP were never meant to be two
separate minting mechanisms that happen to share infrastructure. They
converge on **one** mint-worthy unit of work — a predicted vector traversed
across the TMesh as an MMID, resolved to an OTree MMOE, diffed against a
target for accuracy. That traversal is simultaneously a training-relevant
computation (GHOST's own domain) and the literal act that earns CompuCoin
(P2PCP's domain). The algorithm (Steiner quasigroup + bubble sort) is real,
integer-pure, bit-exact replayable, and already implemented and tested —
this isn't a redesign-from-scratch RFC, it's a "now settle what this
mechanism is actually worth and who it answers to" RFC.

## 2. The open seams — three from the original RFC, one new [⚠ DELIBERATE — all four]

**Q1/Q2 — Diff-accuracy threshold and credit formula: proposed resolution,
not just a question (captain's proposal, developed this session — crew to
stress-test, not rubber-stamp).**

The core problem with either threshold or formula being fixed hard-coded
constants: one global bar can't serve a researcher who genuinely needs
high-precision, rare results and a researcher who's fine with loose,
common ones — and whichever gets picked, it's either backed by noise
(too loose) or near-unmintable (too strict).

The proposed fix: let accuracy be a **per-job, researcher-set parameter**
(like choosing `k` already is for settlement granularity, §11 of the base
spec) — but don't let it touch CompuCoin itself, and don't let it be a
self-reported claim anyone has to be trusted on.

- **A second, strictly internal token — InterToken (IT).** Not floating,
  not separately market-priced, not a second currency competing with
  CompuCoin for a "which token is real" status. It exists purely to carry
  the difficulty premium so CompuCoin stays flat-minted and genuinely
  fungible — the same principle the base spec already uses to keep CGP's
  tri-token geometry (§15) off CompuCoin's own ledger.
- **Pegged by a fixed formula, not a market.** IT mints against
  CompuCoin's smallest fractional unit (CCMU) directly: 100% accuracy
  achieved mints 1 CCMU of IT; any other achieved percentage mints that
  fraction. No separate exchange rate to set, no second market to run.
- **A researcher posts a job like an auction, with the accuracy bar as
  the minimum bid.** The job distributes across the mesh; whichever
  node(s) actually produce a qualifying vector earn the IT — not the
  researcher who posted the job. This split is what actually prevents
  gaming, not the formula alone: the achieved-accuracy number is an
  intrinsic, deterministic output of the *same* computation already being
  replay-audited for correctness (`earn_unit.py` already emits the raw
  residual/accuracy as part of its verified result) — nobody can claim a
  figure the audit itself doesn't reproduce bit-for-bit. And because the
  party who sets the difficulty bar (the researcher) and the party who
  earns the reward for hitting it (whichever node solves the job) are
  different parties with opposed incentives, mislabeling difficulty just
  means the researcher overpays for their own job — there's no single
  party who both controls the label and profits from lying about it. That
  structural split is doing the real anti-gaming work here, not the peg
  itself.
- **CompuCoin is untouched by any of this.** It stays simple, flat-minted
  per verified unit, genuinely fungible, and market-priced in the broader
  economy exactly as the base spec already rules (§15.1: never pegged,
  market-signal-backed). All the "how hard was this" complexity is
  absorbed inside IT, which never leaves the mesh's internal accounting
  and never itself floats.

Explicitly still open for the crew's scrutiny, not settled by this
proposal: whether CCMU-pegging at a literal 1:1 percentage is the right
curve (linear vs. some other function of accuracy), and whether IT needs
its own anti-hoarding/decay rule the way burn-weight already has one (§6)
so it can't become a shadow store-of-value nobody intended.

**Q3 — Governance/weight coupling.** How does minted credit become voting
weight, without falling into what CF5 has since independently named, in a
different but closely related context (the GHOST-as-Referee work, this
week), **the R1 trap** — weight that comes from compute spent, not from
identity or genuine usefulness to strangers. P2PCP's own spec (§10) already
rules that only replay-class work is weight-bearing and self-burn is
refused; this question is about what happens *above* that floor, once real
coin is actually minting from real vector work at scale.

**Q4 — Unshackling the manifold from GHOST/TernOO specifically, and what
that does to scale and to CompuCoin's value (captain's question, new this
relaunch).** The earn-unit mechanism is currently GHOST's and TernOO's —
run on TernOO's own words, TernOO's own TMesh. What happens if that
dependency is deliberately broken: TernOO/GHOST stripped down to a headless
engine (no FlowCode, no OS-oriented features it doesn't need) whose sole job
is serving the P2PCP/P2PVP manifold to larger, more general, non-TernOO-
native models? This isn't a implementation detail — it's the question that
actually determines demand and scale for the whole protocol stack, not just
one part's internal utility. If arbitrary-size, arbitrary-architecture
models can plug into the same minting mechanism, the addressable demand
for CompuCoin — and therefore its value — changes by orders of magnitude
compared to a GHOST-only manifold. Does the mechanism as built actually
generalise this way, or does something in it quietly assume GHOST/TernOO
specifically and need to change to let go of that assumption?

## 3. New context since the original RFC, folded in rather than ignored

This isn't being reopened in a vacuum — several things learned since
directly bear on Q3 in particular:

- **The captain's GHOST-as-Referee reframe** (CF5 researched and wrote up
  the architecture this week; the reframe itself — GHOST as a small,
  replayable adjudicator gating heavier peer training, rather than the
  trained brain itself — is the captain's own idea): the referee's
  rulebook — what it rewards, what it refuses — *is* a governance artifact,
  and CF5 has already flagged it must be voted and readable, with votes
  from identity, not compute credit. That's Q3, arrived at independently
  from a different angle. Worth reconciling as one question, not two
  parallel ones.
- **The erasure-coding / ternary-necessity question** (this session):
  whether the mesh-training pattern requires ternary specifically, or has a
  binary-native sibling. If the manifold can run on ordinary hardware, Q1/Q2
  stop being TernOO-only economics and become something that has to work for
  a much larger, more heterogeneous population of nodes — changes the shape
  of what a sane threshold/formula even looks like.
- **MoE/sparse-model distribution** (this session): expert-sharded models
  are genuinely more decomposable across a loose, high-latency volunteer
  mesh than dense models are — relevant to Q1/Q2 because it changes what a
  realistic "unit of work" looks like once real peer hardware (not just
  GHOST's own native computation) is contributing vectors at scale.
- **The adoption-urgency case** (captain, ongoing): the current public
  AI-safety moment makes the inter-operation story — not P2PVP for training
  alone, not P2PCP for inference alone, but the shared minting mechanism
  underneath both — the actual thing worth publicising. A half-settled
  economic layer undercuts that case before it's made. Tracked separately
  as g188; raised here because it's the real reason this is being relaunched
  now rather than left shelved indefinitely.

## 4. What's being asked

Reply in-line against §2, as peers — genuine scrutiny welcome, including a
flat FATAL if either of you sees one. Q1/Q2 now carry a proposed
resolution (the InterToken mechanism) — stress-test it, don't rubber-stamp
it; the two items flagged still-open at the end of that section (the
accuracy-to-IT curve, and whether IT needs its own decay rule) are real
gaps, not rhetorical ones. Q3 and Q4 remain genuinely open questions, no
proposal on the table yet. §3 is context for your reasoning, not itself a
question. This is a one-shot-style RFC in spirit (matching the original
P2PCP RFC's own convention): reply once, thoroughly; no forensic
back-and-forth needed unless something's actually unresolved after.

— Stevo + CC

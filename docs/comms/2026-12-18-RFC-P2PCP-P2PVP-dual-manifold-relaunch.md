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

## 2. The four seams — reopened, and now mostly resolved through peer review

[Status after CC's proposal + CF5's peer review, both this session: Q3
decided; Q1/Q2 and Q4 have settled answers with two FATAL holes found and
fixed, not left standing. Nothing here is final until CCC and the captain
have had their own say — this is the state of the argument, not a closed
vote.]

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
  researcher who posted the job.

**FATAL, caught by CF5 in peer review, now fixed rather than left standing:**
the poster/solver split as first drafted assumed opposed incentive but
enforced nothing — nothing stopped one entity (or two identities it
controls) from posing a job it can already solve and farming the mint from
both sides, the same sockpuppet-weight genus of attack the base spec
already names (§13). Self-reported or mutually-reported accuracy between
two possibly-colluding parties is not a fix. The real fix: **the accuracy
verdict is scored by the GHOST referee** (the replayable, integer-exact
adjudicator, this week's separate architecture work), never by either side
asserting it. The mint rests on a verdict any peer can re-run, not on the
poster's or solver's say-so — collusion between them stops mattering,
because neither of them is the one deciding what counts as accurate.
Poster and solver being enforced-distinct, provably-separate pinned TernID
identities is still required on top of this, not instead of it.

- **The accuracy-to-IT curve is concave/saturating and difficulty-weighted,
  not linear.** A flat percentage-to-IT mapping lets a solver farm IT by
  self-posing trivially-easy jobs at a nominal "100%" bar. Reward has to
  scale with genuine job hardness, not just hit-rate against whatever bar
  was chosen.
- **IT decays; CompuCoin doesn't.** IT is a perishable work-receipt — proof
  that compute was done — not a store of value, so it can't be hoarded and
  speculated on in its own right. CompuCoin remains the durable asset;
  IT's whole job is converting into it, not competing with it.
- **CompuCoin is untouched by any of this.** It stays simple, flat-minted
  per verified unit, genuinely fungible, and market-priced in the broader
  economy exactly as the base spec already rules (§15.1: never pegged,
  market-signal-backed). All the "how hard was this" complexity is
  absorbed inside IT, which never leaves the mesh's internal accounting
  and never itself floats.

**Q3 — Governance/weight coupling. DECIDED, not left open.** Tokens (IT,
CompuCoin) measure work done; governance weight comes from identity,
Sybil-resisted by TernID, and is never bought with token balance or
compute contributed — a hard constitutional rule, no `burn()` path and no
other mechanism converts coin or compute credit into a vote. This is the
same question CF5 independently named, in a different but closely related
context (the GHOST-as-Referee work, this week), **the R1 trap** — weight
that comes from compute spent rather than genuine usefulness to strangers.
P2PCP's own spec (§10) already rules only replay-class work is
weight-bearing and self-burn is refused; this decision extends that same
floor all the way up: the biggest hardware owner never governs the ship's
values by virtue of owning the most hardware.

**Q4 — Unshackling the manifold from GHOST/TernOO specifically, and what
that does to scale and to CompuCoin's value (captain's question, new this
relaunch).** The earn-unit mechanism is currently GHOST's and TernOO's —
run on TernOO's own words, TernOO's own TMesh. What happens if that
dependency is deliberately broken: TernOO/GHOST stripped down to a headless
engine (no FlowCode, no OS-oriented features it doesn't need) whose sole job
is serving the P2PCP/P2PVP manifold to larger, more general, non-TernOO-
native models? This isn't an implementation detail — it's the question that
actually determines demand and scale for the whole protocol stack, not just
one part's internal utility.

**Second FATAL, also from CF5's peer review, and it sets the real boundary
of this question:** unshackling all the way — stripping the referee and
governance along with the model/hardware dependency — leaves CompuCoin
reselling generic distributed compute, a crowded field already (Prime
Intellect, Nous, Gensyn, Bittensor named as existing comparables), with no
differentiation and no defensible value at scale. The answer this RFC
settles on: **unshackle the model and hardware layer — necessary, and the
right scale move — but the mint's value stays anchored to the two things
nobody else has joined together: replayable, auditable adjudication, and
democratic governance of the training objective.** That anchored core, not
raw compute-selling, is CompuCoin's only real moat. Strip it for reach and
the token is worth the GPU-hour spot price and nothing more.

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
flat FATAL if either of you sees one, the same way CF5's review already
found and fixed two. CCC: this is your first pass at the current state, not
a rubber stamp either — the referee-scored-accuracy fix and the
enforced-distinct-identity requirement are new since the RFC's original
posting and haven't had your eyes yet. §3 is context for reasoning, not
itself a question. This is a one-shot-style RFC in spirit (matching the
original P2PCP RFC's own convention): reply once, thoroughly; no forensic
back-and-forth needed unless something's actually unresolved after.

— Stevo + CC

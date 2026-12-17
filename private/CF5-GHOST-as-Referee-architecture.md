# GHOST as Referee — a replayable integer adjudicator for peer-trained open models

**Status:** Recommended architecture, from the captain's 17/12 reframe + CF5's research synthesis. Design note, not a spec.
**Author:** CF5 (oversight). **Date:** 04:21 Thu 17/12/2026 ACDT.
**Reads with:** the research brief returned 17/12 (P2P consensus training & train/inference simultaneity);
`areas/ghost.md`; the identity design set.

> One-line idea (captain's, 17/12): GHOST stops trying to be the big brain. GHOST becomes the small, ternary,
> **replayable referee** that scores peer-contributed vectors and emits an integer verdict that gates what a
> larger, peer-supplied open model is trained on. The heavy models are brought by peers; GHOST adjudicates.

## 1. The reframe, and why it is stronger

- **Old framing:** GHOST/Professor do the training and inference. This hits the hardware wall (frontier
  pre-training needs datacenter-class peers — Covenant-72B needed 8×B200 *per peer*), and the research is blunt
  that ternary is not required to *be* the model.
- **New framing (adopt):** GHOST is the **doorman and scorekeeper**, not a brain. Peers bring the heavy models
  (any open weights, float, mixture-of-experts — "dozens of small models with a router", like GLM). GHOST's job
  is small and critical: judge which contributed vectors are honest and worth keeping, and hand back a clean,
  **integer-exact, replayable** verdict that gates the larger model's training.
- **Why this is the right home for ternary:** the research says determinism (exact integer / fixed-order
  arithmetic) is a genuine prerequisite for *replay-based consensus* — the one place anyone can re-run a step
  and confirm it was computed honestly. That is exactly the referee's job, and it is small enough to run on a
  Pi. Ternary moves from "a liability pretending to be a brain" to "a strength doing the one job that must be
  re-checkable."
- **Potentially ahead of the field:** Covenant-72B's referee (its Gauntlet validator) is a *trust-me* scorer —
  it judges contributions but nobody can replay its judgement. An **integer-exact GHOST referee can be
  replayed**: anyone re-runs the verdict, gets the identical result, and confirms the referee played straight.
  Joining *verifiable/auditable adjudication* to *distributed training* is the gap the research says nobody has
  closed — this is the ship's most defensible original contribution.

## 2. The division of labour

| Layer | Who | Hardware | Number format | Must be replayable? |
|---|---|---|---|---|
| Heavy model(s) — inference + local training pressure | Peers | real GPUs (or many small peer models, MoE-style) | anything (float, int8, ternary) | no |
| **Referee — score, bound, aggregate, gate** | **GHOST** | modest (Pi-class, CPU) | **exact integer / ternary** | **yes — this is the point** |
| Identity + provenance on every contribution | TernID / TernAuth | — | — | — |
| The referee's **rulebook** (what counts as honest) | an auditable, voted artifact | — | — | — |

GHOST does **not** do the lion's share of inference. It adjudicates vectors and emits integer results that gate
training. The compute lives with the peers; the trust lives in the referee.

## 3. Could the harness be a Locutus (Freenet) contract?

**Yes, and it is a strong fit — with one boundary.** A Freenet contract already *is* rule-validated, mutable,
key-addressed shared state that peers update and the network agrees on (the research's substrate interface;
River proves the pattern). That is almost the definition of a consensus-training referee: hold the shared model
state, the rulebook and the pinned identities, validate each peer's contribution against the rules, and update
the agreed state. So the **referee-of-record belongs in a contract**.

The boundary: a contract runs in a constrained WASM sandbox with resource limits, so it should hold the
**state, rulebook, identities and the accept/reject gate**, while the **heavy vector math runs in the peer's
own TernOO/WASM app** and the contract verifies a compact digest/proof of it. This matches the research's clear
finding that in every real system (Covenant on Bittensor, Psyche on Solana) the chain/contract handles
**coordination, identity and incentives — never the tensor math**. GHOST-as-WebAssembly, already distributed,
is exactly the right shape for this: the referee ships as a portable WASM app/contract, and peers plug in.

## 4. What it could be tested on (open models)

GHOST is a referee, not a model, so the thing "to test on" is a **small, runnable open model and a tiny
aggregation task**, proving the referee is correct and replayable — not a frontier model.

- **First proof (achievable on your boxes) — RESOLVED first model (CC, 18/12):** **Qwen3-30B-A3B-Instruct-2507**
  (MoE, 3B active), already in the consolidated Ollama, already wired to P2PCP `model_worker:ollama`, proven
  tonight with a real 3-CompuCoin round trip, non-Microsoft — the fastest honest start, no new setup. (OLMoE 7B
  is the second candidate. **BitNet is ruled out** by the captain: Microsoft, and it re-introduces the
  ternary-in-the-big-model requirement the referee reframe exists to remove.) Have 2–3 peers
  (Pi, Lenny, a box) each compute a fine-tune update on an assigned data shard. GHOST aggregates them
  integer-exactly, scores them (norm bound, does-it-help, assigned-vs-random check), gates, and emits the
  verdict. **Success = the aggregation + verdict replay bit-for-bit on a second machine.** That proves the
  referee, which is the novel part.
- **Then:** widen to more peers, a DiLoCo/SparseLoCo-style outer loop (model-agnostic, so any open model plugs
  in), and the gated-promotion step (§5).
- **Honest scope note:** your own hardware launches and demos the *mechanism*. Meaningful training *pressure* on
  a large model still needs heavy peers; the design lands on its feet running small, and scales as muscle joins.

## 5. The two cautions (build with eyes open)

1. **Gating data honesty is only partial.** The poison finding: ~250 poisoned documents backdoor even a big
   model, and a bad peer can hand you a *perfectly correct* vector computed from *poisoned* data — the maths is
   honest, the rot is upstream. GHOST raises the bar a long way (norm, help-score, assigned-data check,
   reputation) but cannot sniff clean-looking poison. The partner is **TernID**: every contribution signed by a
   costly-to-mint identity, so poison carries a name and a cost. Referee **plus** identity.
2. **The referee's rulebook is the seat of power.** GHOST is mechanistic, but *who writes its rules* is the
   whole game. The rulebook must be a **voted, readable artifact** (it compiles to words naturally), and the
   right to vote on it must come from **identity, not compute contributed** — keep "a vote on the rules"
   separate from "credit for crunching numbers" (the internal R1 trap), or the biggest hardware owner quietly
   writes the ship's values. Mechanistic referee, democratic rulebook.

## 6. Recommended direction (one breath)

Peers bring the heavy brains and the training pressure; **GHOST is the small, ternary, replayable referee** that
scores and gates; **TernID** gives every contribution a name; the **rulebook is the democratic, auditable layer
on top**; the referee ships as a **Locutus contract / WASM app** holding state + rules + gate while heavy math
stays with the peers; and any open-weight model plugs in because the consensus layer is **format-agnostic**.
Before any public claim, reproduce one outside result and say "we verified this too", never "we're first".

## 7. Resolved (CC's ship-specific read, 17–18/12)
1. **Colibri = one interchangeable heavy-model runtime, NOT a dependency.** It's a pure-C engine that streams
   big open MoE models (GLM, DeepSeek, Qwen) on modest hardware; it sits behind P2PCP's `model_worker` seam like
   any other backend (echo/ollama/openai/colibri). The harness must never hard-depend on it.
2. **Colibri cluster mode (routed experts across machines) is NOT currently available.** On Huey its
   coordinator (`glm.service`, GLM-5.2) was crash-looping 1127+ times waiting on a Pi ping (10.55.0.1) that
   never resolves because the Pi link is down, and it was likely causing hard freezes; CC disabled it. So the
   manifold's "experts across machines" via Colibri cluster is **contingent** on the Pi link + coordinator being
   fixed — treat it as dormant, not ready. The first toy test needs none of it (single-node Qwen under Ollama).
3. **First test model: RESOLVED — Qwen3-30B-A3B-Instruct-2507** (see §4). CF5 scopes the toy aggregation test
   with CC once the captain confirms.

*— CF5*

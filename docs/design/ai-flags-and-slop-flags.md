# AI-authorship flags vs. SLOP flags — two orthogonal lists

*Design note. 30 November 2026. Board item g154.*

## The thesis

"AI slop" is a compound of two things that have nothing to do with each other,
and conflating them makes both harder to reason about:

- **Provenance** — *who or what made this*: a human hand, a model, or (increasingly) both.
- **Slop** — *is this any good*: is the content epistemically honest, internally
  consistent, and sourced — **regardless of who or what produced it**.

These axes are orthogonal. A human can hand-write dishonest, incoherent slop.
A model can produce clean, well-sourced, honest prose. Treating "AI" as a synonym
for "bad" smuggles a provenance claim into a quality judgment (and vice versa), and
it is wrong in all four quadrants:

| | honest content | slop |
|---|---|---|
| **human-authored** | the common case | tabloids, propaganda, careless work |
| **AI-authored** | a well-prompted, verified draft | the thing people *mean* by "AI slop" |

The two lists below are kept strictly separate. **List A** collects stylistic tells
that *raise the prior* a text was machine-generated — and is honest that almost all
of them are weak and getting weaker. **List B** collects markers of low-quality or
dishonest content that hold *whoever* wrote it. The strongest member of List B —
**internal incoherence** — is the one genuinely falsifiable signal we have that can
be checked from the artifact alone, and it is highlighted as such.

> **A note on the existing detector.** `karmicads/slop_detector.py` is ~85% a List-B
> instrument (engagement bait, karmic-justice payoff, stacked coincidence,
> pseudo-forensic precision, miracle reversal, missing attribution — all
> provenance-independent). But it also scores **uniform sentence length / low
> burstiness**, which is a List-A *authorship* tell, into the same slop number. That
> is precisely the conflation this note warns against. Recommendation: keep it, but
> move it to a separate authorship channel (or label it a weak heuristic), so the
> slop score stays provenance-independent.

---

## List A — AI-authorship flags

Stylistic and structural tells that *suggest* a text was machine-generated. Read the
falsifiability column first: these are **priors, not proofs**. Each can be produced
by a human and avoided by a model, and a classifier built on them trends toward a
coin-flip as generative models converge on the human writing distribution. None of
them settles provenance; they only nudge a subjective estimate.

### A1 — Uniform cadence / low burstiness
- **Detects:** machine-even rhythm — sentence lengths clustered tightly around the
  mean (low coefficient of variation). Human prose is *bursty*: long sentences next
  to fragments. This is the signal already in `slop_detector.py` (CV < 0.45).
- **Falsifiability: WEAK.** A copy-edited human newsletter is uniform; a model told
  to "vary your sentence length" is bursty. Measures a *default* style, not a cause.

### A2 — Hedging boilerplate / safety throat-clearing
- **Detects:** assistant-tuning artifacts — "it's important to note", "while there
  are many perspectives", "however, it's worth considering", reflexive caveats before
  a plain claim.
- **Falsifiability: WEAK–MODERATE.** A real correlate of current RLHF-tuned
  assistants, so a non-trivial prior today — but it is a fingerprint of a *training
  regime*, not of machine authorship as such; it is promptable away in one line, and
  lawyers and academics hedge identically.

### A3 — Over-even structure / scaffolding
- **Detects:** template-driven shape — rigid parallel sections, obligatory bulleted
  triads, "Firstly / Secondly / In conclusion", every heading the same width of
  content.
- **Falsifiability: WEAK.** This is a *format*, not a fingerprint. Any competent human
  writing to a house style or a rubric produces it; this very document is well-structured.

### A4 — Register flattening / tonal neutrality
- **Detects:** the smoothed-average voice — no idiolect, no regionalism, no typos, a
  uniformly polished mid-register with the quirks sanded off.
- **Falsifiability: WEAK, and it is an *absence*.** Absences can be noticed but not
  confirmed; a well-edited human draft presents the same flat surface, and you cannot
  observe the quirks that were never there.

### A5 — Signature phrasings / lexical tics
- **Detects:** corpus-frequency fashions of a given model family — "delve", "tapestry",
  "a testament to", "navigate the complexities", "it's not just X, it's Y", heavy
  em-dash density.
- **Falsifiability: VERY WEAK, and time-decaying.** These are per-model-generation
  fashions; humans pick them up by osmosis from reading model output; and any fixed
  list is stale on arrival — publishing it merely trains the next model (and its users)
  to avoid it.

### A6 — Non-committal symmetry / both-sides reflex
- **Detects:** reflexively balancing every claim and declining to land a conclusion —
  a neutrality bias characteristic of assistant tuning.
- **Falsifiability: WEAK.** Diplomats, journalists observing balance, and cautious
  experts write this way on purpose.

### A7 — Perfect-surface anomaly
- **Detects:** zero mechanical errors across a long text, perfectly consistent
  smart-quotes and spacing, no mid-draft self-correction.
- **Falsifiability: WEAK.** Indistinguishable from careful editing or a good
  spell-checker; again, an inference from an absence.

**List A as a whole:** every entry is a feature, and feature-based detection of
provenance is self-defeating over time. As models approach the human distribution,
the achievable accuracy of *any* such classifier approaches chance on the two-class
problem; and as AI-*assisted* writing becomes universal, "was this AI-written" stops
being a clean binary at all (most serious text will be hybrid). Treat List A as a dial
on a prior, never as a verdict.

---

## List B — SLOP flags

Markers of low-quality or dishonest content. Every one is **provenance-independent**:
it fires on bad work whether a person or a model produced it. They vary in how much
can be decided from the artifact alone — that is called out per entry, honestly.

### B1 — Internal incoherence  ★ the strongest signal
- **Detects:** the *same proposition* asserted in two mutually exclusive frames within
  one text. The canonical case is a **valuation claimed as both inherent-in-the-object
  and assigned-by-a-valuer**: "X is worth $Y" (a property of X) sitting beside "we value
  X at $Y" or "the market prices X at $Y" (an act of a valuer). The first says the number
  lives *in* the thing; the second says a valuer *put it there*. Both cannot hold. Other
  shapes: a quantity given as both *measured* and *estimated*; a date asserted as both
  *certain* and *approximate*; a cause stated as both *necessary* and merely *contributory*.
- **Provenance-independent?** Fully. It is a property of the text, not of its author.
- **Why it is the honest, falsifiable core:** it is **line-pointable** (you can cite the
  two exact spans), **prior-independent** (it needs no belief about who wrote it), and
  **refutable by the author** (they either reconcile the two lines or retract one). The
  claim "this text is internally coherent on proposition P" is a real Popperian
  hypothesis: a single contradicting pair falsifies it. No external lookup, no classifier,
  no vibe — just two lines that cannot both be true.

### B2 — Subjective-presented-as-objective
- **Detects:** a value, preference, or aesthetic judgment wearing the grammar of a fact —
  "this is the best approach" (vs. "I prefer this approach because…"), "the obvious answer
  is" for a contested question, a ranking with the valuer deleted so an opinion wears the
  costume of a measurement. The close cousin of B1: here the second frame is merely
  *omitted* rather than contradicted.
- **Provenance-independent?** Yes — marketing, punditry, and reviews do this constantly.
- **Falsifiability: GOOD.** Point at the missing valuer and ask "measured how, by whom, on
  what scale?" If no measurement procedure exists, the objective framing is unsupported on
  its face — a category error between *is* and *ought* visible in the artifact.

### B3 — Unsourced specificity / pseudo-forensic precision
- **Detects:** exact figures, clinical vocabulary, and precise timings deployed as
  *authority costume* rather than as reported measurements — "3 minutes and 42 seconds
  later", "carotid laceration", "neurogenic shock" with nothing behind them. (In the
  detector today.)
- **Provenance-independent?** Yes.
- **Falsifiability: GOOD.** Precision *per se* is not slop — *unsourced* precision presented
  as authoritative is. Ask for the instrument or the citation; its absence is the tell.

### B4 — Missing attribution
- **Detects:** claims about the world carrying none of the epistemic chain real reporting
  shows — no "according to", "police said", "per the record", no citation. (In the detector
  today, as a *negative* signal: attribution subtracts from the slop score.)
- **Provenance-independent?** Yes — a careless human reporter trips it too.
- **Falsifiability: GOOD.** A claim either carries a traceable source or it does not; that
  is checkable in the text.

### B5 — Manufactured emotional arc / karmic payoff
- **Detects:** narrative bent toward a satisfying moral resolution rather than toward what
  happened — karmic justice, poetic comeuppance, the miracle reversal. (In the detector.)
- **Provenance-independent?** Yes — tabloids invented this long before models existed.
- **Falsifiability: WEAK alone.** The arc is a *correlate* of fabrication, not proof of it;
  a true story can have a satisfying shape. Confirmation needs entity verification (the
  detector's Phase-1b), not the linguistic layer.

### B6 — Stacked coincidence
- **Detects:** multiple low-probability events conjoined to drive a plot — "by sheer
  coincidence… of all people… the very same day". (In the detector.)
- **Provenance-independent?** Yes.
- **Falsifiability: WEAK alone, stronger in aggregate.** Improbability is suggestive, not
  dispositive; the world does occasionally stack coincidences.

### B7 — Engagement bait
- **Detects:** attention-capture engineering — "you won't believe", "wait until the end",
  "doctors were stunned". (In the detector.)
- **Provenance-independent?** Yes.
- **Falsifiability: it measures *framing*, not *truth*.** Honest here means naming that
  limit: clickbait can sit atop a true story. B7 flags manipulative packaging, which is a
  quality/honesty signal, not a falsity signal.

### B8 — Unfalsifiable framing
- **Detects:** assertions engineered to dodge refutation — "studies show" (which?),
  "experts agree", "it is well known", claims hedged until they cannot be wrong.
- **Provenance-independent?** Yes.
- **Falsifiability: GOOD — reflexively so.** A claim that cannot *in principle* be checked
  is flagged precisely *as* unfalsifiable; the flag is itself a clean test.

### B9 — Confident fabrication / unresolved referents
- **Detects:** named people, citations, quotes, or statistics that do not resolve to any
  real referent.
- **Provenance-independent?** Yes — humans misremember and invent too.
- **Falsifiability: GOOD, but not artifact-local.** It needs an external lookup to confirm
  (the detector's Phase-1b). At the linguistic layer it is a flag to check, never a verdict.

---

## Limits — read this before trusting any flag

**Provenance cannot be read off the artifact.** Inferring "a human wrote this" from style
is a Popperian dead end. "This text was produced by a human" is, in effect, a universal
claim about a hidden cause: you can *refute* "obviously AI" by finding the human who wrote
it, but no feature of the text can ever *confirm* human authorship, because there is no
observation that rules out a sufficiently good generator having produced the same string.
List A can therefore only ever *lower* confidence in an AI hypothesis; it can never
*establish* human authorship. And it decays: every published List A trains its own evasion,
and feature-based detectors trend to chance as models improve.

**The falsifiable reformulations.** There are exactly two places where we get a real,
artifact-checkable test — one for each axis:

1. **Provenance → verify it, don't infer it.** Do not guess authorship from prose; attach
   and check a **cryptographic signature / content credential**. A signature either verifies
   against a key or it does not — a clean binary that is *indifferent to how good the model
   got*, because it never looks at the text. This is **TernID's edge**: provenance as a
   signed, revocable claim rather than a stylometric guess. It answers "who stands behind
   this", which is the only provenance question that stays answerable.

2. **Quality → internal incoherence (B1).** A self-refuting pair of lines is falsifiable
   from the artifact alone, needs no prior and no lookup, and is refutable by the author.
   It is the one quality signal that behaves like a proper test rather than a correlate.

**Do not overclaim.** Everything else is softer than it looks. List A entries are dials on a
prior. List B's narrative flags (B5, B6, B9) are correlates that need corroboration; B7
measures framing, not truth. Only **B1 (internal incoherence)** and **cryptographic
provenance** give artifact-local, falsifiable answers — one for quality, one for provenance —
and those two are where the engineering effort belongs.

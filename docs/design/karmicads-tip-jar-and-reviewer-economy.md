# KarmicAds — tip jar and reviewer economy (captured, not gated)

*Design note. 23 December 2026. Captured from a late-night brainstorm (Stevo's own
ideas) so they aren't lost before a proper design pass. Nothing in this document is
built or approved — it's a record of the shape of the idea and the open questions
that need resolving before any of it touches code, since it's financial-adjacent.*

## The features, as proposed

1. **Rating bar** — yin-yangs instead of stars. Cheap, on-theme (the whole project
   is named KarmicAds), no further design needed.
2. **Report button** and **comments browser** — standard community-moderation
   surface. Straightforward once the rest of the platform exists.
3. **Tip jar for site owners** — a code snippet a site owner embeds in their HTML.
   Visitors can tip the site without the owner needing to pre-register or accept
   anything; one snippet and they can collect.
4. **A decaying currency** that, when it decays, drains back into freshly minted
   revenue rather than simply vanishing.
5. ~~Reviewer/rater earn-share via a sidebar notifier~~ — **rejected the same
   morning, by the captain's own correction; see below.**

## Correction, 23 December (morning): the sidebar-notifier mechanism is rejected

The original idea (5) pulled ad impressions out of their website context into the
extension's own sidebar, so a reviewer could rate them there for micro-credit. The
captain caught the flaw himself: an ad shown in the sidebar isn't a real impression
— it isn't earning the content provider any actual revenue — so paying a "captive
review panel" to rate non-revenue-bearing placements is clicks-for-cash divorced
from the real economic signal ad-rating is supposed to measure. In his words: like
selling sex as a surrogate for love — extracting the form of engagement while
stripping out the substance that gives it value. **Scrapped.** SlopOff is not a hub
for reviewing ads, and this was explicitly flagged as something that would harm
KarmicAds' reputation, not help it.

**What survives, corrected:** ad-rating has to happen *in situ* — at the actual
moment and place a real, live, revenue-generating impression occurs, not pulled
into a separate review queue. Reward-for-engagement stays as an idea, but only for
genuine interaction with impressions that are actually earning revenue, producing
statistics that enhance the resale value of the campaign/impression package to
advertisers — reward for honest, value-adding engagement is not the same failure
mode as clicks-for-cash on fake impressions. The viewer's profile and demographic
preferences can still feed that reward vector.

**Also still live, unaffected by the correction:**
- The tip jar and decaying currency (3, 4) — unchanged, see below.
- A **comment/feedback box**, explicitly compared to a Play Store review feed:
  users share feedback about a website with each other; the site owner can engage
  or ignore at their discretion; the community-engagement value exists for users
  whether or not the owner participates, and the site never has to host or
  moderate it themselves.

**SlopOff's own sidebar (built the same day) is unrelated to any of this** — it's
a styled breakdown of SlopOff's own content-quality score, not an ad-review
surface. Keeping that boundary explicit on purpose, since this is exactly the kind
of scope-creep this document exists to catch early.

## What (3)+(4) actually are, once connected to a (corrected) reward mechanism

Read separately, the tip jar and the engagement-reward mechanism look like two
features. Read together, they're one circular economy: tips are the input,
site-owner wallets hold them but decay if left unclaimed, and the decayed value
doesn't disappear — it becomes the funding pool that pays viewers for genuine,
in-situ engagement with real, revenue-generating impressions. Dormant tip value
funds active participation instead of being captured by a platform operator or
simply lost. That's a real mechanism, not a slogan, *if* the decay-to-mint step is
made rigorous (see below).

## Two things flagged during capture, not yet resolved

**The wallet should be domain-bound, not IP-bound.** The original framing was "the
public key is set to the IP address of their domain." IP addresses aren't stable
identifiers — hosting migrations, CDNs, and load balancers mean a domain's IP can
change routinely or be several addresses at once. Binding custody to "whatever IP
this domain currently resolves to" means a routine hosting change locks the owner
out of their own wallet. The binding target should be the **domain name**, proven
by DNS control (a TXT record, the same domain-validation method Let's Encrypt
uses) — stable regardless of what IP or host sits behind it.

**How the decay actually mints, worked through:** for this to be more than "trust
us, it decays," the decay itself needs to be a deterministic, publicly verifiable
function — elapsed time × remaining balance × decay rate, something any node can
recompute independently, not something only a platform operator can observe
happened. That makes the decayed delta a *provable* event: burn it out of the
tip-wallet side, mint the equivalent into the reviewer-reward pool as a verifiable
consequence of that specific, recomputable burn — not an arbitrary top-up. This is
the same discipline CompuCoin already runs on (mint only off a provable,
counterparty-verifiable event, never a single party's say-so, per the dual-manifold
RFC this month). This would be a **new, distinct minting pathway** alongside
CompuCoin's existing SETTLE-record-based mint — it needs to be explicitly
reconciled with that existing rule, not bolted on silently alongside it. Concretely
unresolved:

- Is this a new token entirely, or does it extend CompuCoin / InterToken? InterToken
  already exists for "how hard was this work" premiums (per the dual-manifold RFC)
  — a decay-funded reviewer reward is a different shape (funded by *abandonment*,
  not by *work difficulty*), so it may want its own instrument rather than
  overloading an existing one.
- What's the actual decay rate / half-life? Needs a real number, not "it decays."
- Who verifies a decay-mint event in practice — does this ride on the same mesh
  consensus mechanism as P2PCP/P2PVP's existing mints, or does it need its own
  lighter-weight verification given it's a derived/calculated event rather than a
  worker-submitted result?
- Domain-control verification (the DNS TXT record check) needs an actual
  implementation path — who runs the check, how often is it re-verified, what
  happens if DNS control changes hands.

## Where this sits relative to what's actually built

Nothing here touches SlopOff, which is a separate, already-working, non-financial
piece (content-quality scoring only). This document is the record of the
reviewer-economy / tip-jar idea specifically, kept apart so SlopOff's own scope
doesn't quietly grow to include wallet and currency logic it was never meant to
carry. CAI/CF5's design gate decides whether and how this gets built; this note is
the input to that gate, not a commitment.

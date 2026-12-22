# SlopOff

A browser extension (Firefox, MV3) that scores any webpage for a specific genre of
AI-slop — fabricated "true-crime / tragedy" prose dressed up with engineered
emotional arcs, karmic-justice payoffs, stacked impossible coincidences,
pseudo-forensic precision, and engagement bait, while real reporting's
attribution ("police said", "according to the report") is conspicuously absent.

It flags a **style**, not a verdict on AI authorship — see
`docs/design/ai-flags-and-slop-flags.md` in the main repo for why that
distinction matters and is kept deliberately separate.

Explainable by design: every point of score comes with the exact phrase that
earned it, visible both in the on-page badge and the toolbar popup.

## Files

- `slop.js` — the scoring engine. A faithful JS port of `../slop_detector.py`;
  same signals, weights, caps, and the uniform-sentence-length test. Pure,
  dependency-free, exposes `window.SlopOff = { score, verdict, SIGNALS }`.
- `content.js` — runs on every page, extracts the main text, scores it, stores
  the result, and shows a small on-page badge once a page scores 25+.
- `popup.html` / `popup.js` / `popup.css` — the toolbar popup, reads the stored
  score for whichever tab is active.
- `background.js` — opens `onboarding.html` once, on first install.
- `onboarding.html` / `onboarding.css` — a one-time "get started" page (pin the
  extension, how the badge works) in the same spirit as other extensions'
  install walkthroughs.
- `content.css` — styling for the on-page badge.
- `options.html` / `options.js` / `options.css` — lets the user tune the
  on-page-badge display threshold (default 25, matching the "suspect — review"
  verdict boundary). The toolbar popup always shows the full score regardless
  of this setting; it only gates whether the badge appears unprompted.

## Load it (Firefox, temporary install for development)

1. `about:debugging#/runtime/this-firefox`
2. **Load Temporary Add-on…**
3. Select `manifest.json` in this directory

This is the *only* Firefox UI that accepts a raw, unpacked directory — the
regular Add-ons Manager's "Install Add-on From File" only accepts packaged,
signed `.xpi` files and will reject a loose `manifest.json` regardless of its
contents; that's not a bug, they're two different install mechanisms for two
different distribution shapes.

Before loading, it's worth running the real validator rather than trusting a
visual check:

```bash
npx web-ext@7 lint --source-dir karmicads/slopoff
```

(`web-ext@latest` currently requires a newer Node than this project's dev
environment ships; `@7` works against Node 18.)

## Testing

```bash
python3 karmicads/test_slop_ports_match.py
```

Confirms `slop.js` scores identically to `slop_detector.py` on both canonical
samples — against the Python module's own live `score()` output, not frozen
numbers, so a future change to one side that isn't mirrored in the other fails
loudly rather than drifting silently. Requires `node` on PATH.

## Status

Working end-to-end: loads clean (`web-ext lint` passes with zero
errors/warnings), scores pages, shows the badge, popup reads the same result,
the badge threshold is user-configurable, and the JS port is verified to match
the Python reference.

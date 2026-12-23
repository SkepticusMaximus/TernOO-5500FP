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
earned it, visible in both the sidebar and the toolbar popup.

## Files

- `slop.js` — the scoring engine. A faithful JS port of `../slop_detector.py`;
  same signals, weights, caps, and the uniform-sentence-length test. Pure,
  dependency-free, exposes `window.SlopOff = { score, verdict, SIGNALS }`.
- `content.js` — runs on every page, extracts the main text, scores it, stores
  the result, and — for pages scoring above the threshold — shows a slim tab
  on the right edge that expands into a sidebar with the full metrics
  breakdown (each signal, its point contribution as a proportional bar, and
  the exact phrase that triggered it).
- `content.css` — styling for the sidebar.
- `popup.html` / `popup.js` / `popup.css` — the toolbar popup, reads the stored
  score for whichever tab is active, regardless of whether it crossed the
  sidebar threshold.
- `background.js` — opens `onboarding.html` once, on first install.
- `onboarding.html` / `onboarding.css` — a one-time "get started" page
  explaining the sidebar, in the same spirit as other extensions' install
  walkthroughs. Deliberately does *not* count pinning the toolbar icon as a
  listed feature — browsers give extensions no way to request or prompt for
  that (confirmed against MDN's WebExtensions API docs, no difference between
  a temporary and a signed/permanent install), so it's a short practical note
  instead.
- `options.html` / `options.js` / `options.css` — lets the user tune the
  sidebar display threshold (default 25, matching the "suspect — review"
  verdict boundary). The toolbar popup always shows the full score regardless
  of this setting; it only gates whether the sidebar tab appears unprompted.
- `icon.svg` — the KarmicAds mark (yin-yang with a question mark), used for
  both the toolbar icon and the extension listing. A single SVG, not a PNG
  set — Firefox supports SVG icons natively; this isn't Chrome-portable as a
  result, which is fine since this extension targets Firefox specifically
  (`browser_specific_settings.gecko.id`) already.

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
errors/warnings), scores pages, shows the sidebar with the full breakdown,
popup reads the same result, the sidebar threshold is user-configurable, and
the JS port is verified to match the Python reference. Sidebar DOM/scoring
logic verified structurally (accessibility-tree snapshot, computed styles,
and a direct DOM `.click()` on the toggle); full pixel-screenshot
confirmation wasn't available in the dev environment at verification time —
worth a visual sanity check in a real loaded instance.

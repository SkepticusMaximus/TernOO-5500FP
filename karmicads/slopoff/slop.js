/* SlopOff — slop-scoring engine (JavaScript port of karmicads/slop_detector.py)
 *
 * Scores text on the HALLMARKS of fabricated "true-crime / tragedy" slop passed off
 * as real: engineered emotional arcs, karmic-justice payoffs, stacked impossible
 * coincidences, pseudo-forensic precision, engagement bait, and the tell-tale ABSENCE
 * of real journalism's attribution ("police said", "according to the report").
 *
 * Explainable by design: every point of score comes with the phrase that earned it.
 * This is only the linguistic layer — it flags a GENRE, it does not prove AI authorship.
 *
 * Faithful port of the Python reference. Signals, weights, caps, the attribution
 * subtraction and the uniform-sentence-length (CV < 0.45) test all match the original.
 * Pure, dependency-free; shared as a global `SlopOff` by the content script.
 */
var SlopOff = (function () {
  "use strict";

  // Allow both straight (') and curly (’) apostrophes in the engagement-bait patterns.
  var AP = "['’]?";

  // (weight, label, pattern) — each hit adds weight; the first match is kept as the example.
  var SIGNALS = [
    {
      weight: 14,
      label: "engagement bait",
      re: new RegExp(
        "\\b(you won" + AP + "t believe|watch (?:un)?til the end|by the end of this|" +
        "hold on to (?:that|both)|stay with me|the reason will (?:shock|surprise)|" +
        "what happened next|little did (?:he|she|they) know|doctors were stunned|" +
        "changed everything|you" + AP + "ll (?:see|understand) why)\\b",
        "gi"
      )
    },
    {
      weight: 12,
      label: "karmic-justice payoff",
      re: /\b(karma|poetic justice|got what (?:he|she|they) deserved|fate|destiny|comeuppance|justice was served|the irony)\b/gi
    },
    {
      weight: 12,
      label: "stacked coincidence",
      re: /\b(by sheer (?:luck|coincidence|chance)|against all odds|a miracle|just happened to|turned out to be|as luck would have it|of all people|the very same (?:day|man|woman))\b/gi
    },
    {
      weight: 10,
      label: "pseudo-forensic precision",
      re: /\b(neurogenic shock|carotid|laceration|subdural|hypoxia|exsanguination|cardiac arrest|blunt[- ]force|ligature)\b/gi
    },
    {
      weight: 9,
      label: "hyper-precise metric",
      re: /\b\d{1,3} (?:minutes?|seconds?|feet|metres?|meters?|degrees?)(?: and \d{1,3} (?:seconds?|degrees?))\b/gi
    },
    {
      weight: 8,
      label: "miracle recovery / reversal",
      re: /\b(a week later (?:she|he|they) (?:was|were) cured|walked \d+\s?(?:km|kilometres?|miles?)|cured|made a full recovery overnight|against the diagnosis|the error that saved)\b/gi
    }
  ];

  // Genuine-journalism attribution — each hit SUBTRACTS (real reporting sources its claims).
  var ATTRIBUTION = /\b(according to|police said|officials (?:said|confirmed)|in a statement|told reporters|court (?:documents|heard)|the report (?:found|states|said)|a spokesperson|coroner|authorities said|per (?:the )?records|\[\d+\]|\(\d{4}\))\b/gi;

  function findAll(text, re) {
    re.lastIndex = 0;
    var out = [], m;
    while ((m = re.exec(text)) !== null) {
      out.push(m[0]);
      if (m.index === re.lastIndex) re.lastIndex++; // guard against any zero-length match
    }
    return out;
  }

  function pstdev(arr) {
    var n = arr.length;
    if (n === 0) return 0;
    var mean = arr.reduce(function (a, b) { return a + b; }, 0) / n;
    var variance = arr.reduce(function (a, b) { return a + (b - mean) * (b - mean); }, 0) / n;
    return Math.sqrt(variance);
  }

  function clip(s, n) {
    s = String(s).replace(/\s+/g, " ").trim();
    return s.length > n ? s.slice(0, n) : s;
  }

  // Return { score: 0-100, reasons: [...] }. Higher = more likely fabricated slop.
  function score(text) {
    text = text || "";
    var pts = 0;
    var reasons = [];

    for (var i = 0; i < SIGNALS.length; i++) {
      var s = SIGNALS[i];
      var hits = findAll(text, s.re);
      if (hits.length) {
        var add = s.weight * Math.min(hits.length, 3); // cap each signal's contribution
        pts += add;
        reasons.push({
          sign: "+",
          points: add,
          label: s.label,
          count: hits.length,
          example: clip(hits[0], 40)
        });
      }
    }

    var attr = findAll(text, ATTRIBUTION);
    if (attr.length) {
      var sub = 10 * Math.min(attr.length, 4);
      pts -= sub;
      reasons.push({
        sign: "-",
        points: sub,
        label: "real-journalism attribution",
        count: attr.length,
        example: clip(attr[0], 40),
        note: "sources its claims"
      });
    }

    // Structural uniformity: AI prose runs to an even sentence length; real prose varies.
    var sents = text.split(/[.!?]+/).map(function (frag) {
      return frag.trim().split(/\s+/).filter(Boolean).length;
    }).filter(function (w) { return w > 2; });

    if (sents.length >= 6) {
      var mean = sents.reduce(function (a, b) { return a + b; }, 0) / sents.length;
      var cv = pstdev(sents) / (mean || 1);
      if (cv < 0.45) { // suspiciously uniform
        pts += 10;
        reasons.push({
          sign: "+",
          points: 10,
          label: "uniform sentence length",
          count: sents.length,
          note: "machine-even cadence (CV=" + cv.toFixed(2) + ")"
        });
      } else {
        reasons.push({
          sign: "ok",
          points: 0,
          label: "varied sentence length",
          count: sents.length,
          note: "CV=" + cv.toFixed(2)
        });
      }
    }

    var conf = Math.max(0, Math.min(100, pts));
    return { score: conf, reasons: reasons };
  }

  function verdict(conf) {
    return conf >= 45 ? "LIKELY FABRICATED SLOP"
         : conf >= 25 ? "SUSPECT — review"
         : "likely genuine";
  }

  var api = { score: score, verdict: verdict, SIGNALS: SIGNALS };

  // Expose on the global so content.js (same isolated world) can use it.
  if (typeof globalThis !== "undefined") globalThis.SlopOff = api;
  return api;
})();

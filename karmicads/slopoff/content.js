/* SlopOff — content script: scores the current page and surfaces the result.
 *
 * Runs after slop.js (same content_scripts entry, same isolated world), so
 * window.SlopOff is already available. Extracts the page's visible text,
 * scores it, stores the result for the popup, and shows a small on-page badge
 * when there's something worth flagging.
 */
(function () {
  "use strict";

  function extractText() {
    // Prefer <article>/<main> when the page has one — less nav/ad/comment noise —
    // otherwise fall back to the whole visible body text.
    var el = document.querySelector("article, main") || document.body;
    return el ? el.innerText : "";
  }

  function badgeClass(score) {
    return score >= 45 ? "bad" : score >= 25 ? "warn" : "ok";
  }

  function reasonLine(r) {
    var line = document.createElement("div");
    line.className = "slopoff-reason";
    var tag = r.sign === "-" ? "-" : r.sign === "ok" ? "ok" : "+";
    line.textContent = tag + (r.points ? r.points : "") + "  " + r.label +
      (r.count ? " (x" + r.count + ")" : "") +
      (r.example ? "  e.g. \"" + r.example + "\"" : "") +
      (r.note ? "  " + r.note : "");
    return line;
  }

  function buildBadge(record) {
    var wrap = document.createElement("div");
    wrap.id = "slopoff-badge";
    wrap.className = "slopoff-badge slopoff-" + badgeClass(record.score);

    var head = document.createElement("div");
    head.className = "slopoff-head";
    head.textContent = "SlopOff " + record.score + " — " + record.verdict;
    head.title = "Click for the full breakdown";
    wrap.appendChild(head);

    var panel = document.createElement("div");
    panel.className = "slopoff-panel";
    record.reasons.forEach(function (r) { panel.appendChild(reasonLine(r)); });
    wrap.appendChild(panel);

    head.addEventListener("click", function () {
      wrap.classList.toggle("slopoff-open");
    });

    return wrap;
  }

  var text = extractText();
  if (!text || text.trim().length < 40) return; // not enough text to score meaningfully

  var result = SlopOff.score(text);
  var record = {
    url: location.href,
    title: document.title,
    score: result.score,
    verdict: SlopOff.verdict(result.score),
    reasons: result.reasons,
    ts: Date.now()
  };

  var storageKey = "slopoff:" + location.href;
  var toStore = {};
  toStore[storageKey] = record;
  chrome.storage.local.set(toStore);

  // Only show the on-page badge for pages worth flagging — a clean score on
  // every page you visit is noise, not a feature. Threshold is user-configurable
  // (options.js); the toolbar popup always shows the full score regardless.
  chrome.storage.local.get(["slopoff:settings"], function (items) {
    var settings = items["slopoff:settings"] || {};
    var threshold = typeof settings.threshold === "number" ? settings.threshold : 25;
    if (record.score >= threshold && document.body) {
      document.body.appendChild(buildBadge(record));
    }
  });
})();

/* SlopOff — content script: scores the current page and surfaces the result.
 *
 * Runs after slop.js (same content_scripts entry, same isolated world), so
 * window.SlopOff is already available. Extracts the page's visible text,
 * scores it, stores the result for the popup, and — for pages worth
 * flagging — shows a collapsible sidebar with the full metrics breakdown.
 */
(function () {
  "use strict";

  var MAX_BAR_POINTS = 42; // engagement bait, weight 14 × cap 3 — the largest any single signal can score

  function extractText() {
    // Prefer <article>/<main> when the page has one — less nav/ad/comment noise —
    // otherwise fall back to the whole visible body text.
    var el = document.querySelector("article, main") || document.body;
    return el ? el.innerText : "";
  }

  function verdictClass(score) {
    return score >= 45 ? "bad" : score >= 25 ? "warn" : "ok";
  }

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text != null) node.textContent = text;
    return node;
  }

  function metricRow(r) {
    var row = el("div", "slopoff-metric slopoff-metric-" + (r.sign === "-" ? "neg" : r.sign === "ok" ? "neutral" : "pos"));

    var head = el("div", "slopoff-metric-head");
    head.appendChild(el("span", "slopoff-metric-label", r.label));
    head.appendChild(el("span", "slopoff-metric-points",
      (r.sign === "-" ? "−" : r.sign === "ok" ? "" : "+") + (r.points || "")));
    row.appendChild(head);

    var track = el("div", "slopoff-bar-track");
    var fill = el("div", "slopoff-bar-fill");
    var pct = Math.max(2, Math.min(100, Math.round((r.points || 0) / MAX_BAR_POINTS * 100)));
    fill.style.width = pct + "%";
    track.appendChild(fill);
    row.appendChild(track);

    var detail = (r.count ? "×" + r.count + "  " : "") +
      (r.example ? "“" + r.example + "”" : "") +
      (r.note ? (r.example ? "  — " : "") + r.note : "");
    if (detail) row.appendChild(el("div", "slopoff-metric-detail", detail));

    return row;
  }

  function buildSidebar(record) {
    var cls = verdictClass(record.score);

    var root = el("div", "slopoff-sidebar slopoff-" + cls);
    root.id = "slopoff-sidebar";

    var tab = el("button", "slopoff-tab");
    tab.title = "SlopOff " + record.score + " — " + record.verdict + " (click for the breakdown)";
    tab.innerHTML =
      '<svg viewBox="0 0 100 100" class="slopoff-tab-icon" aria-hidden="true">' +
      '<circle cx="50" cy="50" r="48" fill="#f5f5f7" stroke="#1c1c1e" stroke-width="3"/>' +
      '<path fill="#1c1c1e" d="M50,2 a24,24 0 0,1 0,48 a24,24 0 0,0 0,48 a48,48 0 0,1 0,-96 z"/>' +
      '<circle cx="50" cy="26" r="7" fill="#f5f5f7"/><circle cx="50" cy="74" r="7" fill="#1c1c1e"/>' +
      '</svg>';
    tab.appendChild(el("span", "slopoff-tab-score", String(record.score)));
    root.appendChild(tab);

    var panel = el("div", "slopoff-panel");

    var header = el("div", "slopoff-panel-header");
    header.appendChild(el("div", "slopoff-verdict", record.score + " — " + record.verdict));
    header.appendChild(el("div", "slopoff-site-title", record.title || record.url));
    panel.appendChild(header);

    var metrics = el("div", "slopoff-metrics");
    record.reasons.forEach(function (r) { metrics.appendChild(metricRow(r)); });
    if (!record.reasons.length) metrics.appendChild(el("p", "slopoff-empty", "No signals fired."));
    panel.appendChild(metrics);

    root.appendChild(panel);

    tab.addEventListener("click", function () {
      root.classList.toggle("slopoff-open");
    });

    return root;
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

  // Only show the sidebar for pages worth flagging — a clean score on every
  // page you visit is noise, not a feature. Threshold is user-configurable
  // (options.js); the toolbar popup always shows the full score regardless.
  chrome.storage.local.get(["slopoff:settings"], function (items) {
    var settings = items["slopoff:settings"] || {};
    var threshold = typeof settings.threshold === "number" ? settings.threshold : 25;
    if (record.score >= threshold && document.body) {
      document.body.appendChild(buildSidebar(record));
    }
  });
})();

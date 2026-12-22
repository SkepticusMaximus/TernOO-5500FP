/* SlopOff — popup: shows the stored score for the active tab. */
(function () {
  "use strict";

  function badgeClass(score) {
    return score >= 45 ? "bad" : score >= 25 ? "warn" : "ok";
  }

  function reasonLine(r) {
    var line = document.createElement("div");
    line.className = "reason";
    var tag = r.sign === "-" ? "-" : r.sign === "ok" ? "ok" : "+";
    line.textContent = tag + (r.points ? r.points : "") + "  " + r.label +
      (r.count ? " (x" + r.count + ")" : "") +
      (r.example ? "  e.g. \"" + r.example + "\"" : "") +
      (r.note ? "  " + r.note : "");
    return line;
  }

  function render(record) {
    var root = document.getElementById("root");
    root.innerHTML = "";

    if (!record) {
      var p = document.createElement("p");
      p.textContent = "No score yet for this page — reload it, or there wasn't enough text to score.";
      root.appendChild(p);
      return;
    }

    var head = document.createElement("h1");
    head.textContent = record.score + " — " + record.verdict;
    head.className = badgeClass(record.score);
    root.appendChild(head);

    var sub = document.createElement("p");
    sub.className = "subtitle";
    sub.textContent = record.title || record.url;
    root.appendChild(sub);

    var list = document.createElement("div");
    list.className = "reasons";
    (record.reasons || []).forEach(function (r) { list.appendChild(reasonLine(r)); });
    root.appendChild(list);
  }

  chrome.tabs.query({ active: true, currentWindow: true }, function (tabs) {
    var tab = tabs && tabs[0];
    if (!tab || !tab.url) { render(null); return; }
    var key = "slopoff:" + tab.url;
    chrome.storage.local.get([key], function (items) {
      render(items[key]);
    });
  });
})();

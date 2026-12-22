/* SlopOff — options: badge-display threshold, persisted to chrome.storage.local. */
(function () {
  "use strict";

  var SETTINGS_KEY = "slopoff:settings";
  var DEFAULT_THRESHOLD = 25;
  var saveTimer = null;

  var slider = document.getElementById("threshold");
  var valueLabel = document.getElementById("threshold-value");
  var status = document.getElementById("status");

  function render(threshold) {
    slider.value = threshold;
    valueLabel.textContent = threshold;
  }

  function save(threshold) {
    var toStore = {};
    toStore[SETTINGS_KEY] = { threshold: threshold };
    chrome.storage.local.set(toStore, function () {
      status.textContent = "Saved.";
      clearTimeout(saveTimer);
      saveTimer = setTimeout(function () { status.textContent = ""; }, 1500);
    });
  }

  chrome.storage.local.get([SETTINGS_KEY], function (items) {
    var settings = items[SETTINGS_KEY] || {};
    render(typeof settings.threshold === "number" ? settings.threshold : DEFAULT_THRESHOLD);
  });

  slider.addEventListener("input", function () {
    valueLabel.textContent = slider.value;
  });

  slider.addEventListener("change", function () {
    save(parseInt(slider.value, 10));
  });
})();

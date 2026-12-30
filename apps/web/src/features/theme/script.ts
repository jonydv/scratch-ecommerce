export const THEME_STORAGE_KEY = "theme";

/**
 * Runs before the first paint, so a saved theme never flashes. It also handles the
 * button, which is why the button needs no React in the browser.
 */
export const THEME_SCRIPT = `(function () {
  var key = "${THEME_STORAGE_KEY}";
  var root = document.documentElement;
  try {
    var saved = localStorage.getItem(key);
    if (saved === "light" || saved === "dark") root.dataset.theme = saved;
  } catch (e) {}
  document.addEventListener("click", function (event) {
    if (!event.target.closest("[data-theme-toggle]")) return;
    var current = root.dataset.theme ||
      (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
    var next = current === "dark" ? "light" : "dark";
    root.dataset.theme = next;
    try { localStorage.setItem(key, next); } catch (e) {}
  });
})();`;

const themeSelect = document.querySelector("#theme");

function applyTheme(theme) {
  if (theme === "system") {
    delete document.documentElement.dataset.theme;
  } else {
    document.documentElement.dataset.theme = theme;
  }
}

try {
  const stored = localStorage.getItem("site-theme");
  if (["system", "light", "dark"].includes(stored)) {
    themeSelect.value = stored;
  }
} catch {
  // Theme selection still works when persistence is unavailable.
}

applyTheme(themeSelect.value);
document.querySelector("#theme-control").hidden = false;
themeSelect.addEventListener("change", () => {
  applyTheme(themeSelect.value);
  try {
    localStorage.setItem("site-theme", themeSelect.value);
  } catch {
    // Keep the selection until this page closes.
  }
});

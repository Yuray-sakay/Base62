(() => {
  let theme = 'dark';
  try {
    if (localStorage.getItem('theme') === 'bright') theme = 'bright';
  } catch { /* Themes still work when browser storage is unavailable. */ }
  document.documentElement.dataset.theme = theme;
  document.addEventListener('DOMContentLoaded', () => {
    const toggle = document.getElementById('theme-toggle');
    function updateToggle() {
      const next = document.documentElement.dataset.theme === 'dark' ? 'Bright' : 'Dark';
      toggle.textContent = next + ' mode';
      toggle.setAttribute('aria-label', 'Switch to ' + next.toLowerCase() + ' mode');
    }
    updateToggle();
    toggle.addEventListener('click', () => {
      const next = document.documentElement.dataset.theme === 'dark' ? 'bright' : 'dark';
      document.documentElement.dataset.theme = next;
      try { localStorage.setItem('theme', next); } catch { /* Optional persistence. */ }
      updateToggle();
    });
  });
})();

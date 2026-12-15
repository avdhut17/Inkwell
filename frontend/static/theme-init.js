// Theme initialization - prevent flash of wrong theme.
// External file (not inline) so a strict script-src 'self' CSP can be used.
(function() {
    try {
        var theme = localStorage.getItem('theme') || 'dark';
        document.documentElement.setAttribute('data-theme', theme);
        var meta = document.querySelector('meta[name="theme-color"]');
        if (meta) {
            meta.setAttribute('content', theme === 'dark' ? '#1B2632' : '#EEE9DF');
        }
    } catch {
        // localStorage unavailable (e.g. private mode) - non-fatal, default theme stays.
    }
})();

/* Local disclosure only. No form, transport, storage, logging or generated replies. */
(() => {
  const toggle = document.getElementById('assistant-toggle');
  const panel = document.getElementById('assistant-panel');
  const message = document.getElementById('assistant-message');
  if (!toggle || !panel || !message) return;
  function close() {
    message.value = '';
    toggle.setAttribute('aria-expanded', 'false');
    toggle.focus();
    panel.hidden = true;
  }
  toggle.hidden = false;
  toggle.addEventListener('click', () => {
    if (!panel.hidden) return close();
    panel.hidden = false;
    toggle.setAttribute('aria-expanded', 'true');
    message.focus();
  });
  document.getElementById('assistant-close').addEventListener('click', close);
  document.getElementById('assistant-minimise').addEventListener('click', close);
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && !panel.hidden) {
      event.preventDefault();
      close();
    }
  });
  message.addEventListener('keydown', (event) => {
    if (event.key === 'Enter') event.preventDefault();
  });
  window.addEventListener('pagehide', () => { message.value = ''; });
})();

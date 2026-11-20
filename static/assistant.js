/* Local disclosure only. No form, transport, storage, logging or generated replies. */
(() => {
  const toggle = document.getElementById('assistant-toggle');
  const panel = document.getElementById('assistant-panel');
  const message = document.getElementById('assistant-message');
  if (!toggle || !panel || !message) return;
  function fitMessage() {
    const style = window.getComputedStyle(message);
    const padding = parseFloat(style.paddingTop) + parseFloat(style.paddingBottom);
    const borders = parseFloat(style.borderTopWidth) + parseFloat(style.borderBottomWidth);
    const maximum = parseFloat(style.lineHeight) * 4 + padding + borders;
    message.style.height = 'auto';
    message.style.height = Math.min(message.scrollHeight + borders, maximum) + 'px';
    message.style.overflowY = message.scrollHeight + borders > maximum ? 'auto' : 'hidden';
  }
  function close() {
    message.value = '';
    message.style.height = '';
    message.style.overflowY = '';
    toggle.setAttribute('aria-expanded', 'false');
    toggle.focus();
    panel.hidden = true;
  }
  toggle.hidden = false;
  toggle.addEventListener('click', () => {
    if (!panel.hidden) return close();
    panel.hidden = false;
    toggle.setAttribute('aria-expanded', 'true');
    fitMessage();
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
  message.addEventListener('input', fitMessage);
  window.addEventListener('resize', () => { if (!panel.hidden) fitMessage(); });
  window.addEventListener('pagehide', () => { message.value = ''; });
})();

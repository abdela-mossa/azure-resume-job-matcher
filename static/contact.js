/* Presentation only. This never enables the disabled form or transmits data. */
(() => {
  const message = document.getElementById('contact-message');
  const counter = document.getElementById('contact-message-count');
  if (!message || !counter) return;
  function updateCount() {
    counter.textContent = `${message.value.length.toLocaleString('en-US')} of 2,000 characters used`;
  }
  message.addEventListener('input', updateCount);
  updateCount();
})();

/* Only available intake may submit through the existing saved-receipt route. */
(() => {
  const form = document.getElementById('contact-form');
  const message = document.getElementById('contact-message');
  const counter = document.getElementById('contact-message-count');
  const button = document.getElementById('contact-submit');
  const feedback = document.getElementById('contact-feedback');
  if (!form || !message || !counter || !button || !feedback) return;
  function validate() {
    for (const field of [document.getElementById('contact-subject'), message]) {
      field.setCustomValidity(field.value.trim() ? '' : 'Enter text containing more than spaces.');
    }
    counter.textContent = `${message.value.length.toLocaleString('en-US')} of 2,000 characters used`;
  }
  form.addEventListener('input', () => { feedback.hidden = true; validate(); });
  form.addEventListener('submit', event => {
    validate();
    if (!form.reportValidity()) { event.preventDefault(); return; }
    if (form.dataset.available !== 'true' || form.dataset.submitting === 'true') { event.preventDefault(); return; }
    form.dataset.submitting = 'true';
    form.setAttribute('aria-busy', 'true');
    button.disabled = true;
    feedback.textContent = 'Saving your request. Please wait for confirmation.';
    feedback.hidden = false;
  });
  validate();
  button.disabled = form.dataset.available !== 'true';
  window.addEventListener('pageshow', () => {
    delete form.dataset.submitting;
    form.removeAttribute('aria-busy');
    button.disabled = form.dataset.available !== 'true';
  });
})();

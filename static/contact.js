/* Front-end demo only: never transmit contact values or attachments. */
(() => {
  const form = document.getElementById('contact-form');
  const message = document.getElementById('contact-message');
  const counter = document.getElementById('contact-message-count');
  const attachment = document.getElementById('contact-attachment');
  const button = document.getElementById('contact-submit');
  const feedback = document.getElementById('contact-feedback');
  if (!form || !message || !counter || !attachment || !button || !feedback) return;
  function validate() {
    for (const field of [document.getElementById('contact-subject'), message]) {
      field.setCustomValidity(field.value.trim() ? '' : 'Enter text containing more than spaces.');
    }
    const files = Array.from(attachment.files || []);
    attachment.setCustomValidity(files.length > 2 || files.some(file =>
      !/\.(pdf|png|jpe?g)$/i.test(file.name) || file.size === 0 || file.size > 5 * 1024 * 1024)
      ? 'Choose up to two nonempty PDF, PNG or JPEG files, maximum 5 MB each.' : '');
    counter.textContent = `${message.value.length.toLocaleString('en-US')} of 2,000 characters used`;
  }
  form.addEventListener('input', () => { feedback.hidden = true; validate(); });
  attachment.addEventListener('change', () => { feedback.hidden = true; validate(); });
  form.addEventListener('submit', event => {
    event.preventDefault();
    validate();
    if (!form.reportValidity()) return;
    feedback.textContent = 'Demo check complete. Backend not connected: your request and attachments were not sent or saved. Your entries remain here for editing.';
    feedback.hidden = false;
    feedback.focus();
  });
  validate();
  button.disabled = false;
})();

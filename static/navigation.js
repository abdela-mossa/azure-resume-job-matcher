/* A disclosure navigation: ordinary links, with no menu-role focus trapping. */
(() => {
  const header = document.querySelector('[data-navigation]');
  if (!header) return;
  const button = header.querySelector('.menu-toggle');
  const navigation = document.getElementById(button.getAttribute('aria-controls'));
  const narrow = window.matchMedia('(max-width: 1000px)');

  function setOpen(open) {
    button.setAttribute('aria-expanded', String(open));
    navigation.hidden = narrow.matches && !open;
  }

  function syncLayout() {
    if (narrow.matches) button.hidden = false;
    // Move focus before hiding whichever control the new layout removes.
    if (narrow.matches && navigation.contains(document.activeElement)) button.focus();
    if (!narrow.matches && document.activeElement === button) {
      navigation.hidden = false;
      navigation.querySelector('a').focus();
    }
    button.hidden = !narrow.matches;
    setOpen(false);
  }

  button.addEventListener('click', () => {
    setOpen(button.getAttribute('aria-expanded') !== 'true');
  });
  header.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && narrow.matches && button.getAttribute('aria-expanded') === 'true') {
      event.preventDefault();
      button.focus();
      setOpen(false);
    }
  });
  narrow.addEventListener('change', syncLayout);
  syncLayout();
})();

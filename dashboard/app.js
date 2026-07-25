document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('[data-field]').forEach((node) => node.setAttribute('aria-readonly', 'true'));
});

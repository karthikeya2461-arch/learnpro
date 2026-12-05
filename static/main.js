// Dismiss flash messages after 5 seconds.
setTimeout(() => {
  document.querySelectorAll('.flash').forEach(el => el.remove());
}, 5000);

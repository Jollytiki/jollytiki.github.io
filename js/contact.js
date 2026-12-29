// Address assembled in script so basic spam scrapers don't harvest it from the page source
(function () {
  const addr = ['crowley', 'jollytiki.com'].join('@');
  const a = document.createElement('a');
  a.href = 'mailto:' + addr;
  a.textContent = addr;
  document.getElementById('contact-email').replaceChildren(a);
})();

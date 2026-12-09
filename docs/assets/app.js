(function () {
  'use strict';

  var links = Array.prototype.slice.call(document.querySelectorAll('.toc a[href^="#"]'));
  if (!links.length) return;

  var byId = {};
  var targets = [];
  links.forEach(function (a) {
    var id = decodeURIComponent(a.getAttribute('href').slice(1));
    var el = document.getElementById(id);
    if (!el) return;
    byId[id] = a;
    targets.push(el);
  });
  if (!targets.length) return;

  var current = null;
  function setActive(id) {
    if (id === current) return;
    current = id;
    links.forEach(function (a) { a.classList.remove('active'); });
    var link = byId[id];
    if (!link) return;
    link.classList.add('active');
    var parent = link.closest('li');
    if (parent) parent = parent.parentElement && parent.parentElement.closest('li');
    if (parent && parent.firstElementChild && parent.firstElementChild.tagName === 'A') {
      parent.firstElementChild.classList.add('active');
    }
  }

  function pick() {
    var offset = 96;
    var best = targets[0];
    for (var i = 0; i < targets.length; i++) {
      if (targets[i].getBoundingClientRect().top - offset <= 0) best = targets[i];
      else break;
    }
    if (window.scrollY < 40) best = targets[0];
    if (best && best.id) setActive(best.id);
  }

  var ticking = false;
  function onScroll() {
    if (ticking) return;
    ticking = true;
    window.requestAnimationFrame(function () {
      ticking = false;
      pick();
    });
  }

  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll);
  pick();
})();

(() => {
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const finePointer = window.matchMedia('(hover: hover) and (pointer: fine)').matches;

  /* Header: mobile menu + hairline once scrolled */
  const header = document.querySelector('.site-header');
  const toggle = document.querySelector('.nav-toggle');
  if (toggle) {
    toggle.addEventListener('click', () => {
      const open = header.classList.toggle('open');
      toggle.setAttribute('aria-expanded', open);
    });
  }
  const onScroll = () => header && header.classList.toggle('scrolled', window.scrollY > 8);
  onScroll();
  window.addEventListener('scroll', onScroll, { passive: true });

  /* Hero: click the photo stack to bring the next project to the front */
  const stack = document.querySelector('[data-stack]');
  if (stack) {
    stack.setAttribute('role', 'button');
    stack.tabIndex = 0;
    const shuffle = () => stack.appendChild(stack.firstElementChild);
    stack.addEventListener('click', shuffle);
    stack.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); shuffle(); } });
  }

  /* Floating image that follows the cursor (services + work list) */
  function follow(items, img) {
    if (!img || !finePointer) return;
    items.forEach((el) => {
      el.addEventListener('mouseenter', () => { img.src = el.dataset.img; img.classList.add('on'); });
      el.addEventListener('mouseleave', () => img.classList.remove('on'));
      el.addEventListener('mousemove', (e) => { img.style.left = (e.clientX + 150) + 'px'; img.style.top = e.clientY + 'px'; });
    });
  }

  /* Services: hover shows a project image; click/tap opens the description */
  const svcs = document.querySelectorAll('.svc');
  follow(svcs, document.querySelector('.svc-float'));
  svcs.forEach((s) => s.addEventListener('click', () => {
    const wasOpen = s.classList.contains('is-open');
    svcs.forEach((o) => { o.classList.remove('is-open'); o.setAttribute('aria-expanded', 'false'); });
    if (!wasOpen) { s.classList.add('is-open'); s.setAttribute('aria-expanded', 'true'); }
  }));

  /* Work list */
  follow(document.querySelectorAll('.wr'), document.querySelector('.wr-float'));

  /* Clients: names highlight one at a time and swap the image */
  const names = [...document.querySelectorAll('.cl')];
  if (names.length) {
    const img = document.querySelector('.cl-img');
    const what = document.querySelector('.cl-what');
    const link = document.querySelector('.cl-link');
    let i = 0, timer;
    const show = (n) => {
      i = n;
      names.forEach((el, k) => el.classList.toggle('is-on', k === n));
      const el = names[n];
      img.src = el.dataset.img;
      what.textContent = el.dataset.what;
      if (el.dataset.href) { link.href = el.dataset.href; link.hidden = false; } else { link.hidden = true; }
    };
    const play = () => { if (!reduce) timer = setInterval(() => show((i + 1) % names.length), 2600); };
    const stop = () => clearInterval(timer);
    names.forEach((el, k) => {
      el.addEventListener('mouseenter', () => { stop(); show(k); });
      el.addEventListener('focus', () => { stop(); show(k); });
      el.addEventListener('click', () => { stop(); show(k); });
    });
    document.querySelector('.cl-names').addEventListener('mouseleave', () => { stop(); play(); });
    // preload so swaps are instant
    names.forEach((el) => { const p = new Image(); p.src = el.dataset.img; });
    // only cycle while the section is on screen
    new IntersectionObserver(([e]) => { stop(); if (e.isIntersecting) play(); }).observe(img);
  }

  /* Process: stacked cards, click a tab to bring that step forward */
  const pstack = document.querySelector('[data-process]');
  if (pstack) {
    const cards = [...pstack.querySelectorAll('.p-card')];
    let order = cards.map((_, k) => k).reverse(); // last step in front, step 01 on top of the pile
    const render = () => cards.forEach((c, k) => {
      const pos = order.indexOf(k);
      c.dataset.pos = pos;
      c.querySelector('.p-tab').setAttribute('aria-expanded', pos === 0);
    });
    cards.forEach((c, k) => c.querySelector('.p-tab').addEventListener('click', () => {
      order = [k, ...order.filter((x) => x !== k).sort((a, b) => b - a)];
      render();
    }));
    render();
  }

  /* Footer year */
  document.querySelectorAll('[data-year]').forEach((el) => (el.textContent = new Date().getFullYear()));
})();

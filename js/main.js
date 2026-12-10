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

/* ===== v3: work filters, case study progress, table of contents, sticky CTA ===== */
(() => {
  /* Work index filters */
  const chips = document.querySelectorAll('[data-filter]');
  const cards = document.querySelectorAll('.cc');
  if (cards.length) {
    const count = document.querySelector('.f-count');
    const empty = document.querySelector('.f-empty');
    const apply = (f) => {
      let n = 0;
      cards.forEach((c) => {
        const show = f === 'All' || c.dataset.services.split('|').includes(f);
        c.hidden = !show; if (show) n++;
      });
      document.querySelectorAll('.chip').forEach((ch) => {
        const on = ch.dataset.filter === f;
        ch.classList.toggle('is-on', on); ch.setAttribute('aria-pressed', on);
      });
      count.textContent = n + (n === 1 ? ' case study' : ' case studies');
      empty.hidden = n > 0;
      const url = new URL(location); f === 'All' ? url.searchParams.delete('service') : url.searchParams.set('service', f);
      history.replaceState(null, '', url);
    };
    chips.forEach((ch) => ch.addEventListener('click', () => apply(ch.dataset.filter)));
    apply(new URL(location).searchParams.get('service') || 'All');
  }

  /* Case study: reading progress */
  const bar = document.querySelector('.progress span');
  const sticky = document.querySelector('.sticky-cta');
  const mid = document.querySelector('.cs-mid');
  if (bar) {
    const onScroll = () => {
      const h = document.documentElement;
      const p = h.scrollTop / Math.max(1, h.scrollHeight - h.clientHeight);
      bar.style.transform = `scaleX(${Math.min(1, p)})`;
      if (sticky && mid) {
        const past = h.scrollTop > window.innerHeight * 0.8;
        const atCta = mid.getBoundingClientRect().top < window.innerHeight;
        const on = past && !atCta;
        sticky.classList.toggle('on', on);
        sticky.setAttribute('aria-hidden', !on);
        sticky.querySelector('a').tabIndex = on ? 0 : -1;
      }
    };
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
  }

  /* Case study: highlight the section you're reading */
  const links = [...document.querySelectorAll('.toc a')];
  if (links.length) {
    const map = new Map(links.map((a) => [a.getAttribute('href').slice(1), a]));
    const io = new IntersectionObserver((entries) => {
      entries.forEach((e) => {
        if (e.isIntersecting) {
          links.forEach((a) => a.classList.remove('is-active'));
          const a = map.get(e.target.id); if (a) a.classList.add('is-active');
        }
      });
    }, { rootMargin: '-30% 0px -60% 0px' });
    map.forEach((_, id) => { const el = document.getElementById(id); if (el) io.observe(el); });
  }
})();

/* ===== v4: before/after slider + lightbox ===== */
(() => {
  document.querySelectorAll('.compare').forEach((fig) => {
    const input = fig.querySelector('input');
    const set = () => fig.style.setProperty('--pos', input.value + '%');
    input.addEventListener('input', set); set();
  });

  const lb = document.querySelector('.lightbox');
  const zooms = [...document.querySelectorAll('.zoom')];
  if (!lb || !zooms.length) return;
  const img = lb.querySelector('img');
  const count = lb.querySelector('.lb-count');
  let i = 0;
  const show = (n) => {
    i = (n + zooms.length) % zooms.length;
    img.src = zooms[i].dataset.full;
    img.alt = zooms[i].querySelector('img').alt;
    count.textContent = `${i + 1} / ${zooms.length}`;
  };
  zooms.forEach((z, k) => z.addEventListener('click', () => { show(k); lb.showModal(); }));
  lb.querySelector('.lb-close').addEventListener('click', () => lb.close());
  lb.querySelector('.lb-prev').addEventListener('click', () => show(i - 1));
  lb.querySelector('.lb-next').addEventListener('click', () => show(i + 1));
  lb.addEventListener('click', (e) => { if (e.target === lb) lb.close(); });
  lb.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowRight') show(i + 1);
    if (e.key === 'ArrowLeft') show(i - 1);
  });
})();

/* ===== v5/v7: rotating hero word + progress bar ===== */
(() => {
  const words = [...document.querySelectorAll('.rot-word')];
  if (words.length < 2) return;
  const bars = [...document.querySelectorAll('.rot-bar span')];
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let i = 0;
  const mark = () => bars.forEach((b, k) => {
    b.classList.remove('run', 'done');
    if (k < i) b.classList.add('done');
  });
  const run = () => { mark(); const b = bars[i]; if (b && !reduce) { void b.offsetWidth; b.classList.add('run'); } else if (b) b.classList.add('done'); };
  run();
  setInterval(() => {
    const prev = words[i];
    i = (i + 1) % words.length;
    prev.classList.remove('is-on'); prev.classList.add('is-out');
    setTimeout(() => prev.classList.remove('is-out'), 600);
    words[i].classList.add('is-on');
    run();
  }, 2200);
})();

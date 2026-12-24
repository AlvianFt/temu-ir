// Interaksi semua halaman. Tanpa JavaScript, pencarian dan isi halaman tetap berfungsi.
(() => {
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const koran = window.koran;

  // Memutar ulang animasi CSS satu kali.
  const replay = (el, name) => {
    if (!el) return;
    el.classList.remove(name);
    void el.getBoundingClientRect();
    el.classList.add(name);
    el.addEventListener('animationend', e => e.target === el && el.classList.remove(name), { once: true });
  };

  // Mata maskot mengikuti kursor atau kolom yang sedang diketik.
  const look = (x, y) => $$('.mascot').forEach(m => {
    const box = m.getBoundingClientRect();
    if (box.bottom < 0 || box.top > innerHeight) return;
    const dx = x - (box.left + box.width * .47), dy = y - (box.top + box.height * .45);
    const far = Math.hypot(dx, dy) || 1, reach = Math.min(9, far / 14);
    $('.m-pupil', m).style.transform = `translate(${dx / far * reach}px,${dy / far * reach}px)`;
  });
  let waiting = false;
  if (!calm) addEventListener('pointermove', e => {
    if (waiting) return;
    waiting = true;
    requestAnimationFrame(() => { look(e.clientX, e.clientY); waiting = false; });
  }, { passive: true });


  // Pencarian tanpa memuat ulang halaman: isi baru diambil, lalu tiap bagian bergerak dari tempat lamanya.
  const glide = 'cubic-bezier(.2,.8,.2,1)';
  let trip = 0;
  const key = card => card.closest('section').id + card.dataset.doc;
  const snapshot = () => ({
    parts: new Map($$('main [data-flip]').map(el => [el.dataset.flip, el.getBoundingClientRect()])),
    cards: new Map($$('.card[data-doc]').map(el => [key(el), { el, rect: el.getBoundingClientRect() }])),
  });

  function settle(before) {
    $$('main [data-flip]').forEach((el, i) => {
      const a = before.parts.get(el.dataset.flip), b = el.getBoundingClientRect();
      if (!a || !b.width) return;
      const dx = a.left - b.left, dy = a.top - b.top, name = el.dataset.flip;
      if (Math.abs(dx) + Math.abs(dy) < 2 && Math.abs(a.width - b.width) < 2) return;
      const from = name === 'maskot' ? { transform: `translate(${dx}px,${dy}px) scale(${a.width / b.width})`, transformOrigin: '0 0' } : name === 'kolom' ? { transform: `translate(${dx}px,${dy}px)`, width: a.width + 'px' } : { transform: `translate(${dx}px,${dy}px)` };
      const to = name === 'maskot' ? { transform: 'none', transformOrigin: '0 0' } : name === 'kolom' ? { transform: 'none', width: b.width + 'px' } : { transform: 'none' };
      el.animate([from, to], { duration: 460, delay: name === 'maskot' || name === 'kolom' ? 0 : 30 + i * 14, easing: glide, fill: 'backwards' });
    });
    // Kartu yang bertahan bergeser ke urutan barunya. Kartu baru muncul perlahan di tempatnya.
    $$('.card[data-doc]').forEach((card, i) => {
      const now = card.getBoundingClientRect(), old = before.cards.get(key(card));
      before.cards.delete(key(card));
      const wait = Math.min(i, 9) * 35;
      if (old) {
        const dy = old.rect.top - now.top;
        if (Math.abs(dy) > 2) card.animate([{ transform: `translateY(${dy}px)` }, { transform: 'none' }], { duration: 520, easing: glide });
        return;
      }
      card.animate([{ opacity: 0, transform: 'translateY(14px)' }, { opacity: 1, transform: 'none' }], { duration: 320, delay: wait, easing: 'ease-out', fill: 'backwards' });
    });
  }

  // Kartu yang tersisih memudar di tempatnya.
  function leave(before) {
    before.cards.forEach(({ el, rect }, k) => {
      if (rect.bottom < 0 || rect.top > innerHeight) return;
      const ghost = el.cloneNode(true);
      ghost.className = 'card ghost ' + (k.startsWith('hasil-') ? 'method-' + k.slice(6).replace(el.dataset.doc, '') : '');
      ghost.style.cssText = `left:${rect.left}px;top:${rect.top}px;width:${rect.width}px;height:${rect.height}px`;
      ghost.inert = true;
      document.body.append(ghost);
      ghost.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 200, easing: 'ease-out' }).finished.finally(() => ghost.remove());
    });
  }

  async function go(url, { record = true } = {}) {
    const mine = ++trip, fromHome = !!$('.hero'), focus = document.activeElement?.closest('.options') ? document.activeElement : null;
    const began = performance.now();
    if (fromHome) koran?.set('cari');
    let page;
    try {
      const response = await fetch(url);
      if (!response.ok) throw new Error(response.status);
      page = new DOMParser().parseFromString(await response.text(), 'text/html');
    } catch { location.href = url; return; }
    // Lembar yang cocok diberi waktu sebentar untuk masuk ke maskot. Angka milidetik di halaman tetap waktu pencarian yang sebenarnya.
    if (fromHome && !calm) await new Promise(r => setTimeout(r, Math.max(0, 420 - (performance.now() - began))));
    if (mine !== trip) return;
    const before = snapshot();
    if (record) history.pushState(null, '', url);
    document.title = page.title;
    $('main').replaceChildren(...$('main', page).childNodes);
    document.documentElement.classList.add('swapped');
    if (fromHome || $('.hero')) scrollTo(0, 0);
    init();
    if (!calm) { settle(before); if (!$('.hero')) leave(before); }
    const again = focus && $(`.options input[name="${focus.name}"][value="${focus.value}"]`);
    if (again) again.focus({ preventScroll: true }); else $('.results-top h1')?.focus({ preventScroll: true });
  }
  const searchUrl = form => form.getAttribute('action') + '?' + new URLSearchParams(new FormData(form));
  if (koran) {
    addEventListener('popstate', () => { if (location.pathname === $('.brand').pathname) go(location.href, { record: false }); });
    document.addEventListener('click', e => {
      const link = e.target.closest('main a[href]');
      if (!link || e.defaultPrevented || e.button || e.ctrlKey || e.metaKey || e.shiftKey || link.target || link.origin !== location.origin || link.pathname !== $('.brand').pathname || !link.search) return;
      e.preventDefault();
      go(link.href);
    });
    // Klik di mana pun pada bagian atas mendorong lembar di sekitarnya.
    document.addEventListener('pointerdown', e => { if (e.target.closest('.band') === $('.band')) koran.push(e.clientX, e.clientY); });
  }

  // Dipanggil saat halaman dibuka dan setiap kali isi halaman diganti.
  function init() {
  const mascot = $('#mascot'), bubble = $('#bubble'), query = $('#query'), form = $('.search-form');
  const hop = () => replay(mascot && $('.mascot', mascot), 'is-hopping');
  const say = text => { if (bubble && bubble.textContent !== text) { bubble.textContent = text; replay(bubble, 'is-new'); } };

  const facts = ['Tiap lembar koran di sini adalah satu artikel.', 'Semantic Search selalu memberi hasil, walaupun tidak ada yang cocok.', 'Kata yang jarang muncul justru paling berguna untuk mencari.', 'Hybrid memakai peringkat, bukan skor mentah.'];
  let fact = 0;
  if ($('.hero')) mascot.addEventListener('click', () => { hop(); say(facts[fact++ % facts.length]); });

  if (form) {
    const greeting = bubble?.textContent, chosen = () => $('input[name=method]:checked', form).value;
    const read = () => query.value.toLowerCase().trim().split(/\s+/).filter(w => w.length > 1);
    const react = () => {
      const words = read(), n = koran?.match(words) ?? 0;
      if (!words.length) { return say('Tulis saja, aku siap mencari!'); }
      say(n ? `${n} judul memuat ${words.length > 1 ? 'semua kata ini' : 'kata ini'}.` : 'Tidak ada di judul, tetapi isinya bisa saja cocok.');
    };
    koran?.method(chosen());
    if ($('.hero')) {
      koran?.set('sebar');
      query.addEventListener('focus', react);
      query.addEventListener('input', () => {
        const box = query.getBoundingClientRect();
        look(box.left + Math.min(box.width, 40 + query.value.length * 9), box.top + 30);
        react();
      });
      query.addEventListener('blur', () => setTimeout(() => {
        if (!query.isConnected || query.value.trim() || form.contains(document.activeElement) || koran?.mode === 'cari') return;
        koran?.set('sebar'); say(greeting);
      }, 150));
      const hints = { tfidf: 'TF-IDF: aku hitung bobot tiap kata.', bm25: 'BM25: aku cari kata yang sama.', semantic: 'Semantic: aku bandingkan vektor kalimatnya.', hybrid: 'Hybrid: aku pakai BM25 dan Semantic.', compare: 'Empat metode sekaligus? Ayo bandingkan!' };
      $$('input[name=method]', form).forEach(r => r.addEventListener('change', () => { hop(); say(hints[r.value]); koran?.method(r.value); }));
    } else {
      koran?.set('rak');
      koran?.hits($$('.card[data-doc]').map(c => c.dataset.doc));
      $$('.card[data-doc]').forEach(c => c.addEventListener('pointerenter', () => koran?.nudge(c.dataset.doc)));
    }
    koran?.measure();

    form.addEventListener('submit', e => {
      const button = $('button[type=submit]', form);
      button.classList.add('is-loading');
      $('span', button).textContent = 'Mencari…';
      say('Sebentar, aku cari dulu!');
      if (!koran) return;
      e.preventDefault();
      hop();
      if (matchMedia('(pointer: coarse)').matches) query.blur();
      go(searchUrl(form));
    });
    // Klik langsung mengirim; pilihan lewat tombol panah menunggu Enter supaya tidak berpindah tiba-tiba.
    $$('[data-autosubmit]', form).forEach(group => {
      let pointer = false;
      group.addEventListener('pointerdown', () => { pointer = true; });
      group.addEventListener('keydown', () => { pointer = false; });
      group.addEventListener('change', () => { if (pointer) form.requestSubmit(); });
    });
  }

  $('#to-search')?.addEventListener('click', e => { e.preventDefault(); query.focus({ preventScroll: true }); scrollTo({ top: 0, behavior: calm ? 'auto' : 'smooth' }); });

  // Bagian muncul dan batang tumbuh saat terlihat.
  const grow = root => $$('[data-grow]', root).forEach(bar => {
    if (calm) return;
    const value = bar.style.getPropertyValue('--v');
    bar.style.setProperty('--v', 0);
    void bar.offsetWidth;
    requestAnimationFrame(() => bar.style.setProperty('--v', value));
  });
  const seen = new IntersectionObserver(entries => entries.forEach(e => {
    if (!e.isIntersecting) return;
    seen.unobserve(e.target);
    e.target.classList.add('is-in');
    grow(e.target);
  }), { threshold: .12 });
  $$('.reveal').forEach(el => seen.observe(el));
  if ($('#chart')) grow($('#chart'));

  // Jalur belajar menyala mengikuti posisi gulir.
  const steps = $$('.path li');
  if (steps.length && !calm) {
    steps.forEach(li => li.classList.remove('is-on'));
    const lit = new IntersectionObserver(entries => entries.filter(e => e.isIntersecting).forEach((e, i) => {
      lit.unobserve(e.target);
      setTimeout(() => {
        e.target.classList.add('is-on');
        steps.forEach(li => li.classList.toggle('is-now', li === e.target));
      }, i * 260);
    }), { threshold: .6 });
    steps.forEach(li => lit.observe(li));
  }

  // Contoh BM25: tambahan nilai mengecil, rumus sama dengan src/bm25.py pada panjang artikel rata-rata.
  const bm25 = $('#bm25-demo');
  if (bm25) {
    const k1 = Number(bm25.dataset.k1), stack = $('.stack-demo', bm25), note = $('.demo-note', bm25), add = $('[data-add]', bm25);
    const weight = n => n * (k1 + 1) / (n + k1);
    const text = v => v.toFixed(2).replace('.', ',');
    const put = () => {
      const n = stack.children.length + 1, bar = document.createElement('span');
      bar.style.setProperty('--h', weight(n) / (k1 + 1) * 100);
      bar.innerHTML = `<b>${text(weight(n))}</b>`;
      stack.append(bar);
      note.textContent = `Kata muncul ${n} kali: pengali ${text(weight(n))}, hanya naik ${text(weight(n) - weight(n - 1))}.`;
      add.disabled = n >= 7;
      if (n >= 7) note.textContent += ` Batas atasnya ${text(k1 + 1)}.`;
    };
    add.addEventListener('click', put);
    $('[data-reset]', bm25).addEventListener('click', () => {
      while (stack.children.length > 1) stack.lastChild.remove();
      note.textContent = 'Kata muncul 1 kali: pengali 1,00.';
      add.disabled = false;
    });
  }

  const pick = (buttons, on) => buttons.forEach(b => { b.classList.toggle('is-picked', b === on); b.setAttribute('aria-pressed', b === on); });

  // Contoh Semantic: kata yang sama atau seluruh kalimat.
  const modes = $$('#semantic-demo button');
  if (modes.length) {
    const box = $('.sentences'), note = $('#semantic-note'), first = note.textContent;
    modes.forEach(b => b.addEventListener('click', () => {
      pick(modes, b);
      box.dataset.mode = b.dataset.mode;
      note.textContent = b.dataset.mode === 'kata' ? first : 'Tiap kalimat menjadi satu vektor 384 angka, lalu kedekatan arahnya dihitung dengan cosine.';
    }));
  }

  // Contoh Hybrid: artikel berpindah tempat sesuai peringkat tiap metode.
  const sorts = $$('#sort-demo button');
  if (sorts.length) {
    const list = $('.sorter');
    sorts.forEach(b => b.addEventListener('click', () => {
      const key = b.dataset.sort, items = [...list.children];
      const before = new Map(items.map(li => [li, li.getBoundingClientRect().top]));
      pick(sorts, b);
      items.sort((x, y) => x.dataset[key] - y.dataset[key]).forEach(li => {
        list.append(li);
        $('.place', li).textContent = li.dataset[key] === '999' ? '-' : li.dataset[key];
        $('.place', li).className = `place method-${key}`;
      });
      if (!calm) items.forEach(li => {
        const dy = before.get(li) - li.getBoundingClientRect().top;
        if (dy) li.animate([{ transform: `translateY(${dy}px)` }, { transform: 'none' }], { duration: 480, easing: 'cubic-bezier(.34,1.4,.64,1)' });
      });
    }));
  }

  // Bandingkan: lacak artikel yang sama di semua metode.
  const grid = $('.compare-grid');
  grid?.addEventListener('click', e => {
    const chip = e.target.closest('[data-track]');
    if (!chip) return;
    const doc = chip.closest('.card').dataset.doc, off = chip.getAttribute('aria-pressed') === 'true';
    grid.classList.toggle('has-focus', !off);
    $$('.card[data-doc]', grid).forEach(card => {
      const same = !off && card.dataset.doc === doc;
      card.classList.toggle('is-same', same);
      $('[data-track]', card).setAttribute('aria-pressed', same);
      if (same && !calm) card.animate([{ transform: 'none' }, { transform: 'translateY(-14px)' }, { transform: 'none' }], { duration: 420, easing: 'ease-out' });
    });
  });

  // Grafik evaluasi: ganti ukuran dan jenis query tanpa memuat ulang.
  const controls = $('#chart-controls');
  if (controls) {
    const data = JSON.parse($('#summary-data').textContent);
    const help = { map: 'Menilai seberapa banyak artikel relevan yang muncul dan seberapa atas posisinya.', precision: 'Bagian dari hasil teratas yang memang relevan.', recall: 'Bagian dari semua artikel relevan yang berhasil ditemukan.', mrr: 'Menilai seberapa atas posisi artikel relevan yang pertama.' };
    const names = { map: 'MAP', precision: 'Precision', recall: 'Recall', mrr: 'MRR' };
    const kinds = { semua: 'semua query', kata_kunci: 'query kata kunci', parafrase: 'query parafrase' };
    controls.addEventListener('change', () => {
      const { metric, kind } = Object.fromEntries(new FormData(controls));
      $('#chart-title').textContent = names[metric];
      $('#chart-kind').textContent = kinds[kind];
      $('#chart-help').textContent = help[metric];
      $$('#chart .bar-row').forEach(row => {
        const value = data.find(d => d.jenis === kind && d.method === row.dataset.method)[metric];
        $('.bar-fill', row).style.setProperty('--v', value.toFixed(3));
        $('.val', row).textContent = value.toFixed(3);
      });
      hop();
    });
    controls.addEventListener('submit', e => e.preventDefault());
  }
  }
  init();
  addEventListener('pageshow', e => e.persisted && $$('.is-loading').forEach(b => { b.classList.remove('is-loading'); $('span', b).textContent = 'Cari'; }));
})();

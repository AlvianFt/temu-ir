// Satu lembar koran = satu artikel dalam koleksi.
// Dibuat tenang: di beranda hanya sebagian kecil yang tampak, pudar, dan diam. Lembar bergerak sebentar saat ada klik, lalu berhenti.
// Susunan: sebar (diam), lingkar (kolom diklik), cocok (sedang mengetik), cari (menunggu hasil), rak (hasil tampil).
(() => {
  const source = document.getElementById('articles');
  if (!source) return;
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const canvas = document.createElement('canvas');
  canvas.id = 'papers';
  canvas.setAttribute('aria-hidden', 'true');
  document.body.append(canvas);
  const ctx = canvas.getContext('2d');
  const colours = { tfidf: '#1a86d9', bm25: '#3fa32a', semantic: '#a24bd8', hybrid: '#ee7711', compare: '#6c6377', rak: '#a9c6d8' };

  // Acak dengan benih tetap supaya sebarannya sama setiap kali dibuka.
  let seed = 7;
  const random = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  const papers = JSON.parse(source.textContent).map(([id, title]) => ({
    id, title: title.toLowerCase(), x: 0, y: 0, vx: 0, vy: 0, r: (random() - .5) * .9, size: 0, alpha: 0, hx: 0, hy: 0, hs: 0, show: false, slot: -1,
    tilt: (random() - .5) * .9, order: random(), match: false, hit: 0,
  }));
  const byId = new Map(papers.map(p => [p.id, p]));

  let W = 0, H = 0, mode = 'sebar', method = 'hybrid', centre = null, rack = null, placed = false;
  let last = 0, frame = 0, visible = true, slots = 0;
  const most = 10; // jumlah lembar kuning paling banyak yang tampak saat mengetik

  // Gambar lembar disiapkan sekali per warna, lalu ditempel berulang kali.
  const sprites = {};
  const sprite = key => sprites[key] ||= (() => {
    const c = document.createElement('canvas'), g = c.getContext('2d');
    c.width = 88; c.height = 112;
    const [paper, strip, line] = key === 'cocok' ? ['#ffc21f', '#8a5a00', '#c98a00'] : key.startsWith('hasil-') ? [colours[key.slice(6)], '#ffffff', '#ffffffb0'] : ['#ffffff', colours[key], '#c9d8e4'];
    g.fillStyle = '#2f5d7d2e'; g.beginPath(); g.roundRect(8, 10, 76, 98, 9); g.fill();
    g.fillStyle = paper; g.beginPath(); g.roundRect(4, 4, 76, 98, 9); g.fill();
    g.fillStyle = strip; g.fillRect(14, 16, 56, 15); g.fillRect(14, 41, 24, 24);
    g.fillStyle = line; for (const [x, y, w] of [[45, 42, 25], [45, 55, 25], [14, 75, 56], [14, 88, 40]]) g.fillRect(x, y, w, 6);
    return c;
  })();

  const box = el => {
    if (!el) return null;
    const a = el.getBoundingClientRect(), b = canvas.getBoundingClientRect();
    return a.width ? { x: a.left - b.left, y: a.top - b.top, w: a.width, h: a.height } : null;
  };

  // Sebaran diam: isi ruang kosong, jangan menutupi tulisan dan form.
  function scatter(height) {
    const blocked = ['.hero-copy', '#bubble', '#mascot'].map(s => box(document.querySelector(s))).filter(Boolean);
    const free = (x, y) => !blocked.some(b => x > b.x - 20 && x < b.x + b.w + 20 && y > b.y - 18 && y < b.y + b.h + 18);
    const count = Math.max(14, Math.min(40, Math.round(W / 32)));
    let cell = 150, spots = [];
    while (cell > 20) {
      spots = [];
      for (let y = cell / 2; y < height; y += cell) for (let x = cell / 2; x < W; x += cell) if (free(x, y)) spots.push([x, y]);
      if (spots.length >= count) break;
      cell -= 3;
    }
    [...papers].sort((a, b) => a.order - b.order).forEach((p, i) => {
      p.show = i < count && spots.length > 0;
      if (!p.show) return;
      const [x, y] = spots[Math.floor(i * spots.length / count)];
      p.hx = x + (p.order * 97 % 1 - .5) * cell * .5;
      p.hy = y + (p.order * 53 % 1 - .5) * cell * .5;
      p.hs = 19;
    });
  }

  function measure() {
    const main = document.querySelector('main'), band = document.querySelector('.band'), wave = document.querySelector('.band + .band .wave');
    if (!band) return;
    // Halaman hasil yang dibuka langsung tidak punya sebaran, jadi lembarnya mulai dari rak.
    if (!placed && !document.querySelector('.hero')) mode = 'rak';
    W = main.clientWidth;
    const bandHeight = band.offsetHeight;
    H = Math.max(bandHeight, 640);
    const dpr = Math.min(devicePixelRatio || 1, 1.75);
    canvas.style.cssText = `top:${main.offsetTop}px;width:${W}px;height:${H}px`;
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.imageSmoothingQuality = 'high';
    rack = box(document.getElementById('rack'));
    const m = box(document.getElementById('mascot'));
    if (document.querySelector('.hero')) {
      const floor = bandHeight - (wave ? wave.clientHeight : 0);
      const copy = box(document.querySelector('.hero-copy'));
      const cx = m.x + m.w * .5, cy = m.y + m.h * .52;
      const right = copy.x > cx ? copy.x - 14 : W;
      const reach = Math.min(cx, right - cx) - 12;
      centre = { x: cx, y: cy, inner: m.w * .6, rx: reach, ry: Math.min(reach, cy - 14, (copy.x > cx ? floor + 26 : copy.y - 12) - cy) };
      scatter(floor);
    }
    if (rack) {
      const cols = Math.round(Math.sqrt(papers.length * rack.w / rack.h * 1.27));
      const rows = Math.ceil(papers.length / cols), dx = rack.w / cols, dy = rack.h / rows;
      papers.forEach((p, i) => { p.gx = rack.x + (i % cols + .5) * dx; p.gy = rack.y + (Math.floor(i / cols) + .5) * dy; p.gs = Math.min(dx * .72, dy * .56); });
    }
    if (!placed) { papers.forEach(p => { const t = target(p); Object.assign(p, { x: t.x, y: t.y, size: t.s, alpha: t.a, r: t.r }); }); placed = true; }
    wake();
  }

  function target(p) {
    if (mode === 'rak') return rack ? { x: p.gx, y: p.gy, s: p.hit ? p.gs * 1.9 : p.gs, a: 1, r: 0 } : { x: p.x, y: p.y, s: p.size, a: 0, r: 0 };
    if (p.slot >= 0 && centre) {
      if (mode === 'cari') return { x: centre.x, y: centre.y, s: 8, a: 0, r: 0 };
      const a = p.slot / slots * 6.283 - 1.2, k = .3;
      return { x: centre.x + Math.cos(a) * (centre.inner + (centre.rx - centre.inner) * k), y: centre.y + Math.sin(a) * (centre.inner * .92 + (centre.ry - centre.inner * .92) * k), s: 24, a: 1, r: p.tilt * .3 };
    }
    if (!p.show) return { x: p.x, y: p.y, s: p.size, a: 0, r: p.r };
    if (mode === 'sebar' || !centre) return { x: p.hx, y: p.hy, s: p.hs, a: .5, r: p.tilt };
    // Kolom diklik: lembar menepi sedikit dari maskot dan memudar, supaya perhatian ke kolom.
    const dx = p.hx - centre.x, dy = p.hy - centre.y, d = Math.hypot(dx, dy) || 1;
    return { x: p.hx + dx / d * 22, y: p.hy + dy / d * 22, s: p.hs, a: mode === 'lingkar' ? .32 : mode === 'cocok' ? .18 : 0, r: p.tilt };
  }

  // Pindah jauh dilakukan saat lembar tidak terlihat, lalu muncul perlahan. Jadi tidak ada yang melintas di layar.
  function appear(p, shift = 0) {
    const t = target(p);
    Object.assign(p, { x: t.x, y: t.y - shift, size: t.s, r: t.r, alpha: 0, vx: 0, vy: 0 });
  }

  function step(dt) {
    let moving = 0;
    const k = 30, damp = 11, fade = 1 - Math.exp(-dt * 7); // teredam penuh: berhenti tanpa memantul
    for (const p of papers) {
      const t = target(p);
      p.vx += ((t.x - p.x) * k - p.vx * damp) * dt;
      p.vy += ((t.y - p.y) * k - p.vy * damp) * dt;
      p.x += p.vx * dt; p.y += p.vy * dt;
      p.size += (t.s - p.size) * fade; p.alpha += (t.a - p.alpha) * fade; p.r += (t.r - p.r) * fade;
      moving = Math.max(moving, Math.abs(p.vx) + Math.abs(p.vy), Math.abs(t.x - p.x) + Math.abs(t.y - p.y), Math.abs(t.s - p.size) * 20, Math.abs(t.a - p.alpha) * 40);
    }
    return moving;
  }

  function draw() {
    ctx.clearRect(0, 0, W, H);
    const paint = p => {
      if (p.alpha < .02 || p.y < -40) return;
      const c = Math.cos(p.r), s = Math.sin(p.r), w = p.size * 1.16, h = w * 112 / 88;
      ctx.save();
      ctx.globalAlpha = p.alpha;
      ctx.transform(c, s, -s, c, p.x, p.y);
      ctx.drawImage(sprite(mode === 'rak' && p.hit ? 'hasil-' + method : mode !== 'rak' && p.slot >= 0 ? 'cocok' : 'rak'), -w / 2, -h / 2, w, h);
      ctx.restore();
    };
    papers.forEach(p => !(p.slot >= 0 || p.hit) && paint(p));
    papers.forEach(p => (p.slot >= 0 || p.hit) && paint(p));
  }

  function tick(now) {
    frame = 0;
    // Langkah dipecah supaya gerakan tetap stabil saat browser melambat.
    let left = Math.min(.25, (now - last) / 1000 || .016), moving = 0;
    last = now;
    while (left > 0) { moving = step(Math.min(left, 1 / 60)); left -= 1 / 60; }
    draw();
    if (visible && moving > .6) frame = requestAnimationFrame(tick);
  }
  function wake() {
    if (calm) { papers.forEach(p => { const t = target(p); Object.assign(p, { x: t.x, y: t.y, size: t.s, alpha: t.a, r: t.r, vx: 0, vy: 0 }); }); draw(); return; }
    if (!frame && visible) { last = performance.now(); frame = requestAnimationFrame(tick); }
  }

  // Klik menggeser beberapa lembar terdekat sedikit saja.
  function push(clientX, clientY, force = 200) {
    if (calm) return;
    const b = canvas.getBoundingClientRect(), x = clientX - b.left, y = clientY - b.top;
    for (const p of papers) {
      const dx = p.x - x, dy = p.y - y, d = Math.hypot(dx, dy) || 1, f = force * Math.exp(-d / 90);
      p.vx += dx / d * f; p.vy += dy / d * f;
    }
    wake();
  }

  new IntersectionObserver(([e]) => { visible = e.isIntersecting; if (visible) wake(); }).observe(canvas);
  new ResizeObserver(() => measure()).observe(document.querySelector('main'));
  document.fonts?.ready.then(measure);

  window.koran = {
    measure, push,
    set(next) {
      if (mode === next) return;
      const far = next === 'rak' || mode === 'rak';
      mode = next;
      if (far) papers.forEach(p => { p.slot = -1; appear(p); });
      wake();
    },
    get mode() { return mode; },
    method(next) { method = next; wake(); },
    // Cocokkan ketikan dengan judul. Kembalikan jumlah semua judul yang cocok, walaupun yang digambar dibatasi.
    match(words) {
      let n = 0;
      const fresh = [];
      papers.forEach(p => {
        const was = p.slot;
        p.match = words.length > 0 && words.every(w => p.title.includes(w));
        p.slot = p.match && n < most ? n : -1;
        n += p.match;
        if (p.slot >= 0 !== was >= 0) fresh.push(p);
      });
      slots = Math.min(n, most);
      this.set(words.length ? 'cocok' : 'lingkar');
      fresh.forEach(p => appear(p, p.slot >= 0 ? 10 : 0));
      wake();
      return n;
    },
    hits(ids) { papers.forEach(p => { p.hit = 0; p.match = false; }); ids.forEach(id => { const p = byId.get(id); if (p) p.hit++; }); wake(); },
    nudge(id) { const p = byId.get(id); if (p && !calm) { p.vy -= 110; wake(); } },
  };
  measure();
})();

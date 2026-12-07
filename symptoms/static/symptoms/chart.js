// Single-series line chart: average severity per day, last 30 days (plain SVG, no library).
window.SeverityChart = (function () {
  const NS = 'http://www.w3.org/2000/svg';
  const W = 760, H = 260, L = 48, R = 16, T = 12, B = 44;
  const DAY = 86400000;

  function el(name, attrs, text) {
    const n = document.createElementNS(NS, name);
    for (const k in attrs) n.setAttribute(k, attrs[k]);
    if (text !== undefined) n.textContent = text;
    return n;
  }

  const toMs = (iso) => Date.parse(iso + 'T00:00:00Z');
  const label = (ms) => new Date(ms).toLocaleDateString(undefined, { day: 'numeric', month: 'short', timeZone: 'UTC' });

  const level = (v) => (v >= 7 ? 'severe' : v >= 4 ? 'moderate' : 'mild');

  // Latest level, plus the last 7 days compared with the 7 days before.
  function summary(data) {
    const end = toMs(data.end_date);
    const latest = data.days[data.days.length - 1];
    let text = 'Latest: ' + latest.average_severity + ' out of 10 (' + level(latest.average_severity) + ')';
    const mean = (from, to) => {
      const part = data.days.filter((d) => { const age = (end - toMs(d.date)) / DAY; return age >= from && age < to; });
      return part.length ? part.reduce((sum, d) => sum + d.average_severity, 0) / part.length : null;
    };
    const now = mean(0, 7), before = mean(7, 14);
    if (now === null || before === null) return text + ' · Not enough history to compare weeks';
    const change = now - before;
    const word = change <= -0.5 ? '▼ Improving' : change >= 0.5 ? '▲ Worsening' : '► About the same';
    return text + ' · ' + word + ' (this week ' + now.toFixed(1) + ', last week ' + before.toFixed(1) + ')';
  }

  function draw(box, data) {
    box.innerHTML = '';
    const start = toMs(data.start_date), end = toMs(data.end_date);
    const x = (ms) => L + ((ms - start) / (end - start)) * (W - L - R);
    const y = (v) => T + ((10 - v) / 9) * (H - T - B);
    const svg = el('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img',
      'aria-label': 'Average symptom severity per day from ' + label(start) + ' to ' + label(end) });

    [1, 4, 7, 10].forEach((v) => {
      svg.appendChild(el('line', { x1: L, x2: W - R, y1: y(v), y2: y(v), class: 'grid' }));
      svg.appendChild(el('text', { x: L - 8, y: y(v) + 4, 'text-anchor': 'end' }, v));
    });
    [0, 7, 14, 21, 29].forEach((i) => {
      const ms = start + i * DAY;
      svg.appendChild(el('text', { x: x(ms), y: H - B + 18, 'text-anchor': i === 29 ? 'end' : 'middle' }, label(ms)));
    });
    svg.appendChild(el('text', { x: (L + W - R) / 2, y: H - 6, 'text-anchor': 'middle' }, 'Date'));
    svg.appendChild(el('text', { transform: 'rotate(-90)', x: -(T + H - B) / 2, y: 13, 'text-anchor': 'middle' }, 'Average severity'));

    const points = data.days.map((d) => ({ px: x(toMs(d.date)), py: y(d.average_severity), d: d }));
    if (points.length > 1) {
      svg.appendChild(el('polyline', { class: 'series', points: points.map((p) => p.px + ',' + p.py).join(' ') }));
    }

    const tip = document.createElement('div');
    tip.className = 'tip';
    tip.hidden = true;
    points.forEach((p) => {
      const shown = p.d.symptoms.slice(0, 3);
      if (p.d.symptoms.length > 3) shown.push('+' + (p.d.symptoms.length - 3) + ' more (see table)');
      const text = label(toMs(p.d.date)) + ': severity ' + p.d.average_severity + ' (' + level(p.d.average_severity) + ')\n' +
        shown.join('\n');
      svg.appendChild(el('circle', { class: 'dot ' + level(p.d.average_severity), cx: p.px, cy: p.py, r: 5 }));
      const hit = el('circle', { class: 'hit', cx: p.px, cy: p.py, r: 12, tabindex: 0, 'aria-label': text });
      const on = () => {
        tip.textContent = text;
        tip.style.left = Math.min(78, Math.max(22, (p.px / W) * 100)) + '%';
        tip.classList.toggle('below', p.py < H / 2); // stay inside the chart
        tip.style.top = (p.py / H) * 100 + '%';
        tip.hidden = false;
      };
      const off = () => { tip.hidden = true; };
      hit.addEventListener('mouseenter', on); hit.addEventListener('mouseleave', off);
      hit.addEventListener('focus', on); hit.addEventListener('blur', off);
      svg.appendChild(hit);
    });
    // Write the latest value beside its dot, so a single day of data is not easy to miss.
    if (points.length) {
      const p = points[points.length - 1];
      svg.appendChild(el('text', { x: Math.min(p.px, W - R), y: p.py < 24 ? p.py + 20 : p.py - 12, 'text-anchor': 'end' }, p.d.average_severity));
    }
    box.append(svg, tip);
  }

  return { draw: draw, summary: summary, level: level };
})();

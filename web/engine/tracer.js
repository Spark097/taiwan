// 示踪：把一串站点按顺序连成路线，可以逐站播放（停留、行驶、到站）。
// 路线只表示先后，不代表因果，也不是真实道路。

import { boundsOf } from './grid.js';

export const distance = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);

// 两站之间画一段稍弯的曲线，来回的两段才不会叠成一条
export function track(a, b, bend = 0.14, n = 40) {
  const c = [(a[0] + b[0]) / 2 - (b[1] - a[1]) * bend, (a[1] + b[1]) / 2 + (b[0] - a[0]) * bend];
  return Array.from({ length: n + 1 }, (_, i) => {
    const t = i / n, u = 1 - t;
    return [0, 1].map(k => u * u * a[k] + 2 * u * t * c[k] + t * t * b[k]);
  });
}

// 一串点连成的各段路线；同一个地点的相邻两站不画
export const legs = points => points.slice(1).map((b, i) => [points[i], b]).filter(([a, b]) => distance(a, b) > 1e-4).map(([a, b]) => track(a, b));

// 路线上 t（0–1）处的位置
export function along(leg, t) {
  const x = t * (leg.length - 1), k = Math.min(Math.floor(x), leg.length - 2);
  return [0, 1].map(d => leg[k][d] + (leg[k + 1][d] - leg[k][d]) * (x - k));
}

// 播放：stops 是站点，station(stop) 是它的位置，places(stop) 是到站时要放进画面的点。
// 回调：fly(点, {maxZoom}) 移镜头；arrive(i) 到站；leave() 出发；frame() 行驶中每一帧；draw() 控制条要重画
export function createTour({ stops, station, places = s => [station(s)], start = 0, stay = 7000, ride = 2600, fly, arrive, leave = () => {}, frame, draw }) {
  let timer = 0, raf = 0, laidTo = -1, laid = [];
  const halt = () => { clearTimeout(timer); cancelAnimationFrame(raf); };
  const tour = {
    list: stops, i: start, leg: null, t: 0, west: false, playing: true,
    jump(i) { halt(); fly(places(stops[i]), { maxZoom: 9.5 }); tour.arrive(i); },
    arrive(i) {
      Object.assign(tour, { i, leg: null, t: 0 });
      if (i === stops.length - 1) tour.playing = false;
      arrive(i);
      draw();
      if (tour.playing) timer = setTimeout(() => tour.ride(i + 1), stay);
    },
    ride(to) {
      halt();
      const a = station(stops[tour.i]), b = station(stops[to]);
      if (distance(a, b) < 1e-4) return tour.arrive(to);   // 同一个地点，不用开
      tour.leg = track(a, b);
      tour.west = b[0] < a[0];
      leave();
      fly(tour.leg, { maxZoom: 12.5 });
      let t0;
      const step = now => {
        t0 ??= now;
        const x = Math.min(1, Math.max(0, now - t0 - 700) / ride);   // 先等镜头转过去
        tour.t = x * x * (3 - 2 * x);
        if (x === 1) return tour.arrive(to);
        frame();
        raf = requestAnimationFrame(step);
      };
      raf = requestAnimationFrame(step);
    },
    next() { tour.leg ? tour.jump(tour.i + 1) : tour.ride(tour.i + 1); },
    prev() { tour.jump(tour.i - 1); },
    toggle() {
      tour.playing = !tour.playing;
      if (!tour.playing) { halt(); return tour.leg ? tour.jump(tour.i) : draw(); }
      tour.i < stops.length - 1 ? tour.ride(tour.i + 1) : tour.jump(0);
      draw();
    },
    stop: halt,
    // 已经走过的路线（到这一站为止）
    laid() {
      if (laidTo !== tour.i) { laidTo = tour.i; laid = legs(stops.slice(0, tour.i + 1).map(station)); }
      return laid;
    },
    at() { return tour.leg ? along(tour.leg, tour.t) : station(stops[tour.i]); }
  };
  return tour;
}

// ---------- 图层（依赖全局 deck） ----------
const dashed = (id, data, alpha, size) => [
  new deck.PathLayer({ id: id + '-bed', data, getPath: d => d, getColor: [0, 0, 0, alpha], widthUnits: 'pixels', getWidth: 8 * size, capRounded: true, jointRounded: true }),
  new deck.PathLayer({ id, data, getPath: d => d, getColor: [255, 255, 255, alpha], widthUnits: 'pixels', getWidth: 4.5 * size,
    getDashArray: [2, 1.6], extensions: [new deck.PathStyleExtension({ highPrecisionDash: true })] })
];
export const railLayers = tour => [...dashed('laid', tour.laid(), 130, 0.7), ...dashed('leg', tour.leg ? [tour.leg] : [], 255, 1)];

let engines;
function trainAtlas() {   // 小火车，朝东、朝西各一张
  if (engines) return engines;
  const c = Object.assign(document.createElement('canvas'), { width: 256, height: 96 }), g = c.getContext('2d');
  const draw = () => {
    const part = (color, path) => { g.fillStyle = color; g.strokeStyle = '#000'; g.lineWidth = 5; g.beginPath(); path(); g.stroke(); g.fill(); };
    part('#ffc53d', () => g.rect(14, 18, 40, 46));
    part('#e5484d', () => g.roundRect(50, 34, 58, 30, 8));
    part('#e5484d', () => g.rect(84, 12, 14, 24));
    part('#1b2a3d', () => g.rect(23, 26, 21, 17));
    part('#5b6675', () => g.rect(10, 62, 104, 9));
    for (const x of [30, 62, 94]) part('#dfe5ec', () => g.arc(x, 76, 11, 0, 7));
  };
  draw(); g.translate(256, 0); g.scale(-1, 1); draw();
  return engines = c;
}
export function trainLayer(tour) {
  const icon = { width: 128, height: 96, y: 0, anchorY: 94, mask: false };
  return new deck.IconLayer({
    id: 'train', data: [{ at: tour.at(), west: tour.west }], getPosition: d => d.at, getIcon: d => d.west ? 'west' : 'east', getSize: 46, sizeUnits: 'pixels',
    iconAtlas: trainAtlas(), iconMapping: { east: { ...icon, x: 0 }, west: { ...icon, x: 128 } }
  });
}

// 控制条：上一站、播放、下一站、标题、进度条、色带、下车
export function tourBar(box, tour, { title, strip, end }) {
  const n = tour.list.length - 1;
  box.innerHTML = `<button data-go="prev" aria-label="上一站" ${tour.i ? '' : 'disabled'}>⏮</button>
    <button data-go="toggle" aria-label="${tour.playing ? '暂停' : '开车'}">${tour.playing ? '⏸' : '▶'}</button>
    <button data-go="next" aria-label="下一站" ${tour.i < n ? '' : 'disabled'}>⏭</button>
    <div class="line"><div>${title(tour.list[tour.i])}<span>第 ${tour.i + 1} / ${n + 1} 站</span></div>
      <input type="range" min="0" max="${n}" value="${tour.i}" aria-label="进度">
      ${strip ? `<div class="strip">${tour.list.map(s => `<i style="background:${strip(s)}"></i>`).join('')}</div>` : ''}</div>
    <button data-go="end" aria-label="结束">✕</button>`;
  const go = { prev: tour.prev, next: tour.next, toggle: tour.toggle, end };
  box.querySelectorAll('[data-go]').forEach(b => b.onclick = () => go[b.dataset.go]());
  box.querySelector('input').onchange = ev => tour.jump(+ev.target.value);
}

export { boundsOf };

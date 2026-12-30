// 推演内容包：尼采「惩罚」的四种意义在欧洲与地中海上争地，跑 30 次。规则见 rule.js。
import { makeGrid } from '../../engine/grid.js';
import { space, simulate, share, wins, layers } from '../../engine/sim.js';
import { stack } from '../../engine/stack.js';
import { $, esc, createDock } from '../../engine/view.js';
import { GROUPS, TURNS, EVERY, RUNS, links, config } from './rule.js';

export const title = '惩罚的谱系 · 推演';
export const map = {
  home: { desk: [[-11, 30], [42, 62]], phone: [[-10, 33], [40, 60]] },
  padding: { left: 300, right: 300, top: 140, bottom: 20 }, zoom: [2.5, 8], basemap: 'data/land.json'
};
export const data = ['cells'];

const rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
const EMPTY = [58, 64, 74], G = GROUPS.length, FRAMES = TURNS / EVERY + 1;
const mix = (a, b, t) => a.map((v, k) => Math.round(v + (b[k] - v) * t));
const sw = g => `<i class="sw" style="background:${GROUPS[g].color}"></i>`;
const tag = (g, rest) => `<span class="nw">${sw(g)}${rest}</span>`;   // 色块和文字不拆行
// 地名只为认路；推演的起点是随机的，和这些地方的历史无关
const PLACES = [
  ['伊比利亚', 40, -4], ['不列颠', 53, -1.8], ['法兰西', 46.8, 2.4], ['意大利', 42.6, 12.6], ['巴尔干', 42.6, 21.5],
  ['安纳托利亚', 39, 33], ['马格里布', 33.6, 2], ['埃及', 30.6, 30.6], ['黎凡特', 33.6, 36.4], ['中欧', 50.6, 12.5],
  ['斯堪的纳维亚', 61.5, 14], ['东欧平原', 54, 32]
].map(([text, lat, lng]) => ({ text, position: [lng, lat] }));
const SEAS = [['地中海', 35.2, 18], ['黑海', 43.3, 34.2], ['北海', 56, 3], ['波罗的海', 57.5, 19.4], ['大西洋', 44, -8.5]]
  .map(([text, lat, lng]) => ({ text, position: [lng, lat] }));

export function start(view, [{ cells: ids, sea }]) {
  const { map, overlay, phone, lines, text, placeTip, roomy } = view;
  const grid = makeGrid(ids.map(h3 => ({ h3 })));
  const sp = space(ids, links(grid, sea));
  const hexes = ids.map((h3, i) => ({ h3, i }));
  const state = { together: false, seed: 1, runs: [], run: 0, frame: FRAMES - 1, all: false, show: 'starts', pin: null, hover: null, playing: false };
  let busy = false, timer = 0;
  $('title').querySelector('p').textContent = `欧洲与地中海 · ${ids.length.toLocaleString()} 格 · 跑 ${RUNS} 次`;
  $('credit').querySelector('div').innerHTML = '底图：<a href="https://www.naturalearthdata.com/">Natural Earth</a>（公有领域）· 格子：H3 res 4 · 文本：尼采《论道德的谱系》第二篇';

  // ---------- 推演：一次一次跑，跑完一次就让画面喘口气 ----------
  async function runAll() {
    busy = true; stop();
    state.runs = [];
    const cfg = config(sp, { together: state.together });
    for (let k = 0; k < RUNS; k++) {
      state.runs.push(simulate({ ...cfg, seed: state.seed + k }));
      drawEra(`推演中 ${k + 1} / ${RUNS}`);
      await new Promise(r => setTimeout(r));
    }
    cache.clear();
    busy = false;
    drawLegend(); card();
  }
  const cache = new Map();
  const memo = (key, f) => cache.has(key) ? cache.get(key) : cache.set(key, f()).get(key);
  const run = () => state.runs[state.run];
  const shareAt = f => memo('share' + f, () => share(state.runs, G, f));
  // 到第 f 帧为止，每格先后有过几种意义
  const heldAt = (r, f) => memo(`held${state.runs.indexOf(r)}-${f}`, () => {
    const out = new Uint8Array(sp.N);
    for (let k = 0; k <= f; k++) { const o = r.frames[k]; for (let i = 0; i < sp.N; i++) if (o[i] >= 0) out[i] |= 1 << o[i]; }
    return out;
  });
  const meanLayers = f => memo('layers' + f, () => {
    const out = new Float32Array(sp.N);
    for (const r of state.runs) { const h = heldAt(r, f); for (let i = 0; i < sp.N; i++) out[i] += layers(h[i]) / state.runs.length; }
    return out;
  });
  const top = (s, i) => { let g = -1, v = 0; for (let k = 0; k < G; k++) if (s[i * G + k] > v) { v = s[i * G + k]; g = k; } return [g, v]; };

  // ---------- 底色：这一次 = 这一回合归谁；合起来 = 几成的推演归它最多的那一方 ----------
  function colorOf(d) {
    if (!state.runs.length || busy) return EMPTY;
    if (!state.all) { const g = run().frames[state.frame][d.i]; return g < 0 ? EMPTY : rgb(GROUPS[g].color); }
    const [g, v] = top(shareAt(state.frame), d.i);
    return g < 0 ? EMPTY : mix(EMPTY, rgb(GROUPS[g].color), Math.min(1, 0.15 + (v - 0.25) / 0.75 * 0.85));
  }

  // ---------- 叠加（至多一种）：起点 | 层数 ----------
  function overlayOf() {
    if (!state.runs.length || busy) return null;
    if (state.show === 'starts' && !state.all) {
      const turn = state.frame * EVERY, list = (run().state.starts || []).map((s, g) => s && s.turn <= turn && { ...s, g, position: grid.center(ids[s.cell]) }).filter(Boolean);
      return { id: 'starts', over: [
        new deck.ScatterplotLayer({ id: 'starts', data: list, getPosition: d => d.position, getRadius: 9, radiusUnits: 'pixels', getFillColor: d => rgb(GROUPS[d.g].color),
          stroked: true, getLineColor: [255, 255, 255], lineWidthUnits: 'pixels', getLineWidth: 3 }),
        text('start-label', list.map(d => ({ position: d.position, text: `${GROUPS[d.g].name}从这里开始${d.took >= 0 ? `（接管${GROUPS[d.took].name}）` : ''}` })), 13,
          { getPixelOffset: [0, -20], getColor: [255, 255, 255] })
      ] };
    }
    if (state.show === 'layers') {
      const n = state.all ? meanLayers(state.frame) : heldAt(run(), state.frame);
      const val = i => state.all ? n[i] : layers(n[i]);
      return { id: 'layers', over: [new deck.ScatterplotLayer({
        id: 'layers', data: hexes.filter(d => val(d.i) >= (state.all ? 2.5 : 3)), getPosition: d => grid.center(d.h3), radiusUnits: 'meters',
        getRadius: d => 6000 * (val(d.i) - 1.5), getFillColor: [255, 255, 255, 215], stroked: true, getLineColor: [0, 0, 0, 160], lineWidthUnits: 'pixels', getLineWidth: 1,
        updateTriggers: { getRadius: [state.all, state.run, state.frame] }
      })] };
    }
    return null;
  }

  function render() {
    const key = [busy, state.all, state.run, state.frame, state.runs.length].join();
    overlay.setProps({
      getCursor: ({ isHovering }) => isHovering ? 'pointer' : 'grab',
      onHover: hover, onClick: ({ object }) => { state.pin = object ? object.i : null; card(); render(); },
      layers: stack({
        base: new deck.H3HexagonLayer({
          id: 'hex', data: hexes, getHexagon: d => d.h3, extruded: false, highPrecision: true, filled: true, stroked: true,
          getFillColor: colorOf, getLineColor: colorOf, lineWidthUnits: 'pixels', getLineWidth: 0.6, pickable: true,
          updateTriggers: { getFillColor: key, getLineColor: key }
        }),
        overlay: overlayOf(),
        chrome: [
          state.hover != null && lines('hovered', grid.outline(ids[state.hover], [ids[state.hover]]), [255, 255, 255], 2),
          state.pin != null && lines('pin-back', grid.outline(ids[state.pin], [ids[state.pin]]), [0, 0, 0], 7),
          state.pin != null && lines('pin', grid.outline(ids[state.pin], [ids[state.pin]]), [255, 214, 110], 3.5)
        ],
        labels: [
          text('places', PLACES, 13, { getColor: [255, 255, 255, 200], outlineWidth: 4 }),
          text('seas', SEAS, 14, { getColor: [120, 170, 220], fontWeight: 400, outlineWidth: 0 })
        ]
      })
    });
  }

  // ---------- 悬停 ----------
  function hover({ object, x, y }) {
    const tip = $('tip'), i = object ? object.i : null;
    if (i !== state.hover) { state.hover = i; render(); }
    if (i == null || !state.runs.length || busy || phone.matches) return tip.style.display = 'none';
    tip.innerHTML = `<b>第 ${state.frame * EVERY} 回合</b><br>` + (state.all
      ? `${RUNS} 次里归：` + GROUPS.map((g, k) => [k, shareAt(state.frame)[i * G + k]]).filter(([, v]) => v > 0).sort((a, b) => b[1] - a[1])
          .map(([k, v]) => tag(k, `${GROUPS[k].name} ${Math.round(v * RUNS)}`)).join('　') || '还没人'
      : (g => g < 0 ? '还没有人给这里的惩罚定义' : `${sw(g)}这里的惩罚是「${GROUPS[g].name}」`)(run().frames[state.frame][i]))
      + '<br><span class="note">点一下看这格 30 次的经过</span>';
    tip.style.display = 'block';
    placeTip(tip, x, y);
  }

  // ---------- 图例：四种意义、出场顺序、30 次的结局 ----------
  function drawLegend() {
    const box = $('legend'), done = state.runs.length === RUNS && !busy;
    const finals = done ? state.runs.map(r => r.counts.at(-1)) : [], won = done ? wins(state.runs, G) : [];
    box.innerHTML = `<h2>惩罚的四种意义</h2>
      <p class="lead">程序不变，意义一次次被接管、改写（《论道德的谱系》第二篇 §12–13）</p>
      ${GROUPS.map((g, k) => `<div class="grp">${sw(k)}<b>${g.name}</b><span>${g.who} · ${state.together ? '一开始' : g.enter ? `第 ${g.enter} 回合` : '一开始'}出场</span>
        <small>${esc(g.says)}（${g.ref}）</small></div>`).join('')}
      <div class="seg" role="group" aria-label="出场顺序">${[[false, '按谱系先后出场'], [true, '同时出场（对照）']].map(([v, t]) =>
        `<button data-together="${v}" aria-pressed="${state.together === v}">${t}</button>`).join('')}</div>
      <h2>跑 ${RUNS} 次，各自的结局</h2>
      <div class="runs">${done ? finals.map((c, k) => { const sum = c.reduce((a, b) => a + b, 0) || 1;
        return `<button data-run="${k}" aria-pressed="${!state.all && state.run === k}" aria-label="第 ${k + 1} 次">${[...c].map((n, g) => `<i style="height:${n / sum * 100}%;background:${GROUPS[g].color}"></i>`).join('')}</button>`; }).join('') : '<span class="note">推演中…</span>'}</div>
      <div class="runs-foot"><span>每一条是一次推演最后的版图，点开看经过</span></div>
      ${done ? `<p class="won">占地最多：${GROUPS.map((g, k) => tag(k, `${g.name} <b>${won[k]}</b> 次`)).join('　')}</p>` : ''}
      <div class="seg"><button data-all="1" aria-pressed="${state.all}">${RUNS} 次合起来看</button><button data-reseed>换一批随机种子再跑</button></div>
      <p class="key">${state.all ? `颜色：${RUNS} 次里最常归谁；越深 = 越多次都归它，越淡 = 每次不一样` : `颜色：这一回合这格的惩罚是什么意思；灰 = 还没人定义`}</p>
      <h2>地图上叠什么</h2>
      <div class="seg">${[['starts', '起点'], ['layers', '层数'], ['', '不叠加']].map(([v, t]) =>
        `<button data-show="${v}" aria-pressed="${state.show === v}" ${v === 'starts' && state.all ? 'disabled' : ''}>${t}</button>`).join('')}</div>
      <p class="key">${state.show === 'layers' ? `白点：这格先后有过 ${state.all ? `2.5 种以上（${RUNS} 次平均）` : '3 种以上'}的意义，越大越多` : state.show === 'starts' ? (state.all ? '起点每次不同，合起来看时不画' : '每种意义出场的地方；落在别人的地上就是接管') : ''}</p>
      <p class="note">数值是设定，尼采没有给数字；起点随机，地名只为认路，和历史无关。</p>`;
    box.querySelectorAll('[data-together]').forEach(b => b.onclick = () => { state.together = b.dataset.together === 'true'; restart(); });
    box.querySelectorAll('[data-run]').forEach(b => b.onclick = () => pickRun(+b.dataset.run));
    box.querySelector('[data-all]').onclick = () => { state.all = !state.all; if (state.all && state.show === 'starts') state.show = ''; update(); };
    box.querySelector('[data-reseed]').onclick = () => { state.seed += RUNS; restart(); };
    box.querySelectorAll('[data-show]').forEach(b => b.onclick = () => { state.show = b.dataset.show; update(); });
    dock.draw();
  }
  function pickRun(k) { Object.assign(state, { run: k, all: false, frame: 0 }); update(); play(); }
  function restart() { state.pin = null; card(); runAll().then(() => pickRun(0)); render(); drawLegend(); }
  function update() { drawLegend(); drawEra(); card(); render(); }

  // ---------- 时间轴：回合、播放、各意义的格数随时间 ----------
  function drawEra(msg) {
    const box = $('era');
    if (msg) { box.innerHTML = `<div class="row"><b>${msg}</b></div>`; return; }
    const counts = state.all ? Array.from({ length: TURNS + 1 }, (_, t) => GROUPS.map((_, g) => state.runs.reduce((s, r) => s + r.counts[t][g], 0) / RUNS)) : run().counts;
    // 堆叠面积：各意义占了几格
    let base = new Array(TURNS + 1).fill(0);
    const areas = GROUPS.map((g, k) => {
      const lo = base, hi = base.map((v, t) => v + counts[t][k] / sp.N);
      base = hi;
      const pts = [...hi.map((v, t) => `${t},${(1 - v) * 40}`), ...lo.map((v, t) => `${t},${(1 - v) * 40}`).reverse()].join(' ');
      return `<polygon points="${pts}" fill="${g.color}"/>`;
    }).join('');
    const turn = state.frame * EVERY;
    box.innerHTML = `<div class="row"><button class="play" aria-label="${state.playing ? '暂停' : '播放'}">${state.playing ? '⏸' : '▶'}</button>
        <b>第 ${turn} 回合</b><span class="when">${state.all ? `${RUNS} 次合起来` : `第 ${state.run + 1} 次推演 · 种子 ${run().seed}`}</span></div>
      <div class="track"><svg viewBox="0 0 ${TURNS} 40" preserveAspectRatio="none" aria-hidden="true">${areas}${state.together ? '' : GROUPS.slice(1).map(g => `<line x1="${g.enter}" x2="${g.enter}" y1="0" y2="40" stroke="${g.color}" stroke-dasharray="2 2" vector-effect="non-scaling-stroke"/>`).join('')}
        <line x1="${turn}" x2="${turn}" y1="0" y2="40" stroke="#fff" stroke-width="1.2" vector-effect="non-scaling-stroke"/></svg>
        <div class="enters">${state.together ? '' : GROUPS.slice(1).map((g, k) => `<i style="left:${g.enter / TURNS * 100}%;color:${g.color}">${g.name}</i>`).join('')}</div>
        <input type="range" min="0" max="${FRAMES - 1}" value="${state.frame}" aria-label="回合"></div>`;
    box.querySelector('.play').onclick = () => state.playing ? stop() : play();
    box.querySelector('input').oninput = ev => { stop(); state.frame = +ev.target.value; drawEra(); card(); render(); };
  }
  function play() {
    stop();
    if (state.frame === FRAMES - 1) state.frame = 0;
    state.playing = true;
    const step = () => {
      drawEra(); card(); render();
      if (state.frame === FRAMES - 1) return stop();
      state.frame++;
      timer = setTimeout(step, 160);
    };
    step();
  }
  function stop() { clearTimeout(timer); if (state.playing) { state.playing = false; if (state.runs.length && !busy) drawEra(); } }

  // ---------- 点格子：这一格在 30 次推演里的经过 ----------
  function card() {
    const box = $('pin'), i = state.pin;
    if (i == null || !state.runs.length || busy) { box.style.display = 'none'; return dock.draw(); }
    const W = 300, H = 6, rows = state.runs.map((r, k) => {
      let out = '', from = 0;
      for (let f = 1; f <= FRAMES; f++) {
        const g = r.frames[from][i];
        if (f < FRAMES && r.frames[f][i] === g) continue;
        out += `<rect x="${from / FRAMES * W}" y="${k * H}" width="${(f - from) / FRAMES * W + .3}" height="${H - 1}" fill="${g < 0 ? '#2c333d' : GROUPS[g].color}"/>`;
        from = f;
      }
      return out + `<rect class="hit" data-run="${k}" x="0" y="${k * H}" width="${W}" height="${H}" fill="transparent"/>`;
    }).join('');
    const s = share(state.runs, G), fin = GROUPS.map((g, k) => [k, Math.round(s[i * G + k] * RUNS)]).filter(([, n]) => n).sort((a, b) => b[1] - a[1]);
    const mean = state.runs.reduce((a, r) => a + layers(r.held[i]), 0) / RUNS;
    const [lng, lat] = grid.center(ids[i]), near = PLACES.reduce((a, b) => (b.position[0] - lng) ** 2 + (b.position[1] - lat) ** 2 < (a.position[0] - lng) ** 2 + (a.position[1] - lat) ** 2 ? b : a);
    const now = state.all ? null : run().frames[state.frame][i];
    box.innerHTML = `<button class="x" aria-label="关闭">✕</button>
      <h3>${near.text}一带的一格</h3><p class="note">北纬 ${lat.toFixed(1)}°、东经 ${lng.toFixed(1)}°</p>
      ${now == null ? '' : `<p>第 ${state.frame * EVERY} 回合：${now < 0 ? '还没人定义' : `${sw(now)}这里的惩罚是「${GROUPS[now].name}」`}</p>`}
      <h4>${RUNS} 次推演里的经过</h4>
      <svg class="strata" viewBox="0 0 ${W} ${RUNS * H}" width="${W}" height="${RUNS * H}">${rows}
        ${state.all ? '' : `<rect x="-1" y="${state.run * H - 1}" width="${W + 2}" height="${H + 1}" fill="none" stroke="#fff" stroke-width="1.5"/>`}
        <line x1="${(state.frame + .5) / FRAMES * W}" x2="${(state.frame + .5) / FRAMES * W}" y1="0" y2="${RUNS * H}" stroke="#fff" stroke-width="1" opacity=".7"/></svg>
      <div class="axis"><span>第 0 回合</span><span>每一行是一次推演，点一行换过去</span><span>${TURNS}</span></div>
      <p>最后归：${fin.map(([k, n]) => tag(k, `${GROUPS[k].name} ${n} 次`)).join('　') || '一直没人'}</p>
      <p class="note">平均先后有过 ${mean.toFixed(1)} 种意义。同一个程序，换一次推演，意思就不一样。</p>`;
    if (box.style.display !== 'block' && phone.matches) Object.assign(dock, { tab: 'pin', open: true });   // 窄屏：点了格子就翻到这一页
    box.style.display = 'block';
    box.querySelector('.x').onclick = () => { state.pin = null; card(); render(); };
    box.querySelectorAll('.hit').forEach(r => r.onclick = () => pickRun(+r.dataset.run));
    dock.draw();
  }
  const pinned = () => $('pin').style.display === 'block';
  const dock = createDock(phone, {
    tabs: () => [['legend', '四种意义'], ...pinned() ? [['pin', '这一格']] : []],
    settle: d => { if (d.tab === 'pin' && !pinned()) d.tab = 'legend'; }
  });

  $('events').style.display = 'none';
  drawLegend(); render();
  runAll().then(() => pickRun(0));
  window.__sim = { map, state, grid, roomy };
}

// 事件：有日期（at）、类型（type）和一个或几个地点（places: [{lat, lng, name}]）。
// 每个地点归到所在的格子，一格一个符号；点一地时可以回溯落在这里的事件。

const byTime = (a, b) => a.at < b.at ? -1 : a.at > b.at ? 1 : 0;

// 给每个地点补上 cell（所在格子）和 spot（格心经纬度）。prefer(p) 返回优先挪去的格子判断（坐标落在格子外时用）
export function placeEvents(events, grid, prefer = () => null) {
  for (const e of events) for (const p of e.places) {
    p.cell = grid.cellOf(p.lat, p.lng, prefer(p));
    p.spot = grid.center(p.cell);
  }
  return events;
}

// 按格子分组：{cell, position, events（按时间）, n, art}；事件多的格子排在后面（画在上面）
export function groupByCell(events, types, keep = () => true) {
  const cells = new Map();
  for (const e of events) for (const p of e.places) {
    if (!keep(p, e)) continue;
    if (!cells.has(p.cell)) cells.set(p.cell, { cell: p.cell, position: p.spot, events: [] });
    const g = cells.get(p.cell);
    if (!g.events.includes(e)) g.events.push(e);
  }
  return [...cells.values()].map(g => {
    g.events.sort(byTime);
    return { ...g, n: g.events.length, art: artName(types.filter(t => g.events.some(e => e.type === t))) };
  }).sort((a, b) => a.n - b.n);
}

// 落在某些格子里的事件，新的在前
export function eventsWhere(events, pick) {
  return events.filter(e => e.places.some(p => pick(p.cell))).sort((a, b) => byTime(b, a));
}

// 符号名：一种类型就用类型名；几类混在一格用 mix-甲-乙
export const artName = types => types.length === 1 ? types[0] : 'mix-' + types.join('-');
export function artNames(types) {
  const out = [...types];
  for (let m = 1; m < 2 ** types.length; m++) {
    const pick = types.filter((_, i) => m >> i & 1);
    if (pick.length > 1) out.push(artName(pick));
  }
  return out;
}

// 符号：底色是类型颜色，一种类型时画上该类型的图案（glyphs 由内容包给，128×128 坐标）；几类就切成几块
export function glyphArt(name, { colors, glyphs = {}, ink = '#10151c' }) {
  const types = name.startsWith('mix-') ? name.slice(4).split('-') : [name], r = 50;
  const P = v => `${(64 + r * Math.cos(v)).toFixed(1)} ${(64 + r * Math.sin(v)).toFixed(1)}`;
  const wedge = (t, i, n) => { const a = -Math.PI / 2 + i / n * 2 * Math.PI, b = a + 2 * Math.PI / n; return `<path d="M64 64L${P(a)}A${r} ${r} 0 0 1 ${P(b)}Z" fill="${colors[t]}"/>`; };
  const body = types.length === 1 ? `<circle cx="64" cy="64" r="${r}" fill="${colors[types[0]]}"/>${glyphs[types[0]] || ''}` : types.map((t, i) => wedge(t, i, types.length)).join('');
  return 'data:image/svg+xml,' + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">${body}<circle cx="64" cy="64" r="${r}" fill="none" stroke="${ink}" stroke-width="8"/></svg>`);
}

// 格子：一组 H3 格，每格带几层归属（由粗到细，例如 ['大区', '小区']）。
// 边界、轮廓、名称位置都由格子的邻接关系算出来，不需要另外的边界档。
// 依赖全局 h3（h3-js），浏览器里由 vendor/h3-js.umd.js 提供。

const H = () => globalThis.h3;
const lngLat = ([lat, lng]) => [lng, lat];

export function makeGrid(cells, { levels = [], sep = '' } = {}) {
  const byId = new Map(cells.map(c => [c.h3, c]));
  const res = H().getResolution(cells[0].h3);
  const keyOf = (c, depth) => levels.slice(0, depth + 1).map(k => c[k]).join(sep);
  const edge = (a, b) => H().directedEdgeToBoundary(H().cellsToDirectedEdge(a, b)).map(lngLat);

  // boundaries[d]：两格在第 d 层不同、更粗的各层都相同时，画它们共用的那条边
  // byParent[d]：同一批边，按上一层的归属分组（选中一个大区时只画它里面的小区界）
  const boundaries = levels.map(() => []), byParent = levels.map(() => new Map());
  for (const c of cells) {
    for (const n of H().gridDisk(c.h3, 1)) {
      const o = byId.get(n);
      if (!o || c.h3 >= n) continue;
      const d = levels.findIndex(k => c[k] !== o[k]);
      if (d < 0) continue;
      const path = edge(c.h3, n);
      boundaries[d].push(path);
      if (d > 0) {
        const p = keyOf(c, d - 1);
        if (!byParent[d].has(p)) byParent[d].set(p, []);
        byParent[d].get(p).push(path);
      }
    }
  }

  const neighbors = id => H().gridDisk(id, 1).filter(n => n !== id && byId.has(n));
  const center = id => lngLat(H().cellToLatLng(id));

  // 一组格子的外框：格子与组外邻居共用的边。members 可以是格子编号的数组，或对格子的判断函数
  const outlines = new Map();
  function outline(key, members) {
    if (!outlines.has(key)) {
      const mine = new Set(Array.isArray(members) ? members : cells.filter(members).map(c => c.h3));
      outlines.set(key, [...mine].flatMap(c => H().gridDisk(c, 1).filter(n => n !== c && !mine.has(n)).map(n => edge(c, n))));
    }
    return outlines.get(key);
  }

  // 名称位置：每组放在离重心最近的那一格，保证落在组内
  function labels(keyFn) {
    const groups = new Map();
    for (const c of cells) {
      const [lng, lat] = center(c.h3), k = keyFn(c);
      if (!groups.has(k)) groups.set(k, []);
      groups.get(k).push({ lng, lat, c });
    }
    return [...groups.entries()].map(([key, g]) => {
      const x = g.reduce((s, p) => s + p.lng, 0) / g.length, y = g.reduce((s, p) => s + p.lat, 0) / g.length;
      const best = g.reduce((a, b) => (b.lng - x) ** 2 + (b.lat - y) ** 2 < (a.lng - x) ** 2 + (a.lat - y) ** 2 ? b : a);
      return { key, position: [best.lng, best.lat], cell: best.c, size: g.length };
    });
  }

  // 经纬度 → 格子。落在格子外（海上）时，挪到最近的一格；prefer 是优先考虑的格子（例如同一个小区）
  function cellOf(lat, lng, prefer = null) {
    const c = H().latLngToCell(lat, lng, res);
    if (byId.has(c)) return c;
    for (let k = 1; k <= 6; k++) {
      const near = H().gridDisk(c, k).filter(n => byId.has(n)), good = prefer ? near.filter(n => prefer(byId.get(n))) : [];
      if (near.length) return (good.length ? good : near).sort((a, b) => H().gridDistance(c, a) - H().gridDistance(c, b))[0];
    }
    return c;
  }

  return { cells, byId, res, levels, keyOf, boundaries, byParent, neighbors, center, outline, labels, cellOf };
}

export const boundsOf = pts => [[Math.min(...pts.map(p => p[0])), Math.min(...pts.map(p => p[1]))],
  [Math.max(...pts.map(p => p[0])), Math.max(...pts.map(p => p[1]))]];

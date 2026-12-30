// 引擎测试：用一块和台湾无关的假格子（地中海上随便一处）跑格子、事件、示踪、推演，
// 并检查引擎源码里没有台湾专用的字眼。执行：node checks/engine_test.mjs
import { createRequire } from 'node:module';
import { readFileSync, readdirSync } from 'node:fs';
import assert from 'node:assert/strict';

const require = createRequire(import.meta.url);
globalThis.h3 = require('../web/vendor/h3-js.umd.js');
const engine = new URL('../web/engine/', import.meta.url);
const { makeGrid } = await import(new URL('grid.js', engine));
const { placeEvents, groupByCell, eventsWhere, artNames } = await import(new URL('events.js', engine));
const { track, legs, along } = await import(new URL('tracer.js', engine));
const { rng, simulate, runMany, spread } = await import(new URL('sim.js', engine));
const { stack } = await import(new URL('stack.js', engine));

let n = 0;
const ok = (name, f) => { f(); n++; console.log('ok  ' + name); };

// 一块 res 5 的格子，切成东西两区、各区再分南北
const origin = h3.latLngToCell(38, 15, 5);
const cells = h3.gridDisk(origin, 6).map(id => {
  const [lat, lng] = h3.cellToLatLng(id);
  return { h3: id, region: lng < 15 ? 'W' : 'E', part: lat < 38 ? 'S' : 'N' };
});
const grid = makeGrid(cells, { levels: ['region', 'part'] });

ok('格子：边界按层分开', () => {
  assert.equal(grid.res, 5);
  assert.ok(grid.boundaries[0].length > 0 && grid.boundaries[1].length > 0);
  assert.deepEqual([...grid.byParent[1].keys()].sort(), ['E', 'W']);
  for (const path of grid.boundaries[0]) assert.equal(path.length, 2);
});
ok('格子：外框与名称', () => {
  assert.ok(grid.outline('W', c => c.region === 'W').length > 0);
  const labels = grid.labels(c => c.region + c.part);
  assert.equal(labels.length, 4);
  for (const l of labels) assert.equal(l.cell.region + l.cell.part, l.key);   // 名称落在自己的组里
});
ok('格子：海上的点挪到最近的格子', () => {
  const [lat, lng] = h3.cellToLatLng(h3.gridDisk(origin, 8).find(c => !grid.byId.has(c)));
  assert.ok(grid.byId.has(grid.cellOf(lat, lng)));
});

const events = placeEvents([
  { id: 'a', at: '1100', type: 'x', places: [{ lat: 38, lng: 15 }] },
  { id: 'b', at: '1000', type: 'y', places: [{ lat: 38, lng: 15 }, { lat: 38.3, lng: 15.6 }] },
  { id: 'c', at: '1200', type: 'x', places: [{ lat: 37.6, lng: 14.5 }] }
], grid);
ok('事件：同格合并，按时间排', () => {
  const g = groupByCell(events, ['x', 'y']);
  const home = g.find(c => c.cell === grid.cellOf(38, 15));
  assert.deepEqual(home.events.map(e => e.id), ['b', 'a']);
  assert.equal(home.art, 'mix-x-y');
  assert.deepEqual(artNames(['x', 'y', 'z']).length, 7);
});
ok('事件：回溯某区，新的在前', () => {
  const west = eventsWhere(events, c => grid.byId.get(c).region === 'W');
  assert.equal(west[0].id, 'c');
});
ok('示踪：路线连起各站', () => {
  const route = legs(events.map(e => e.places[0].spot));
  assert.equal(route.length, 1);   // a、b 同一格，不画
  assert.deepEqual(along(track([0, 0], [1, 0]), 1), [1, 0]);
});

const four = ['甲', '乙', '丙', '丁'].map((id, i) => ({ id, start: [grid.cells[i * 30].h3], grab: 0.3 + i * 0.05, fight: 0.4 }));
const config = { cells: cells.map(c => c.h3), neighbors: grid.neighbors, groups: four, rule: spread, turns: 20 };
ok('推演：同一个种子，结果一样', () => {
  const a = simulate({ ...config, seed: 7 }), b = simulate({ ...config, seed: 7 }), c = simulate({ ...config, seed: 8 });
  assert.deepEqual([...a.owner], [...b.owner]);
  assert.notDeepEqual([...a.owner], [...c.owner]);
  assert.equal(rng(1)(), rng(1)());
});
ok('推演：四个群体跑 30 次', () => {
  const r = runMany(30, config);
  assert.equal(r.runs.length, 30);
  assert.equal(Object.values(r.wins).reduce((s, v) => s + v, 0) >= 30, true);
  for (const s of r.share.values()) assert.ok(Object.values(s).reduce((a, b) => a + b, 0) <= 1 + 1e-9);
  const total = Object.values(r.final[0]).reduce((a, b) => a + b, 0);
  assert.ok(total > 0 && total <= cells.length);
});
ok('图层栈：只能叠一种符号', () => {
  assert.deepEqual(stack({ base: 'b', overlay: { under: ['u'], over: ['o'] }, chrome: ['c'], labels: ['l'] }), ['b', 'u', 'c', 'l', 'o']);
  assert.throws(() => stack({ base: 'b', overlay: [{}, {}] }));
});
ok('引擎不认得台湾', () => {
  const banned = /台湾|臺灣|taiwan|\b(county|counties|towns?|elections?|party|parties|kmt|dpp)\b|县|乡|选举|政党/i;
  for (const f of readdirSync(engine)) {
    readFileSync(new URL(f, engine), 'utf8').split('\n').forEach((line, i) => assert.ok(!banned.test(line), `${f}:${i + 1} ${line.trim()}`));
  }
});
console.log(`${n} 项通过`);

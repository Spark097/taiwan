// 引擎测试：用一块和台湾无关的假格子（地中海上随便一处）跑格子、事件、示踪、推演，
// 再用欧洲格子跑「惩罚」内容包的规则；并检查引擎源码里没有台湾专用的字眼。执行：node checks/engine_test.mjs
import { createRequire } from 'node:module';
import { readFileSync, readdirSync } from 'node:fs';
import assert from 'node:assert/strict';

const require = createRequire(import.meta.url);
globalThis.h3 = require('../web/vendor/h3-js.umd.js');
const engine = new URL('../web/engine/', import.meta.url);
const { makeGrid } = await import(new URL('grid.js', engine));
const { placeEvents, groupByCell, eventsWhere, artNames } = await import(new URL('events.js', engine));
const { track, legs, along } = await import(new URL('tracer.js', engine));
const { rng, space, simulate, runMany, share, wins, layers, spread } = await import(new URL('sim.js', engine));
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

const sp = space(cells.map(c => c.h3), grid.neighbors);
const four = ['甲', '乙', '丙', '丁'].map((id, i) => ({ id, grab: 0.3 + i * 0.05, fight: 0.4, enter: i * 3 }));
const config = { space: sp, groups: four, rule: spread, turns: 20, every: 5,
  init: w => four.forEach((_, g) => { w.owner[g * 30] = g; }) };
ok('推演：同一个种子，结果一样', () => {
  const a = simulate({ ...config, seed: 7 }), b = simulate({ ...config, seed: 7 }), c = simulate({ ...config, seed: 8 });
  assert.deepEqual(a.owner, b.owner);
  assert.notDeepEqual(a.owner, c.owner);
  assert.equal(a.frames.length, 5);
  assert.equal(rng(1)(), rng(1)());
});
ok('推演：四个群体跑 30 次', () => {
  const runs = runMany(30, config);
  assert.equal(runs.length, 30);
  assert.ok(wins(runs, 4).reduce((s, v) => s + v, 0) >= 30);
  const s = share(runs, 4);
  for (let i = 0; i < sp.N; i++) assert.ok(s[i * 4] + s[i * 4 + 1] + s[i * 4 + 2] + s[i * 4 + 3] <= 1 + 1e-6);
  assert.equal(layers(0b1011), 3);
});
ok('推演：晚出场的群体在 enter 之前不动', () => {
  const r = simulate({ ...config, seed: 3 });
  assert.equal(r.counts[5][3], 1);   // 丁第 9 回合才出场，第 5 回合还只有起点一格
});

// 第一个推演内容包：欧洲格子上的「惩罚」，同种子可复现、30 次的结局不只一种
const R = await import('../web/packs/punish/rule.js');
const eu = JSON.parse(readFileSync(new URL('../web/packs/punish/data/cells.json', import.meta.url)));
ok('惩罚：欧洲格子上跑 30 次', () => {
  const g = makeGrid(eu.cells.map(h3 => ({ h3 }))), s = space(eu.cells, R.links(g, eu.sea)), cfg = R.config(s);
  assert.deepEqual(simulate({ ...cfg, seed: 11 }).owner, simulate({ ...cfg, seed: 11 }).owner);
  const runs = runMany(R.RUNS, cfg), w = wins(runs, R.GROUPS.length);
  assert.equal(runs.length, 30);
  assert.ok(w.filter(n => n > 0).length >= 2, '30 次的结局都一样：' + w);
  assert.equal(runs[0].frames.length, R.TURNS / R.EVERY + 1);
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

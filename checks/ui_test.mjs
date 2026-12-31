// 界面检查：开真的浏览器走一遍主要操作，并用另写的算法核对地图上的数字。约 1 分多钟。
//   node checks/ui_test.mjs [网址] [截图目录] [--only=组名,组名]
// 不给网址就检查本地的 web/；截图默认放 pipeline/out/shots/（不进 git），跑完要自己看一遍。
// 需要 Playwright 和 Chromium：npm i -g playwright && npx playwright install chromium
import { createRequire } from 'node:module';
import { execSync } from 'node:child_process';
import { createServer } from 'node:http';
import { mkdirSync, readFileSync } from 'node:fs';
import { extname } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('..', import.meta.url));
let playwright;
try { playwright = createRequire(import.meta.url)('playwright'); }
catch { playwright = createRequire(execSync('npm root -g').toString().trim() + '/')('playwright'); }
const { chromium, devices } = playwright;

const args = process.argv.slice(2).filter(a => !a.startsWith('--')), only = process.argv.find(a => a.startsWith('--only='))?.slice(7).split(',');
const TYPE = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml' };
const server = args[0] ? null : createServer((q, s) => {
  const path = new URL(q.url, 'http://x').pathname;
  try {
    const body = readFileSync(root + 'web' + (path === '/' ? '/index.html' : path));
    s.writeHead(200, { 'content-type': TYPE[extname(path)] || (path === '/' ? 'text/html' : 'application/octet-stream') }).end(body);
  } catch { s.writeHead(path === '/favicon.ico' ? 204 : 404).end(); }
});
if (server) await new Promise(r => server.listen(0, '127.0.0.1', r));
const url = args[0] || `http://127.0.0.1:${server.address().port}/`;
const shots = (args[1] || root + 'pipeline/out/shots').replace(/\/$/, '') + '/';
mkdirSync(shots, { recursive: true });

const errors = [];
let passed = 0;
const ok = (good, what) => good ? passed++ : errors.push(what);

// ---------- 另写一遍算法：每一场各有几个区越过中线 ----------
const load = n => JSON.parse(readFileSync(`${root}web/packs/taiwan/data/${n}.json`));
const recent = load('elections'), past = load('history'), towns = load('districts').towns, all = { ...past, ...recent };
function gapOf(key, t) {
  const sum = {}, e = all[key];
  for (const [i, n] of (key in recent ? t.votes[key] : e.towns[t.county + t.town]) || []) sum[e.candidates[i].party] = (sum[e.candidates[i].party] || 0) + n;
  const blue = sum['中國國民黨'], green = sum['民主進步黨'];
  return blue && green ? (blue - green) / Object.values(sum).reduce((a, b) => a + b) : null;
}
function crossings(key) {
  // 预设和同类选举的上一场比（种类 = 场次名去掉年份）
  const kind = key.replace(/\d+$/, ''), before = Object.keys(all).filter(k => k.replace(/\d+$/, '') === kind && all[k].date < all[key].date).sort((a, b) => all[a].date < all[b].date ? -1 : 1).slice(-1);
  const n = { 绿变蓝: 0, 蓝变绿: 0, compared: 0 };
  for (const t of towns) {
    const now = gapOf(key, t), was = before.map(k => gapOf(k, t)).filter(v => v !== null);
    if (now === null || !was.length) continue;
    const from = was.reduce((a, b) => a + b) / was.length;
    n.compared++;
    if (from < 0 && now > 0) n.绿变蓝++;
    if (from > 0 && now < 0) n.蓝变绿++;
  }
  return n;
}

// 拔河绳：第三人（两大党以外得票最多的候选人）得票 ≥ 25% 的区数
function ropes(key) {
  return towns.filter(t => {
    const rows = (key in recent ? t.votes[key] : all[key].towns[t.county + t.town]) || [], total = rows.reduce((a, [, n]) => a + n, 0);
    const third = rows.filter(([i]) => !['中國國民黨', '民主進步黨'].includes(all[key].candidates[i].party)).reduce((a, [, n]) => Math.max(a, n), 0);
    return total && third / total >= .25;
  }).length;
}
// 每场一句结论：北部各区（两场都是两党对决的）票加起来，这场减上一场的两党差距
function northMove(key, prev) {
  const north = ['台北市', '新北市', '基隆市', '桃園市', '新竹市', '新竹縣', '宜蘭縣'];
  const tally = (t, k) => { const rows = (k in recent ? t.votes[k] : all[k].towns[t.county + t.town]) || [], s = { b: 0, g: 0, a: 0 };
    for (const [i, n] of rows) { const party = all[k].candidates[i].party; s.a += n; if (party === '中國國民黨') s.b += n; if (party === '民主進步黨') s.g += n; } return s; };
  const ts = towns.filter(t => north.includes(t.county) && [key, prev].every(k => { const s = tally(t, k); return s.b && s.g; }));
  const g = k => { const s = ts.map(t => tally(t, k)).reduce((x, y) => ({ b: x.b + y.b, g: x.g + y.g, a: x.a + y.a })); return (s.b - s.g) / s.a * 100; };
  return Math.round(g(key) - g(prev));
}
// 公投箭头：用该场选举各区民进党得票率，按票数加权画直线推估同意率；实际减推估就是箭头
const ballots = load('ballots');
function refArrows(key) {
  const c = ballots.cases.find(x => x.key === key), dpp = t => {
    const rows = (c.ref in recent ? t.votes[c.ref] : all[c.ref].towns[t.county + t.town]) || [], total = rows.reduce((a, [, n]) => a + n, 0);
    const mine = rows.filter(([i]) => all[c.ref].candidates[i].party === '民主進步黨');   // 民进党没人参选的区不算
    return total && mine.length ? mine.reduce((a, [, n]) => a + n, 0) / total : null;
  };
  const pts = ballots.towns.map((id, i) => { const v = ballots.votes[key][i], t = towns.find(t => t.county + t.town === id); return t && v && v[0] + v[1] ? { id, x: dpp(t), y: v[0] / (v[0] + v[1]), w: v[0] + v[1] } : null; }).filter(q => q && q.x != null);
  const W = pts.reduce((a, q) => a + q.w, 0), mx = pts.reduce((a, q) => a + q.w * q.x, 0) / W, my = pts.reduce((a, q) => a + q.w * q.y, 0) / W;
  const k = pts.reduce((a, q) => a + q.w * (q.x - mx) * (q.y - my), 0) / pts.reduce((a, q) => a + q.w * (q.x - mx) ** 2, 0);
  return new Map(pts.map(q => { const g = my + k * (q.x - mx); return [q.id, { move: (q.y - g) * 100, flip: (g - .5) * (q.y - .5) < 0 }]; }));
}

// 投票率票箱：比全台高或低 8 点以上的区数（全台含只能算进县市合计的官方更正）
function boxes(key) {
  const list = ballots.turnout[key], sum = [0, 0];
  list.forEach(v => { if (v) { sum[0] += v[0]; sum[1] += v[1]; } });
  for (const v of Object.values(ballots.extra[key] || {})) { sum[0] += v[0]; sum[1] += v[1]; }
  const all = sum[0] / sum[1], n = { 高: 0, 低: 0 };
  list.forEach(v => { if (v?.[1] && Math.abs(v[0] / v[1] - all) >= .08) n[v[0] / v[1] > all ? '高' : '低']++; });
  return n;
}

// ---------- 浏览器 ----------
const browser = await chromium.launch();
async function open(options, hash = '') {
  const page = await (await browser.newContext(options)).newPage();
  page.setDefaultTimeout(20000);
  page.on('pageerror', e => errors.push('网页报错：' + e.message));
  page.on('console', m => ['error', 'warning'].includes(m.type()) && !/GPU stall|WebGL/.test(m.text()) && errors.push('控制台：' + m.text()));
  page.on('response', r => r.status() >= 400 && errors.push(`${r.status()} ${r.url()}`));
  await page.goto(url + hash);
  await page.waitForSelector('#legend .seg', { state: 'attached' });
  await page.waitForTimeout(2000);
  return page;
}
const desk = { viewport: { width: 1280, height: 860 } }, TAIPEI = [121.53, 25.05], RENAI = [121.15, 24.03];
const state = (p, k) => p.evaluate(k => window.__civ.state[k], k);
const point = (p, at) => p.evaluate(at => { const q = window.__civ.map.project(at); return [q.x, q.y]; }, at);
const fly = async (p, center, zoom) => { await p.evaluate(o => window.__civ.map.jumpTo(o), { center, zoom }); await p.waitForTimeout(1000); };
const clickAt = async (p, at) => { await p.mouse.click(...await point(p, at)); await p.waitForTimeout(1300); };
const shot = (p, name) => p.screenshot({ path: `${shots}${name}.png` });
const clean = async (p, where) => ok(!/NaN|undefined|\bnull\b/.test(await p.innerText('body')), where + '：画面上出现 NaN / undefined / null');
const pick = async (p, attr, value) => { await p.click(`#legend [data-${attr}="${value}"]`); await p.waitForTimeout(250); };

const checks = {
  // 每一种叠加符号、点区、点空白、卡片、投票率
  async 零件() {
    const p = await open(desk);
    ok(await state(p, 'token') === 'pull', '默认应是箭头');
    // 顶部两颗棋子：现在是民进党执政、立法院没有一党过半，悬停写各党席次
    const seats = await p.$$eval('#era .seat', x => x.map(e => e.innerText + '|' + e.title));
    ok(seats.length === 2 && /总统府 民进党/.test(seats[0]) && /立法院 没有一党过半/.test(seats[1]) && /国民党 52、民进党 51、民众党 8/.test(seats[1]), '顶部的总统府、立法院棋子不对：' + seats.join(' / '));
    await shot(p, 'pull-island');
    // 箭头另算一遍：中线 = 原本，箭头指向的方向和字都要和「这次 − 原本」同号
    const wrong = await p.evaluate(() => window.__civ.overlay._deck.layerManager.getLayers().find(l => l.id === 'tokens-pull').props.data.filter(t => {
      const m = t.to - t.from, say = Math.abs(m) < .5 ? '没动' : (m > 0 ? '往蓝 ' : '往绿 ') + Math.round(Math.abs(m));
      if (/^往|^没动/.test(t.cell)) return t.cell !== say;
      const v = +t.cell.replace('f', '');
      return t.cell.startsWith('f') !== (t.from * t.to < 0) || (Math.abs(m) >= .5 && Math.sign(v) !== Math.sign(m));
    }).map(t => t.id));
    ok(!wrong.length, '箭头方向或字不对：' + wrong.slice(0, 3).join('、'));
    const tideText = await p.innerText('#legend');
    ok(/原本 = 2022 县市长/.test(tideText) && /全台大潮：往绿移 10 点/.test(tideText), '箭头默认应和同类的上一场比，图例写全台大潮');
    await p.click('#legend [data-since=pres]'); await p.waitForTimeout(300);
    ok(/原本 = 2016、2020、2024 总统平均/.test(await p.innerText('#legend')), '切到总统选举平均，图例应跟着改');
    await p.click('#legend [data-since=last]'); await p.waitForTimeout(300);
    // 没有选区时点空白，不能报错
    await p.mouse.click(420, 820);
    await fly(p, TAIPEI, 10.8);
    const ids = () => p.evaluate(() => window.__civ.overlay._deck.layerManager.getLayers().map(l => l.id));
    for (const [token, name] of [['pull', '箭头'], ['rope', '拔河'], ['fort', '票仓'], ['age', '年龄'], ['coin', '所得'], ['box', '投票率'], ['mark', '标志'], ['', '事件']]) {
      await pick(p, 'token', token);
      await p.waitForTimeout(900);
      ok((await state(p, 'token') || '') === token, name + '没有切换成功');
      const on = await ids();
      ok(on.includes('towers') && on.includes('native'), name + '：高楼和原乡点线应一直显示');
      await clean(p, name);
      await shot(p, 'taipei-' + (token || 'event'));
    }
    // 高楼（常驻）：全岛只画人多的区，层数和另算的一致
    await pick(p, 'token', 'pull');
    const towers = () => p.evaluate(() => window.__civ.overlay._deck.layerManager.getLayers().find(l => l.id === 'towers').props.data.map(t => [t.id || t.county + (t.town || ''), t.floors]));
    const height = Object.fromEntries(towns.map(t => [t.county + t.town, Math.max(1, Math.round(t.pop / 25000))]));
    await p.waitForTimeout(500);
    const every = await towers();
    ok(every.length === towns.length && every.every(([id, n]) => n === height[id]), '放大后高楼应每区一栋，层数和人口一致');
    await fly(p, [121, 23.7], 6.6);
    const few = await towers();
    ok(few.length >= 15 && few.length < 80 && few.every(([id, n]) => n >= 4 && n === height[id]), '全岛画面的高楼数不对：' + few.length);
    await shot(p, 'pop-island');
    // 雾跟着看的内容走：2026 县市长只有云林、花莲（验票前票数）起雾；2024 总统没有雾；看所得时换成报税少的区
    ok((await ids()).includes('fog') && /验票前/.test(await p.innerText('#legend')), '2026 县市长应在云林、花莲起雾，图例写原因');
    await pick(p, 'kind-of', 'president');
    ok(!(await ids()).includes('fog'), '2024 总统不应起雾');
    await pick(p, 'token', 'coin');
    ok((await ids()).includes('fog') && /报税/.test(await p.innerText('#legend')), '看所得时应在报税少的区起雾');
    await pick(p, 'kind-of', 'mayor');
    await pick(p, 'election', 'mayor2026');
    await pick(p, 'token', 'pull');
    await fly(p, RENAI, 9.6);
    await p.mouse.move(...await point(p, RENAI));
    await p.waitForTimeout(400);
    ok(/15,741/.test(await p.innerText('#tip')), '悬停仁愛鄉应写人口 15,741');
    await clickAt(p, RENAI);
    const card = await p.innerText('#pin');
    ok(/仁愛鄉/.test(card) && /山地原住民乡/.test(card), '仁愛鄉卡片应注明山地原住民乡');
    ok(/这次蓝多 75 点/.test(card) && /往蓝移 \d+ 点/.test(card), '仁愛鄉 2026 卡片应写往蓝移几点、这次蓝多 75 点');
    ok(/投票率 73\.0%/.test(await p.innerText('.turn summary')), '仁愛鄉 2026 投票率应是 73.0%');
    await clean(p, '卡片');
    await shot(p, 'card');
    await p.click('.turn summary');
    ok(await p.locator('.turn tr').count() > 30, '投票率应列出历届各场');
    await p.click('#pin .x');
    ok(!await p.isVisible('#pin'), '卡片关不掉');
  },
  // 26 场都切一遍，图例里的越线数要和另算的一致
  async 历届() {
    const p = await open(desk);
    let seen = 0;
    for (const kind of ['president', 'mayor', 'legislator']) {
      await pick(p, 'kind-of', kind);
      for (const key of await p.$$eval('#legend .chips button', x => x.map(b => b.dataset.election))) {
        await pick(p, 'election', key);
        seen++;
        const text = (await p.innerText('#legend')).replace(/\s+/g, ' '), want = crossings(key);
        if (!want.compared) ok(/没有上一场可比/.test(text), key + '：应注明没法比');
        else for (const side of ['绿变蓝', '蓝变绿']) {
          const got = text.match(new RegExp(side + '\\s*(\\d+)\\s*个?区'))?.[1];
          ok(+got === want[side], `${key} ${side}：画面 ${got ?? '没写'}，另算 ${want[side]}`);
        }
        await clean(p, key);
      }
    }
    ok(seen === Object.keys(all).length, `应有 ${Object.keys(all).length} 场，只看到 ${seen} 场`);
    // 一句结论：图例的「北部」移动点数和另算的一致
    for (const [kind, key, prev] of [['mayor', 'mayor2026', 'mayor2022'], ['president', 'president2024', 'president2020']]) {
      await pick(p, 'kind-of', kind); await pick(p, 'election', key); await p.waitForTimeout(400);
      const txt = await p.$eval('#legend .tide', e => { e.querySelector('details')?.setAttribute('open', ''); return e.innerText; });
      ok(/这场往[蓝绿]最多的是/.test(txt), key + '：图例应有一句结论');
      const m = txt.match(/北部（\d+ 区）\s*(?:往([蓝绿]) (\d+)|没动)/), got = m ? (m[1] ? (m[1] === '蓝' ? 1 : -1) * m[2] : 0) : null, want = northMove(key, prev);
      ok(got === want || (got === 0 && Math.abs(want) < 1), `${key} 北部：画面 ${got}，另算 ${want}`);
    }
    // 拔河绳：第三人 ≥ 25% 的区数和另算的一致；底色不再有「民进党 ±」
    ok(!(await p.$('#legend [data-trend]')), '「民进党 ±」底色应已拿掉');
    await pick(p, 'kind-of', 'president');
    await pick(p, 'token', 'rope');
    for (const key of ['president2000', 'president2024']) {
      await pick(p, 'election', key); await p.waitForTimeout(800);
      const n = (await p.innerText('#legend')).match(/三方拔河\s*(\d+)/)?.[1];
      ok(+n === ropes(key), `${key} 三方拔河：画面 ${n ?? '没写'}，另算 ${ropes(key)}`);
      ok(await p.evaluate(() => window.__civ.overlay._deck.layerManager.getLayers().some(l => l.id === 'tokens-rope')), key + '：地图上应有拔河绳');
      ok(await p.$('#legend svg.rope'), key + '：图例应有全台拔河绳');
    }
    await clean(p, '拔河');
    // 投票率票箱：特别高、特别低的区数和另算的一致
    await pick(p, 'token', 'box');
    for (const key of ['president2024', 'president2000']) {
      await pick(p, 'election', key); await p.waitForTimeout(800);
      const text = await p.innerText('#legend'), want = boxes(key);
      for (const side of ['高', '低']) {
        const got = text.match(new RegExp('特别' + side + '\\s*(\\d+)'))?.[1] ?? '0';
        ok(+got === want[side], `${key} 投票率特别${side}：画面 ${got}，另算 ${want[side]}`);
      }
      ok(await p.evaluate(() => window.__civ.overlay._deck.layerManager.getLayers().some(l => l.id === 'tokens-box')), key + '：地图上应有票箱');
    }
    await clean(p, '投票率');
    await shot(p, 'box');
    await shot(p, 'rope');
    await pick(p, 'token', 'pull');
  },
  // 县市、格子、公投、旧连结
  async 单位与公投() {
    const p = await open(desk, '#ref');
    ok(await state(p, 'layer') === 'ref', '#ref 应打开公投');
    await shot(p, 'ref');
    for (const year of await p.$$eval('[data-refyear]', x => x.map(b => b.dataset.refyear))) {
      await p.click(`[data-refyear="${year}"]`);
      await clean(p, year + ' 公投');
    }
    // 公投箭头：方向、越过一半和另算的一致
    await p.click('[data-refyear="2018"]'); await pick(p, 'token', 'pull'); await fly(p, TAIPEI, 10.8); await p.waitForTimeout(1500);
    const key = await state(p, 'ref'), want = refArrows(key);
    const got = await p.evaluate(() => (window.__civ.overlay._deck.layerManager.getLayers().find(l => l.id === 'tokens-pull')?.props.data || []).filter(t => /^r/.test(t.cell)).map(t => [t.id, t.move, t.flip]));
    ok(got.length >= 5, '公投图上应有箭头，只有 ' + got.length);
    const off = got.filter(([id, m, f]) => !want.has(id) || Math.abs(want.get(id).move - m) > .01 || want.get(id).flip !== f);
    ok(!off.length, '公投箭头和另算不符：' + off.slice(0, 3).map(x => x[0]).join('、'));
    const flips = [...want.values()].filter(v => v.flip).length, legendText = await p.innerText('#legend');
    ok(flips ? legendText.includes(`${flips} 区过不过半和推估相反`) : !/过不过半和推估相反/.test(legendText), `公投越过一半应是 ${flips} 区`);
    await clean(p, '公投箭头');
    await shot(p, 'ref-pull');
    await pick(p, 'kind-of', 'mayor');
    ok(await state(p, 'layer') === 'election', '切回选举失败');
    await pick(p, 'election', 'mayor2026');
    for (const [u, word] of [['hex', '单格'], ['county', '南投縣']]) {
      await pick(p, 'unit', u);
      await fly(p, RENAI, 9);
      await clickAt(p, RENAI);
      ok((await p.innerText('#pin')).includes(word), `单位 ${u}：卡片应有「${word}」`);
      await clean(p, '单位 ' + u);
      await shot(p, 'unit-' + u);
    }
  },
  // 事件清单、人物支线、火车
  async 事件() {
    const p = await open(desk);
    await p.click('#events > button');
    ok(!await state(p, 'token'), '打开事件面板应换成看事件');
    await p.click('#events [data-event] >> nth=0');
    await p.waitForTimeout(1200);
    ok(/出处/.test(await p.innerText('#pin')), '事件卡片应有出处');
    await clean(p, '事件');
    for (const id of await p.$$eval('#events [data-thread]', x => x.map(b => b.dataset.thread))) {
      await p.click(`#events [data-thread="${id}"]`);
      await p.waitForTimeout(500);
      await clean(p, '支线 ' + id);
    }
    await shot(p, 'thread');
    await p.click('#events .ride');
    await p.waitForTimeout(1500);
    ok(await p.isVisible('#tour'), '火车控制条没有出现');
    await shot(p, 'train');
    await clean(p, '火车');
  },
  // 手机：不横向溢出，地图不被面板盖住
  async 手机() {
    const p = await open({ ...devices['iPhone 13'] });
    ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), '手机画面横向溢出');
    const [top, map, dock] = await p.evaluate(() => ['top', 'map', 'dock'].map(id => document.getElementById(id).getBoundingClientRect().toJSON()));
    ok(map.top >= top.bottom - 1 && map.bottom <= dock.top + 1, '手机上地图被面板盖住');
    const arrows = await p.evaluate(() => window.__civ.overlay._deck.layerManager.getLayers().find(l => l.id === 'tokens-pull')?.props.data.length || 0);
    ok(arrows >= 8, '手机的全岛画面应看得到箭头，只有 ' + arrows / 2);   // 每个箭头两笔：图和数字
    await shot(p, 'phone');
    await p.click('#dock [data-tab=events]');
    await p.waitForTimeout(600);
    ok(await p.isVisible('#events ol'), '手机上打不开事件页');
    await shot(p, 'phone-events');
    await clean(p, '手机');
  }
};

try {
  // 两个两个跑：同时开太多页面，机器忙不过来会误报超时
  const queue = Object.entries(checks).filter(([name]) => !only || only.includes(name));
  if (!queue.length) throw new Error('没有这一组：' + only);
  const work = async () => { for (let c; (c = queue.shift());) { const t = Date.now(); await c[1]().catch(e => errors.push(`${c[0]}：${e.message.slice(0, 300)}`)); console.log(`${c[0]} ${((Date.now() - t) / 1000).toFixed(0)} 秒`); } };
  await Promise.all([work(), work()]);
} finally {
  await browser.close();
  server?.close();
}
for (const e of new Set(errors)) console.log('✗ ' + e);
console.log(errors.length ? `没通过：${new Set(errors).size} 项` : `全部 ${passed} 项通过`, '截图在 ' + shots);
process.exitCode = errors.length ? 1 : 0;

// 台湾内容包：选举、公投、区标识、历史事件、地图标志。格子、事件、示踪、图层栈由引擎提供。
import { makeGrid, boundsOf } from '../../engine/grid.js';
import { atlas, svgUrl } from '../../engine/atlas.js';
import { placeEvents, groupByCell, eventsWhere, artNames, glyphArt } from '../../engine/events.js';
import { createTour, railLayers, trainLayer, tourBar, legs } from '../../engine/tracer.js';
import { stack } from '../../engine/stack.js';
import { $, esc, createDock } from '../../engine/view.js';

export const title = '台湾 Civ 地图';
// 手机上只看本岛和澎湖；金门、马祖要自己拖过去
export const map = {
  home: { desk: [[118.2, 21.8], [122.1, 26.4]], phone: [[119.3, 21.85], [122.05, 25.35]] },
  padding: { left: 240, right: 200, top: 20, bottom: 20 }, zoom: [5, 13.5], basemap: 'data/land.json'
};
export const data = ['hexes', 'elections', 'districts', 'events', 'landmarks', 'history', 'ballots', 'ages'];

const TERRAIN = { plain:['平原','#a3c665'], hill:['丘陵','#6a9f4e'], mountain:['山地','#456f4c'] };
// 单一色相，暗底上由暗到亮
// 公投的同意、不同意：避开政党色，免得误认成哪一党
const YES = '#c2930f', NO = '#8f6ae0';
// 沿用各党惯用色；其余一律灰色，不另外发明颜色
const PARTY = { '中國國民黨': ['国民党', '#338ced'], '民主進步黨': ['民进党', '#0aac23'], '台灣民眾黨': ['民众党', '#5fd6dc'],
  '親民黨': ['亲民党', '#f08a3c'], '新黨': ['新党', '#f2d13d'], '台灣團結聯盟': ['台联', '#b98350'], '時代力量': ['时代力量', '#e3e04a'] };
const OTHER = ['无党籍 / 其他', '#aeb6c2'];
// 宋楚瑜 2000 年以无党籍参选，选后才创立亲民党；用同一个颜色，三人竞争才看得出来
// 柯文哲 2014、2018 以无党籍参选，2019 年才创立民众党；同样的道理用民众党的颜色，但名字写无党籍
const partyOf = c => c.name === '宋楚瑜' && c.party === '連署' ? PARTY['親民黨'] : c.name === '柯文哲' && !PARTY[c.party] ? ['柯文哲（无党籍）', PARTY['台灣民眾黨'][1]] : PARTY[c.party] || OTHER;
const NODATA = [90, 97, 107, 120];
const rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
const fmt = (v, unit = '', d = 0) => v == null ? '无资料'
  : v.toLocaleString('zh-TW', { minimumFractionDigits: d, maximumFractionDigits: d }) + unit;

const quantile = (sorted, q) => {
  const p = (sorted.length - 1) * q, i = Math.floor(p);
  return sorted[i] + ((sorted[i + 1] ?? sorted[i]) - sorted[i]) * (p - i);
};

export function start(view, [{ meta, hexes }, recent, districts, history, { kinds, landmarks }, past, ballots, ages], base) {
  const { map, overlay, phone, goHome, roomy, metersPerPixel, uncrowded, lines, text, placeTip } = view;
  // 历届选举：最近两场有格子资料，其余到乡镇市区
  const KIND = { president: '总统', mayor: '县市长', legislator: '立委' };
  const elections = Object.fromEntries(Object.entries({ ...past, ...recent }).map(([k, e]) =>
    [k, { ...e, key: k, kind: k.slice(0, -4), year: +k.slice(-4), coarse: !e.hexes, notes: e.notes || {} }]).sort((a, b) => a[1].date < b[1].date ? -1 : 1));
  const series = kind => Object.values(elections).filter(e => e.kind === kind);
  // ---------- 状态 ----------
  const state = {
    layer: location.hash === '#ref' ? 'ref' : 'election',   // 整张图上色看什么：选举 | 公投
    unit: 'town',              // town 乡镇市区 | county 县市 | hex 格子
    election: 'mayor2026', pin: null, event: null, era: 'all', hover: null, tour: null,
    type: null, thread: null,        // 事件类型 | 人物支线
    ref: 'ref2018-14',   // 哪一案公投
    since: 'last',                   // 箭头的原本：last 同类选举的上一场 | pres 之前最多 3 次总统选举平均
    token: 'pull',                   // 选举图上放什么：pull 箭头 | fort 票仓 | age 年龄 | coin 所得 | null 历史事件和地图标志
    kinds: new Set(kinds.map(k => k.id))   // 显示哪几类地图标志
  };
  // 公投、历届选举和增减只到乡镇市区
  const unit = () => state.layer === 'ref' && state.unit === 'hex' ? 'town'
    : state.layer === 'election' && state.unit === 'hex' && elections[state.election].coarse ? 'town' : state.unit;

  // ---------- 三种单位统一成同一种记录：{id, county, town, pop, area, income, votes} ----------
  const hexById = new Map(hexes.map(h => [h.h3, h]));
  const towns = new Map(districts.towns.map(t => [t.county + t.town, { ...t, id: t.county + t.town }]));
  const counties = new Map(districts.counties.map(c => [c.county, { ...c, id: c.county }]));
  for (const [k, e] of Object.entries(past)) {
    for (const t of towns.values()) t.votes[k] = e.towns[t.id];
    for (const c of counties.values()) c.votes[k] = e.counties[c.id];
  }
  for (const h of hexes) {
    h.id = h.h3;
    h.area = h3.cellArea(h.h3, 'km2');
    h.income = h.income_median;
    h.votes = {};
    // 跨县市界的格子会混进邻县的票，县市长只比较本县市的候选人
    for (const [k, e] of Object.entries(recent)) {
      h.votes[k] = (e.hexes[h.h3] || []).filter(([i]) => !e.candidates[i].county || e.candidates[i].county === h.county)
        .sort((a, b) => b[1] - a[1]);
    }
  }
  // 年龄：每次大选时各年龄段的人数，县市和全台由乡镇加总
  const allAges = {};
  for (const [k, list] of Object.entries(ages.people)) {
    allAges[k] = ages.bands.map(() => 0);
    list.forEach((v, i) => {
      const t = towns.get(ages.towns[i]), c = counties.get(t.county);
      (t.ages ||= {})[k] = v;
      for (const sum of [(c.ages ||= {})[k] ||= ages.bands.map(() => 0), allAges[k]]) v.forEach((n, j) => { sum[j] += n; });
    });
  }
  const people = (v, from, to = 200) => v.reduce((a, n, i) => a + (ages.bands[i] >= from && ages.bands[i] < to ? n : 0), 0);
  // 年轻人算占 20 岁以上的比例，和民调的年龄层一致
  const youthOf = v => people(v, 20, 40) / people(v, 20);
  // 公投与投票率：县市由乡镇加总
  const cases = Object.fromEntries(ballots.cases.map(c => [c.key, { ...c, year: +c.date.slice(0, 4) }]));
  const national = { ref: {}, poll: {} };
  for (const r of [...towns.values(), ...counties.values()]) { r.ref = {}; r.poll = {}; }
  for (const [field, table] of [['ref', ballots.votes], ['poll', ballots.turnout]]) {
    for (const [k, list] of Object.entries(table)) {
      national[field][k] = [0, 0];
      list.forEach((v, i) => {
        if (!v) return;
        const t = towns.get(ballots.towns[i]), c = counties.get(t.county);
        t[field][k] = v;
        for (const sum of [c[field][k] ||= [0, 0], national[field][k]]) { sum[0] += v[0]; sum[1] += v[1]; }
      });
    }
  }
  for (const [k, list] of Object.entries(ballots.extra)) {   // 官方分区数字有误，只能算进县市合计
    for (const [name, v] of Object.entries(list)) {
      for (const sum of [counties.get(name).poll[k] ||= [0, 0], national.poll[k]]) { sum[0] += v[0]; sum[1] += v[1]; }
    }
  }
  const areaOf = r => r.h3 ? towns.get(r.county + r.town) : r;   // 单格没有这两种资料，用所在乡镇的
  const yesOf = (r, key) => { const v = (r ? areaOf(r) : national).ref[key]; return v && v[0] + v[1] ? v[0] / (v[0] + v[1]) : null; };
  const pollOf = (r, key) => { const v = (r ? areaOf(r) : national).poll[key]; return v?.[1] ? v[0] / v[1] : null; };
  // 投票率的场次：各次选举，加上公投（同一天的几案投票率几乎相同，只留一案）
  const polls = [...Object.values(elections).map(e => ({ key: e.key, kind: e.kind, year: e.year, date: e.date, name: e.name, note: [e.note, ballots.extra[e.key] && `官方的${Object.keys(ballots.extra[e.key])}旧市区分区投票率有误，只计入全市`].filter(Boolean).join('；') })),
    ...ballots.cases.filter((c, i, all) => all.findIndex(x => x.date === c.date) === i).map(c => ({ key: c.key, kind: 'ref', year: +c.date.slice(0, 4), date: c.date,
      name: `${c.date.slice(0, 7).replace('-', '/')} 公投`, tag: c.date.startsWith('2008') ? c.date.slice(0, 7).replace('-', '/') : null,
      note: c.date === '2025-08-23' ? '单独举行，没有和全国选举同日' : c.date === '2021-12-18' ? '单独举行，没有和选举同日' : '和选举同日举行，但可以不领公投票' }))];
  const pollBy = Object.fromEntries(polls.map(p => [p.key, p])), POLL = { ...KIND, ref: '公投' };
  const pollSeries = kind => polls.filter(p => p.kind === kind).sort((a, b) => a.date < b.date ? -1 : 1);
  // 换到另一场投票；单位跟着变时，原来选中的格子不再适用
  function show(key) {
    const was = unit();
    Object.assign(state, cases[key] ? { layer: 'ref', ref: key } : { layer: 'election', election: key });
    if (unit() !== was && state.pin) { state.pin = null; card(null); }
    update();
  }
  // 用民进党得票率推估同意率（按票数加权的直线），剩下的差额就是「不跟党走」的部分
  const fits = {};
  function fitOf(key) {
    if (fits[key]) return fits[key];
    let n = 0, mx = 0, my = 0;
    const pts = [...towns.values()].map(t => [shareOf(t, cases[key].ref, '民主進步黨'), yesOf(t, key), t.ref[key] ? t.ref[key][0] + t.ref[key][1] : 0]).filter(p => p[0] != null && p[1] != null);
    for (const [x, y, w] of pts) { n += w; mx += w * x; my += w * y; }
    mx /= n; my /= n;
    let xx = 0, xy = 0, yy = 0;
    for (const [x, y, w] of pts) { xx += w * (x - mx) ** 2; xy += w * (x - mx) * (y - my); yy += w * (y - my) ** 2; }
    return fits[key] = { at: x => my + xy / xx * (x - mx), slope: xy / xx, r2: xy * xy / xx / yy };
  }
  function residual(r, key) {
    const a = yesOf(r, key), x = shareOf(areaOf(r), cases[key].ref, '民主進步黨');
    if (a == null || x == null) return null;
    const guess = fitOf(key).at(x);
    return { a, guess, d: a - guess };
  }

  const recordOf = (h, u = unit()) => u === 'hex' ? h : u === 'town' ? towns.get(h.county + h.town) : counties.get(h.county);
  const records = u => u === 'hex' ? hexes : [...(u === 'town' ? towns : counties).values()];
  const nameOf = r => r.town ? `${r.county} ${r.town}` : r.county;

  function result(r, key) {
    // 单格没有历届资料，用所在乡镇的
    const e = elections[key], v = (r.h3 && e.coarse ? towns.get(r.county + r.town) : r).votes[key] || [], total = v.reduce((a, x) => a + x[1], 0);
    if (!total) return null;
    return { total, margin: (v[0][1] - (v[1]?.[1] || 0)) / total, rows: v.map(([i, n]) => ({ c: e.candidates[i], n, share: n / total })) };
  }

  // 某党在一地的得票率；该党没有推出候选人时是 null
  function shareOf(r, key, party) {
    if (!r) {
      const c = elections[key].candidates, mine = c.filter(x => x.party === party);
      return mine.length ? mine.reduce((a, x) => a + x.votes, 0) / c.reduce((a, x) => a + x.votes, 0) : null;
    }
    const mine = result(r, key)?.rows.filter(v => v.c.party === party);
    return mine?.length ? mine.reduce((a, v) => a + v.share, 0) : null;
  }


  // ---------- 区标识：年龄、所得、票仓，各用一个徽章表示 ----------
  const KEY_OF = { pull: '箭头', rope: '拔河', fort: '票仓', age: '年龄', coin: '所得', box: '投票率' }, TOKEN = { ...KEY_OF, mark: '标志' };
  const TOKEN_GROUPS = [['结果', ['pull', 'rope', 'fort']], ['因素', ['age', 'coin', 'box']], ['历史', ['', 'mark']]];   // 只是排列，全图仍一次只叠一种
  const GEN = [['young', '青年', 20, 40], ['middle', '中年', 40, 60], ['old', '老年', 60, 200]], LEVEL = ['低', '偏低', '中等', '偏高', '高'];
  const [KMT, DPP] = ['中國國民黨', '民主進步黨'];
  // 这场选举当时的年龄资料；同一天的选举共用一份，2018 年以前没有
  const agesFor = key => ages.people[key] ? key : Object.keys(ages.people).find(k => elections[k].date === elections[key].date);
  const genShare = (v, [, , a, b]) => people(v, a, b) / people(v, 20);
  // 这场之前的历届选举，两党各领先几场；两党都没人参选的不算
  const before = key => Object.keys(elections).filter(k => elections[k].date < elections[key].date);
  function camps(r, key = state.election) {
    const n = { blue: 0, green: 0 };
    for (const k of before(key)) {
      const a = shareOf(r, k, KMT) || 0, b = shareOf(r, k, DPP) || 0;
      if (a !== b) n[a > b ? 'blue' : 'green']++;
    }
    return n;
  }
  // 箭头：中线 = 原本（预设是同类选举的上一场，可改成之前最多 3 次总统选举的平均），箭头 = 这一场往哪边移了几点；正数往蓝（国民党），负数往绿（民进党）
  const formerOf = key => state.since === 'pres' ? series('president').filter(e => e.date < elections[key].date).slice(-3)
    : series(elections[key].kind).filter(e => e.date < elections[key].date).slice(-1);
  const formerName = key => (list => !list.length ? '' : state.since === 'pres' ? `${list.map(e => e.year).join('、')} 总统${list.length > 1 ? '平均' : ''}` : `${list[0].year} ${KIND[list[0].kind]}`)(formerOf(key));
  const gap = (r, key) => { const a = shareOf(r, key, KMT), b = shareOf(r, key, DPP); return a && b ? (a - b) * 100 : null; };   // 有一党没人参选就没法比
  const lead = v => Math.abs(v) < .5 ? '平手' : `${v > 0 ? '蓝' : '绿'}多 ${Math.round(Math.abs(v))} 点`;
  function pullOf(r, key) {
    const to = gap(r, key), past = formerOf(key).map(e => gap(r, e.key)).filter(v => v != null);
    if (to == null || !past.length) return null;
    const from = past.reduce((a, b) => a + b) / past.length, move = to - from, flip = from * to < 0;
    return { from, to, move, flip, text: `${Math.abs(move) < .5 ? '几乎没动' : `往${move > 0 ? '蓝' : '绿'}移 ${Math.round(Math.abs(move))} 点`}${flip ? '，越过中线' : ''}`, note: `原本${lead(from)}，这次${lead(to)}`, weight: Math.abs(move) + (flip ? 100 : 0), strong: flip };
  }
  // 公投箭头：中线 = 按政党票推估的同意率，箭头指到实际；正数往同意
  function refPullOf(r, key) {
    const g = residual(r, key), pc = x => (x * 100).toFixed(1) + '%';
    if (!g) return null;
    const from = (g.guess - .5) * 100, to = (g.a - .5) * 100, move = to - from, flip = from * to < 0;
    return { ref: true, from, to, move, flip, text: `${Math.abs(move) < .5 ? '和推估差不多' : `比推估往${move > 0 ? '同意' : '不同意'}多 ${Math.round(Math.abs(move))} 点`}${flip ? '，过不过半和推估相反' : ''}`,
      note: `按政党票推估同意 ${pc(g.guess)}，实际 ${pc(g.a)}`, weight: Math.abs(move) + (flip ? 100 : 0), strong: flip || Math.abs(move) >= 8 };
  }
  const BOX_MIN = .08;   // 投票率比全台高或低这么多才标票箱；自己定的门槛
  // 投票率票箱：高的选票满出来、箱子亮；低的箱子半空、发灰，再写「高 / 低」和数字；不用党色
  function boxArt(turn, whole, bare) {
    const K = '#10151c', high = turn > whole, H = bare ? 112 : 140, box = high ? '#f4f6f9' : '#7d8794', paper = '#fffdf5';
    const slips = high ? [[-24, 30], [-4, 22], [18, 28]].map(([x, y], i) => `<g transform="translate(${50 + x} ${y}) rotate(${(i - 1) * 14})"><rect x="-10" y="-20" width="20" height="26" rx="2" fill="${paper}" stroke="${K}" stroke-width="3"/><path d="M-5 -12h10M-5 -6h10" stroke="#b9b09a" stroke-width="2"/><path d="M-4 -1l3 3 6-7" fill="none" stroke="#2c3440" stroke-width="2.5"/></g>`).join('') : '';
    const inside = high ? `<rect x="20" y="46" width="60" height="52" rx="2" fill="${paper}"/>` : `<rect x="20" y="82" width="60" height="16" rx="2" fill="#c9ced6"/>`;
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 ${H}" width="100" height="${H}">${slips}
      <rect x="12" y="40" width="76" height="64" rx="6" fill="${K}"/><rect x="16" y="44" width="68" height="56" rx="4" fill="${high ? '#dfe6ee' : '#3b434e'}"/>${inside}
      <rect x="12" y="40" width="76" height="64" rx="6" fill="none" stroke="${K}" stroke-width="6"/><rect x="14" y="42" width="72" height="60" rx="5" fill="none" stroke="${box}" stroke-width="3"/>
      <rect x="32" y="36" width="36" height="8" rx="3" fill="${K}"/>
      ${bare ? '' : `<text x="50" y="135" font-size="28" font-weight="800" text-anchor="middle" fill="#fff" stroke="${K}" stroke-width="6" paint-order="stroke" font-family="PingFang SC,PingFang TC,Microsoft YaHei,Noto Sans CJK SC,sans-serif">${high ? '高' : '低'} ${Math.round(turn * 100)}%</text>`}</svg>`.replace(/\n\s*/g, '');
  }
  const ROPE_MIN = .25;   // 第三人得票到这个比例才在地图上画拔河绳；自己定的门槛
  // 箭头两边的颜色：选举蓝在左、绿在右；公投同意（金）在左、不同意（紫）在右，和卡片一致
  const SIDES = { vote: [['#a9cbf4', '#338ced'], ['#9fd9a8', '#0aac23']], ref: [['#e4ce93', YES], ['#cdbcf1', NO]] };
  // 蓝在左、绿在右，和卡片里的绳子一致。箭头从中线出发，长度：22 点以内每点 1.6 像素，22–50 点压缩着画
  const pullX = v => { const a = Math.min(50, Math.abs(v)); return Math.sign(v) * (Math.min(a, 22) * 1.6 + Math.max(0, a - 22) * .26); };
  const pullSay = (m, ref) => Math.abs(m) < .5 ? (ref ? '没差' : '没动') : (m > 0 ? ref ? '往同意 ' : '往蓝 ' : ref ? '往不同意 ' : '往绿 ') + Math.round(Math.abs(m));
  function pullArt({ move, flip, ref }, bare) {
    const [[la, sa], [lb, sb]] = SIDES[ref ? 'ref' : 'vote'], K = '#10151c', L = Math.max(6, Math.abs(pullX(move))), d = move > 0 ? -1 : 1, b = 60 + d * L, h = Math.min(12, L * .7), q = b - d * h;
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="-6 0 132 84" width="198" height="126">${flip ? '<rect x="1" y="9" width="118" height="46" rx="23" fill="#ffd23f"/>' : ''}
      <rect x="8" y="16" width="104" height="32" rx="16" fill="${K}"/><path d="M60 19H24a13 13 0 0 0 0 26H60z" fill="${la}"/><path d="M60 19H96a13 13 0 0 1 0 26H60z" fill="${lb}"/>
      ${Math.abs(move) < .5 ? '' : `<path d="M60 27.500H${q}V22L${b} 32L${q} 42V36.500H60Z" fill="${move > 0 ? sa : sb}" stroke="${K}" stroke-width="2.5" stroke-linejoin="round"/>`}<path d="M60 11V53" stroke="#fff" stroke-width="3.5"/>
      ${bare ? '' : `<text x="60" y="77" font-size="21" font-weight="800" text-anchor="middle" fill="#fff" stroke="${K}" stroke-width="5" paint-order="stroke" stroke-linejoin="round" font-family="PingFang SC,PingFang TC,Microsoft YaHei,Microsoft JhengHei,Noto Sans CJK SC,Noto Sans SC,sans-serif">${pullSay(move, ref)}</text>`}</svg>`;
  }
  const kits = {};
  function kitOf(u, key = state.layer === 'ref' ? state.ref : state.election) {
    if (cases[key]) return kits[u + key] ||= new Map(records(u).map(r => [r.id, { pull: refPullOf(r, key) }]));   // 公投只有箭头
    const at = agesFor(key), id = u + key + state.since;
    if (kits[id]) return kits[id];
    const list = records(u), out = new Map(list.map(r => [r.id, {}]));
    if (at) {
      // 青年或老年比其他区多出半个标准差以上才标，两样都有取较突出的；中年各区差别小，不标
      const table = GEN.map(g => { const v = list.map(r => genShare(r.ages[at], g)), m = v.reduce((a, b) => a + b) / v.length; return { v, m, sd: Math.sqrt(v.reduce((a, b) => a + (b - m) ** 2, 0) / v.length) }; });
      out.usual = table.map(t => t.m);   // 平常的区：各区平均
      list.forEach((r, i) => {
        const z = table.map(t => (t.v[i] - t.m) / t.sd), k = z[0] > z[2] ? 0 : 2, share = Math.round(table[k].v[i] * 100);
        if (z[k] >= .5) out.get(r.id).age = { art: GEN[k][0], share, text: `${GEN[k][1]} ${share}%，比平常多 ${((table[k].v[i] - table[k].m) * 100).toFixed(1)} 个百分点`, weight: z[k], strong: z[k] > 1.3 };
      });
    }
    const inc = list.filter(r => r.income != null).sort((a, b) => a.income - b.income);
    for (const r of inc) {
      const n = Math.floor(inc.findIndex(x => x.income === r.income) / inc.length * 5);
      out.get(r.id).coin = { art: `coin${n + 1}`, text: LEVEL[n] + (foggy(r) ? '（报税的人少，看不全）' : ''), weight: Math.abs(n - 2) - (foggy(r) ? 3 : 0), strong: !foggy(r) && (n === 0 || n === 4) };
    }
    for (const r of list) {
      out.get(r.id).pull = pullOf(r, key);
      const turn = pollOf(r, key), whole = pollOf(null, key);
      if (turn != null && whole != null && Math.abs(turn - whole) >= BOX_MIN) out.get(r.id).box = { turn, whole, text: `${(turn * 100).toFixed(1)}%，比全台${turn > whole ? '高' : '低'} ${Math.round(Math.abs(turn - whole) * 100)} 点`, weight: Math.abs(turn - whole), strong: true };
      const t = result(r, key), third = t && thirdOf(t);
      if (third && third.share >= ROPE_MIN) out.get(r.id).rope = { t, text: `${third.c.name} ${(third.share * 100).toFixed(1)}%，三方拔河`, weight: third.share, strong: true };
      const { blue, green } = camps(r, key), top = Math.max(blue, green) / (blue + green), side = blue >= green ? 'blue' : 'green', name = side === 'blue' ? '蓝' : '绿';
      if (blue + green < 3) continue;
      const won = result(r, key)?.rows[0].c.party, flip = top >= .65 && won === (side === 'blue' ? DPP : KMT), to = side === 'blue' ? '绿' : '蓝';
      out.get(r.id).fort = { ...(flip ? { art: side === 'blue' ? 'flipgreen' : 'flipblue', text: `${top >= .85 ? `${name}营铁票区` : `偏${name}的区`}这次翻${to}`, flip: true } : top >= .85 ? { art: side + 3, text: `${name}营铁票` } : top >= .65 ? { art: side + 2, text: `偏${name}` } : { art: 'battle', text: '蓝绿拉锯' }), blue, green, weight: Math.abs(top - .75) + (flip ? 9 : 0), strong: flip || top >= .85 || top < .65 };
    }
    return kits[id] = out;
  }
  // 每 100 人不到 15 户报税的区，所得只代表一小部分人；这条线是自己定的，不是官方标准
  const filing = r => r.filers / r.pop * 100, foggy = r => !!r.town && filing(r) < 15;
  // 地图上一次只叠一种符号：区标识（只在选举图上）、历史事件、地图标志三选一
  const tokensOn = () => !state.tour && (state.layer === 'election' ? state.token in KEY_OF : state.token === 'pull');   // 公投图上只有箭头
  const eventsOn = () => state.tour || !state.token;
  const marksOn = () => !state.tour && state.token === 'mark';
  const tokenUnit = () => unit() === 'county' ? 'county' : 'town';

  // ---------- 颜色 ----------
  const PALE = [226, 230, 236];   // 差距越小越淡；底色够亮，黑色边框才看得清
  const shade = (hex, m, full = 0.4, least = 0.25) => {
    const t = least + (1 - least) * Math.min(1, m / full);
    return rgb(hex).map((v, k) => Math.round(PALE[k] + (v - PALE[k]) * t));
  };
  const fill = {
    election: r => {
      const t = result(r, state.election); return t ? shade(partyOf(t.rows[0].c)[1], t.margin) : NODATA;
    },
    ref: r => {
      const v = yesOf(r, state.ref); return v == null ? NODATA : shade(v < .5 ? NO : YES, Math.abs(v - .5), 0.35, 0.1);
    }
  };
  const FADE = [20, 30, 44];   // 选中一个区时，其他县市退到背景
  let cache = new Map();
  const colorOf = h => {
    if (state.tour) return [58, 72, 92];   // 坐火车时底图用素色，让铁轨突出
    const r = recordOf(h);
    if (!cache.has(r.id)) cache.set(r.id, fill[state.layer](r));
    const c = cache.get(r.id);
    return state.pin && h.county !== state.pin.county ? c.slice(0, 3).map((v, k) => Math.round(v * 0.22 + FADE[k] * 0.78)) : c;
  };

  // ---------- 格子：县市、乡镇两层；边界、轮廓、名称位置由引擎从邻接算出 ----------
  const grid = makeGrid(hexes, { levels: ['county', 'town'] });
  const [countyEdges, townEdges] = grid.boundaries, townEdgesOf = grid.byParent[1];
  const outline = r => grid.outline(r.id, r.h3 ? [r.h3] : h => h.county === r.county && (!r.town || h.town === r.town));
  // ---------- 名称 ----------
  const labels = key => grid.labels(key).map(d => ({ position: d.position, county: d.cell.county, text: d.cell.town, size: d.size }));
  const countyLabels = labels(h => h.county).map(d => ({ ...d, text: d.county }));
  const townLabels = labels(h => h.county + h.town).sort((a, b) => b.size - a.size);
  // 面积小、紧挨着大县的几个市，名称往旁边挪（像素）
  const NUDGE = { '嘉義市': [-14, -9], '嘉義縣': [22, 10], '基隆市': [24, -8], '台北市': [-6, -4], '新北市': [4, 12], '新竹市': [-16, 0] };
  const TOWN_ZOOM = 8.6;   // 放大到这一级，名称从县市换成乡镇

  // ---------- 历史事件 ----------
  // 当时的时代与执政者：取起始日不晚于该日期的最后一条
  const asOf = (list, day) => list.filter(x => x.from <= day).at(-1);
  const rulerColor = x => x.party ? PARTY[x.party][1] : '#b58ad6';
  const rulingParty = x => x.party ? PARTY[x.party][0] : '日本总督府（没有政党执政）';
  // 总时间轴：1895 年到今天按真实年数等比例排开
  const yearOf = day => { const [y, m = 1, d = 1] = day.split('-').map(Number); return y + (m - 1) / 12 + (d - 1) / 365; };
  const FIRST = 1895, NOW = yearOf(new Date().toISOString().slice(0, 10));
  const along = day => Math.min(100, Math.max(0, (yearOf(day) - FIRST) / (NOW - FIRST) * 100));
  const spans = (list, html) => list.map((x, i) => {
    const a = along(x.from), b = list[i + 1] ? along(list[i + 1].from) : 100;
    return html(x, `left:${a}%;width:${b - a}%`, b - a);
  }).join('');
  const axis = (day, p) => `<div class="axis"><div class="periods">${spans(history.periods, (x, box, w) =>
      `<i style="${box}" class="${x === p ? 'on' : ''}" title="${esc(x.name)} ${esc(x.span)}">${w > 7 ? esc(x.short) : ''}</i>`)}</div>
    <div class="rule">${spans(history.rulers, (x, box) => `<i style="${box};background:${rulerColor(x)}"></i>`)}</div>
    <div class="dots">${history.events.map(v => `<i style="left:${along(v.at)}%"></i>`).join('')}</div>
    <div class="years">${[1895, 1920, 1945, 1970, 2000].map(y => `<i style="left:${along(y + '-01-01')}%">${y}</i>`).join('')}<i style="left:100%">今</i></div>
    <div class="here" style="left:${day === '9999' ? 100 : along(day)}%"></div></div>`;
  let reign = '';
  const PAWN = (c, x, base, h) => `<g transform="translate(${(x - h * .375).toFixed(1)} ${(base - h * .97).toFixed(1)}) scale(${(h / 32).toFixed(3)})" fill="${c}" stroke="#10151c" stroke-width="1.8"><path d="M12 2a6 6 0 0 1 4 10.5c0 5 2 8 4 11H4c2-3 4-6 4-11A6 6 0 0 1 12 2z"/><rect x="2.5" y="23" width="19" height="7" rx="2"/></g>`;
  // 顶部的两颗棋子：总统府按执政党上色；立法院按过半的党上色，没有一党过半就按席次切成几条（国民党在左、民进党在右）
  const seatPawn = parts => {
    let at = 0;
    const stops = parts.map(([c, w]) => `<stop offset="${at}" stop-color="${c}"/><stop offset="${at += w}" stop-color="${c}"/>`).join(''), id = 'pawn' + parts.map(([c, w]) => c.slice(1) + Math.round(w * 1000)).join('-');
    return `<svg class="pawn" viewBox="0 0 24 32" width="24" height="32" aria-hidden="true"><defs><linearGradient id="${id}">${stops}</linearGradient></defs>${PAWN(`url(#${id})`, 12, 31, 30)}</svg>`;
  };
  function legSeat(l) {
    const colorOf = k => PARTY[k]?.[1] || OTHER[1], nameOf = k => PARTY[k]?.[0] || k;
    if (!l.seats) return `<span class="seat" title="${esc(l.note)}">${seatPawn([[colorOf(l.majority), 1]])}立法院 <b>${nameOf(l.majority)}</b> <span class="when">${esc(l.term)}，没有全面改选</span></span>`;
    const rest = l.total - Object.values(l.seats).reduce((a, b) => a + b, 0), named = Object.entries(l.seats).filter(([k]) => PARTY[k]);
    const other = l.total - named.reduce((a, [, n]) => a + n, 0), top = Object.entries(l.seats).find(([, n]) => n > l.total / 2);
    const order = [...named.filter(([k]) => k === KMT), ...named.filter(([k]) => k !== KMT && k !== DPP), ...(other ? [['', other]] : []), ...named.filter(([k]) => k === DPP)];
    const say = Object.entries(l.seats).map(([k, n]) => `${nameOf(k)} ${n}`).concat(rest ? [`无党籍及其他 ${rest}`] : []).join('、');
    return `<span class="seat" title="${esc(`立法院${l.term}，共 ${l.total} 席：${say}`)}" aria-label="${esc(`立法院${l.term}，共 ${l.total} 席：${say}`)}">${seatPawn(top ? [[colorOf(top[0]), 1]] : order.map(([k, n]) => [k ? colorOf(k) : OTHER[1], n / l.total]))}立法院 <b>${top ? `${nameOf(top[0])}过半` : '没有一党过半'}</b> <span class="when seats">${top ? `${top[1]} / ${l.total} 席` : order.map(([k, n]) => `${k ? nameOf(k) : '其他'} ${n}`).join(' · ')}</span></span>`;
  }
  function drawReign() {
    const e = state.tour ? state.tour.list[state.tour.i] : state.event, day = e ? e.at : '9999';
    const p = asOf(history.periods, day), x = asOf(history.rulers, day), l = asOf(history.legislatures, day);
    const html = `<div class="row"><span class="when">${e ? `${e.year} 年当时` : '现在'}</span><span><b>${esc(p.name)}</b> <span class="when">${esc(p.span)}</span></span>
      <span class="seat" title="${esc(`${x.party ? '总统府' : '总督府'}：${rulingParty(x)}`)}">${seatPawn([[rulerColor(x), 1]])}${x.party ? '总统府' : '总督府'} <b>${esc(rulingParty(x))}</b> <span class="when">${esc(x.role)} ${esc(x.name)} ${esc(x.span)}</span></span>
      ${l ? legSeat(l) : ''}</div>${x.note ? `<div class="note">${esc(x.note)}</div>` : ''}${axis(day, p)}`;
    if (html !== reign) $('era').innerHTML = reign = html;
  }
  const eraName = Object.fromEntries(history.eras.map(e => [e.id, e.name]));
  const inThread = e => state.thread && e.roles && threadsOn().some(t => t.id in e.roles);
  const shownEvents = () => state.thread ? history.events.filter(inThread) : state.era === 'none' ? []
    : history.events.filter(e => (state.era === 'all' || e.era === state.era) && (!state.type || e.type === state.type));
  const typeColor = Object.fromEntries(history.types.map(t => [t.id, t.color]));
  // ---------- 事件落在格子上：每个地点归到所在的格子，一格一个符号 ----------
  const TYPES = history.types.map(t => t.id), typeName = Object.fromEntries(history.types.map(t => [t.id, t.name]));
  // 地点归到格子；坐标落在海上的，优先挪到同乡镇的格子
  placeEvents(history.events, grid, p => h => h.county + h.town === p.town);
  const inRecord = r => r.h3 ? c => c === r.h3 : r.town ? c => hexById.get(c)?.county === r.county && hexById.get(c).town === r.town : c => hexById.get(c)?.county === r.county;
  const pastOf = new Map();
  const eventsIn = r => pastOf.get(r.id) || pastOf.set(r.id, eventsWhere(history.events, inRecord(r))).get(r.id);
  const eventCells = () => groupByCell(shownEvents(), TYPES, p => !state.pin || hexById.get(p.cell)?.county === state.pin.county);
  // 符号：底色是类型颜色，单一类型时画上图案（抗争＝旗、镇压＝铁窗、制度＝投票箱），几类混在一格就切成几块
  const GLYPH = {   // 抗争＝旗、镇压＝铁窗、制度＝投票箱
    protest: '<path d="M48 96V30" stroke="#10151c" stroke-width="7" stroke-linecap="round"/><path d="M52 32h34l-9 14 9 14H52z" fill="#10151c"/>',
    repress: '<rect x="38" y="36" width="52" height="56" rx="6" fill="none" stroke="#10151c" stroke-width="7"/><path d="M52 38v52M64 38v52M76 38v52" stroke="#10151c" stroke-width="6"/>',
    system: '<path d="M50 28h28v38H50z" fill="#fff" stroke="#10151c" stroke-width="5"/><path d="M56 39h16M56 49h12" stroke="#10151c" stroke-width="4"/><path d="M32 62h64v32H32z" fill="#10151c"/>'
  };
  const eventArt = name => glyphArt(name, { colors: typeColor, glyphs: GLYPH });
  const EVENT_ART = artNames(TYPES);
  let eventAtlas;   // 用到才画
  const EVENT_PX = 20, eventPx = () => Math.max(EVENT_PX, .8 * HEX_M / metersPerPixel());
  const typeIcon = t => `<img class="glyph" src="${eventArt(t)}" alt="${esc(typeName[t])}">`;
  // 点一个有事件的格子：只有一件就直接打开，多件就列出来
  function pickCell(g) {
    if (g.n === 1) return openEvent(g.events[0], false);
    state.pin = state.event = null;
    const h = hexById.get(g.cell);
    card(`<h3>这一格有 ${g.n} 件事</h3><div class="note">${esc(h ? `${h.county} ${h.town}` : '')}</div><ul class="pick">${g.events.map(e => `<li><button data-event="${e.id}"><span>${e.year}</span><span class="t">${typeIcon(e.type)}${esc(e.title)}</span></button></li>`).join('')}</ul>`);
    bindEvents($('pin'), false);
    $('events').classList.add('closed');
    drawEvents();
    render();
  }
  const bindEvents = (box, fly) => box.querySelectorAll('[data-event]').forEach(b =>
    b.onclick = () => openEvent(history.events.find(e => e.id === b.dataset.event), fly));

  // ---------- 插画：都绑在格子上，尺寸按公里算，跟着地图一起缩放 ----------
  const artUrl = name => `${base}art/${name}.svg`;
  const KM = 111320;
  const byNorth = (a, b) => b.at[1] - a.at[1];   // 由北往南画，南边的压在北边上面

  // 地标：固定在所在格子的正中；同一格有好几个时，在格内分位置摆
  const HEX_M = 2600, SLOTS = {
    1: [[0, 0, .94]], 2: [[-.2, -.17, .6], [.2, .17, .6]],
    6: [[-.2, -.3, .42], [.22, -.3, .42], [-.23, 0, .42], [.21, 0, .42], [-.2, .3, .42], [.22, .3, .42]]
  };
  const cellOf = l => h3.latLngToCell(l.lat, l.lng, 7), housed = new Map();
  for (const l of landmarks) housed.set(cellOf(l), [...(housed.get(cellOf(l)) || []), l]);
  for (const [cell, list] of housed) {
    const [lat, lng] = h3.cellToLatLng(cell), slots = SLOTS[Object.keys(SLOTS).find(n => n >= list.length)];
    list.forEach((l, i) => {
      const [x, y, size] = slots[i];
      Object.assign(l, { size: size * HEX_M, at: [lng + x * HEX_M / KM / Math.cos(lat * Math.PI / 180), lat - y * HEX_M / KM] });
    });
  }
  const landmarkArt = atlas([...new Set(landmarks.map(l => l.art))], 384, 7, artUrl, () => render());
  // 大小永远跟格子一致，不另外放大；格子小到看不清时就不画，放大后再出现
  const BADGE_PX = 15, badgesFit = () => HEX_M / metersPerPixel() >= BADGE_PX;
  function badgeLayer() {
    const focus = state.pin?.county;
    return new deck.IconLayer({
      id: 'badges', data: landmarks.filter(l => state.kinds.has(l.kind) && (!focus || l.town.startsWith(focus))).sort(byNorth),
      getPosition: l => l.at, getIcon: l => l.art, sizeUnits: 'meters', getSize: l => l.size,
      iconAtlas: landmarkArt.image, iconMapping: landmarkArt.map, pickable: true
    });
  }

  // 区标识：站在区名上面，大小跟格子走，不随区的面积变（翻盘的特意大一点）；挤不下的先不画，放大后再出现
  // 30 个山地原住民乡（区），只在卡片里标，不上地图，行政院核定；另有 25 个平地原住民乡镇市没有列入
  const NATIVE = new Set(Object.entries({
    新北市: '烏來區', 桃園市: '復興區', 新竹縣: '尖石鄉 五峰鄉', 苗栗縣: '泰安鄉',
    台中市: '和平區', 南投縣: '信義鄉 仁愛鄉', 嘉義縣: '阿里山鄉', 高雄市: '桃源區 那瑪夏區 茂林區',
    屏東縣: '三地門鄉 霧台鄉 瑪家鄉 泰武鄉 來義鄉 春日鄉 獅子鄉 牡丹鄉', 台東縣: '達仁鄉 金峰鄉 延平鄉 海端鄉 蘭嶼鄉', 花蓮縣: '卓溪鄉 萬榮鄉 秀林鄉', 宜蘭縣: '大同鄉 南澳鄉'
  }).flatMap(([c, list]) => list.split(' ').map(t => c + t)));
  const KIT = ['young', 'old', ...LEVEL.map((_, i) => `coin${i + 1}`), 'blue3', 'blue2', 'battle', 'green2', 'green3', 'flipblue', 'flipgreen'], TOKEN_PX = 27;
  const popOf = (u, d) => (u === 'county' ? counties.get(d.county) : towns.get(d.county + d.text)).pop;
  const minPx = () => ({ pull: 31, rope: 30, box: 56 }[state.token] || TOKEN_PX);
  const wideOf = () => ({ pull: 1.45, rope: 2.96, box: .74 }[state.token] || 1);   // 标识的宽是高的几倍
  const far = near => phone.matches && !near && !state.pin && tokenUnit() === 'town';   // 手机的全岛画面太小，标识先放、下面写区名，县市名让位
  let kitArt, pulls, placed = {};
  function tokenList(near) {   // 挤不下时，箭头让人多的区先显示
    const u = tokenUnit(), focus = state.pin?.county, sig = [u, near, focus, state.pin?.id, state.token, state.election, state.since, map.getZoom().toFixed(2)].join();
    if (placed.sig === sig) return placed.list;
    const kit = kitOf(u), all = u === 'county' ? countyLabels : townLabels, scale = metersPerPixel(), kept = [];
    const boxed = (d, w) => { const { x, y } = map.project(d.position), [a, b] = u === 'county' || !near ? NUDGE[d.county] || [0, 0] : [0, 0]; return { d, x: x + a, y: y + b, w }; };
    // 已经写在地图上的名称不能被盖住
    const names = far(near) ? [] : u === 'county' || !near && !focus ? countyLabels.map(d => boxed(d, 26)) : uncrowded(focus ? townLabels.filter(d => d.county === focus) : townLabels, focus ? 40 : 42).map(d => boxed(d, 21));
    const list = all.filter(d => !focus || u === 'county' || d.county === focus).map(d => {
      const id = u === 'county' ? d.county : d.county + d.text, t = kit.get(id)?.[state.token];
      const pop = popOf(u, d);
      return t && (near || focus || u === 'county' || t.strong) && { ...t, id, ...(state.token === 'pull' ? { weight: pop } : {}), county: d.county, town: u === 'county' ? undefined : d.text, d, nudge: u === 'county' ? NUDGE[d.county] || [0, 0] : [0, 0], meters: (state.token === 'pull' ? .85 : state.token === 'rope' ? .9 : state.token === 'box' ? 1.6 : t.flip ? 1.15 : .95) * HEX_M };
    }).filter(Boolean).sort((a, b) => (b.id === state.pin?.id) - (a.id === state.pin?.id) || b.weight - a.weight);
    for (const t of list) {
      const at = map.project(t.d.position), x = at.x + t.nudge[0], y = at.y + t.nudge[1], px = Math.max(minPx(), t.meters / scale), w = px * wideOf();
      t.lift = u === 'town' && !near && !focus ? px / 2 : -9;   // 看全岛时罩在区中心，放大后站在区名上面
      const q = { t, x, y: y + t.lift - px / 2, px, w };
      if (kept.every(k => Math.abs(k.x - q.x) > (k.w + w) * .46 || Math.abs(k.y - q.y) > (k.px + px) * .48 + (far(near) ? 11 : 0))
        && names.every(n => n.d === t.d || t.id === state.pin?.id || Math.abs(n.x - q.x) > n.w + w * .42 || Math.abs(n.y - q.y) > 7 + px * .45)) kept.push(q);
    }
    placed = { sig, list: kept.map(k => k.t).sort((a, b) => b.d.position[1] - a.d.position[1]) };
    return placed.list;
  }
  // 箭头只画一张图，所有场次共用，换场次不重画：长度每 2 像素一格，发不发黄光各一张；字另外贴上去
  const MOVES = Array.from({ length: 22 }, (_, i) => (i + 1) * 2).map(x => x <= 35.2 ? x / 1.6 : 22 + (x - 35.2) / .26).filter(v => v <= 50);
  const moveAt = m => Math.abs(m) < .5 ? 0 : Math.sign(m) * MOVES.reduce((a, b) => Math.abs(pullX(b) - pullX(Math.abs(m))) < Math.abs(pullX(a) - pullX(Math.abs(m))) ? b : a);
  const pullCell = t => (t.ref ? 'r' : '') + (t.flip ? 'f' : '') + moveAt(t.move);
  async function drawPulls(sheet) {
    const k = 5 / 6, W = 165, H = 105, w = 165, cols = 20, img = new Image(), steps = [0, ...MOVES, ...MOVES.map(v => -v)], arts = [false, true].flatMap(ref => [false, true].flatMap(flip => steps.map(move => ({ move, flip, ref }))));
    const says = ['没动', '没差', ...Array.from({ length: 100 }, (_, i) => [`往蓝 ${i + 1}`, `往绿 ${i + 1}`]).flat(), ...Array.from({ length: 60 }, (_, i) => [`往同意 ${i + 1}`, `往不同意 ${i + 1}`]).flat()], top = H * Math.ceil(arts.length / cols);
    const c = Object.assign(document.createElement('canvas'), { width: W * cols, height: top + H * Math.ceil(says.length / cols) }), g = c.getContext('2d');
    // 全部拼成一张再解码，比逐张快得多
    img.src = svgUrl(`<svg xmlns="http://www.w3.org/2000/svg" width="${W * cols}" height="${top}">${arts.map((a, i) => {
      const x = i % cols * W, y = Math.floor(i / cols) * H;
      sheet.map[(a.ref ? 'r' : '') + (a.flip ? 'f' : '') + a.move] = { x, y, width: W, height: H, anchorY: 102, mask: false };
      return pullArt(a, true).replace(/width="198" height="126"/, `x="${x}" y="${y}" width="${W}" height="${H}"`);
    }).join('')}</svg>`);
    await img.decode();
    g.drawImage(img, 0, 0);
    Object.assign(g, { textAlign: 'center', lineJoin: 'round', strokeStyle: '#10151c' });
    const font = 'PingFang SC,PingFang TC,Microsoft YaHei,Microsoft JhengHei,Noto Sans CJK SC,Noto Sans SC,sans-serif';
    says.forEach((s, i) => {
      const x = i % cols * w, y = top + Math.floor(i / cols) * H, m = 99;
      g.setTransform(k, 0, 0, k, x, y);
      sheet.map[s] = { x, y, width: w, height: H, anchorY: 102, mask: false };
      Object.assign(g, { font: `800 30px ${font}`, fillStyle: '#fff', lineWidth: 7.5 });
      g.strokeText(s, m, 115); g.fillText(s, m, 115);
    });
    sheet.image = c;
    render();
  }
  // 手机全岛画面：标识下面写是哪个区，否则看不出来
  const tokenNames = near => far(near) && text('token-name', tokenList(near).map(t => ({ ...t, position: t.d.position, text: t.town })), 11, { getPixelOffset: t => [t.nudge[0], t.nudge[1] + t.lift + 7] });
  function pullLayer(near) {
    if (!pulls) drawPulls(pulls = { map: {} }).catch(e => console.warn('箭头没有画出来：' + e.message));
    return pulls.image && new deck.IconLayer({
      id: 'tokens-pull', data: tokenList(near).flatMap(t => [pullCell(t), pullSay(t.move, t.ref)].map(cell => ({ ...t, cell }))),
      getPosition: t => t.d.position, getIcon: t => t.cell, sizeUnits: 'meters', getSize: t => t.meters, sizeMinPixels: minPx(),
      getPixelOffset: t => [t.nudge[0], t.nudge[1] + t.lift], iconAtlas: pulls.image, iconMapping: pulls.map, pickable: true
    });
  }
  // 拔河绳：每个区一张图，比例取整到 1%，相同的共用
  function ropeLayer(near) {
    return new deck.IconLayer({
      id: 'tokens-rope', data: tokenList(near), getPosition: t => t.d.position, sizeUnits: 'meters', getSize: t => t.meters, sizeMinPixels: minPx(),
      getIcon: t => { const q = { rows: t.t.rows.map(v => ({ ...v, share: Math.round(v.share * 100) / 100 })) }, svg = rope(q, true); return { id: svg, url: svgUrl(svg), width: 320, height: 92, anchorY: 90, mask: false }; },
      getPixelOffset: t => [t.nudge[0], t.nudge[1] + t.lift], pickable: true
    });
  }
  function boxLayer(near) {
    return new deck.IconLayer({
      id: 'tokens-box', data: tokenList(near), getPosition: t => t.d.position, sizeUnits: 'meters', getSize: t => t.meters, sizeMinPixels: minPx(),
      getIcon: t => { const a = Math.round(t.turn * 100) / 100, b = Math.round(t.whole * 100) / 100; return { id: `box${a}-${b}`, url: svgUrl(boxArt(a, b)), width: 100, height: 140, anchorY: 138, mask: false }; },
      getPixelOffset: t => [t.nudge[0], t.nudge[1] + t.lift], pickable: true
    });
  }
  // 人口高楼：全台同一栋楼，只有高度不同；乡镇市区每 2.5 万人一层，县市每 20 万人一层，最少一层
  const FLOOR = { town: 25000, county: 200000 }, TOP_FLOOR = 24, TOWER_W = 44, TOWER_H = TOP_FLOOR * 6 + 23;
  const floors = (u, pop) => Math.min(TOP_FLOOR, Math.max(1, Math.round(pop / FLOOR[u])));
  function towerArt(n) {
    const K = '#2a211c', w = 17, d = w / 2, h = n * 6 + 4, x = 22, y = TOWER_H - 2, pane = (q, k, c) => `<path d="M${x + w * q} ${y - 3 - k * 6 - w * q * .5}l${w * .28} ${-w * .14}v-3.500l${-w * .28} ${w * .14}z" fill="${c}"/><path d="M${x - w * q} ${y - 3 - k * 6 - w * q * .5}l${-w * .28} ${-w * .14}v-3.500l${w * .28} ${w * .14}z" fill="#ffd98a"/>`;
    return `<path d="M${x - w} ${y - d}V${y - d - h}L${x} ${y - h}V${y}Z" fill="#a89a87"/><path d="M${x + w} ${y - d}V${y - d - h}L${x} ${y - h}V${y}Z" fill="#f6efe2"/><path d="M${x - w} ${y - d - h}L${x} ${y - w - h}L${x + w} ${y - d - h}L${x} ${y - h}Z" fill="#b5563a"/>`
      + Array.from({ length: n }, (_, k) => pane(.14, k, k ? '#4b4038' : '#8f3f29') + pane(.56, k, '#4b4038')).join('')
      + `<path d="M${x - w} ${y - d}V${y - d - h}L${x} ${y - w - h}L${x + w} ${y - d - h}V${y - d}L${x} ${y}ZM${x - w} ${y - d - h}L${x} ${y - h}L${x + w} ${y - d - h}M${x} ${y - h}V${y}" fill="none" stroke="${K}" stroke-width="2.4" stroke-linejoin="round"/>`;
  }
  let towers;
  // 薄雾：这里看的资料不准就起雾（跟着看的内容走）。先把这些格子画成柔边的范围，再乘上横向拉长的噪声
  const FOG_KM = .25, fogs = {};
  const grain = (x, y, z) => { const n = Math.sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453; return n - Math.floor(n); };
  function noise(x, y, z) {
    let sum = 0, amp = .5, f = 1;
    for (let o = 0; o < 4; o++, amp /= 2, f *= 2) {
      const a = x * f, b = y * f, i = Math.floor(a), j = Math.floor(b), u = (a - i) ** 2 * (3 - 2 * (a - i)), v = (b - j) ** 2 * (3 - 2 * (b - j)), k = z + o;
      sum += amp * ((grain(i, j, k) * (1 - u) + grain(i + 1, j, k) * u) * (1 - v) + (grain(i, j + 1, k) * (1 - u) + grain(i + 1, j + 1, k) * u) * v);
    }
    return sum / .9375;
  }
  function blur(a, w, h, r) {   // 横竖各平均一次，做两遍就接近高斯
    const b = new Float32Array(a.length);
    const pass = (from, to, n, m, step, jump) => {
      for (let j = 0; j < m; j++) for (let i = 0, s = 0, at = j * jump; i < n + r; i++) {
        if (i < n) s += from[at + i * step];
        if (i > 2 * r) s -= from[at + (i - 2 * r - 1) * step];
        if (i >= r) to[at + (i - r) * step] = s / (2 * r + 1);
      }
    };
    for (let k = 0; k < 2; k++) { pass(a, b, w, h, 1, w); pass(b, a, h, w, w, 1); }
    return a;
  }
  // 这一视图哪些格子的资料不准、为什么；没有就是 null
  function fogWhy() {
    if (state.tour) return null;
    const focus = state.pin?.county, inside = h => !focus || h.county === focus;
    if (state.layer === 'election' && state.token === 'coin' && unit() !== 'county')
      return { key: 'coin', why: '报税的人少，所得看不全', has: h => inside(h) && foggy(towns.get(h.county + h.town) || {}) };
    if (state.layer !== 'election') return null;
    const e = elections[state.election], late = Object.keys(e.notes), coarse = unit() === 'hex' && e.coarse;
    if (!late.length && !coarse) return null;
    return { key: e.key + coarse, why: [late.length && `${late.join('、')}为验票前票数`, coarse && '历届资料只到乡镇市区，格子显示的是所在乡镇的结果'].filter(Boolean).join('；'), has: h => inside(h) && (coarse || late.includes(h.county)) };
  }
  function fogOf(f) {
    const id = f.key + (state.pin?.county || '');
    if (id in fogs) return fogs[id];
    const cells = hexes.filter(f.has);
    if (!cells.length) return fogs[id] = null;
    const my = lat => Math.log(Math.tan(Math.PI / 4 + lat * Math.PI / 360)) * 180 / Math.PI, back = y => Math.atan(Math.exp(y * Math.PI / 180)) * 360 / Math.PI - 90;
    const rings = cells.map(h => h3.cellToBoundary(h.h3).map(([lat, lng]) => [lng, my(lat)])), all = rings.flat(), pad = .05, k = 102 / FOG_KM;   // 台湾一度经线约 102 公里
    const w0 = Math.min(...all.map(p => p[0])) - pad, e0 = Math.max(...all.map(p => p[0])) + pad, s0 = Math.min(...all.map(p => p[1])) - pad, n0 = Math.max(...all.map(p => p[1])) + pad;
    const w = Math.ceil((e0 - w0) * k), h = Math.ceil((n0 - s0) * k), g = Object.assign(document.createElement('canvas'), { width: w, height: h }).getContext('2d', { willReadFrequently: true });
    g.lineWidth = 2; g.beginPath();
    for (const r of rings) { r.forEach(([x, y], i) => g[i ? 'lineTo' : 'moveTo']((x - w0) * k, (n0 - y) * k)); g.closePath(); }
    g.fill(); g.stroke();
    const px = g.getImageData(0, 0, w, h).data, mask = blur(Float32Array.from({ length: w * h }, (_, i) => px[i * 4 + 3] / 255), w, h, 3);
    const X0 = w0 * 102, Y0 = n0 * 102, out = new ImageData(w, h), d = out.data, c = v => Math.min(1, Math.max(0, v));
    for (let i = 0; i < mask.length; i++) {
      d[i * 4] = 238; d[i * 4 + 1] = 244; d[i * 4 + 2] = 252;
      if (mask[i] < .01) continue;
      const x = X0 + i % w * FOG_KM, y = Y0 - Math.floor(i / w) * FOG_KM;
      const thin = c(2.6 * noise(x / 8, y / 3.6, 0) - .9) * .9, bank = c(3 * noise(x / 18, y / 7, 40) - 1.15) * .55;
      d[i * 4 + 3] = 255 * mask[i] * (1 - .7 * (1 - thin) * (1 - bank));
    }
    return fogs[id] = { image: out, bounds: [w0, back(s0), e0, back(n0)] };
  }
  function fogLayer() {
    const why = fogWhy(), f = why && fogOf(why);
    return f && new deck.BitmapLayer({ id: 'fog', image: f.image, bounds: f.bounds, opacity: .8, pickable: false });
  }
  // 山地原住民乡：区边框换成赭色点线，常驻，不占零件位置
  const NATIVE_INK = [192, 112, 58];
  function nativeLayer(near) {   // 看全岛时细一点，免得一大片山区都是赭色
    const focus = state.pin?.county, edges = [...NATIVE].filter(id => !focus || towns.get(id).county === focus).flatMap(id => outline(towns.get(id)));
    return new deck.PathLayer({ id: 'native', data: edges, getPath: d => d, getColor: NATIVE_INK, widthUnits: 'pixels', getWidth: near || focus ? 3.5 : 1.5, capRounded: true,
      getDashArray: [1.1, 1.6], dashJustified: true, extensions: [new deck.PathStyleExtension({ dash: true })], pickable: false });
  }
  function towerLayer(near) {
    if (!towers) {
      towers = { map: {} };
      const W = TOWER_W * 2, H = TOWER_H * 2, img = new Image();
      img.onload = () => {
        const c = Object.assign(document.createElement('canvas'), { width: W * TOP_FLOOR, height: H });
        c.getContext('2d').drawImage(img, 0, 0);
        towers.image = c;
        render();
      };
      img.onerror = () => console.warn('高楼没有画出来');
      img.src = svgUrl(`<svg xmlns="http://www.w3.org/2000/svg" width="${W * TOP_FLOOR}" height="${H}">${Array.from({ length: TOP_FLOOR }, (_, i) => {
        towers.map[i + 1] = { x: i * W, y: 0, width: W, height: H, anchorY: H - 4, mask: false };
        return `<svg x="${i * W}" width="${W}" height="${H}" viewBox="0 0 ${TOWER_W} ${TOWER_H}">${towerArt(i + 1)}</svg>`;
      }).join('')}</svg>`);
    }
    // 常驻：楼站在区名左边，零件站在区名上面，两者不重叠；看全岛时没有区名，楼站在区中间，有零件的区让到零件左边。楼宽跟着格子走
    const u = tokenUnit(), focus = state.pin?.county, all = u === 'town' && !near && !focus, shift = d => u === 'county' && NUDGE[d.county] || [0, 0];
    const kit = tokensOn() ? new Map(tokenList(near).map(t => [u === 'county' ? t.county : t.id, t])) : new Map();
    const wide = Math.max(u === 'county' ? phone.matches ? 15 : 24 : all ? 12 : 9, .5 * HEX_M / metersPerPixel());
    let list = (u === 'county' ? countyLabels : townLabels).filter(d => !focus || u === 'county' || d.county === focus)
        .map(d => ({ d, county: d.county, town: u === 'county' ? undefined : d.text, pop: popOf(u, d), floors: floors(u, popOf(u, d)) }));
    if (all) {   // 看全岛时只画 10 万人以上的区，人多的先放，挤不下的放大再看
      const kept = [];
      list = list.filter(t => t.pop >= 1e5).sort((a, b) => b.pop - a.pop).filter(t => {
        const { x, y } = map.project(t.d.position);
        return kept.every(k => Math.abs(k.x - x) > wide * .85 || Math.abs(k.y - y) > 26) && kept.push({ x, y });
      });
    }
    return towers.image && new deck.IconLayer({
      id: 'towers', data: list.sort((a, b) => b.d.position[1] - a.d.position[1]),
      getPosition: t => t.d.position, getIcon: t => t.floors, sizeUnits: 'pixels', getSize: TOWER_H / TOWER_W * wide,
      getPixelOffset: t => {
        const [a, b] = shift(t.d);
        if (all) { const k = kit.get(t.county + t.town); return [k ? -(Math.max(minPx(), k.meters / metersPerPixel()) * wideOf() * .5 + wide * .5) : 0, 3]; }
        const size = u === 'county' ? phone.matches ? 13 : 15 : t.town === state.pin?.town ? 17 : 13, k = kit.get(t.county + (t.town || ''));
        const half = Math.max(t.d.text.length * size * .5, k ? Math.max(minPx(), k.meters / metersPerPixel()) * (wideOf() > 1 ? wideOf() * .43 : .5) : 0);   // 让开区名和零件里比较宽的那个
        return [a - (half + 3 + wide * .5), b + size * .5];
      },
      iconAtlas: towers.image, iconMapping: towers.map, pickable: true, opacity: .9, updateTriggers: { getPixelOffset: [state.token, state.pin?.id, near, map.getZoom().toFixed(1)] }
    });
  }
  function tokenLayer(near) {
    if (state.token === 'pull') return pullLayer(near);
    if (state.token === 'rope') return ropeLayer(near);
    if (state.token === 'box') return boxLayer(near);
    if (!kitArt) {
      // 年龄徽章把百分比写进字带，每个数字一张，由同一张图改字得来
      const svg = {}, load = k => svg[k] ||= fetch(artUrl('kit/' + k)).then(r => r.ok ? r.text() : Promise.reject());
      const shares = [...new Set(['town', 'county'].flatMap(u => Object.keys(ages.people).flatMap(k => [...kitOf(u, k).values()].filter(v => v.age).map(v => `${v.age.art}-${v.age.share}`))))].sort();
      kitArt = atlas([...KIT, ...shares].map(k => 'kit/' + k), 256, 8, name => {   // 用到才下载
        const [, k, n] = name.match(/^kit\/(young|old)-(\d+)$/) || [];
        return k ? load(k).then(t => 'data:image/svg+xml,' + encodeURIComponent(t.replace(/font-size="21"([^>]*)>(..)<\/text>/, `font-size="19"$1>$2${n}%</text>`))) : artUrl(name);
      }, () => render());
      for (const m of Object.values(kitArt.map)) m.anchorY = 246;   // 脚底对准区名上缘
    }
    // 角标画在同样大小的透明图上，和徽章用同一个位置，不会错开；跟着徽章一起画，南边的才压得住北边的
    const list = tokenList(near);
    return kitArt.image && new deck.IconLayer({
      id: 'tokens', data: list, getPosition: t => t.d.position, getIcon: t => 'kit/' + t.art + (t.share ? '-' + t.share : ''), sizeUnits: 'meters', getSize: t => t.meters, sizeMinPixels: TOKEN_PX,
      getPixelOffset: t => [t.nudge[0], t.nudge[1] + t.lift], iconAtlas: kitArt.image, iconMapping: kitArt.map, pickable: true
    });
  }
  // 20 岁以上的人分三段：青年、中年、老年
  const ageBar = (name, v) => `<span class="gens"><s>${esc(name)}</s>${v.map((x, i) => `<u style="flex:${x.toFixed(3)}">${'青中老'[i]} ${Math.round(x * 100)}</u>`).join('')}</span>`;
  // 点开一个区时，三种标识连同数字一起列出
  function kitBlock(r) {
    const a = areaOf(r), u = a.town ? 'town' : 'county', k = kitOf(u).get(a.id), at = agesFor(state.election), pc = x => (x * 100).toFixed(1) + '%', n = camps(a);
    const line = (kind, art, text, note) => `<button data-token="${kind}" aria-pressed="${state.token === kind}" title="在地图上看${TOKEN[kind]}">${art ? kind === 'pull' ? `<img class="wide" src="${svgUrl(art)}" alt="">` : `<img src="${artUrl('kit/' + art)}" alt="">` : '<i></i>'}<span><b>${TOKEN[kind]}：${text}</b><em>${note}</em></span></button>`;
    const fort = k.fort ? line('fort', k.fort.art, k.fort.text, `这场之前的蓝绿对比：蓝领先 ${n.blue} 场，绿领先 ${n.green} 场`) : '';
    return `${NATIVE.has(a.id) ? `<div class="native"><i></i><span>山地原住民乡<span class="note">（全台 30 个之一）：青年多，又大多投国民党，看年龄时别只看这一项</span></span></div>` : ''}<div class="kit">${k.pull ? line('pull', pullArt(k.pull), k.pull.text, `${k.pull.note}<br>原本 = ${formerName(state.election)}`) : ''}${fort}${at ? line('age', k.age?.art, k.age?.text || '和平常的区差不多', ageBar(a.town || a.county, GEN.map(g => genShare(a.ages[at], g))) + ageBar('平常', kitOf(u).usual)) : ''}
      ${a.income == null ? '' : line('coin', k.coin.art, k.coin.text, `${fmt(a.income)} 千元${a.rank ? `，全台第 ${a.rank} / ${u === 'town' ? towns.size : counties.size}` : ''}${foggy(a) ? `<br>每 100 人只有 ${Math.round(filing(a))} 户报税，不代表全区` : ''}`)}</div>`;
  }
  // 图例里的徽章直接标上门槛，不另写说明
  const KEY = {
    age: [['young', '青年多'], ['old', '老年多']], coin: LEVEL.map((t, i) => [`coin${i + 1}`, t]),
    fort: [['blue3', '蓝 ≥85%'], ['blue2', '偏蓝'], ['battle', '<65%'], ['green2', '偏绿'], ['green3', '绿 ≥85%']]
  };
  // 箭头怎么读：拿一个越过中线的例子，把各部分直接标在图上
  function pullKey() {
    const t = (x, y, s, a = 'middle', c = '#a3adba') => `<text x="${x}" y="${y}" text-anchor="${a}" fill="${c}" font-size="12">${s}</text>`;
    return `<div class="note keep">和哪一场比</div>${seg('since', [['last', '同类的上一场'], ['pres', '总统选举平均']], state.since)}
      <svg class="pullkey" viewBox="0 0 230 120" role="img" aria-label="箭头：中线是原本，箭头指向这次往哪边移，越过中线发黄光">
      ${pullArt({ move: 14, flip: true }, true).replace(/width="198" height="126"/, 'x="16" y="14" width="198" height="126"')}
      ${t(37, 18, '← 往蓝', 'start', PARTY[KMT][1])}${t(193, 18, '往绿 →', 'end', PARTY[DPP][1])}
      ${t(115, 114, '中线 = 原本', 'middle', '#eef1f5')}</svg>
      <div class="note keep">原本 = ${formerName(state.election)}；箭头 = 这次往哪边移几点；发黄光 = 越过中线，换了一党领先。谁领先看底色</div>${tide()}`;
  }
  // 全台大潮：全台往哪边移，各区的箭头有多少是跟着大潮走的
  function tide() {
    const key = state.election, past = formerOf(key).map(e => gap(null, e.key)).filter(v => v != null), to = gap(null, key);
    if (to == null || !past.length) return '';
    const from = past.reduce((a, b) => a + b) / past.length, m = to - from, say = v => Math.abs(v) < .5 ? '几乎没动' : `往${v > 0 ? '蓝' : '绿'}移 ${Math.round(Math.abs(v))} 点`;
    const groups = groupMoves(key), [hi, lo] = groups.length > 1 ? [groups[0], groups.at(-1)] : [];
    // 一句结论：哪一类区移得最多、哪一类最少（按大潮的方向排）
    const back = Math.sign(lo?.move || 0) === -Math.sign(m) && Math.abs(lo.move) >= .5;
    const line = hi ? `<div class="sum">这场${m > 0 ? '往蓝' : '往绿'}最多的是<b>${hi.name}</b>（${say(hi.move)}）；${back ? '反而' : '最少的是'}<b>${lo.name}</b>${back ? '' : '（'}${say(lo.move)}${back ? '' : '）'}</div>` : '';
    return `<div class="tide"><b>全台大潮：${say(m)}</b><span class="note keep">原本${lead(from)}，这次${lead(to)}。各区的箭头多半跟着大潮走，比大潮移得更多或反方向的区才特别</span>${line}
      ${hi ? `<details class="note groups"><summary>各类区移了多少</summary>${groups.map(g => `<div class="line"><span>${g.name}<span class="note">（${g.n} 区）</span></span><i>${Math.abs(g.move) < .5 ? '没动' : `往${g.move > 0 ? '蓝' : '绿'} ${Math.round(Math.abs(g.move))}`}</i></div>`).join('')}<div class="note">把同一类区的票加起来比，只算两场都是两党对决的区；只看得出地区差异，不代表个人怎么投</div></details>` : ''}</div>`;
  }
  // 几类区：地理、人多人少、所得、年龄、原乡；每类把票加起来，像全台一样算移了几点
  const REGION = { 北部: ['台北市', '新北市', '基隆市', '桃園市', '新竹市', '新竹縣', '宜蘭縣'], 中部: ['苗栗縣', '台中市', '彰化縣', '南投縣', '雲林縣'],
    南部: ['嘉義市', '嘉義縣', '台南市', '高雄市', '屏東縣'], 东部: ['花蓮縣', '台東縣'], 离岛: ['澎湖縣', '金門縣', '連江縣'] };
  function groupGap(list, key) {
    const sum = {}; let all = 0;
    for (const t of list) for (const v of result(t, key)?.rows || []) { sum[v.c.party] = (sum[v.c.party] || 0) + v.n; all += v.n; }
    return sum[KMT] && sum[DPP] ? (sum[KMT] - sum[DPP]) / all * 100 : null;
  }
  function groupMoves(key) {
    const list = [...towns.values()], sorted = (f, n) => list.filter(t => f(t) != null).sort((a, b) => f(a) - f(b)).slice(0, n);
    const cut = Math.round(list.length / 5), at = agesFor(key), young = t => genShare(t.ages[at], GEN[0]), old = t => genShare(t.ages[at], GEN[2]);
    const sets = [...Object.entries(REGION).map(([name, c]) => [name, list.filter(t => c.includes(t.county))]),
      ['10 万人以上的区', list.filter(t => t.pop >= 1e5)], ['2 万人以下的区', list.filter(t => t.pop < 2e4)],
      ['所得最高的两成', sorted(t => t.income == null ? null : -t.income, cut)], ['所得最低的两成', sorted(t => t.income, cut)],
      ...(at ? [['青年最多的两成', sorted(t => t.ages?.[at] ? -young(t) : null, cut)], ['老年最多的两成', sorted(t => t.ages?.[at] ? -old(t) : null, cut)]] : []),
      ['山地原住民乡', list.filter(t => NATIVE.has(t.id))]];
    const tide = gap(null, key) - formerOf(key).map(e => gap(null, e.key)).filter(v => v != null).reduce((a, b, _, all) => a + b / all.length, 0);
    const both = t => gap(t, key) != null && formerOf(key).every(e => gap(t, e.key) != null);   // 两场都是两党对决的区才比
    return sets.map(([name, all]) => {
      const ts = all.filter(both), to = groupGap(ts, key), past = formerOf(key).map(e => groupGap(ts, e.key)).filter(v => v != null);
      return to == null || !past.length || ts.length < 8 ? null : { name, n: ts.length, move: to - past.reduce((a, b) => a + b) / past.length };
    }).filter(Boolean).sort((a, b) => (b.move - a.move) * Math.sign(tide || 1));
  }
  // 常驻层的图例：高楼、原乡点线、雾（这一视图有雾才写）
  function standingKey(u) {
    const f = fogWhy(), all = u === 'town' && !near() && !state.pin;
    return `<div class="standing"><div class="note keep">一直显示</div>
      <div class="tower"><svg viewBox="0 0 132 ${TOWER_H}">${[1, 6, 22].map((n, i) => `<g transform="translate(${i * 44} 0)">${towerArt(n)}</g>`).join('')}</svg><span>楼越高，人越多<br><span class="note keep">${u === 'county' ? '每 20 万人一层' : '每 2.5 万人一层'}（2021 年人口）${all ? '；10 万人以下和挤不下的区，放大才画' : ''}</span></span></div>
      <div class="sk"><i class="native-line"></i><span>山地原住民乡（30 个）</span></div>
      ${f && hexes.some(f.has) ? `<div class="sk"><i class="fog-swatch"></i><span>起雾 = 资料不准<br><span class="note keep">${esc(f.why)}${f.key === 'coin' ? '' : Object.keys(elections[state.election].notes).length ? '，点开可看更正值' : ''}</span></span></div>` : ''}</div>`;
  }
  function tokenLegend(u) {
    const at = agesFor(state.election), what = u === 'county' ? '县市' : '区', past = before(state.election), kit = state.token in KEY_OF;
    const empty = state.token === 'pull' ? !records(u).some(r => kitOf(u).get(r.id).pull) : state.token === 'rope' ? !records(u).some(r => kitOf(u).get(r.id).rope) : state.token === 'box' ? pollOf(null, state.election) == null : state.token === 'age' ? !at : state.token === 'fort' && past.length < 3;
    const crossed = state.token === 'pull' ? records(u).filter(r => kitOf(u).get(r.id).pull?.flip) : [], base = formerOf(state.election);
    const flips = state.token === 'fort' ? records(u).filter(r => kitOf(u).get(r.id).fort?.flip) : [], to = side => flips.filter(r => kitOf(u).get(r.id).fort.art === side);
    const names = (side, label, found = to(side), src = artUrl('kit/' + side)) => (list => `<div class="flip"><img src="${src}" alt=""><details><summary>${label} <b>${list.length}</b> ${u === 'county' ? '个县市' : '区'}</summary>${list.map(r => `<button data-go="${esc(r.id)}">${esc(nameOf(r))}</button>`).join('')}</details></div>`)(found);
    const swing = (blue, from) => names('', blue ? '绿变蓝' : '蓝变绿', crossed.filter(r => (kitOf(u).get(r.id).pull.to > 0) === blue), svgUrl(pullArt({ move: from, flip: true })));
    const ropes = state.token === 'rope' ? records(u).filter(r => kitOf(u).get(r.id).rope).sort((a, b) => kitOf(u).get(b.id).rope.weight - kitOf(u).get(a.id).rope.weight) : [];
    const ropeKey = () => `<img class="ropekey" src="${svgUrl(rope({ rows: [{ c: { party: KMT }, share: .36 }, { c: elections[state.election].candidates.filter(c => !BIG.includes(c.party)).sort((a, b) => b.votes - a.votes)[0] || { party: '' }, share: .3 }, { c: { party: DPP }, share: .34 }] }, true))}" alt="">
      <div class="note keep">整条绳是这个${what}的全部选票：蓝在左、绿在右，第三人站中间，用自己的政党色，越高拉走越多。只画第三人得票 ≥ ${ROPE_MIN * 100}% 的${what}</div>`
      + (ropes.length ? `<div class="flip"><details><summary>三方拔河 <b>${ropes.length}</b> ${u === 'county' ? '个县市' : '区'}</summary>${ropes.map(r => `<button data-go="${esc(r.id)}">${esc(nameOf(r))}</button>`).join('')}</details></div>` : '');
    const boxes = side => records(u).filter(r => { const b = kitOf(u).get(r.id).box; return b && (b.turn > b.whole) === side; });
    const boxKey = () => { const all = pollOf(null, state.election); return `<div class="key">${[[all + .2, '投票率特别高'], [all - .3, '投票率特别低']].map(([v, t]) => `<span><img src="${svgUrl(boxArt(Math.min(.98, v), all, true))}" alt="">${t}</span>`).join('')}</div>
      <div class="note keep">选票满出来 = 投票率比全台（${(all * 100).toFixed(1)}%）高 ${BOX_MIN * 100} 点以上；箱子半空发灰 = 低 ${BOX_MIN * 100} 点以上。其他${what}不标</div>`
      + [[true, '特别高'], [false, '特别低']].map(([side, label]) => (list => list.length ? `<div class="flip"><details><summary>${label} <b>${list.length}</b> ${u === 'county' ? '个县市' : '区'}</summary>${list.map(r => `<button data-go="${esc(r.id)}">${esc(nameOf(r))}</button>`).join('')}</details></div>` : '')(boxes(side))).join(''); };
    const pull = () => pullKey() + swing(true, 14) + swing(false, -14)
      + (state.since === 'pres' && elections[state.election].kind !== 'president' ? `<div class="note keep">拿县市长、立委和总统选举比，含候选人和选举种类的差别</div>` : '')
      + (state.since === 'last' && state.election === 'legislator2008' ? '<div class="note keep">2008 年起用政党票，之前用区域立委得票，两段不能直接相比</div>' : '');
    const note = { box: empty ? '这一场没有投票率资料' : `离岛和山区偏低，部分是户籍在当地、人住外地`, rope: empty ? `这一场没有第三人拿到 ${ROPE_MIN * 100}% 的${what}` : '', pull: empty ? (state.since === 'pres' ? '这一场之前没有总统直选，没法比' : '这是这一类选举的第一场，没有上一场可比') : `有一党没人参选的${what}不画`, age: at ? '' : '官方年龄资料从 2018 年起，这一场没有',
      coin: `2021 年每户申报所得排名，每级两成`, fort: past.length < 3 ? '这一场之前的场次太少，看不出票仓' : `这场之前 ${past.length} 场，蓝绿各赢几成` }[state.token];
    const more = kit && !empty && !near() && state.token !== 'age' ? `<div class="note keep">只标最突出的，放大看其他${what}</div>` : '';
    return `<div class="tokens"><div class="note keep">地图上叠什么（一次一种）</div>${TOKEN_GROUPS.map(([name, list]) => `<div class="group"><span>${name}</span>${seg('token', list.map(k => [k, k ? TOKEN[k] : '事件']), state.token || '')}</div>`).join('')}`
      + (!kit ? '' : `${empty ? '' : state.token === 'pull' ? pull() : state.token === 'rope' ? ropeKey() : state.token === 'box' ? boxKey() : `${state.token === 'fort' ? names('flipgreen', '蓝区翻绿') + names('flipblue', '绿区翻蓝') : ''}<div class="key">${KEY[state.token].map(([a, t]) => `<span><img src="${artUrl('kit/' + a)}" alt="">${t}</span>`).join('')}${state.token === 'age' && at ? '<span><i class="none"></i>接近平常</span>' : ''}</div>`}`
        + (state.token === 'age' && at ? `<div class="usual">${ageBar('平常', kitOf(u).usual)}</div><div class="note keep">底色和徽章不一定有关</div>${youthVote(at)}` : '')
        + (note ? `<div class="note keep">${note}</div>` : '') + more) + '</div>';
  }
  const near = () => map.getZoom() >= TOWN_ZOOM || unit() === 'county';

  function openLandmark(l) {
    state.pin = state.event = null;
    $('events').classList.add('closed');
    card(`<img class="art" src="${artUrl(l.art)}" alt=""><h3>${esc(l.name)}</h3><div class="note">${esc(kinds.find(k => k.id === l.kind).name)} · ${esc(l.town)}${l.approx ? ' · 大致位置' : ''}</div>
      ${l.note ? `<p>${esc(l.note)}</p>` : ''}<p><a href="${esc(l.url)}" target="_blank" rel="noopener">维基百科</a></p>`);
    drawEvents();
    render();
  }

  // ---------- 绘制 ----------
  function render() {
    drawReign();
    const near = map.getZoom() >= TOWN_ZOOM, byHex = unit() === 'hex', byTown = unit() === 'town';
    const { tour, pin } = state, focus = pin?.county;
    const stop = tour ? new Map(tour.list.map((e, i) => [e, i])) : null;
    const cells = eventsOn() ? eventCells() : [], px = eventPx();
    if (cells.length && !eventAtlas) eventAtlas = atlas(EVENT_ART, 128, 7, eventArt, () => render());
    const lit = g => !tour || g.events.some(e => stop.get(e) <= tour.i);   // 坐火车时，还没到的站先暗着
    const version = [state.layer, state.unit, state.election, state.since, state.ref, unit(), focus, !!tour].join();
    const hovered = !tour && !byHex && state.hover;
    // 一张图只叠一种符号：地图标志、区标识、历史事件三选一（由 stack 保证）
    const overlayOf = () => {
      if (marksOn()) return { id: 'marks', under: [landmarkArt.image && badgesFit() && badgeLayer()] };   // 压在边界线下面，看起来是格子的一部分
      if (tokensOn()) return { id: 'kit', over: [tokenLayer(near), tokenNames(near)] };
      if (!eventsOn()) return null;
      const box = state.event && state.event.places.flatMap(p => outline({ id: p.cell, h3: p.cell }));   // 选中的事件：把它的各个格子框出来
      return {
        id: 'events',
        mid: tour ? railLayers(tour) : state.thread ? threadLayers() : [],
        over: [
          box && lines('event-cells-back', box, [0, 0, 0], 7), box && lines('event-cells', box, [255, 255, 255], 3.5),
          eventAtlas?.image && new deck.IconLayer({
            id: 'events', data: cells, getPosition: g => g.position, getIcon: g => g.art, sizeUnits: 'meters', getSize: .8 * HEX_M, sizeMinPixels: EVENT_PX,
            getColor: g => [255, 255, 255, lit(g) ? 255 : 80], iconAtlas: eventAtlas.image, iconMapping: eventAtlas.map, pickable: true,
            updateTriggers: { getColor: tour?.i }
          }),
          eventAtlas?.image && text('event-count', cells.filter(g => g.n > 1 && lit(g)), 11, { getText: g => String(g.n), getColor: [16, 21, 28], outlineWidth: 0,
            background: true, getBackgroundColor: [255, 255, 255], backgroundPadding: [3, 1], getPixelOffset: [px * .4, -px * .4] }),
          tour && trainLayer(tour),
          (state.event || (near && !focus)) && text('event-label', state.event
              ? uncrowded(state.event.places.map(p => ({ position: p.spot, text: p.name.replace(/（.*/, '') })), 80)   // 选中后标各个地点
              : uncrowded(cells.filter(g => g.n === 1).map(g => ({ position: g.position, text: g.events[0].title })), 90), 13,
            { getColor: [255, 214, 110], getPixelOffset: [0, tour ? px / 2 + 12 : -px / 2 - 9] })
        ]
      };
    };
    overlay.setProps({
      onHover: hover,
      onClick: ({ object, layer }) => {
        if (tour) return object && layer.id === 'events' && jump(Math.min(...object.events.map(e => stop.get(e))));
        if (!object) return select(null);
        layer.id === 'events' ? pickCell(object) : layer.id === 'badges' ? openLandmark(object) : select(recordOf(object));
      },
      getCursor: ({ isHovering }) => isHovering ? 'pointer' : 'grab',
      layers: stack({
        base: new deck.H3HexagonLayer({
          id: 'hex', data: hexes, getHexagon: h => h.h3, extruded: false, highPrecision: true, filled: true, stroked: true,
          getFillColor: colorOf, getLineColor: h => byHex && !state.tour ? [14, 17, 22, 150] : colorOf(h),   // 整区上色时把格子缝盖掉
          lineWidthUnits: 'pixels', getLineWidth: 0.7, pickable: true,
          autoHighlight: byHex && !tour, highlightColor: [255, 255, 255, 90],
          updateTriggers: { getFillColor: version, getLineColor: version }
        }),
        // 常驻层：雾盖住地块和区界；原乡点线、高楼压在名称下面。不占叠加符号的名额
        standing: { under: [fogLayer()], mid: [!tour && nativeLayer(near), towerLayer(near)] },
        overlay: overlayOf(),
        chrome: [
          // 选中后只画所在县市的区界，其他县市的收起来
          unit() !== 'county' && !tour && lines('town-border', focus ? townEdgesOf.get(focus) || [] : townEdges, [0, 0, 0], focus || near ? 2.4 : 0.9),
          lines('county-border', countyEdges, [0, 0, 0, focus || tour ? 150 : 255], focus || tour ? 2 : near ? 6 : 3.4),
          focus && lines('focus-back', outline(counties.get(focus)), [0, 0, 0], 9),
          focus && lines('focus', outline(counties.get(focus)), [255, 255, 255], 4),
          hovered && lines('hovered', outline(hovered), [255, 255, 255], 2),
          pin && pin.id !== focus && lines('selected-back', outline(pin), [0, 0, 0], 7),
          pin && pin.id !== focus && lines('selected', outline(pin), [255, 214, 110], 4)
        ],
        labels: nameLayers(near, byTown)
      })
    });
  }

  // 手机全岛画面上还放得下的县市名：不压到标识，也不互相压到
  function spareNames(near) {
    const kept = !tokensOn() ? [] : tokenList(near).map(t => { const { x, y } = map.project(t.d.position), px = Math.max(minPx(), t.meters / metersPerPixel()); return { x, y: y + t.lift - px / 2 + 7, w: Math.max(18, px * wideOf() / 2), h: px / 2 + 7 }; });
    return countyLabels.filter(d => {
      const { x, y } = map.project(d.position), [a, b] = NUDGE[d.county] || [0, 0], q = { x: x + a, y: y + b, w: 21, h: 8 };
      return kept.every(k => Math.abs(k.x - q.x) > k.w + q.w || Math.abs(k.y - q.y) > k.h + q.h) && kept.push(q);
    });
  }
  function nameLayers(near, byTown) {
    const focus = state.pin?.county;
    const nudge = { getPixelOffset: d => NUDGE[d.county] || [0, 0] };
    if (!focus) {
      return [near && unit() !== 'county' && !state.tour ? text('town-label', uncrowded(townLabels, 42), 13) : text('county-label', far(near) ? spareNames(near) : countyLabels, phone.matches ? 13 : 15, nudge)];
    }
    const [[w], [e, n]] = boundsOf(outline(counties.get(focus)).flat());
    const mine = townLabels.filter(d => d.county === focus).sort((a, b) => (b.text === state.pin.town) - (a.text === state.pin.town));
    return [
      text('county-label', countyLabels.filter(d => d.county !== focus), 13, { ...nudge, getColor: [255, 255, 255, 120] }),
      unit() !== 'county' && text('town-label', uncrowded(mine, 40), d => d.text === state.pin.town ? 17 : 13,
        { getColor: d => d.text === state.pin.town ? [255, 214, 110] : [255, 255, 255], updateTriggers: { getSize: state.pin.id, getColor: state.pin.id } }),
      text('focus-label', [{ position: [(w + e) / 2, n], text: focus }], 22, { getPixelOffset: [0, -20] })
    ];
  }

  // ---------- 人物支线：把一个人的几站按时间连起来 ----------
  const threadsOn = () => history.threads.filter(t => state.thread === 'all' ? t.group === 'wave' : state.thread === t.id);
  const stopsOf = t => history.events.filter(e => e.roles && t.id in e.roles);
  function threadLayers() {
    // 政党支线有二十多站、反复回到台北，连线会缠成一团，只标地点；路线坐火车时再看
    return threadsOn().filter(t => !t.phases).flatMap(t => {
      const route = legs(stopsOf(t).map(station));
      return [lines('thread-back-' + t.id, route, [0, 0, 0], 7), lines('thread-' + t.id, route, rgb(PARTY[t.party][1]), 4)];
    });
  }
  // 接力图：每次 20 多岁的人最支持谁，和 60 岁以上差多少。黄线是同一股情绪，圆点颜色是接住它的人
  function relay() {
    const { stops, text, note } = history.relay, w = 258, H = 176, T = 20, B = 46, x = i => 22 + i * (w - 44) / (stops.length - 1), y = v => T + (1 - v / 85) * (H - T - B);
    return `<div class="chart relay"><div class="key"><b>${esc(text)}</b></div><div class="key"><span><i style="background:#ffc53d"></i>20 多岁的支持度</span><span><i style="border:1.5px solid #aeb6c2;box-sizing:border-box"></i>60 岁以上</span></div>
      <svg viewBox="0 0 ${w} ${H}" width="${w}" height="${H}" role="group" aria-label="${esc(text)}"><path d="M4 ${y(0)}H${w - 4}" class="grid"/>
      ${stops.map((p, i) => `<path d="M${x(i)} ${y(p.young)}V${y(p.old)}" stroke="${PARTY[p.party][1]}" stroke-width="5" opacity=".4"/>`).join('')}
      <path d="M${stops.map((p, i) => `${x(i)} ${y(p.young)}`).join('L')}" fill="none" stroke="#ffc53d" stroke-width="3" stroke-linejoin="round"/>
      ${stops.map((p, i) => `<circle cx="${x(i)}" cy="${y(p.old)}" r="3.5" fill="#171b22" stroke="#aeb6c2" stroke-width="1.5"/><circle cx="${x(i)}" cy="${y(p.young)}" r="6" fill="${PARTY[p.party][1]}" stroke="#171b22" stroke-width="2"/>
        <text class="end" x="${x(i)}" y="${y(p.young) - 10}" text-anchor="middle">${p.young}</text><text x="${x(i) + 7}" y="${y(p.old) + 4}">${p.old}</text>
        <text class="end" x="${x(i)}" y="${H - 31}" text-anchor="middle">${esc(p.who)}</text><text x="${x(i)}" y="${H - 18}" text-anchor="middle">${esc(p.place)}</text><text x="${x(i)}" y="${H - 5}" text-anchor="middle">${p.date.slice(0, 4)}</text>
        <rect x="${x(i) - 21}" y="0" width="42" height="${H}" tabindex="0" role="button" data-event="${p.event}" data-say="${esc(`${p.date} ${p.who}（${p.place}）|20 多岁 ${p.young}%|60 岁以上 ${p.old}%|相差 ${p.young - p.old} 点`)}" aria-label="${esc(`${p.date} ${p.who}，20 多岁 ${p.young}%，60 岁以上 ${p.old}%`)}"/>`).join('')}</svg></div>
      <button class="go" data-youth>在选举图上看年轻人在哪里</button><details><summary>数字怎么来的</summary><p class="note">${esc(note)}</p><p class="note">${stops.map(p => `<a href="${p.source.url}" target="_blank" rel="noopener">${p.date} ${esc(p.source.name)}</a>`).join('　')}</p></details><h4>三人各自的脉络</h4>`;
  }
  // 一个政党的支线：三种选举的全台得票率走势，加上分阶段的大事
  // 总统用该党的颜色；立委的颜色要和它分得开（含色盲），所以两党不同
  const LINES = { '民主進步黨': ['#0aac23', '#a06be8'], '中國國民黨': ['#338ced', '#e0702b'] };
  function partyCard(t, list, item) {
    const LINE = { president: LINES[t.party][0], mayor: '#d9dde3', legislator: LINES[t.party][1] };
    const w = 258, H = 128, L = 2, R = 4, T = 16, B = 30, from = t.chart || t.phases[0].from, t0 = yearOf(from), t1 = yearOf('2027-06-01');   // chart：走势图从哪天画起，更早没有全台选举
    const x = day => L + (yearOf(day) - t0) / (t1 - t0) * (w - L - R), y = v => T + (1 - v / 0.65) * (H - T - B);
    // 总统和立委常在同一天选，点会挤在一起：可点范围不超过到最近一点距离的一半
    const dots = Object.keys(LINE).flatMap(k => series(k).map(e => [e.key, x(e.date), y(shareOf(null, e.key, t.party))]));
    const reach = (key, a, b) => Math.min(6, ...dots.filter(q => q[0] !== key).map(q => Math.hypot(q[1] - a, q[2] - b) / 2));
    const start = t.phases.map(p => x(p.from)), end = i => start[i + 1] ?? w - R;
    const chart = `<div class="chart"><div class="key">${Object.entries(LINE).map(([k, c]) => `<span><i style="background:${c}"></i>${KIND[k]}</span>`).join('')}<span class="note">全台得票率</span></div>
      <svg viewBox="0 0 ${w} ${H}" width="${w}" height="${H}" role="group" aria-label="${esc(t.name)}历届全台得票率">
      ${t.phases.map((p, i) => p.from < from ? '' : `<path d="M${start[i]} ${T - 14}H${end(i)}V${y(0)}H${start[i]}Z" fill="${i % 2 ? '#ffffff12' : '#ffffff05'}"/><text x="${(start[i] + end(i)) / 2}" y="${T - 4}" text-anchor="middle">${i + 1}</text>`).join('')}
      <path d="M${L} ${y(.5)}H${w - R}" class="grid" stroke-dasharray="2 3"/><path d="M${L} ${y(0)}H${w - R}" class="grid"/><text x="${L + 2}" y="${y(.5) - 2}">50%</text>
      ${Object.entries(LINE).map(([k, c]) => { const pts = series(k).map(e => [x(e.date), y(shareOf(null, e.key, t.party)), e, shareOf(null, e.key, t.party)]);
        return `<path d="M${pts.map(q => `${q[0].toFixed(1)} ${q[1].toFixed(1)}`).join('L')}" fill="none" stroke="${c}" stroke-width="2" stroke-linejoin="round"/>` + pts.map(q => { const say = `${q[2].name}|${t.name} ${(q[3] * 100).toFixed(1)}%`;
          return `<g class="hit" tabindex="0" role="button" data-pick="${q[2].key}" data-say="${esc(say)}" aria-label="${esc(say.replace('|', '，'))}"><circle cx="${q[0]}" cy="${q[1]}" r="${reach(q[2].key, q[0], q[1]).toFixed(1)}" fill="transparent"/><circle cx="${q[0]}" cy="${q[1]}" r="2.6" fill="${c}" style="pointer-events:none"/></g>`; }).join(''); }).join('')}
      ${list.filter(e => e.at >= from).map(e => `<path d="M${x(e.at)} ${y(0) + 4}v7" stroke="#aeb6c2" stroke-width="1.5"/>`).join('')}
      ${[1980, 1990, 2000, 2010, 2020].filter(v => v >= t0).map(v => `<text x="${x(v + '-01-01')}" y="${H - 3}" text-anchor="middle">${v}</text>`).join('')}</svg></div>`;
    return `<h3>${esc(t.name)}怎么走到今天</h3><p>${esc(t.text)}</p>${chart}` + t.phases.map((p, i) => {
      const mine = list.filter(e => e.at >= p.from && !(t.phases[i + 1] && e.at >= t.phases[i + 1].from));
      return `<h4 class="phase">${i + 1}　${esc(p.name)}<span>${p.from.slice(0, 4)}–${t.phases[i + 1] ? t.phases[i + 1].from.slice(0, 4) : '今'}</span></h4><div class="note">${esc(p.text)}</div><ul class="pick">${mine.map(item).join('')}</ul>`;
    }).join('');
  }
  function openThread(id) {
    if (phone.matches) $('events').classList.add('closed');
    state.thread = state.thread === id ? null : id;
    state.event = state.pin = null;
    if (state.thread) {
      showEvents();
      const on = threadsOn(), [solo] = on, x = day => (yearOf(day) - 2014) / 13.2 * 100, list = shownEvents();
      const shared = list.filter(e => on.filter(t => t.id in e.roles).length > 1);
      const item = e => `<li><button data-event="${e.id}"><span>${e.year}</span><span class="who">${esc(e.title)}${on.filter(t => t.id in e.roles).map(t =>
          `<small><i style="background:${PARTY[t.party][1]}"></i>${on.length > 1 ? esc(t.name) + '：' : ''}${esc(e.roles[t.id])}</small>`).join('')}</span></button></li>`;
      if (solo.phases) card(partyCard(solo, list, item));
      else card(`<h3>${on.length > 1 ? '三股热潮怎么接上' : esc(on[0].name)}</h3>${on.length > 1 ? relay() : ''}
        <div class="lanes">${shared.map(e => `<u style="left:calc(58px + (100% - 66px) * ${x(e.at) / 100})"></u>`).join('')}
        ${on.map(t => `<div><b style="color:${PARTY[t.party][1]}">${esc(t.name)}</b><p>${stopsOf(t).map(e =>
          `<button data-event="${e.id}" title="${e.year} ${esc(e.title)}" aria-label="${e.year} ${esc(e.title)}" style="left:${x(e.at)}%;background:${PARTY[t.party][1]}"></button>`).join('')}</p></div>`).join('')}
        <div class="years"><b></b><p>${[2014, 2018, 2022, 2026].map(y => `<i style="left:${x(y + '-06-01')}%">${y}</i>`).join('')}</p></div></div>
        ${on.length > 1 ? `<p class="note">${esc(history.threads_note)}</p>` : `<p>${esc(on[0].text)}</p>`}
        <ul class="pick">${list.map(item).join('')}</ul>`);
      bindEvents($('pin'), true);
      bindChart($('pin'));
      $('pin').querySelector('[data-youth]')?.addEventListener('click', () => { if (!agesFor(state.election)) state.election = 'mayor2026'; state.layer = 'election'; showToken('age'); });
      map.fitBounds(boundsOf(list.map(station)), roomy({ maxZoom: 9 }));
    } else card(null);
    drawEvents();
    render();
  }

  // ---------- 时间列车：按年份把事件连成一条路线（引擎的示踪） ----------
  const station = e => e.places[0].spot;
  function startTour() {
    if (state.era === 'none') state.era = 'all';
    if (!shownEvents().length) state.type = null;
    state.pin = state.hover = null;
    $('tip').style.display = 'none';
    document.body.classList.add('touring');
    const list = shownEvents();
    state.tour = createTour({
      stops: list, station, start: Math.max(0, list.indexOf(state.event)),
      places: e => e.places.map(p => [p.lng, p.lat]),
      fly: (pts, o) => map.fitBounds(boundsOf(pts), roomy(o)),
      arrive: i => openEvent(list[i], false),
      leave: () => { state.event = null; },
      frame: () => render(), draw: drawTour
    });
    state.tour.jump(state.tour.i);
  }
  function endTour() {
    state.tour.stop();
    state.tour = state.event = null;
    document.body.classList.remove('touring');
    card(null);
    drawEvents();
    drawTour();
    render();
    goHome();
  }
  const jump = i => state.tour.jump(i);
  function drawTour() {
    const box = $('tour'), { tour } = state;
    box.style.display = tour ? 'flex' : 'none';
    if (tour) tourBar(box, tour, { title: e => `<b>${e.year}</b> ${esc(e.title)}`, strip: e => rulerColor(asOf(history.rulers, e.at)), end: endTour });
  }

  // ---------- 提示、卡片 ----------
  const dot = c => `<i style="display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px;background:${partyOf(c)[1]}"></i>`;
  function hover({ object, layer, x, y }) {
    const tip = $('tip'), over = object && ['hex', 'tokens', 'tokens-pull', 'towers'].includes(layer.id) ? recordOf(object) : null;
    if (over !== state.hover) {
      state.hover = over;
      if (unit() !== 'hex' && !state.tour) render();
    }
    if (state.tour && over) object = null;
    tip.style.display = object ? 'block' : 'none';
    if (!object) return;
    if (layer.id === 'badges') {
      tip.innerHTML = `<h3>${esc(object.name)}</h3><div class="note">${esc(object.note)}</div>`;
    } else if (layer.id === 'events') {
      const [e] = object.events, place = e.places.find(p => p.cell === object.cell);
      tip.innerHTML = object.n === 1 ? `<h3>${esc(e.title)}</h3><div>${esc(e.date)} · ${esc(place.name)}</div>`
        : `<h3>这一格有 ${object.n} 件事</h3>${object.events.slice(0, 6).map(v => `<div>${v.year} ${esc(v.title)}</div>`).join('')}<div class="city">${object.n > 6 ? `还有 ${object.n - 6} 件，` : ''}点击查看</div>`;
    } else {
      const r = recordOf(object), rows = [];
      if (state.layer === 'election') {
        const t = result(r, state.election);
        (t ? t.rows.slice(0, 3) : []).forEach(v => rows.push([dot(v.c) + esc(v.c.name), (v.share * 100).toFixed(1) + '%']));
      }
      if (tokensOn()) { const a = areaOf(r); rows.push(['人口', fmt(a.pop)]); const t = kitOf(a.town ? 'town' : 'county').get(a.id)[state.token]; if (t) rows.push([TOKEN[state.token], t.text]); else if (state.token === 'age' && agesFor(state.election)) rows.push(['年龄', '和平常的区差不多']); }
      if (!tokensOn() && eventsIn(r).length) rows.push(['历史事件', `${eventsIn(r).length} 件，点开看`]);
      const pc = v => v == null ? '无资料' : (v * 100).toFixed(1) + '%', pts = d => `${d < 0 ? '−' : '+'}${Math.abs(d * 100).toFixed(1)} 点`;
      if (state.layer === 'ref') {
        const c = residual(r, state.ref);
        rows.push(['同意', pc(yesOf(r, state.ref))]);
        if (c) rows.push(['按政党票推估', pc(c.guess)]);
      }
      tip.innerHTML = `<h3>${esc(nameOf(r))}</h3>` + (r.city ? `<div class="city">★ 城市：${esc(r.city)}</div>` : '')
        + `<dl>${rows.map(([a, b]) => `<dt>${a}</dt><dd>${b}</dd>`).join('')}</dl>`;
    }
    placeTip(tip, x, y);
  }

  // 拔河：整条绳是全部选票，蓝在左、绿在右，其他人里票最多的站中间，再其余的合成深灰一段
  const thirdOf = t => t.rows.find(v => !BIG.includes(v.c.party));
  function rope(t, bare) {
    const sum = p => t.rows.filter(v => v.c.party === p).reduce((a, v) => a + v.share, 0);
    const b = sum(KMT), g = sum(DPP), third = thirdOf(t), v = third?.share || 0, rest = Math.max(0, 1 - b - g - v);
    const L = 40, W = 240, x1 = L + b * W, x2 = x1 + v * W, x3 = x2 + rest * W, mid = (x1 + x2) / 2, tall = 20 + 34 * Math.min(1, v * 2.2);
    const seg = (a, z, c) => z - a > .5 ? `<path d="M${a.toFixed(1)} 58H${z.toFixed(1)}" stroke="${c}" stroke-width="11"/><path d="M${a.toFixed(1)} 58H${z.toFixed(1)}" stroke="#0004" stroke-width="11" stroke-dasharray="2 9"/>` : '';
    const top = t.rows[0].c.party, [cx, cy] = top === KMT ? [20, 37] : top === DPP ? [300, 37] : [mid, 63 - tall * .97];
    const pc = x => (x * 100).toFixed(1) + '%', says = [b && `国民党 ${pc(b)}`, v && `${third.c.name} ${pc(v)}`, rest > .0005 && `其余 ${pc(rest)}`, g && `民进党 ${pc(g)}`].filter(Boolean).join('，');
    if (bare) return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 92" width="320" height="92"><path d="M32 58H288" stroke="#10151c" stroke-width="21" stroke-linecap="round"/>${seg(L, x1, PARTY[KMT][1])}${third ? seg(x1, x2, partyOf(third.c)[1]) : ''}${seg(x2, x3, '#56616e')}${seg(x3, L + W, PARTY[DPP][1])}<path d="M160 44v28" stroke="#fff" stroke-width="4"/>${b ? PAWN(PARTY[KMT][1], 20, 88, 50) : ''}${g ? PAWN(PARTY[DPP][1], 300, 88, 50) : ''}${PAWN(partyOf(third.c)[1], mid, 64, tall)}</svg>`.replace(/\n\s*/g, '');
    return `<svg class="rope" viewBox="0 0 320 108" role="img" aria-label="${esc(says)}"><title>${esc(says)}</title>
      <path d="M32 58H288" stroke="#10151c" stroke-width="17" stroke-linecap="round"/>${seg(L, x1, PARTY[KMT][1])}${third ? seg(x1, x2, partyOf(third.c)[1]) : ''}${seg(x2, x3, '#56616e')}${seg(x3, L + W, PARTY[DPP][1])}
      <path d="M160 72v16" stroke="#fff" stroke-width="3"/><text x="160" y="103" font-size="13" fill="#a9b4c0" text-anchor="middle">一半</text>
      ${[[b, (L + x1) / 2, .12], [v, mid, .1], [g, (x3 + L + W) / 2, .12]].map(([p, x, min]) => p >= min ? `<text x="${x.toFixed(1)}" y="84" font-size="12" font-weight="700" fill="#fff" text-anchor="middle">${Math.round(p * 100)}%</text>` : '').join('')}
      ${b ? PAWN(PARTY[KMT][1], 20, 88, 50) : ''}${g ? PAWN(PARTY[DPP][1], 300, 88, 50) : ''}${v > .03 ? PAWN(partyOf(third.c)[1], mid, 64, tall) : ''}
      ${v > .03 || BIG.includes(top) ? `<path d="M${(cx - 10).toFixed(1)} ${cy.toFixed(1)}l-2-12 7 5 5-9 5 9 7-5-2 12z" fill="#ffd23f" stroke="#10151c" stroke-width="2" stroke-linejoin="round"/>` : ''}</svg>`;
  }

  function voteBlock(r, key) {
    const e = elections[key], t = result(r, key);
    if (!t) return `<h4>${esc(e.name)}</h4>无资料`;
    return `<h4>${esc(e.name)}（${r.h3 && !e.coarse ? '约 ' : ''}${fmt(Math.round(t.total))} 票${pollOf(r, key) == null ? '' : ` · ${r.h3 ? '所在乡镇' : ''}投票率 ${(pollOf(r, key) * 100).toFixed(1)}%`}）</h4>` + rope(t) + t.rows.filter((v, i) => i < 3 || v === thirdOf(t) && v.share > .03).map(v =>
        `<div class="v"><span>${dot(v.c)}${esc(v.c.name)}${v.c.sum ? `（${partyOf(v.c)[0]}）` : ''}${v.c.won ? ' <span class="note">当选</span>' : ''}</span><span>${(v.share * 100).toFixed(1)}%</span></div>`).join('')
      + (thirdOf(t)?.share > .03 ? '<div class="note">站中间的人只是位置，不代表立场居中</div>' : '')
      + (e.notes[r.county] ? `<div class="note">⚠ ${esc(e.notes[r.county])}</div>` : '')
      + (r.h3 && e.coarse ? '<div class="note">历届资料只到乡镇，这是所在乡镇的结果</div>' : '')
      + (e.note ? `<div class="note">${esc(e.note)}</div>` : '');
  }

  // ---------- 历届得票率折线：点某一年就切换到那一届 ----------
  const BIG = ['民主進步黨', '中國國民黨'];
  function chart(r, kind, w) {
    const list = series(kind), H = 86, L = 4, R = 30, T = 8, B = 16, span = [list[0].year, list.at(-1).year];
    const x = y => L + (y - span[0]) / (span[1] - span[0]) * (w - L - R), max = 0.8, y = v => T + (1 - Math.min(v, max) / max) * (H - T - B);
    const lines = BIG.map(p => {
      const pts = list.map(e => [x(e.year), shareOf(r, e.key, p)]);
      let d = '', pen = 'M';
      for (const [a, v] of pts) { if (v == null) { pen = 'M'; continue; } d += `${pen}${a.toFixed(1)} ${y(v).toFixed(1)}`; pen = 'L'; }
      return { p, pts, d, last: pts.at(-1)[1] };
    });
    const ends = lines.filter(l => l.last != null).map(l => ({ l, y: y(l.last) })).sort((a, b) => a.y - b.y);
    if (ends.length === 2 && ends[1].y - ends[0].y < 12) { const m = (ends[0].y + ends[1].y) / 2; ends[0].y = m - 6; ends[1].y = m + 6; }
    const now = elections[state.election];
    return `<div class="chart"><div class="key">${BIG.map(p => `<span><i style="background:${PARTY[p][1]}"></i>${PARTY[p][0]}</span>`).join('')}<span class="note">${KIND[kind]}历届得票率</span></div>
      <svg viewBox="0 0 ${w} ${H}" width="${w}" height="${H}" role="group" aria-label="${KIND[kind]}历届得票率">
      <path d="M${L} ${y(.5)}H${w - R}" class="grid" stroke-dasharray="2 3"/><path d="M${L} ${y(0)}H${w - R}" class="grid"/><text x="${L}" y="${y(.5) - 2}">50%</text>
      ${now.kind === kind ? `<path d="M${x(now.year)} ${T}V${y(0)}" class="now"/>` : ''}
      ${lines.map(l => `<path d="${l.d}" fill="none" stroke="${PARTY[l.p][1]}" stroke-width="2" stroke-linejoin="round"/>${l.pts.map(([a, v], i) => v == null ? '' :
        `<circle cx="${a}" cy="${y(v)}" r="${list[i] === now ? 4.5 : 3}" fill="${PARTY[l.p][1]}"/>`).join('')}`).join('')}
      ${ends.map(e => `<text x="${w - R + 6}" y="${e.y + 4}" class="end">${Math.round(e.l.last * 100)}%</text>`).join('')}
      ${list.map((e, i) => i % 2 && list.length > 8 ? '' : `<text x="${x(e.year)}" y="${H - 3}" text-anchor="${i ? i === list.length - 1 ? 'end' : 'middle' : 'start'}">${w > 230 ? e.year : String(e.year).slice(2)}</text>`).join('')}
      ${list.map((e, i) => { const a = i ? (x(list[i - 1].year) + x(e.year)) / 2 : 0, b = i < list.length - 1 ? (x(e.year) + x(list[i + 1].year)) / 2 : w;
        const say = BIG.map(p => [p, shareOf(r, e.key, p)]).map(([p, v]) => `${PARTY[p][0]} ${v == null ? '没有候选人' : (v * 100).toFixed(1) + '%'}`);
        return `<rect x="${a}" y="0" width="${b - a}" height="${H}" tabindex="0" role="button" data-pick="${e.key}" data-say="${esc([e.name, ...say].join('|'))}" aria-label="${esc([e.name, ...say].join('，'))}"/>`; }).join('')}
      </svg></div>`;
  }
  // 投票率历届折线；选中一区时加一条全台对照线
  function pollChart(r, kind, w, on) {
    const list = pollSeries(kind), H = 86, L = 4, R = 30, T = 8, B = 16, t0 = Date.parse(list[0].date), t1 = Date.parse(list.at(-1).date);
    const X = list.map(p => L + (Date.parse(p.date) - t0) / (t1 - t0) * (w - L - R)), y = v => T + (1 - v) * (H - T - B);
    const lines = [...(r ? [['全台', '#8b96a5', list.map(p => pollOf(null, p.key))]] : []), [r ? r.town || r.county : '全台', '#e274ab', list.map(p => pollOf(r, p.key))]];
    const pc = v => v == null ? '无资料' : (v * 100).toFixed(1) + '%';
    let lastTick = -99;
    return `<div class="chart"><div class="key">${lines.map(l => `<span><i style="background:${l[1]}"></i>${esc(l[0])}</span>`).join('')}<span class="note">${POLL[kind]}历次投票率</span></div>
      <svg viewBox="0 0 ${w} ${H}" width="${w}" height="${H}" role="group" aria-label="${POLL[kind]}历次投票率">
      <path d="M${L} ${y(.5)}H${w - R}" class="grid" stroke-dasharray="2 3"/><path d="M${L} ${y(0)}H${w - R}" class="grid"/><text x="${L}" y="${y(.5) - 2}">50%</text>
      ${lines.map(l => { const pts = l[2].map((v, i) => v == null ? null : [X[i], y(v)]).filter(Boolean); return `<path d="M${pts.map(p => p.map(n => n.toFixed(1)).join(' ')).join('L')}" fill="none" stroke="${l[1]}" stroke-width="2" stroke-linejoin="round"/>`
        + l[2].map((v, i) => v == null ? '' : `<circle cx="${X[i]}" cy="${y(v)}" r="${list[i].key === on ? 4.5 : 3}" fill="${l[1]}"/>`).join(''); }).join('')}
      ${(v => v == null ? '' : `<text x="${w - R + 6}" y="${y(v) + 4}" class="end">${Math.round(v * 100)}%</text>`)(lines.at(-1)[2].at(-1))}
      ${list.map((p, i) => { if (X[i] - lastTick < 22) return ''; lastTick = X[i]; return `<text x="${X[i]}" y="${H - 3}" text-anchor="${i ? 'middle' : 'start'}">${String(p.year).slice(2)}</text>`; }).join('')}
      ${list.map((p, i) => { const a = i ? (X[i - 1] + X[i]) / 2 : 0, b = i < list.length - 1 ? (X[i] + X[i + 1]) / 2 : w, say = [p.name, ...lines.map(l => `${l[0]} ${pc(l[2][i])}`)];
        return `<rect x="${a}" y="0" width="${b - a}" height="${H}" tabindex="0" role="button" data-pick="${p.key}" data-say="${esc(say.join('|'))}" aria-label="${esc(say.join('，'))}"/>`; }).join('')}
      </svg></div>`;
  }
  let turnOpen = false;   // 换场次时维持展开
  function pollBlock(r) {
    const p = state.layer === 'ref' ? polls.find(q => q.kind === 'ref' && q.date === cases[state.ref].date) : pollBy[state.election];
    const v = areaOf(r).poll[p.key], pc = x => x == null ? '–' : (x * 100).toFixed(1) + '%', mine = pollOf(r, p.key), all = pollOf(null, p.key);
    return `<details class="turn"${turnOpen ? ' open' : ''}><summary>投票率 ${mine == null ? '无资料' : `${pc(mine)}，${mine >= all ? '高' : '低'}于全台 ${Math.abs((mine - all) * 100).toFixed(1)} 点`}</summary>${mine == null ? '' : `
      <div class="note">${fmt(v[0])} 人投票，选举人 ${fmt(v[1])} 人${r.h3 ? '（所在乡镇）' : ''}</div>`}${pollChart(areaOf(r), p.kind, 252, p.key)}${p.note ? `<div class="note">${esc(p.note)}</div>` : ''}
      <div class="note">离岛和山区偏低，部分是户籍在当地、人住外地</div><table><tr><th></th><th>本区</th><th>全台</th></tr>${[...polls].sort((a, b) => a.date < b.date ? 1 : -1).map(q =>
        `<tr><td>${esc(q.name)}</td><td>${pc(pollOf(r, q.key))}</td><td>${pc(pollOf(null, q.key))}</td></tr>`).join('')}</table></details>`;
  }
  const yesBar = v => `<div class="meter" style="background:${NO}"><i style="width:${v * 100}%;background:${YES}"></i></div>`;
  function refBlock(r) {
    const c = cases[state.ref], v = yesOf(r, c.key), all = yesOf(null, c.key), g = residual(r, c.key), pc = x => x == null ? '–' : (x * 100).toFixed(1) + '%';
    return `<h4>${c.year} 公投 · ${esc(c.name)}</h4>` + (v == null ? '无资料' : `<div class="v"><span><i class="dot" style="background:${YES}"></i>同意 ${pc(v)}</span><span>不同意 ${pc(1 - v)}<i class="dot after" style="background:${NO}"></i></span></div>${yesBar(v)}
      <div class="note">全台同意 ${pc(all)} · 本区投票率 ${pc(pollOf(r, c.key))}</div>`
      + (g ? `<div class="note">按这里的政党票推估 ${pc(g.guess)}，实际${Math.abs(g.d) < .01 ? '几乎相同' : `${g.d > 0 ? '多' : '少'} ${Math.abs(g.d * 100).toFixed(1)} 点`}</div>` : ''))
      + `<details><summary>全部 ${ballots.cases.length} 案的同意率</summary><table><tr><th></th><th>本区</th><th>全台</th></tr>${[...ballots.cases].reverse().map(q =>
        `<tr><td>${q.date.slice(0, 4)} ${esc(q.name)}</td><td>${pc(yesOf(r, q.key))}</td><td>${pc(yesOf(null, q.key))}</td></tr>`).join('')}</table></details>`;
  }
  // 公投箭头的图例：中线是按政党票推估的同意率；推估方法和假设写清楚，再列落差最大的区
  function refPullKey(c, u) {
    const f = fitOf(c.key), list = records(u).map(r => ({ r, p: kitOf(u).get(r.id)?.pull })).filter(x => x.p && (u === 'county' || x.r.ref[c.key][0] + x.r.ref[c.key][1] >= 2000)).sort((a, b) => b.p.move - a.p.move);
    const t = (x, y, s, a = 'middle', k = '#a3adba') => `<text x="${x}" y="${y}" text-anchor="${a}" fill="${k}" font-size="12">${s}</text>`;
    const row = x => `<button data-go="${esc(x.r.id)}">${esc(nameOf(x.r))} ${pullSay(x.p.move, true)}</button>`, flips = list.filter(x => x.p.flip).length;
    return `<svg class="pullkey" viewBox="0 0 230 120" role="img" aria-label="公投箭头：中线是按政党票推估的同意率，箭头指向实际">
      ${pullArt({ move: 9, flip: false, ref: true }, true).replace(/width="198" height="126"/, 'x="16" y="14" width="198" height="126"')}
      ${t(37, 18, '← 往同意', 'start', YES)}${t(193, 18, '往不同意 →', 'end', NO)}${t(115, 114, '中线 = 按政党票推估', 'middle', '#eef1f5')}</svg>
      <div class="note keep">推估：用${esc(elections[c.ref].name)}各区的民进党得票率，按票数加权画一条直线，推出各区「如果跟着政党走」的同意率。箭头 = 实际比推估往哪边多几点；发黄光 = 推估和实际一边过半、一边没过半。只看得出地区差异，不代表个人怎么投</div>
      <div class="note keep">各区差异有 <b>${Math.round(f.r2 * 100)}%</b> 能用民进党得票率解释（${f.r2 < 0.05 ? '几乎和党派无关' : f.slope > 0 ? '民进党越强，同意越多' : '民进党越强，同意越少'}）${flips ? `；${flips} ${u === 'county' ? '个县市' : '区'}过不过半和推估相反` : ''}</div>
      <div class="flip"><details><summary>落差最大的${u === 'county' ? '县市' : '区'}</summary>${[...list.slice(0, 5), ...list.slice(-5)].map(row).join('')}</details></div>`;
  }
  function refLegend(units, u, unitName) {
    const c = cases[state.ref], v = national.ref[c.key], p = national.poll[c.key], pc = x => (x * 100).toFixed(1) + '%', yes = yesOf(null, c.key);
    const years = [...new Set(ballots.cases.map(x => +x.date.slice(0, 4)))];
    const head = units + seg('kind-of', Object.entries(POLL), 'ref') + `<div class="chips">${years.map(y => `<button data-refyear="${y}" aria-pressed="${y === c.year}">${y}</button>`).join('')}</div>
      <select data-choose="ref" aria-label="公投案">${years.toReversed().map(y => `<optgroup label="${y}">${ballots.cases.filter(x => x.date.startsWith(y)).map(x =>
        `<option value="${x.key}" ${x === ballots.cases.find(z => z.key === c.key) ? 'selected' : ''}>${y} ${esc(x.name)}</option>`).join('')}</optgroup>`).join('')}</select>`;
    const foot = `<div class="tokens"><div class="note keep">地图上叠什么</div>${seg('token', [['pull', '箭头'], ['', '事件'], ['mark', '标志']], state.token in KEY_OF ? state.token : state.token || '')}${state.token === 'pull' ? refPullKey(c, u) : ''}</div>${standingKey(u)}<div class="note opt"><b>${c.passed ? '✓ 通过' : '✗ 没通过'}</b>：投票率 ${pc(p[0] / p[1])}，同意票占选举人 ${pc(v[0] / p[1])}。${esc(c.rule)}</div>
      <details class="note"><summary>官方题目（${esc(c.no)}）</summary>${esc(c.topic)}</details>`;
    const most = records(u).filter(r => yesOf(r, c.key) > .5).length, n = records(u).filter(r => yesOf(r, c.key) != null).length;
    return head + `<div class="line"><span><u style="background:${YES}"></u>同意</span><b>${pc(yes)}</b></div><div class="note keep">${esc(c.yes)}</div>
      <div class="line"><span><u style="background:${NO}"></u>不同意</span><b>${pc(1 - yes)}</b></div><div class="note keep">${esc(c.against)}</div>`
      + bar([[NO, .35], [NO, .18], [NO, 0], [YES, .18], [YES, .35]].map(([k, m]) => `rgb(${shade(k, m, .35, .1)})`)) + ends('同意 ≤15%', '同意 ≥85%')
      + `<div class="note">${most} ${unitName}同意过半，${n - most} 个没有</div>` + foot;
  }
  function bindChart(box) {
    box.querySelectorAll('[data-pick], rect[data-say]').forEach(b => {
      const pick = () => { $('tip').style.display = 'none'; if (b.dataset.event) return b.dispatchEvent(new Event('click')); if (!b.dataset.pick) return; show(b.dataset.pick); };
      if (b.dataset.event) b.addEventListener('click', () => { $('tip').style.display = 'none'; });
      else b.onclick = pick;
      b.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(); } };
      b.onmousemove = e => {
        const [name, ...say] = b.dataset.say.split('|'), tip = $('tip');
        tip.innerHTML = `<h3>${esc(name)}</h3>${say.map(v => `<div>${esc(v)}</div>`).join('')}${b.dataset.event ? '<div class="note">点一下看这件事</div>' : b.dataset.pick ? '<div class="note">点一下切换到这一届</div>' : ''}`;
        tip.style.display = 'block';
        tip.style.left = Math.max(4, Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 8)) + 'px';
        tip.style.top = Math.max(4, Math.min(e.clientY + 14, innerHeight - tip.offsetHeight - 8)) + 'px';
      };
      b.onmouseleave = () => { $('tip').style.display = 'none'; };
    });
  }
  // 选中一地后：目前这场的得票、历届走势、完整数字
  function votes(r) {
    const { kind } = elections[state.election], pct = v => v == null ? '–' : (v * 100).toFixed(1);
    const rows = Object.values(elections).filter(e => result(r, e.key)).reverse().map(e =>
      `<tr><td>${esc(e.name)}</td>${BIG.map(p => `<td>${pct(shareOf(r, e.key, p))}</td>`).join('')}<td>${dot(result(r, e.key).rows[0].c)}${esc(result(r, e.key).rows[0].c.name.slice(0, 4))}</td></tr>`).join('');
    return voteBlock(r, state.election) + chart(r, kind, 252)
      + `<details><summary>全部 ${Object.keys(elections).length} 场的数字</summary><table><tr><th></th><th>民进党</th><th>国民党</th><th>最高票</th></tr>${rows}</table></details>`;
  }

  // 各年龄段占 20 岁以上的比例，本区和全台并排；出生年份按当时的年龄推
  function ageBlock(r) {
    const at = agesFor(state.election);
    if (!at) return '';
    const v = areaOf(r).ages[at], all = allAges[at], year = +ages.months[at].slice(0, 4), pc = x => (x * 100).toFixed(1) + '%';
    const steps = [20, 30, 40, 50, 60, 70].map(a => { const to = a === 70 ? 200 : a + 10; return { a, to, me: people(v, a, to) / people(v, 20), tw: people(all, a, to) / people(all, 20) }; });
    const top = Math.max(...steps.flatMap(b => [b.me, b.tw]));
    return `<details><summary>各年龄段和出生年（${year} 年）</summary><div class="ages"><div class="note"><b>岁</b><p>▍全台　占 20 岁以上的比例</p><u>出生年</u></div>${steps.map(b => `<div><b>${b.a === 70 ? '70+' : `${b.a}–${b.a + 9}`}</b><p><i style="width:${b.me / top * 100}%"></i><s style="left:${b.tw / top * 100}%"></s></p><em>${pc(b.me)}</em><u>${b.a === 70 ? `≤${year - 70}` : `${year - b.a - 9}–${String(year - b.a).slice(2)}`}</u></div>`).join('')}</div></details>`;
  }
  // 把乡镇按年轻人比例由低到高排，切成票数相等的五组，看各党在每组的得票率
  function ageVote(key) {
    const e = elections[key], list = [...towns.values()].filter(t => t.votes[key]).map(t => {
      const by = {}; let all = 0;
      for (const [i, n] of t.votes[key]) { by[e.candidates[i].party] = (by[e.candidates[i].party] || 0) + n; all += n; }
      return { y: youthOf(t.ages[key]), by, all };
    }).sort((a, b) => a.y - b.y);
    const total = list.reduce((a, t) => a + t.all, 0), groups = Array.from({ length: 5 }, () => ({ all: 0, by: {} }));
    let run = 0;
    for (const t of list) {
      run += t.all;
      const g = groups[Math.min(4, Math.floor(run / total * 5))];
      g.all += t.all;
      for (const [p, n] of Object.entries(t.by)) g.by[p] = (g.by[p] || 0) + n;
    }
    // 相关系数：年轻人比例和该党得票率，每个乡镇算一个点
    const corr = p => {
      const x = list.map(t => t.y), z = list.map(t => (t.by[p] || 0) / t.all), mean = v => v.reduce((a, b) => a + b) / v.length, mx = mean(x), mz = mean(z);
      const dot = (a, ma, b, mb) => a.reduce((sum, v, i) => sum + (v - ma) * (b[i] - mb), 0);
      return dot(x, mx, z, mz) / Math.sqrt(dot(x, mx, x, mx) * dot(z, mz, z, mz));
    };
    const parties = ['民主進步黨', '中國國民黨', ...(e.kind === 'president' && e.year >= 2024 ? ['台灣民眾黨'] : [])];
    return parties.map(p => ({ p, name: PARTY[p][0], color: PARTY[p][1], v: groups.map(g => (g.by[p] || 0) / g.all), r: corr(p) }));
  }
  function youthVote(at) {
    const pc = x => (x * 100).toFixed(1) + '%', lines = ageVote(at), w = 190, H = 96, L = 4, R = 32, T = 8, B = 16, x = i => L + i / 4 * (w - L - R), y = v => T + (1 - v / .65) * (H - T - B);
    const best = lines.reduce((a, b) => Math.abs(b.r) > Math.abs(a.r) ? b : a), ends5 = lines.map(l => ({ l, y: y(l.v[4]) })).sort((a, b) => a.y - b.y);
    ends5.forEach((q, i) => { if (i) q.y = Math.max(q.y, ends5[i - 1].y + 11); });
    return `<details class="youth opt"><summary>越年轻的区，投给谁？</summary>
      <div class="chart"><div class="key">${lines.map(l => `<span><i style="background:${l.color}"></i>${l.name}</span>`).join('')}<span class="note">${esc(elections[at].name)}</span></div>
      <svg viewBox="0 0 ${w} ${H}" width="${w}" height="${H}" role="img" aria-label="${esc(lines.map(l => `${l.name}从${pc(l.v[0])}到${pc(l.v[4])}`).join('，'))}"><path d="M${L} ${y(.5)}H${w - R}" class="grid" stroke-dasharray="2 3"/><path d="M${L} ${y(0)}H${w - R}" class="grid"/><text x="${L}" y="${y(.5) - 2}">50%</text>
      ${lines.map(l => `<path d="M${l.v.map((v, i) => `${x(i)} ${y(v).toFixed(1)}`).join('L')}" fill="none" stroke="${l.color}" stroke-width="2"/>${l.v.map((v, i) => `<circle cx="${x(i)}" cy="${y(v)}" r="3" fill="${l.color}"/>`).join('')}`).join('')}
      ${ends5.map(q => `<text class="end" x="${w - R + 6}" y="${q.y + 4}">${Math.round(q.l.v[4] * 100)}%</text>`).join('')}
      <text x="${L}" y="${H - 3}">年轻人少</text><text x="${w - R}" y="${H - 3}" text-anchor="end">年轻人多</text>
      ${[0, 1, 2, 3, 4].map(i => { const say = [`第 ${i + 1} 组（共 5 组，越后越年轻）`, ...lines.map(l => `${l.name} ${pc(l.v[i])}`)]; return `<rect x="${x(i) - 19}" y="0" width="38" height="${H}" tabindex="0" data-say="${esc(say.join('|'))}" aria-label="${esc(say.join('，'))}"/>`; }).join('')}</svg></div>
      <div class="note">${Math.abs(best.r) >= .4 ? `${best.name}和年轻人比例的关系最明显（相关 ${best.r > 0 ? '+' : '−'}${Math.abs(best.r).toFixed(2)}）` : '各党都和年轻人比例关系不大'}。这是比较各区，不是每个年轻人怎么投</div>
      <button class="go" data-relay>年轻人每次投向谁 →</button></details>`;
  }
  function economy(r) {
    if (r.income == null) return '<h4>经济</h4>无资料';
    const all = districts.income_all, diff = Math.round((r.income / all - 1) * 100);
    const c = counties.get(r.county), rank = r.rank ? `<div class="note">全台第 ${r.rank} / ${r.town ? towns.size : counties.size} 名</div>` : '';
    return `<h4>经济：每户申报所得中位数</h4><div class="v"><span class="big">${fmt(r.income)} 千元</span><span>${diff >= 0 ? '高' : '低'}于全台 ${Math.abs(diff)}%</span></div>${rank}
      <div class="note">${r.town ? `${esc(r.county)} ${fmt(c.income)} · ` : ''}全台 ${fmt(all)}（各区中位数加权平均）</div>
      <div class="note">2021 年居民申报的所得，不代表当地产值</div>`;
  }

  function card(html) {
    $('pin').style.display = html ? 'block' : 'none';
    if (phone.matches) {   // 卡片打开就切到「详情」；关掉时回到原来的面板
      if (html) Object.assign(dock, { tab: 'pin', open: true });
      else if (dock.tab === 'pin') dock.tab = $('events').classList.contains('closed') ? 'legend' : 'events';
      drawTabs();
    }
    if (!html) return;
    $('pin').innerHTML = '<button class="x" aria-label="关闭">✕</button>' + html;
    $('pin').scrollTop = 0;
    $('pin').firstChild.onclick = () => {
      if (state.tour) return endTour();
      if (!state.thread || state.pin) return select(null);
      const back = state.event && state.thread;   // 从支线里的一站退回支线总览
      state.thread = null;
      back ? openThread(back) : select(null);
    };
  }

  // 标识和事件不同时出现：选了标识就收起事件，看事件时先放下标识
  let resume = null;   // 打开事件面板前在看哪种标识，收起面板时换回来
  let lastKit = 'pull';   // 公投图上选「不叠加」后，回到选举图时用回原来的标识
  function showToken(k) {
    if (k === 'off') k = lastKit;
    if (k in KEY_OF) lastKit = k;
    state.token = k || null;
    resume = null;
    if (k && (state.event || state.thread)) { state.event = state.thread = null; card(null); }
    if (k || !phone.matches) $('events').classList.toggle('closed', !!k);
    drawEvents();
    update();
  }
  function showEvents() {
    if (!state.token) return;
    state.token = null;
    drawLegend();
  }
  const bindTokens = box => {
    if (box === $('legend')) bindChart(box);
    box.querySelectorAll('[data-relay]').forEach(b => b.onclick = () => { state.thread = null; openThread('all'); });
    box.querySelectorAll('[data-token]').forEach(b => b.onclick = () => showToken(b.dataset.token));
    box.querySelectorAll('[data-go]').forEach(b => b.onclick = () => { const r = towns.get(b.dataset.go) || counties.get(b.dataset.go); select(r); map.fitBounds(boundsOf(outline(counties.get(r.county)).flat()), roomy({ maxZoom: 10.5 })); });
  };
  // 点一地时回溯：这里发生过的事，新的在前；多的收起来
  function pastBlock(r) {
    const list = eventsIn(r), item = e => `<li><button data-event="${e.id}"><span>${e.year}</span><span class="t">${typeIcon(e.type)}${esc(e.title)}</span></button></li>`;
    if (!list.length) return '';
    return `<h4>这里发生过的事（${list.length}）</h4><ul class="pick">${list.slice(0, 4).map(item).join('')}</ul>`
      + (list.length > 4 ? `<details class="past"><summary>更早的 ${list.length - 4} 件</summary><ul class="pick">${list.slice(4).map(item).join('')}</ul></details>` : '');
  }
  function select(r) {
    state.pin = r;
    state.event = null;
    if (r) $('events').classList.add('closed');
    card(r && `<h3>${esc(nameOf(r))}${r.h3 ? ' <span class="note">单格</span>' : ''}</h3>`
      + (r.city ? `<div class="city">★ 城市：${esc(r.city)}</div>` : '')
      + `<details class="note land"><summary>${fmt(r.pop)} 人 · 面积和地形</summary>${fmt(r.area, ' km²', 1)}${r.terrain ? ` · ${TERRAIN[r.terrain][0]} · 海拔 ${fmt(r.elev, ' m')} · 坡度 ${fmt(r.slope, '°', 1)}` : ''}</details>`
      + pastBlock(r)
      + (state.layer === 'ref' ? refBlock(r) + pollBlock(r) + votes(r) : kitBlock(r) + ageBlock(r) + votes(r) + pollBlock(r) + economy(r)));
    if (r) bindEvents($('pin'), true);
    if (r) $('pin').querySelector('.turn').ontoggle = e => { turnOpen = e.target.open; };
    bindTokens($('pin'));
    bindChart($('pin'));
    drawEvents();
    render();
    frameCounty(r);
  }

  // 点一个区时把整个县市放进画面；关掉时回到全台（中途自己动过地图就不回）
  let zoomedIn = false;
  map.on('movestart', e => { if (e.originalEvent) zoomedIn = false; });
  function frameCounty(r) {
    if (!r) {
      if (zoomedIn) goHome();
      zoomedIn = false;
    } else if (unit() !== 'county') {
      const box = boundsOf(outline(counties.get(r.county)).flat()), fit = roomy({ maxZoom: 10.5 });
      if (map.getZoom() < map.cameraForBounds(box, fit).zoom - 0.3) { map.fitBounds(box, fit); zoomedIn = true; }
    }
  }

  function openEvent(e, fly = true) {
    state.event = e;
    state.pin = null;
    showEvents();
    card(`<h3>${esc(e.title)}</h3><div class="note">${esc(e.date)} · ${esc(eraName[e.era])}</div>
      <p>${esc(e.text)}</p>`
      + (e.roles ? `<h4>在这条脉络里</h4>${history.threads.filter(t => t.id in e.roles).map(t => `<div class="role"><i style="background:${PARTY[t.party][1]}"></i>${esc(t.name)}：${esc(e.roles[t.id])}</div>`).join('')}` : '')
      + (e.vote && !state.tour ? `<button class="go" data-vote>在地图上看这场选举${e.since ? '的变化' : '的得票'}</button>` : '')
      + (e.ref && !state.tour ? `<button class="go" data-ref>在地图上看公投：${esc(cases[e.ref].name)}</button>` : '')
      + (e.disputed ? `<h4>说法不一</h4><div class="note">${esc(e.disputed)}</div>` : '')
      + `<h4>地点</h4>${e.places.map(p => `<div>${esc(p.name)}${p.approx ? ' <span class="note">大致位置</span>' : ''}</div>`).join('')}
      <h4>出处</h4>${e.sources.map(s => `<div><a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.name)}</a></div>`).join('')}`);
    const go = $('pin').querySelector('[data-vote]');
    if (go) go.onclick = () => {
      Object.assign(state, { layer: 'election', election: e.vote, since: e.since || 'last' }, e.since ? { token: 'pull' } : {});
      update();
      goHome();
    };
    const toRef = $('pin').querySelector('[data-ref]');
    if (toRef) toRef.onclick = () => {
      Object.assign(state, { layer: 'ref', ref: e.ref });
      update();
      goHome();
    };
    drawEvents();
    if (fly) {
      map.fitBounds(boundsOf(e.places.map(p => [p.lng, p.lat])), roomy({ maxZoom: 10 }));
    }
    render();
  }

  // 打开事件面板就换成看事件，收起时换回原来的标识
  function toggleEvents(open) {
    $('events').classList.toggle('closed', !open);
    if (open && state.token) { resume = state.token; showEvents(); render(); }
    else if (!open && resume && !state.event && !state.thread) { state.token = resume; resume = null; drawLegend(); render(); }
    drawEvents();
  }

  // ---------- 窄屏的下方抽屉：图例、事件、详情三页，一次只开一页 ----------
  const isOpen = () => !$('events').classList.contains('closed'), pinned = () => $('pin').style.display === 'block';
  const dock = createDock(phone, {
    tabs: () => [['legend', legendTitle()], ['events', `历史事件（${shownEvents().length}）`], ...pinned() ? [['pin', '详情']] : []],
    settle: d => {
      if (d.tab === 'events' && !isOpen()) d.tab = pinned() ? 'pin' : 'legend';
      if (d.tab === 'pin' && !pinned()) d.tab = isOpen() ? 'events' : 'legend';
    },
    // 换到「历史事件」就打开事件面板，从它回到图例就收起
    pick: (k, was) => k === 'events' && !isOpen() ? (toggleEvents(true), true) : was === 'events' && k === 'legend' && isOpen() ? (toggleEvents(false), true) : false
  });
  const drawTabs = dock.draw;
  phone.addEventListener('change', () => { drawEvents(); drawLegend(); goHome(0); });

  const leaveThread = () => { if (state.thread) { state.thread = null; card(null); } };
  function drawEvents() {
    const box = $('events'), list = shownEvents(), top = box.querySelector('ol')?.scrollTop || 0;
    const eras = [{ id: 'all', name: '全部' }, ...history.eras, { id: 'none', name: '隐藏' }];
    box.innerHTML = `<button aria-expanded="${!box.classList.contains('closed')}"><span>历史事件（${list.length}）</span><span>${box.classList.contains('closed') ? '▸' : '▾'}</span></button>
      ${state.tour ? '' : `<button class="ride">🚂 ${state.thread ? '坐火车看这条支线' : '坐火车看时间线'}</button>`}
      <div class="body"><div class="eras">${eras.map(e => `<button data-era="${e.id}" aria-pressed="${!state.thread && e.id === state.era}">${esc(e.name)}</button>`).join('')}</div>
      <div class="eras">${history.types.map(t => `<button data-type="${t.id}" aria-pressed="${!state.thread && t.id === state.type}">${typeIcon(t.id)}${esc(t.name)}</button>`).join('')}</div>
      <div class="eras">${[{ id: 'all', name: '三股热潮' }, ...history.threads].map(t => `<button data-thread="${t.id}" aria-pressed="${t.id === state.thread}">${t.party ? `<i style="background:${PARTY[t.party][1]}"></i>` : ''}${esc(t.name)}</button>`).join('')}</div>
      <ol>${list.map(e => `<li><button data-event="${e.id}" aria-current="${e === state.event}"><span>${e.year}</span><span class="t">${typeIcon(e.type)}${esc(e.title)}</span></button></li>`).join('')}</ol></div>`;
    box.firstChild.onclick = () => toggleEvents(box.classList.contains('closed'));
    box.querySelectorAll('[data-era]').forEach(b => b.onclick = () => { leaveThread(); state.era = b.dataset.era; drawEvents(); render(); });
    box.querySelectorAll('[data-type]').forEach(b => b.onclick = () => {
      leaveThread();
      state.type = state.type === b.dataset.type ? null : b.dataset.type;
      if (state.era === 'none') state.era = 'all';
      drawEvents();
      render();
    });
    box.querySelectorAll('[data-thread]').forEach(b => b.onclick = () => openThread(b.dataset.thread));
    bindEvents(box, true);
    if (!state.tour) box.querySelector('.ride').onclick = startTour;
    box.querySelector('ol').scrollTop = top;
    drawTabs();
  }

  // ---------- 图例 ----------
  const bar = stops => `<div class="bar" style="background:linear-gradient(90deg,${stops})"></div>`;
  const ends = (a, b) => `<div class="row note" style="justify-content:space-between"><span>${a}</span><span>${b}</span></div>`;
  const seg = (attr, items, on) => `<div class="seg">${items.map(([k, v]) => `<button data-${attr}="${k}" aria-pressed="${k === on}">${esc(v)}</button>`).join('')}</div>`;
  const UNITS = [['town', '乡镇市区'], ['county', '县市'], ['hex', '格子']];

  function electionLegend(units, u, unitName) {
    const e = elections[state.election], all = Object.values(elections);
    const options = (on, skip) => Object.entries(KIND).map(([k, name]) => `<optgroup label="${name}">${series(k).filter(x => x.key !== skip).reverse().map(x =>
      `<option value="${x.key}" ${x.key === on ? 'selected' : ''}>${esc(x.name)}</option>`).join('')}</optgroup>`).join('');
    const tokens = tokenLegend(tokenUnit());
    const head = units + seg('kind-of', Object.entries(POLL), e.kind)
      + `<div class="chips">${series(e.kind).map(x => `<button data-election="${x.key}" aria-pressed="${x === e}">${x.year}</button>`).join('')}</div>
        <select class="phone" data-choose="election" aria-label="选举">${options(e.key)}</select>`;
    const foot = tokens + standingKey(tokenUnit()) + chart(null, e.kind, 190) + (e.note ? `<div class="note opt">${esc(e.note)}</div>` : '');
    const lead = new Map(), sum = new Map(), who = e.kind === 'president';
    const id = c => who ? c.name : partyOf(c)[0], look = new Map();
    for (const c of e.candidates) {
      look.set(id(c), look.get(id(c)) || [who ? `${c.name}` : partyOf(c)[0], partyOf(c)[1], who ? c.party : partyOf(c)[0]]);
      sum.set(id(c), (sum.get(id(c)) || 0) + c.votes);
    }
    for (const x of records(u)) { const t = result(x, e.key); if (t) lead.set(id(t.rows[0].c), (lead.get(id(t.rows[0].c)) || 0) + 1); }
    const total = e.candidates.reduce((a, c) => a + c.votes, 0);
    const rows = [...sum].sort((a, b) => b[1] - a[1]).filter(([k, n]) => n / total >= 0.01 || lead.get(k));
    // 全台得票画成一条拔河绳；领先几个区留在旁边
    const rep = new Map(e.candidates.map(c => [id(c), c]).reverse()), national = { rows: [...sum].sort((a, b) => b[1] - a[1]).map(([k, n]) => ({ c: { ...rep.get(k), name: look.get(k)[0] }, share: n / total })) };
    return head + `<div class="note keep">全台得票</div>${rope(national)}<div class="line head"><span></span><i>领先</i></div>` + rows.map(([k, n]) =>
        `<div class="line" title="${esc(look.get(k)[2])}"><span><u style="background:${look.get(k)[1]}"></u>${esc(look.get(k)[0])}</span><i>${lead.get(k) || 0}</i></div>`).join('')
      + bar([0, .1, .2, .3, .4].map(m => `rgb(${shade(OTHER[1], m)})`)) + ends('势均力敌', '领先 ≥40 点')
      + foot;
  }

  function legend() {
    const u = unit(), unitName = { town: '个乡镇市区', county: '个县市', hex: '格' }[u];
    return state.layer === 'ref' ? refLegend(seg('unit', UNITS.slice(0, 2), u), u, unitName) : electionLegend(seg('unit', UNITS, state.unit), u, unitName);
  }

  const legendTitle = () => state.layer === 'election' ? `${elections[state.election].name} · ${TOKEN[state.token] || '事件'}` : `${cases[state.ref].year} 公投`;
  function drawLegend() {
    $('legend').innerHTML = legend() + `<div class="kinds"${marksOn() ? '' : ' hidden'}><span class="note">地图标志（放大后出现在格子里）</span>${kinds.map(k =>
      `<button data-kind="${k.id}" aria-pressed="${state.kinds.has(k.id)}" title="${esc(k.name)}" aria-label="${esc(k.name)}"><img src="${artUrl(k.art)}" alt=""><span>${esc(k.name)}</span></button>`).join('')}</div>`;
    document.querySelectorAll('#legend [data-kind]').forEach(b => b.onclick = () => {
      state.kinds.delete(b.dataset.kind) || state.kinds.add(b.dataset.kind);
      update();
    });
    for (const k of ['unit', 'election']) {
      document.querySelectorAll(`#legend [data-${k}]`).forEach(b => b.onclick = () => {
        if (k === 'unit') { state.pin = null; if (!state.event) card(null); }
        state[k] = b.dataset[k];
        update();
      });
    }
    document.querySelectorAll('#legend [data-kind-of]').forEach(b => b.onclick = () => {   // 换种类时留在最接近的年份
      const { year } = state.layer === 'ref' ? cases[state.ref] : elections[state.election], kind = b.dataset.kindOf;
      show((kind === 'ref' ? Object.values(cases) : series(kind)).reduce((a, x) => Math.abs(x.year - year) <= Math.abs(a.year - year) ? x : a).key);
    });
    document.querySelectorAll('#legend [data-refyear]').forEach(b => b.onclick = () => { state.ref = ballots.cases.find(c => c.date.startsWith(b.dataset.refyear)).key; update(); });
    document.querySelectorAll('#legend [data-since]').forEach(b => b.onclick = () => { state.since = b.dataset.since; update(); });
    document.querySelectorAll('#legend [data-choose]').forEach(b => b.onchange = () => { state[b.dataset.choose] = b.value; update(); });
    bindTokens($('legend'));
    drawTabs();
  }
  function update() {
    window.history.replaceState(null, '', '#' + state.layer);
    cache = new Map();
    drawLegend();
    if (state.pin) select(state.pin); else render();
  }
  let wasNear = near();
  map.on('zoomend', () => {
    if (near() !== wasNear) { wasNear = near(); if (tokensOn() && state.layer === 'election') document.querySelector('#legend .tokens').outerHTML = tokenLegend(tokenUnit()), bindTokens($('legend')); }
    render();
  });

  $('stat').textContent = `${counties.size} 县市 · ${towns.size} 乡镇市区 · ${fmt(districts.towns.reduce((a, t) => a + t.pop, 0))} 人（2021）`;
  $('credit').lastElementChild.innerHTML = Object.values(meta.sources).map(s =>
      `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.name)}</a>（${esc(s.version)}${s.credit ? '；' + esc(s.credit) : ''}）`).join('、')
    + '。政府资料依<a href="https://data.gov.tw/license" target="_blank" rel="noopener">政府資料開放授權條款第1版</a>使用。周边陆地轮廓：Natural Earth。历史事件与地图标志为人工整理，标志是示意插画，出处见各条目。';
  $('events').classList.add('closed');   // 先看标识，点开才看事件
  drawEvents();
  update();
  if (phone.matches) goHome(0);   // 抽屉填满内容后地图变矮，重新取景
  window.__civ = { map, overlay, hexes, state, groupMoves };
}

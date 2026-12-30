// 推演：几个群体在格子上占地，每回合按规则改变各格的归属；同一组设定跑很多次，看结果的分布。
// 只依赖格子的编号和连接，不碰地图和画面，所以可以在 Node 里测试。
// 内部用编号 0…N-1 和定长数组，几千格 × 几百回合 × 几十次也跑得动。

// 可复现的随机数（mulberry32）：同一个种子，结果完全一样
export function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = a + 0x6D2B79F5 >>> 0;
    let t = a;
    t = Math.imul(t ^ t >>> 15, t | 1);
    t ^= t + Math.imul(t ^ t >>> 7, t | 61);
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}

// 推演用的空间：ids 是格子编号，links(id) 给出相连的格子，可以是编号，或 [编号, 权重]（权重 < 1 表示远路，例如海路）
export function space(ids, links) {
  const index = new Map(ids.map((id, i) => [id, i])), off = new Int32Array(ids.length + 1), to = [], w = [];
  ids.forEach((id, i) => {
    for (const x of links(id)) {
      const [n, v] = Array.isArray(x) ? x : [x, 1];
      if (!index.has(n)) continue;
      to.push(index.get(n)); w.push(v);
    }
    off[i + 1] = to.length;
  });
  return { ids, index, N: ids.length, off, to: Int32Array.from(to), w: Float32Array.from(w) };
}

// 一次推演。
//   space：见上；groups：[{ id, ...规则要用的参数 }]，最多 8 个
//   rule(world)：一回合，改 world.owner（每格的群体序号，-1 表示没人）；init(world)：开局
//   turns：回合数；seed：随机种子；every：每隔几回合存一帧（0 = 不存）
// 返回 owner（最后的归属）、held（每格先后被哪些群体占过，位元）、counts（每回合各群体格数）、frames
export function simulate({ space: s, groups, rule, init, turns, seed = 1, every = 0 }) {
  const G = groups.length, world = { space: s, groups, G, owner: new Int8Array(s.N).fill(-1), held: new Uint8Array(s.N), turn: 0, rand: rng(seed), state: {} };
  init?.(world);
  const counts = [], frames = [];
  const look = () => {
    const n = new Int32Array(G), { owner, held } = world;
    for (let i = 0; i < s.N; i++) if (owner[i] >= 0) { n[owner[i]]++; held[i] |= 1 << owner[i]; }
    counts.push(n);
    if (every && world.turn % every === 0) frames.push(owner.slice());
  };
  look();
  for (world.turn = 1; world.turn <= turns; world.turn++) { rule(world); look(); }
  return { seed, owner: world.owner, held: world.held, counts, frames, state: world.state };
}

// 跑 runs 次（种子 seed, seed+1, …）
export const runMany = (runs, config, seed = 1) => Array.from({ length: runs }, (_, i) => simulate({ ...config, seed: seed + i }));

// 汇总：share[i*G+g] = 第 i 格在几成的推演里归群体 g；frame 指定看哪一帧（默认最后）
export function share(runs, G, frame = null) {
  const N = runs[0].owner.length, out = new Float32Array(N * G);
  for (const r of runs) {
    const owner = frame == null ? r.owner : r.frames[frame];
    for (let i = 0; i < N; i++) if (owner[i] >= 0) out[i * G + owner[i]] += 1 / runs.length;
  }
  return out;
}
// 每个群体在几次推演里最后占格最多（平手都算）
export function wins(runs, G) {
  const out = new Array(G).fill(0);
  for (const r of runs) {
    const last = r.counts.at(-1), top = Math.max(...last);
    if (top > 0) last.forEach((n, g) => { if (n === top) out[g]++; });
  }
  return out;
}
export const layers = held => { let n = 0; for (let b = held; b; b >>= 1) n += b & 1; return n; };

// 现成的规则：扩张。每回合，每个已出场的群体从边界向外伸手，按 grab 的机率拿下相邻一格；
// 拿别人已占的格子时，机率再乘上 fight。远路（权重 < 1）乘上权重，群体可用 far 换成自己的数值。
// 群体在 enter 回合之后才出场。同一格被几方同时拿时，按随机次序以最后一个为准，名单前后不影响结果。
export function spread(world) {
  const { space: { N, off, to, w }, groups, owner, rand, turn } = world, moves = [];
  for (let i = 0; i < N; i++) {
    const g = owner[i];
    if (g < 0) continue;
    const p = groups[g];
    if (turn < (p.enter ?? 0)) continue;
    for (let k = off[i]; k < off[i + 1]; k++) {
      const j = to[k], o = owner[j];
      if (o === g) continue;
      const road = w[k] < 1 && p.far != null ? p.far : w[k];
      if (rand() < (p.grab ?? 0.3) * road * (o < 0 ? 1 : p.fight ?? 0.5)) moves.push(j, g);
    }
  }
  for (let m = moves.length / 2 - 1; m > 0; m--) {
    const r = Math.floor(rand() * (m + 1));
    [moves[2 * m], moves[2 * r]] = [moves[2 * r], moves[2 * m]];
    [moves[2 * m + 1], moves[2 * r + 1]] = [moves[2 * r + 1], moves[2 * m + 1]];
  }
  for (let m = 0; m < moves.length; m += 2) owner[moves[m]] = moves[m + 1];
}

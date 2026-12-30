// 推演：几个群体在格子上占地，每回合按内容包给的规则改变各格的归属；同一组设定跑很多次，看结果的分布。
// 只依赖格子的编号和邻接，不碰地图和画面，所以可以在 Node 里测试。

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

// 一次推演。
//   cells: 格子编号；neighbors(id): 相邻格子
//   groups: [{ id, start: [起始格子], ...规则要用的参数 }]
//   rule(world): 改动 world.owner 的一回合；可以往 world.log 里记事
//   turns: 回合数；seed: 随机种子
// 返回每回合各群体的格数（counts）和最后的归属（owner：格子 → 群体 id 或 null）
export function simulate({ cells, neighbors, groups, rule, turns, seed = 1, init }) {
  const owner = new Map(cells.map(c => [c, null]));
  for (const g of groups) for (const c of g.start || []) owner.set(c, g.id);
  const world = { cells, neighbors, groups, owner, turn: 0, rand: rng(seed), log: [], state: {} };
  init?.(world);
  const counts = [tally(world)];
  for (world.turn = 1; world.turn <= turns; world.turn++) {
    rule(world);
    counts.push(tally(world));
  }
  return { seed, owner, counts, log: world.log, state: world.state };
}

const tally = ({ owner, groups }) => {
  const n = Object.fromEntries(groups.map(g => [g.id, 0]));
  for (const v of owner.values()) if (v != null) n[v]++;
  return n;
};

// 同一组设定跑 runs 次（种子 seed, seed+1, …），汇总：
//   share：每格在几成的推演里最后归哪个群体
//   wins：每个群体在几次推演里占格最多（平手都算）
//   final：每次推演最后各群体的格数
export function runMany(runs, config, seed = 1) {
  const all = Array.from({ length: runs }, (_, i) => simulate({ ...config, seed: seed + i }));
  const share = new Map(config.cells.map(c => [c, {}]));
  const wins = Object.fromEntries(config.groups.map(g => [g.id, 0]));
  for (const r of all) {
    for (const [c, g] of r.owner) if (g != null) share.get(c)[g] = (share.get(c)[g] || 0) + 1 / runs;
    const last = r.counts.at(-1), top = Math.max(...Object.values(last));
    for (const [g, n] of Object.entries(last)) if (n === top && top > 0) wins[g]++;
  }
  return { runs: all, share, wins, final: all.map(r => r.counts.at(-1)) };
}

// 现成的规则：扩张。每回合每个群体从边界向外伸手，按 grab（0–1）的机率拿下一格；
// 拿别人已占的格子时，机率再乘上 fight（0–1）。群体的参数写在 groups 里。
export const spread = world => {
  const { owner, neighbors, groups, rand } = world, moves = [];
  for (const g of groups) {
    for (const [c, o] of owner) {
      if (o !== g.id) continue;
      for (const n of neighbors(c)) {
        const held = owner.get(n);
        if (held === g.id) continue;
        if (rand() < (g.grab ?? 0.3) * (held == null ? 1 : g.fight ?? 0.5)) moves.push([n, g.id]);
      }
    }
  }
  // 同一格被几方同时拿时，以随机次序最后一个为准，避免名单前面的群体总是吃亏
  for (let i = moves.length - 1; i > 0; i--) { const j = Math.floor(rand() * (i + 1)); [moves[i], moves[j]] = [moves[j], moves[i]]; }
  for (const [c, g] of moves) owner.set(c, g);
};

"""村里人口按面积分摊到格子，并标出城市。

pop(hex) = Σ pop(vill) × vill_share(hex, vill)

村界里找不到的村里，如果所在乡镇有 01 补上的缺口地块，就放进那个地块；
否则（太小而被简化掉、或改制新设的里）按同一乡镇市区内其他村里的人口比例分摊。总数不变。
TODO：面积加权会把山区大村的人口摊到无人的高山上，之后可按海拔或土地利用修正。
"""
import h3
import geopandas as gpd
import pandas as pd

from common import OUT, RAW

CITY_TOP_N = 200   # 人口最多的 N 格（各格面积相近，等同于按密度排）
CITY_MIN_CLUSTER = 2


def village_units(codes):
    """返回每个村里的人口，以及它在村界里对应的地块（unit）；没有对应地块的 unit 为空。"""
    p = pd.read_csv(RAW / "D3_population" / "population.csv", dtype=str)
    p["pop"] = p["people_total"].astype("float64")
    p = p.groupby("district_code", as_index=False)["pop"].sum()
    gaps = {}
    for c in codes:
        if c[8:9] == "G":
            gaps.setdefault(c[:8], []).append(c)
    if any(len(v) > 1 for v in gaps.values()):
        raise SystemExit(f"同一乡镇有多个缺口，无法判断缺失的里在哪个：{gaps}")
    p["unit"] = [c if c in codes else gaps.get(c[:8], [None])[0] for c in p["district_code"]]
    return p


def unit_population(units, codes):
    pop = units.groupby("unit")["pop"].sum()
    miss = units[units["unit"].isna()]
    town = pop.index.to_series().str[:8]
    town_total = pop.groupby(town).sum()
    extra = miss["pop"].groupby(miss["district_code"].str[:8]).sum()
    lost = set(extra.index) - set(town_total.index[town_total > 0])
    if lost:
        raise SystemExit(f"这些乡镇在村界里完全找不到：{sorted(lost)}")
    pop = pop * (1 + town.map(extra).fillna(0) / town.map(town_total))
    in_gap = units[units["unit"].notna() & ~units["district_code"].isin(codes)]
    total = units["pop"].sum()
    print(f"  村界里缺 {len(in_gap) + len(miss)} 个村里：{len(in_gap)} 个（{in_gap['pop'].sum():,.0f} 人）放回缺口地块，"
          f"{len(miss)} 个（{miss['pop'].sum():,.0f} 人，{miss['pop'].sum() / total:.2%}）在乡镇内分摊")
    return pop


def city_name(town):
    """大安區 → 大安；東區 这类两个字的保留原样。"""
    return town[:-1] if len(town) > 2 else town


def mark_cities(pop, town):
    top = set(pop.nlargest(CITY_TOP_N).index)
    city, seen = {}, set()
    for c in top:
        if c in seen:
            continue
        cluster, stack = {c}, [c]
        while stack:
            for n in h3.grid_disk(stack.pop(), 1):
                if n in top and n not in cluster:
                    cluster.add(n)
                    stack.append(n)
        seen |= cluster
        if len(cluster) >= CITY_MIN_CLUSTER:
            city.update({x: city_name(town[x]) for x in cluster})
    return city


def main():
    w = pd.read_parquet(OUT / "hex_vill_weights.parquet")
    grid = gpd.read_parquet(OUT / "grid.parquet").set_index("h3")
    codes = set(w["VILLCODE"])
    units = village_units(codes)
    units.to_parquet(OUT / "village_units.parquet", index=False)
    vp = unit_population(units, codes)
    vp.rename("pop").rename_axis("VILLCODE").reset_index().to_parquet(OUT / "unit_pop.parquet", index=False)
    w["pop"] = w["VILLCODE"].map(vp) * w["vill_share"]
    pop = w.groupby("h3")["pop"].sum(min_count=1)
    out = pop.reset_index()
    out["city"] = out["h3"].map(mark_cities(pop, grid["TOWNNAME"]))
    out.to_parquet(OUT / "population.parquet", index=False)
    print(f"  合计 {pop.sum():,.0f} 人；城市格 {out['city'].notna().sum()} 个")


if __name__ == "__main__":
    main()

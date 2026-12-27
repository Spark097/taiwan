"""用 H3 铺满陆地，并输出 格子×村里 对照表 out/hex_vill_weights.parquet。

对照表字段：
  h3, VILLCODE
  area_m2     该村里归到这一格的陆地面积
  vill_share  area_m2 / 该村里总面积（每个村里加总 = 1，用来分摊人口、选票等总量）
  hex_share   area_m2 / 这一格归到的陆地总面积（每格加总 = 1，用来判定所属乡镇）

取舍规则：格心在陆地上、或陆地占比 >= 50% 的格子保留；其余海岸碎片格舍弃，
其中的陆地并入最近的保留格，所以总量守恒。附近没有保留格的小岛（陆地 >= 2%），保留陆地最多的那一格。
"""
import geopandas as gpd
import h3
import pandas as pd
import shapely

from common import EQUAL_AREA, H3_RES, OUT, hex_frame

MIN_LAND = 0.5
MIN_ISLET = 0.02   # 低于此比例的礁石不单独成格，否则画出来就是海上的格子


def enclosed_cells(kept):
    """被保留格完全围住的非保留格（空洞）。"""
    border = {n for c in kept for n in h3.grid_disk(c, 1)} - kept
    holes = set()
    while border:
        seen, stack, open_ = set(), [border.pop()], False
        while stack:
            c = stack.pop()
            if c in seen:
                continue
            seen.add(c)
            if len(seen) > 2000:      # 走到了外海
                open_ = True
                break
            stack += [n for n in h3.grid_disk(c, 1) if n not in kept and n not in seen]
        border -= seen
        if not open_:
            holes |= seen
    return holes


def nearest_kept(cell, keep):
    """距离最近的一圈里的全部保留格。"""
    k = 1
    while not (found := keep.intersection(h3.grid_disk(cell, k))):
        k += 1
    return found


def assign_towns(area):
    """每格归给占地最大的乡镇，但保证每个乡镇至少有一格。

    台中市中區等几个市中心小区不到一格大，永远排不到第一。让它拿走自己占地最多的那一格，
    前提是原来的乡镇还有别的格子。
    """
    town = area.sort_values("area_m2").drop_duplicates("h3", keep="last").set_index("h3")["TOWNCODE"]
    for code in sorted(set(area["TOWNCODE"]) - set(town)):
        for h in area[area["TOWNCODE"] == code].sort_values("area_m2", ascending=False)["h3"]:
            if (town == town[h]).sum() > 1:
                print(f"  {code} 不足一格，分给它 {h}")
                town[h] = code
                break
        else:
            raise SystemExit(f"{code} 分不到格子")
    return town


def main():
    vill = gpd.read_parquet(OUT / "villages.parquet")
    parts = vill.geometry.explode(index_parts=False)
    cand = set()
    for p in parts[parts.geom_type == "Polygon"]:   # 修复几何时会留下零面积的线段
        cand |= set(h3.h3shape_to_cells_experimental(h3.geo_to_h3shape(p), H3_RES, contain="overlap"))
    hexes = hex_frame(sorted(cand))
    hx = hexes.to_crs(EQUAL_AREA)
    hx["hex_area"] = hx.area
    va = vill[["VILLCODE", "geometry"]].to_crs(EQUAL_AREA)
    va["geometry"] = va.make_valid()

    inter = gpd.overlay(hx[["h3", "geometry"]], va, how="intersection", keep_geom_type=True)
    inter["area_m2"] = inter.area
    pairs = inter.groupby(["h3", "VILLCODE"], as_index=False)["area_m2"].sum()

    hx = hx.set_index("h3")
    land = pairs.groupby("h3")["area_m2"].sum().reindex(hx.index, fill_value=0)
    frac = land / hx["hex_area"]
    centers = gpd.GeoSeries(
        shapely.points([h3.cell_to_latlng(c)[::-1] for c in hx.index]), index=hx.index, crs=vill.crs)
    tree = shapely.STRtree(vill.geometry.values)
    on_land = pd.Series(False, index=hx.index)
    on_land.iloc[tree.query(centers.values, predicate="intersects")[0]] = True

    keep = set(hx.index[((frac >= MIN_LAND) | on_land) & (land > 0)])
    for c in land[frac >= MIN_ISLET].drop(list(keep), errors="ignore").sort_values(ascending=False).index:
        if not keep.intersection(h3.grid_disk(c, 1)):
            keep.add(c)
    keep |= {c for c in enclosed_cells(keep) if land.get(c, 0) > 0}

    # 舍弃格的陆地并入最近的保留格：优先同一村里占比最大的邻格，否则陆地最多的邻格
    area = {(r.h3, r.VILLCODE): r.area_m2 for r in pairs.itertuples()}
    target = [
        r.h3 if r.h3 in keep else
        max(nearest_kept(r.h3, keep),
            key=lambda n: (area.get((n, r.VILLCODE), 0), land[n]))
        for r in pairs.itertuples()]
    w = pairs.assign(h3=target).groupby(["h3", "VILLCODE"], as_index=False)["area_m2"].sum()
    w["vill_share"] = w["area_m2"] / w.groupby("VILLCODE")["area_m2"].transform("sum")
    w["hex_share"] = w["area_m2"] / w.groupby("h3")["area_m2"].transform("sum")
    missing = set(vill["VILLCODE"]) - set(w["VILLCODE"])
    if missing:
        raise SystemExit(f"有村里没有落到任何格子：{sorted(missing)[:10]}")
    w.to_parquet(OUT / "hex_vill_weights.parquet", index=False)

    w["TOWNCODE"] = w["VILLCODE"].str[:8]
    town = assign_towns(w.groupby(["h3", "TOWNCODE"], as_index=False)["area_m2"].sum())
    names = vill.assign(TOWNCODE=vill["VILLCODE"].str[:8]).drop_duplicates("TOWNCODE").set_index("TOWNCODE")
    grid = hexes[hexes["h3"].isin(keep)].copy()
    grid["TOWNCODE"] = grid["h3"].map(town)
    for c in ("COUNTYNAME", "TOWNNAME"):
        grid[c] = grid["TOWNCODE"].map(names[c])
    grid["land_frac"] = grid["h3"].map(frac)
    grid["center_on_land"] = grid["h3"].map(on_land)
    grid.to_parquet(OUT / "grid.parquet")
    lost = land.drop(list(keep)).sum() / land.sum()
    print(f"  保留 {len(grid)} 格；舍弃 {(land > 0).sum() - len(grid)} 个海岸碎片格"
          f"（占陆地 {lost:.2%}，已并入邻格）")


if __name__ == "__main__":
    main()

"""读取村里界，转成 WGS84，输出 out/villages.parquet。

优先用 raw/D1_village_boundary/ 里的官方 SHP；没有就用 fetch.py 下载的 TopoJSON（简化版）。
"""
import geopandas as gpd
import pandas as pd
import shapely
from shapely.geometry import Polygon

from common import EQUAL_AREA, OUT, RAW, WGS84

COLS = ["VILLCODE", "COUNTYNAME", "TOWNNAME", "VILLNAME", "geometry"]
# 台湾本岛（含绿岛、兰屿、龟山岛、北方三岛）、澎湖、金门、马祖的范围。
# 东沙、南沙、钓鱼台在村里界里挂在旗津区、头城镇名下，不在本阶段范围内，
# 留着会按面积分走这些村里的人口。
SCOPE = (118.0, 21.7, 122.3, 26.5)


MIN_GAP_M2 = 10_000


def fill_gaps(g):
    """把陆地内部的缺口补成地块，代码为「乡镇代码 + G + 序号」，归到接壤最长的乡镇。

    简化版村界丢了几十个里，也不含几处军用机场，留下总共约 26 km² 的洞。
    """
    p = g.to_crs(EQUAL_AREA)
    p["geometry"] = p.make_valid()
    rings = [Polygon(r) for part in shapely.get_parts(p.union_all()) if part.geom_type == "Polygon"
             for r in part.interiors]
    rows = []
    for i, ring in enumerate(r for r in rings if r.area >= MIN_GAP_M2):
        near = p[p.intersects(ring.buffer(5))]
        shared = near.intersection(ring.buffer(5)).area.groupby(near["VILLCODE"].str[:8]).sum()
        n = near[near["VILLCODE"].str[:8] == shared.idxmax()].iloc[0]
        rows.append({"VILLCODE": f"{shared.idxmax()}G{i:02d}", "COUNTYNAME": n["COUNTYNAME"],
                     "TOWNNAME": n["TOWNNAME"], "VILLNAME": "", "geometry": ring})
        print(f"  补缺口 {n['COUNTYNAME']}{n['TOWNNAME']} {ring.area / 1e6:.2f} km²")
    if not rows:
        return g
    return pd.concat([g, gpd.GeoDataFrame(rows, crs=EQUAL_AREA).to_crs(WGS84)], ignore_index=True)


def main():
    shp = sorted((RAW / "D1_village_boundary").rglob("*.shp"))
    if len(shp) > 1:
        raise SystemExit(f"raw/D1_village_boundary 里应该只有一个 .shp，找到 {len(shp)} 个")
    if shp:
        g = gpd.read_file(shp[0])
    else:
        g = gpd.read_file(RAW / "D1_village_boundary" / "villages-10t.json", layer="villages")
        g = g.set_crs(WGS84, allow_override=True)
    g = g[COLS].to_crs(WGS84)
    g["geometry"] = g.make_valid()
    # 不同版本混用「臺」「台」，显示上统一
    for c in ("COUNTYNAME", "TOWNNAME"):
        g[c] = g[c].str.replace("臺", "台")
    codes = set(g["VILLCODE"].dropna())
    g = g.explode(index_parts=False)
    g = g[g.geom_type.isin(["Polygon", "MultiPolygon"])]
    b = g.bounds
    g = g[(b.minx > SCOPE[0]) & (b.miny > SCOPE[1]) & (b.maxx < SCOPE[2]) & (b.maxy < SCOPE[3])]
    # 没有 VILLCODE 的是未编定村里的地块（水域、未登录地），保留几何才不会出现空洞
    blank = g["VILLCODE"].isna() | (g["VILLCODE"].str.strip() == "")
    if blank.any():
        print(f"  {int(blank.sum())} 个地块没有 VILLCODE")
        g.loc[blank, "VILLCODE"] = [f"NOCODE{i:05d}" for i in range(int(blank.sum()))]
    g = g.dissolve("VILLCODE", as_index=False)
    g = fill_gaps(g)
    out_of_scope = codes - set(g["VILLCODE"])
    if out_of_scope:
        print(f"  整个村里都在范围外：{sorted(out_of_scope)}")
    g[COLS].to_parquet(OUT / "villages.parquet")
    print(f"  {len(g)} 个村里")


if __name__ == "__main__":
    main()

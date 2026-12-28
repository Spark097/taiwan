"""验收：python -I checks/verify.py。任何一项不通过则退出码为 1。

只读最终产物 web/data/hexes.json 和原始数据，不引用管线里的判断结果。
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import h3
import pandas as pd
from shapely.geometry import Polygon

ROOT = Path(__file__).resolve().parent.parent
EQUAL_AREA = "+proj=laea +lat_0=24 +lon_0=120.5 +datum=WGS84 +units=m"
# 内政部公布的全国总人口（与村里表分开发布）。换人口期别时在这里补上对应数字。
OFFICIAL = {
    "11009": 23_430_948,  # https://www.moi.gov.tw/News_Content.aspx?n=9&s=237197
    "11409": 23_317_031,
    "11509": 23_213_251,  # https://www.moi.gov.tw/News_Content.aspx?n=9&s=342353
}
FIELDS = {"h3", "county", "town", "elev", "slope", "terrain", "pop", "city", "income_median"}
failed = []


def check(name, ok, detail):
    print(f"[{'通过' if ok else '失败'}] {name}：{detail}")
    if not ok:
        failed.append(name)


doc = json.loads((ROOT / "web/data/hexes.json").read_text(encoding="utf-8"))
hx = pd.DataFrame(doc["hexes"])
cells = set(hx["h3"])

# 1 结构
check("字段齐全、格子不重复", all(set(h) == FIELDS for h in doc["hexes"]) and len(cells) == len(hx), f"{len(hx)} 格")
check("地形、县市、乡镇无缺失", hx[["elev", "slope", "terrain", "county", "town"]].notna().all().all(),
      f"海拔 {hx['elev'].min():.0f}–{hx['elev'].max():.0f} m；地形 {hx['terrain'].value_counts().to_dict()}")
print(f"       人口缺失 {hx['pop'].isna().sum()} 格，所得缺失 {hx['income_median'].isna().sum()} 格")

# 2 人口
ym = pd.read_csv(ROOT / "raw/D3_population/population.csv", dtype=str, nrows=1)["statistic_yyymm"][0]
total, ref = hx["pop"].sum(), OFFICIAL.get(ym)
if ref is None:
    check("全台人口", False, f"OFFICIAL 里没有 {ym} 期的官方总数，请补上")
else:
    err = abs(total - ref) / ref
    check("全台人口误差 < 0.5%", err < 0.005, f"{total:,.0f} / 官方 {ref:,}（{err:.4%}）")

# 3 范围：22 县市都在
check("22 个县市都有格子", hx["county"].nunique() == 22,
      "；".join(f"{c} {n}" for c, n in hx["county"].value_counts().items() if c in ("澎湖縣", "金門縣", "連江縣")))

# 4 空洞 / 落海：直接拿村界几何比对
vill = gpd.read_parquet(ROOT / "pipeline/out/villages.parquet").to_crs(EQUAL_AREA)
land = gpd.GeoDataFrame(geometry=[vill.make_valid().union_all()], crs=EQUAL_AREA).explode(index_parts=False)
grid = gpd.GeoDataFrame({"h3": sorted(cells)}, crs=4326, geometry=[
    Polygon([(x, y) for y, x in h3.cell_to_boundary(c)]) for c in sorted(cells)]).to_crs(EQUAL_AREA)
grid["area"] = grid.area
part = gpd.overlay(grid, land, keep_geom_type=True)
frac = (part.area.groupby(part["h3"]).sum() / grid.set_index("h3")["area"]).reindex(grid["h3"]).fillna(0)
check("没有格子落在海里（陆地 >= 2%）", (frac >= 0.02).all(),
      f"最低 {frac.min():.1%}；陆地不足一半的有 {(frac < 0.5).sum()} 格（海岸与小岛）")

ring = {n for c in cells for n in h3.grid_disk(c, 1)} - cells
holes = [c for c in ring if all(n in cells for n in h3.grid_ring(c, 1))]
check("没有被完全围住的空格", not holes, f"{len(holes)} 个")

covered = part.area.sum() / land.area.sum()
check("陆地覆盖率 > 99%", covered > 0.99, f"{covered:.2%}，其余是不足半格的海岸碎片")

# 5 选举：格子加总与中选会公布的县市合计逐一核对
for key, e in json.loads((ROOT / "web/data/elections.json").read_text(encoding="utf-8")).items():
    got = [0.0] * len(e["candidates"])
    for votes in e["hexes"].values():
        for i, n in votes:
            got[i] += n
    official = pd.read_csv(ROOT / f"raw/D6_election/{key}_county.csv")
    worst = max(abs(g - c["votes"]) / c["votes"] for g, c in zip(got, e["candidates"]))
    check(f"{e['name']}：每位候选人得票误差 < 0.5%",
          worst < 0.005 and official["ticket_num"].sum() == sum(c["votes"] for c in e["candidates"]) and set(e["hexes"]) <= cells,
          f"{len(got)} 人，最大误差 {worst:.3%}，合计 {sum(got):,.0f} 票，覆盖 {len(e['hexes'])} 格")

# 6 乡镇、县市资料：与官方总数核对，且每个乡镇至少有一格
d = json.loads((ROOT / "web/data/districts.json").read_text(encoding="utf-8"))
el = json.loads((ROOT / "web/data/elections.json").read_text(encoding="utf-8"))
shown = set(zip(hx["county"], hx["town"]))
check("每个乡镇市区都有格子", {(t["county"], t["town"]) for t in d["towns"]} == shown, f"{len(shown)} 个")
check("乡镇人口加总与官方一致", sum(t["pop"] for t in d["towns"]) == ref, f"{sum(t['pop'] for t in d['towns']):,}")
for key, e in el.items():
    for level in ("towns", "counties"):
        got = [0] * len(e["candidates"])
        for t in d[level]:
            for i, n in t["votes"][key]:
                got[i] += n
        check(f"{e['name']} {level} 得票与官方一致", got == [c["votes"] for c in e["candidates"]], f"{sum(got):,} 票")

# 7 历史事件（人工整理）：坐标要落在写明的乡镇里，每条都要有出处
import geopandas as gpd
from shapely.geometry import Point
v = gpd.read_parquet(ROOT / "pipeline/out/villages.parquet").to_crs(3826)
area = dict(tuple(v.groupby(v["COUNTYNAME"] + v["TOWNNAME"])))
ev = json.loads((ROOT / "web/data/events.json").read_text(encoding="utf-8"))
places = [(e["title"], p) for e in ev["events"] for p in e["places"]]
xy = {(p["lng"], p["lat"]): gpd.GeoSeries([Point(p["lng"], p["lat"])], crs=4326).to_crs(3826)[0] for _, p in places}
off = [f"{t}/{p['name']}" for t, p in places
       if p["town"] not in area or area[p["town"]].distance(xy[p["lng"], p["lat"]]).min() > 100]   # 简化界线，容许 100 m
check("历史地点都落在写明的乡镇", not off, f"{len(places)} 个地点；不符 {off}")
ids, eras = [e["id"] for e in ev["events"]], {e["id"] for e in ev["eras"]}
bad = [e["title"] for e in ev["events"] if not e["sources"] or not e["places"] or e["era"] not in eras
       or not all(s["url"].startswith("https://") for s in e["sources"])]
check("历史事件都有出处和地点，且按年份排列", not bad and len(set(ids)) == len(ids)
      and [e["year"] for e in ev["events"]] == sorted(e["year"] for e in ev["events"]), f"{len(ids)} 件；不符 {bad}")

starts = [[x["from"] for x in ev[k]] for k in ("periods", "rulers")]
days = [e["at"] for e in ev["events"]]
check("每件事都查得到当时的时代和执政者", all(x == sorted(x) and x[0] <= min(days) for x in starts)
      and all(len(a) == 10 and int(a[:4]) == e["year"] for a, e in zip(days, ev["events"])), f"{len(ev['rulers'])} 任")

# 8 历届选举：每个政党得票与中选会县市资料相同，乡镇、县市两级加总一致
past = json.loads((ROOT / "web/data/history.json").read_text(encoding="utf-8"))
top = pd.read_csv(ROOT / "raw/D6_election/history_county.csv", keep_default_na=False)
bad, now = [], {t["county"] + t["town"] for t in d["towns"]}
for key, e in past.items():
    ref_votes = int(top[top["key"] == key]["votes"].sum())
    sums = [sum(n for v in e[level].values() for _, n in v) for level in ("towns", "counties")]
    named = [0] * len(e["candidates"])
    for v in e["towns"].values():
        for i, n in v:
            named[i] += n
    if sums[0] != sums[1] or abs(sums[0] - ref_votes) > ref_votes * 0.001 or not set(e["towns"]) <= now \
            or len(e["towns"]) != (358 if key == "mayor1994" else 368) \
            or any(abs(a - c["votes"]) > max(100, c["votes"] * 0.005) for a, c in zip(named, e["candidates"])):
        bad.append((key, sums, ref_votes))
check("历届选举得票与官方一致", not bad and len(past) == 24, f"{len(past)} 场；不符 {bad}")
# 总统选举有效票总数，另以维基百科所载官方公告核对
known = {"president1996": 10766119, "president2000": 12664393, "president2008": 7659014 + 5444949}
check("总统选举总票数与公告一致", all(sum(c["votes"] for c in past[k]["candidates"]) == n for k, n in known.items()), f"{len(known)} 场")
kinds_, who = {t["id"] for t in ev["types"]}, {t["id"] for t in ev["threads"]}
bad = [e["title"] for e in ev["events"] if e.get("type") not in kinds_ or not set(e.get("roles", {})) <= who
       or ("vote" in e and e["vote"] not in {**past, **el})]
check("事件都有类型，支线和选举连结有效", not bad, f"不符 {bad}")

lm = json.loads((ROOT / "web/data/landmarks.json").read_text(encoding="utf-8"))["landmarks"]
def gap(p):   # 离写明的乡镇多远（公尺）；港口、海上景点容许 1.5 公里
    q = gpd.GeoSeries([Point(p["lng"], p["lat"])], crs=4326).to_crs(3826)[0]
    return area[p["town"]].distance(q).min() if p["town"] in area else 1e9
off = [f"{p['name']} {gap(p):.0f} m" for p in lm if gap(p) > (1500 if p["kind"] in ("port", "nature", "power") else 100)]
check("地图标志都落在写明的乡镇", not off, f"{len(lm)} 个；不符 {off}")

lost = sorted({p["art"] for p in lm if not (ROOT / f"web/art/{p['art']}.svg").exists()})
check("每个地图标志都有插画", not lost, f"{len({p['art'] for p in lm})} 张；缺 {lost}")

print("\n" + ("全部通过" if not failed else f"未通过：{failed}"))
sys.exit(bool(failed))

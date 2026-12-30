"""输出 web/packs/taiwan/data/districts.json：每个乡镇市区、每个县市的人口、面积、所得、选举结果。

这些数字直接用官方的村里或乡镇资料加总，不经过格子，所以没有分摊误差。
县市所得没有口径一致的官方中位数（官方县市表用的是「总所得」，乡镇表用的是「综合所得总额」），
改用各乡镇中位数按纳税单位数加权平均，页面上要写明。
"""
import json

import geopandas as gpd
import pandas as pd

from common import EQUAL_AREA, OUT, RAW, WEB_DATA

ELECTIONS = ["mayor2026", "president2024"]
CODES = {"ris_prv_code": str, "ris_city_code": str, "ris_dept_code": str}


def income():
    d = pd.read_csv(RAW / "D4_income" / "income.csv", encoding="utf-8-sig", dtype=str)
    d = d.rename(columns={d.columns[0]: "site", "中位數": "median"})
    units = d.columns[d.columns.str.startswith("納稅單位")][0]
    d = d[d["村里"] == "合計"]
    return pd.DataFrame({"site": d["site"], "median": d["median"].astype(float), "units": d[units].astype(float)}).set_index("site")


def rank(s):
    return s.rank(ascending=False, method="min").astype(int)


def main():
    p = pd.read_csv(RAW / "D3_population" / "population.csv", dtype=str)
    p["code"], p["pop"] = p["district_code"].str[:8], p["people_total"].astype(int)
    town = p.groupby("code").agg(site=("site_id", "first"), pop=("pop", "sum"))
    v = gpd.read_parquet(OUT / "villages.parquet").to_crs(EQUAL_AREA)
    v["code"] = v["VILLCODE"].str[:8]
    town["area"] = v.assign(a=v.make_valid().area / 1e6).groupby("code")["a"].sum()
    names = v.drop_duplicates("code").set_index("code")
    town["county"], town["town"] = names["COUNTYNAME"], names["TOWNNAME"]
    town = town.join(income(), on="site")
    if town.isna().any().any():
        raise SystemExit(f"乡镇资料不完整：{town[town.isna().any(axis=1)]}")
    county = town.assign(x=town["median"] * town["units"]).groupby("county")[["pop", "area", "units", "x"]].sum()
    county["median"] = county["x"] / county["units"]
    town["rank"], county["rank"] = rank(town["median"]), rank(county["median"])

    votes = {k: {"town": {}, "county": {}} for k in ELECTIONS}
    cands = json.loads((WEB_DATA / "elections.json").read_text(encoding="utf-8"))
    for k in ELECTIONS:
        index = {(c["county"], c["name"]): i for i, c in enumerate(cands[k]["candidates"])}
        r = pd.read_csv(RAW / "D6_election" / f"{k}_village.csv", dtype=CODES)
        r["code"] = r["ris_prv_code"] + r["ris_city_code"] + r["ris_dept_code"]
        r["county"] = r["code"].map(town["county"])
        nation = cands[k]["scope"] == "nation"
        r["i"] = [index[(None if nation else c, n)] for c, n in zip(r["county"], r["cand_name"])]
        for level, key in (("town", "code"), ("county", "county")):
            s = r.groupby([key, "i"])["ticket_num"].sum().sort_values(ascending=False)
            for (a, i), n in s.items():
                votes[k][level].setdefault(a, []).append([i, int(n)])
        if len(votes[k]["town"]) != len(town):
            raise SystemExit(f"{k} 只有 {len(votes[k]['town'])} 个乡镇有票")

    def rows(d, level, extra):
        return [{**extra(k, r), "pop": int(r["pop"]), "area": round(r["area"], 2), "income": round(r["median"]),
                 "rank": int(r["rank"]), "filers": int(r["units"]), "votes": {e: votes[e][level][k] for e in ELECTIONS}} for k, r in d.iterrows()]
    total = town["units"].sum()
    doc = {"income_all": round((town["median"] * town["units"]).sum() / total),
           "towns": rows(town, "town", lambda k, r: {"county": r["county"], "town": r["town"]}),
           "counties": rows(county, "county", lambda k, r: {"county": k})}
    path = WEB_DATA / "districts.json"
    path.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"  {len(town)} 个乡镇市区、{len(county)} 个县市 → {path}（{path.stat().st_size / 1e3:.0f} KB）")


if __name__ == "__main__":
    main()

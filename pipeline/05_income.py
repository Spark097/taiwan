"""村里所得中位数按人口加权，得出每一格的所得（千元）。

所得表只有名称没有代码，所以先用人口表的「名称 → 代码」对照，对不上再用村界的名称。
"""
import re
import unicodedata

import geopandas as gpd
import pandas as pd

from common import OUT, RAW

# 各表对罕用字的写法不同（造字区、异体字、[石曹] 拆字），统一成同一个字再比对
VARIANTS = str.maketrans({"台": "臺", "濓": "濂", "売": "壳", "殼": "壳", "豊": "豐", "双": "雙", "峯": "峰",
                          "舘": "館", "鷄": "雞", "鶏": "雞", "脚": "腳", "恒": "恆", "羣": "群", "磘": "窯",
                          "塩": "鹽", "庄": "莊", "槺": "康", "廍": "部", "猪": "豬", "厦": "廈"})


def norm(s):
    s = unicodedata.normalize("NFKC", str(s)).translate(VARIANTS)
    return re.sub(r"\s+", "", s)


def fuzzy(s):
    """罕用字（造字区、扩展区汉字、方括号拆字、问号）一律换成通配符。"""
    s = re.sub(r"\[[^\]]*\]|\([^)]*\)", "?", s)
    return "".join("?" if c in "?□*" or ord(c) > 0xFFFF or 0xE000 <= ord(c) <= 0xF8FF else c for c in s)


def read_income():
    d = pd.read_csv(RAW / "D4_income" / "income.csv", encoding="utf-8-sig", dtype=str)
    d = d.rename(columns={d.columns[0]: "site"})
    d = d[~d["村里"].isin(["合計", "其他"])].copy()
    units = d.columns[d.columns.str.startswith("納稅單位")][0]
    for c in (units, "中位數"):
        d[c] = pd.to_numeric(d[c].str.replace(",", ""), errors="coerce")
    d = d[d[units] > 0]
    return pd.DataFrame({"town": d["site"].map(norm), "vill": d["村里"].map(norm), "median": d["中位數"]})


def match_codes(inc):
    p = pd.read_csv(RAW / "D3_population" / "population.csv", dtype=str)
    v = gpd.read_parquet(OUT / "villages.parquet")
    names = pd.concat([
        pd.DataFrame({"code": p["district_code"], "town": p["site_id"].map(norm), "vill": p["village"].map(norm)}),
        pd.DataFrame({"code": v["VILLCODE"], "town": (v["COUNTYNAME"] + v["TOWNNAME"]).map(norm),
                      "vill": v["VILLNAME"].fillna("").map(norm)})])
    names = names.drop_duplicates()
    exact = {(r.town, r.vill): r.code for r in names.itertuples()}
    codes = [exact.get((r.town, r.vill)) for r in inc.itertuples()]
    used = {c for c in codes if c}
    by_town = {t: g for t, g in names[~names["code"].isin(used)].groupby("town")}

    def loose(r):
        if r.town not in by_town:
            return None
        g = by_town[r.town]
        a = fuzzy(r.vill)
        hit = {c for c, n in zip(g["code"], g["vill"]) if len(b := fuzzy(n)) == len(a)
               and all(x == y or "?" in (x, y) for x, y in zip(a, b))}
        return hit.pop() if len(hit) == 1 else None      # 不唯一就放弃，不猜
    return [c or loose(r) for c, r in zip(codes, inc.itertuples())]


def main():
    inc = read_income()
    inc["VILLCODE"] = match_codes(inc)
    bad = inc[inc["VILLCODE"].isna()]
    dup = inc["VILLCODE"].dropna().duplicated().sum()
    if dup:
        raise SystemExit(f"{dup} 个村里代码被重复对应")
    print(f"  所得表 {len(inc)} 个村里，对不上 {len(bad)} 个：{(bad['town'] + bad['vill']).tolist()[:15]}")

    w = pd.read_parquet(OUT / "hex_vill_weights.parquet")
    w["pop"] = w["VILLCODE"].map(pd.read_parquet(OUT / "unit_pop.parquet").set_index("VILLCODE")["pop"]) * w["vill_share"]
    # 缺口地块包含好几个里，按人口加权合成一个值
    u = pd.read_parquet(OUT / "village_units.parquet").merge(inc, left_on="district_code", right_on="VILLCODE")
    u = u[u["unit"].notna() & (u["pop"] > 0) & u["median"].notna()]
    u = u.assign(x=u["median"] * u["pop"]).groupby("unit")[["x", "pop"]].sum()
    w["median"] = w["VILLCODE"].map(u["x"] / u["pop"])
    print(f"  {w.loc[w['median'].isna(), 'VILLCODE'].nunique()} 个地块没有所得数据")
    w = w[w["median"].notna() & (w["pop"] > 0)]
    g = w.assign(x=w["median"] * w["pop"]).groupby("h3")[["x", "pop"]].sum()
    (g["x"] / g["pop"]).rename("income_median").reset_index().to_parquet(OUT / "income.parquet", index=False)
    print(f"  {len(g)} 格有所得")


if __name__ == "__main__":
    main()

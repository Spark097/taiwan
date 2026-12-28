"""历届总统、县市长、立委选举的乡镇市区得票，换算到今天的行政区，输出 web/data/history.json。

2010、2014 年县市改制后，乡镇市都改成区，边界没有变，所以按名称对应即可；台南市中区、西区合并成中西区。
"""
import json

import pandas as pd

from common import RAW, WEB_DATA

DATES = {
    "president": {1996: "1996-03-23", 2000: "2000-03-18", 2004: "2004-03-20", 2008: "2008-03-22", 2012: "2012-01-14",
                  2016: "2016-01-16", 2020: "2020-01-11"},
    "mayor": {1994: "1994-12-03", 1998: "1998-12-05", 2002: "2002-12-07", 2006: "2006-12-09", 2010: "2010-11-27",
              2014: "2014-11-29", 2018: "2018-11-24", 2022: "2022-11-26"},
    "legislator": {1995: "1995-12-02", 1998: "1998-12-05", 2001: "2001-12-01", 2004: "2004-12-11", 2008: "2008-01-12",
                   2012: "2012-01-14", 2016: "2016-01-16", 2020: "2020-01-11", 2024: "2024-01-13"},
}
NAMES = {"president": "總統", "mayor": "縣市長", "legislator": "立委"}
NOTES = {
    "president2000": "宋楚瑜以无党籍参选，选后才创立亲民党，这里沿用该党的橙色",
    "mayor1994": "台湾省长与台北、高雄市长；金门、连江没有投票",
    "mayor1998": "台北、高雄市长 1998 年选，其余县市长 1997 年选",
    "mayor2002": "台北、高雄市长 2002 年选，其余县市长 2001 年选",
    "mayor2006": "台北、高雄市长 2006 年选，其余县市长 2005 年选",
    "mayor2010": "五都市长 2010 年选，其余县市长 2009 年选",
    "mayor2022": "嘉义市延到 12 月 18 日投票",
    "legislator2001": "台北县的乡镇资料比官方合计少 0.12%",
}
COUNTY = {"台北縣": "新北市", "台中縣": "台中市", "台南縣": "台南市", "高雄縣": "高雄市", "桃園縣": "桃園市"}
TOWN = {("高雄縣", "三民鄉"): "那瑪夏區", ("台南市", "中區"): "中西區", ("台南市", "西區"): "中西區",
        ("彰化縣", "員林鎮"): "員林市", ("苗栗縣", "頭份鎮"): "頭份市"}
SMALL = 0.01   # 立委选举里，全台得票不到 1% 的政党并成「其他政黨」
REST = "其他政黨"


def main():
    now = json.loads((WEB_DATA / "districts.json").read_text(encoding="utf-8"))["towns"]
    # 今天的名称里「台」「臺」混用，比对时统一
    place = {(t["county"], t["town"].replace("臺", "台")): (t["county"], t["town"]) for t in now}

    def locate(county, town):
        c = COUNTY.get(county, county)
        for name in (TOWN.get((county, town)), town, town[:-1] + "區"):
            if (c, name) in place:
                return place[c, name]
        raise SystemExit(f"对应不到今天的乡镇：{county}{town}")

    t = pd.read_csv(RAW / "D6_election" / "history_town.csv", keep_default_na=False)
    top = pd.read_csv(RAW / "D6_election" / "history_county.csv", keep_default_na=False)
    for d in (t, top):
        for c in ("county", "town"):
            if c in d:
                d[c] = d[c].str.replace("臺", "台").str.strip()
    where = {k: locate(*k) for k in t[["county", "town"]].drop_duplicates().itertuples(index=False, name=None)}
    t["now"] = [where[k] for k in zip(t["county"], t["town"])]
    doc = {}
    for kind, dates in DATES.items():
        for year, date in dates.items():
            key = f"{kind}{year}"
            a, c = t[t["key"] == key].copy(), top[top["key"] == key].copy()
            twice = a.drop_duplicates(["county", "town"]).groupby("now").size()
            if set(twice[twice > 1].index) - {("台南市", "中西區")}:
                raise SystemExit(f"{key} 有两个旧乡镇对到同一个新乡镇")
            if kind == "legislator":
                share = c.groupby("party")["votes"].sum() / c["votes"].sum()
                small = set(share[share < SMALL].index)
                for d in (a, c):
                    d["party"] = d["party"].where(~d["party"].isin(small), REST)
                    d["cid"] = d["cand"] = d["party"]
                    d["race"] = ""
            else:
                for d in (a, c):
                    d["race"] = "" if kind == "president" else d["county"]
                    if key == "mayor1994":
                        d.loc[~d["county"].isin(["台北市", "高雄市"]), "race"] = "台灣省"
                    d["cid"] = d["race"] + "/" + d["cand"]
            g = c.groupby("cid", sort=False)
            cands = g.agg(name=("cand", "first"), party=("party", "first"), county=("race", "first"), votes=("votes", "sum"))
            cands["won"] = g["won"].any() if kind == "mayor" else False
            if kind == "president":
                cands["won"] = cands["votes"] == cands["votes"].max()
            if key == "mayor1994":
                prov = cands[cands["county"] == "台灣省"]
                cands.loc[prov.index, "won"] = prov["votes"] == prov["votes"].max()
            if kind == "mayor" and (cands.groupby("county")["won"].sum() != 1).any():
                raise SystemExit(f"{key} 有县市不是恰好一人当选")
            index = {cid: i for i, cid in enumerate(cands.index)}
            rows = [{"name": r.name_, "party": r.party, "county": r.county or None, "votes": int(r.votes), "won": bool(r.won)}
                    for r in cands.rename(columns={"name": "name_"}).itertuples()]

            def table(groups, idx):
                out = {}
                for (p, i), n in a.groupby([groups, idx])["votes"].sum().sort_values(ascending=False).items():
                    if n:
                        out.setdefault(p, []).append([int(i), int(n)])
                return out
            a["i"] = a["cid"].map(index)
            a["id"], a["c"] = a["now"].str[0] + a["now"].str[1], a["now"].str[0]
            towns = table("id", "i")
            # 改制前分开选的县市（如台中县、台中市）合起来看时，候选人不同，改按政党加总
            mixed = set() if kind != "mayor" else {n for n, k in a.groupby("c")["race"].nunique().items() if k > 1}
            a["j"] = a["i"]
            for r in a[a["c"].isin(mixed)][["c", "party"]].drop_duplicates().itertuples(index=False):
                a.loc[(a["c"] == r.c) & (a["party"] == r.party), "j"] = len(rows)
                rows.append({"name": "兩縣市合計", "party": r.party, "county": r.c, "votes": 0, "won": False, "sum": True})
            doc[key] = {"name": f"{year} {NAMES[kind]}", "date": date, "scope": "county" if kind == "mayor" else "nation",
                        "note": NOTES.get(key, ("区域立委得票按政党加总，不含原住民选区" if year < 2008 else "政党票") if kind == "legislator" else ""),
                        "candidates": rows, "towns": towns, "counties": table("c", "j")}
            if kind == "legislator" and key in NOTES:
                doc[key]["note"] = "区域立委得票按政党加总，不含原住民选区；" + NOTES[key]
            print(f"  {doc[key]['name']}：{len(towns)} 个乡镇，{a['votes'].sum():,} 票")
    path = WEB_DATA / "history.json"
    path.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"  → {path}（{path.stat().st_size / 1e3:.0f} KB）")


if __name__ == "__main__":
    main()

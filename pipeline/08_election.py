"""村里级得票按面积分摊到格子，输出 web/packs/taiwan/data/elections.json。

votes(hex, 候选人) = Σ votes(vill, 候选人) × vill_share(hex, vill)

村里对应到村界地块的顺序：
1. 代码相同；
2. 几个村合并开票（名称写成「甲村、乙村」）：按名称拆开，按人口分；
3. 村界版本之后新设的里：分给同乡镇里没有得票的旧地块（多半就是被改制的里），没有就分给全乡镇，按人口分。
"""
import json

import pandas as pd

from common import OUT, RAW, WEB_DATA

META = {
    "mayor2026": {"name": "2026 縣市長", "date": "2026-11-28", "scope": "county",
                  # 资料库仍是开票当晚的数字；更正值见中选会 2026-12-18 公告
                  "notes": {"雲林縣": "驗票後更正為劉建國 178,338、張嘉郡 178,188，當選人不變；此處為更正前票數",
                            "花蓮縣": "驗票後更正為游淑貞 62,786、張峻 62,548，當選人不變；此處為更正前票數"}},
    "president2024": {"name": "2024 總統", "date": "2024-01-13", "scope": "nation", "notes": {}},
}
CODES = {"ris_prv_code": str, "ris_city_code": str, "ris_dept_code": str, "li_code": str}


def assign_units(places, units, pop):
    """返回 DataFrame(code, VILLCODE, share)，每个 code 的 share 加总为 1。"""
    unit = units.dropna(subset=["unit"]).set_index("district_code")["unit"].to_dict()
    names = pd.read_csv(RAW / "D3_population" / "population.csv", dtype=str)
    by_name = {(c[:8], n): c for c, n in zip(names["district_code"], names["village"])}
    by_town = pop.groupby(pop.index.str[:8]).groups
    out, late, stat = [], [], {"合并开票": 0, "新设的里": 0}

    def split(code, targets):
        weight = pop.reindex(targets).fillna(0)
        weight = weight / weight.sum() if weight.sum() else weight + 1 / len(weight)
        out.extend((code, t, s) for t, s in weight.items())

    voted = set()
    for code, name in places:
        if code in unit:
            split(code, [unit[code]])
            voted.add(unit[code])
            continue
        parts = [unit.get(by_name.get((code[:8], n))) for n in name.split("、")]
        if all(parts):
            split(code, sorted(set(parts)))
            voted.update(parts)
            stat["合并开票"] += 1
        else:
            late.append(code)
    for code in late:
        town = list(by_town[code[:8]])
        split(code, [t for t in town if t not in voted] or town)
        stat["新设的里"] += 1
    return pd.DataFrame(out, columns=["code", "VILLCODE", "share"]), stat


def main():
    w = pd.read_parquet(OUT / "hex_vill_weights.parquet")[["h3", "VILLCODE", "vill_share"]]
    units = pd.read_parquet(OUT / "village_units.parquet")
    pop = pd.read_parquet(OUT / "unit_pop.parquet").set_index("VILLCODE")["pop"]
    doc = {}
    for key, meta in META.items():
        v = pd.read_csv(RAW / "D6_election" / f"{key}_village.csv", dtype=CODES)
        v["code"] = v["ris_prv_code"] + v["ris_city_code"] + v["ris_dept_code"] + v["li_code"].str[-3:]
        # 连江县在选举资料里是 09007，与村里代码一致；总统候选人全国共用，县市长候选人各县市分开
        c = pd.read_csv(RAW / "D6_election" / f"{key}_county.csv", dtype=CODES)
        for d in (v, c):
            d["cid"] = d["cand_no"].astype(str) if meta["scope"] == "nation" else \
                d["ris_prv_code"] + d["ris_city_code"] + "-" + d["cand_no"].astype(str)
        c["county"] = c["area_name"].str.replace("臺", "台")
        g = c.groupby("cid", sort=False)
        cands = g.agg(name=("cand_name", "first"), party=("party_name", "first"), county=("county", "first"),
                      votes=("ticket_num", "sum"), won=("is_victor", lambda s: (s.str.strip() != "").any()))
        cands["votes"] = cands["votes"].astype(int)
        if meta["scope"] == "nation":
            cands["county"] = None
            cands["won"] = cands["votes"] == cands["votes"].max()
        index = {cid: i for i, cid in enumerate(cands.index)}

        places = v.drop_duplicates("code")[["code", "area_name"]].itertuples(index=False)
        a, stat = assign_units(places, units, pop)
        x = v.merge(a, on="code").merge(w, on="VILLCODE")
        x["n"] = x["ticket_num"] * x["share"] * x["vill_share"]
        x = x.groupby(["h3", "cid"], as_index=False)["n"].sum()
        off = abs(x["n"].sum() - cands["votes"].sum())
        if off > 1:
            raise SystemExit(f"{key} 分摊后票数不守恒，差 {off:.1f}")
        hexes = {}   # 留 2 位小数：得票只有几百的候选人摊到上千格，取 1 位就会丢掉近 1%
        for r in x[x["n"] >= 0.005].itertuples():
            hexes.setdefault(r.h3, []).append([index[r.cid], round(r.n, 2)])
        doc[key] = {**meta, "candidates": json.loads(cands.to_json(orient="records", force_ascii=False)), "hexes": hexes}
        print(f"  {meta['name']}：{len(cands)} 位候选人，{x['n'].sum():,.0f} 票，{len(hexes)} 格；{stat}")
    path = WEB_DATA / "elections.json"
    path.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"  → {path}（{path.stat().st_size / 1e6:.1f} MB）")


if __name__ == "__main__":
    main()

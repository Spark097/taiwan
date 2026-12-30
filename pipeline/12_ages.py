"""各乡镇市区在五次大选时的年龄结构 → web/packs/taiwan/data/ages.json"""
import json

import pandas as pd

from common import RAW, WEB_DATA, town_locator

MONTHS = {"mayor2018": "10711", "president2020": "10812", "mayor2022": "11111", "president2024": "11212", "mayor2026": "11511"}
# 65 岁单独切开，才能算出通用的「65 岁以上占总人口」
BANDS = [0, 20, 30, 40, 50, 60, 65, 70]


def main():
    locate = town_locator()
    names, out = None, {}
    for key, ym in MONTHS.items():
        d = pd.read_csv(RAW / "D8_age" / f"{ym}.csv", encoding="utf-8")
        site = d["site_id"].str.replace("臺", "台")
        ages = list(d.columns[3:])
        if (d[ages].sum(axis=1) != d["people_total"]).any():
            raise SystemExit(f"{ym} 各年龄加总和总人口不符")
        g = d[ages].groupby(["".join(locate(s[:3], s[3:])) for s in site]).sum()
        names = names or sorted(g.index)
        if sorted(g.index) != names or len(names) != 368:
            raise SystemExit(f"{ym} 的乡镇数不对：{len(g)}")
        cuts = [*BANDS, 101]
        out[key] = [[int(g.loc[t].iloc[a:b].sum()) for a, b in zip(cuts, cuts[1:])] for t in names]
    doc = {"towns": names, "bands": BANDS, "months": {k: f"{int(m[:3]) + 1911}-{m[3:]}" for k, m in MONTHS.items()}, "people": out}
    path = WEB_DATA / "ages.json"
    path.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"  {len(out)} 次、{len(names)} 个乡镇市区 → {path}（{path.stat().st_size / 1e3:.0f} KB）")


if __name__ == "__main__":
    main()

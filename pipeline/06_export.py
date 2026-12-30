"""合并各步结果，输出 web/packs/taiwan/data/hexes.json。缺失值写 null。"""
import json
from datetime import datetime, timezone

import geopandas as gpd
import pandas as pd

from common import H3_RES, OUT, RAW, WEB_DATA

COLS = ["h3", "county", "town", "elev", "slope", "terrain", "pop", "city", "income_median"]


def main():
    g = gpd.read_parquet(OUT / "grid.parquet").drop(columns="geometry")
    g = g.rename(columns={"COUNTYNAME": "county", "TOWNNAME": "town"})
    for name in ("terrain", "population", "income"):
        g = g.merge(pd.read_parquet(OUT / f"{name}.parquet"), on="h3", how="left", validate="one_to_one")
    g = g.sort_values("h3")
    num = lambda v, d: None if pd.isna(v) else (int(round(v)) if d == 0 else round(float(v), d))
    text = lambda v: None if pd.isna(v) else v
    # 人口保留 1 位小数：上千个山区格子不足 1 人，取整会让总数漂移
    digits = {"elev": 0, "slope": 1, "pop": 1, "income_median": 0}
    hexes = [{c: num(r[c], digits[c]) if c in digits else text(r[c]) for c in COLS}
             for r in g[COLS].to_dict("records")]
    sources = json.loads((RAW / "sources.json").read_text(encoding="utf-8"))
    doc = {"meta": {"h3_res": H3_RES, "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "units": {"elev": "m", "slope": "degree", "pop": "person", "income_median": "thousand TWD"},
                    "sources": sources},
           "hexes": hexes}
    path = WEB_DATA / "hexes.json"
    path.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    print(f"  {len(hexes)} 格 → {path}（{path.stat().st_size / 1e6:.1f} MB）")


if __name__ == "__main__":
    main()

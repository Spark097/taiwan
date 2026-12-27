"""把原始数据下载到 raw/：python -I pipeline/fetch.py

三项统计对齐到 2021 年，因为目前能自动下载的村里界是 2021-09 版。
官方 SHP（data.gov.tw/dataset/7438、130549）只放在 www.tgos.tw 和 www.land.moi.gov.tw，
这两个网站拒绝云端机器访问。用普通电脑下载后，把 SHP 解压到 raw/D1_village_boundary/，
01_boundaries 会优先使用它；此时应同时把人口、所得换到对应年份，例如：
    python -I pipeline/fetch.py --pop 11410 --income 112
"""
import argparse
import csv
import http.client
import io
import json
import sys
import tarfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "raw"
ATLAS = "https://registry.npmjs.org/taiwan-atlas/-/taiwan-atlas-2021.9.20.tgz"
LAND = "https://registry.npmjs.org/world-atlas/-/world-atlas-2.0.2.tgz"   # Natural Earth，公有领域
POP = "https://www.ris.gov.tw/rs-opendata/api/v1/datastore/ODRP014/{ym}?page={page}"
INCOME = "https://www.fia.gov.tw/WEB/fia/ias/ias{y}/{y}_165-9.csv"
CEC = "https://db.cec.gov.tw/static/elections/data/tickets/ELC/{subject}/00/{theme}/{level}/{area}.json"
# 中选会选举资料库的主题代码：每场选举可由几个主题组成（直辖市长、县市长分开存）
ELECTIONS = {
    "mayor2026": [("C1", "30c6d409ffd4adbb8c006ce93b1527a1"), ("C2", "a6c6cd25c412b6f615fd67cf86a33ca1")],
    "president2024": [("P0", "4d83db17c1707e3defae5dc4d4e9c800")],
}
GLO30 = "https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif"
# 含陆地的 1°×1° 图幅（北纬, 东经）
TILES = [(21, 120), (21, 121), (22, 120), (22, 121), (23, 119), (23, 120), (23, 121), (24, 118),
         (24, 119), (24, 120), (24, 121), (24, 122), (25, 119), (25, 121), (25, 122), (26, 119), (26, 120)]


def get(url, tries=4, ok=lambda b: True):
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                body = r.read()
            if ok(body):
                return body
            err = f"内容异常：{body[:120]!r}"
        except (OSError, http.client.HTTPException) as e:
            err = e
        time.sleep(2 ** i)
    sys.exit(f"下载失败 {url}：{err}")


def fetch_boundary():
    folder = RAW / "D1_village_boundary"
    shp = sorted(folder.rglob("*.shp"))
    if shp:
        return {"name": "村里界圖(TWD97經緯度)", "version": shp[0].stem, "url": "https://data.gov.tw/dataset/7438"}
    with tarfile.open(fileobj=io.BytesIO(get(ATLAS))) as t:
        (folder / "villages-10t.json").write_bytes(t.extractfile("package/villages-10t.json").read())
    return {"name": "村里界圖(TWD97經緯度)", "version": "2021-09，经 taiwan-atlas 简化",
            "url": "https://data.gov.tw/dataset/7438"}


def fetch_land():
    with tarfile.open(fileobj=io.BytesIO(get(LAND))) as t:
        (RAW / "D5_land" / "land-10m.json").write_bytes(t.extractfile("package/land-10m.json").read())


def fetch_population(ym):
    """接口按页返回 JSON；只留总人口，写成一个 CSV。接口偶尔返回空页，要重试。"""
    has_rows = lambda b: b'"responseData"' in b
    first = json.loads(get(POP.format(ym=ym, page=1), ok=has_rows))
    with ThreadPoolExecutor(3) as ex:
        pages = [first] + list(ex.map(lambda p: json.loads(get(POP.format(ym=ym, page=p), ok=has_rows)),
                                      range(2, int(first["totalPage"]) + 1)))
    rows = [r for p in pages for r in p["responseData"]]
    if len(rows) != int(first["totalDataSize"]):
        sys.exit(f"人口数据不完整：{len(rows)} / {first['totalDataSize']}")
    cols = ["statistic_yyymm", "district_code", "site_id", "village", "household_no", "people_total"]
    with open(RAW / "D3_population" / "population.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    return {"name": "村里戶數、單一年齡人口", "version": f"民國 {ym[:3]} 年 {ym[3:]} 月", "url": "https://data.gov.tw/dataset/77132"}


def fetch_income(year):
    (RAW / "D4_income" / "income.csv").write_bytes(
        get(INCOME.format(y=year), ok=lambda b: "中位數".encode() in b[:400]))
    return {"name": "綜稅綜合所得總額全國各縣市鄉鎮村里統計分析表", "version": f"民國 {year} 年度",
            "url": "https://data.gov.tw/dataset/103066"}


def fetch_elections():
    """每场选举存两个 CSV：村里级得票，以及官方县市合计（只用来核对）。"""
    cols = ["ris_prv_code", "ris_city_code", "ris_dept_code", "li_code", "area_name",
            "cand_no", "cand_name", "party_name", "ticket_num", "is_victor"]

    def rows(subject, theme, level, area="00_000_00_000_0000"):
        d = json.loads(get(CEC.format(subject=subject, theme=theme, level=level, area=area), ok=lambda b: b[:1] == b"{"))
        return [r for part in d.values() for r in part if r.get("is_vice") != "Y"]   # 副总统候选人是重复行

    for name, themes in ELECTIONS.items():
        county, village = [], []
        for subject, theme in themes:
            c = rows(subject, theme, "C")
            areas = sorted({f"{r['prv_code']}_{r['city_code']}_00_000_0000" for r in c})
            county += c
            with ThreadPoolExecutor(6) as ex:
                for part in ex.map(lambda a: rows(subject, theme, "L", a), areas):
                    village += part
        for kind, data in (("county", county), ("village", village)):
            with open(RAW / "D6_election" / f"{name}_{kind}.csv", "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, cols, extrasaction="ignore")
                w.writeheader()
                w.writerows(data)
    return {"name": "中央選舉委員會選舉資料庫", "version": f"2026 縣市長、2024 總統，{time.strftime('%Y-%m-%d')} 下载",
            "url": "https://db.cec.gov.tw/"}


def fetch_glo30():
    def one(t):
        n = f"Copernicus_DSM_COG_10_N{t[0]:02d}_00_E{t[1]:03d}_00_DEM"
        path = RAW / "D2b_glo30" / f"{n}.tif"
        if not path.exists():
            path.write_bytes(get(GLO30.format(n=n)))
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(one, TILES))
    return {"name": "Copernicus DEM GLO-30", "credit": "© DLR e.V. 2010–2014, © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA; all rights reserved",
            "version": "2021", "url": "https://registry.opendata.aws/copernicus-dem/"}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--pop", default="11009", help="人口统计年月（民国 yyymm）")
    a.add_argument("--income", default="110", help="所得年度（民国）")
    a = a.parse_args()
    for d in ("D1_village_boundary", "D2_dem100", "D2b_glo30", "D3_population", "D4_income", "D5_land", "D6_election"):
        (RAW / d).mkdir(parents=True, exist_ok=True)
    jobs = {"D1": fetch_boundary, "D2b": fetch_glo30, "D3": lambda: fetch_population(a.pop),
            "D4": lambda: fetch_income(a.income), "D6": fetch_elections, "land": fetch_land}
    with ThreadPoolExecutor(len(jobs)) as ex:
        s = {k: f.result() for k, f in {k: ex.submit(job) for k, job in jobs.items()}.items()}
    del s["land"]
    if any(p.suffix.lower() in {".tif", ".tiff", ".grd", ".asc"} for p in (RAW / "D2_dem100").rglob("*")):
        s["D2"] = {"name": "內政部100公尺網格數值地形模型資料", "version": "2014 上架", "url": "https://data.gov.tw/dataset/7507"}
    (RAW / "sources.json").write_text(json.dumps(dict(sorted(s.items())), ensure_ascii=False, indent=2), encoding="utf-8")
    print("完成")


if __name__ == "__main__":
    main()

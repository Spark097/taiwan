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
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "raw"
ATLAS = "https://registry.npmjs.org/taiwan-atlas/-/taiwan-atlas-2021.9.20.tgz"
LAND = "https://registry.npmjs.org/world-atlas/-/world-atlas-2.0.2.tgz"   # Natural Earth，公有领域
POP = "https://www.ris.gov.tw/rs-opendata/api/v1/datastore/ODRP014/{ym}?page={page}"
INCOME = "https://www.fia.gov.tw/WEB/fia/ias/ias{y}/{y}_165-9.csv"
CEC = "https://db.cec.gov.tw/static/elections/data/tickets/ELC/{subject}/{kind}/{theme}/{level}/{area}.json"
# 中选会选举资料库的主题代码：每场选举可由几个主题组成（直辖市长、县市长分开存）
ELECTIONS = {
    "mayor2026": [("C1", "30c6d409ffd4adbb8c006ce93b1527a1"), ("C2", "a6c6cd25c412b6f615fd67cf86a33ca1")],
    "president2024": [("P0", "4d83db17c1707e3defae5dc4d4e9c800")],
}
# 历届选举只到乡镇市区一级：(选举种类, 立委类别, 主题代码)。
# 县市长 2014 年以前分两年选（例如 1997 县市长 + 1998 直辖市长），1994 年用台湾省长 + 直辖市长；
# 立委 2008 年起用政党票（L4），之前没有政党票，用区域立委（L1）得票按政党加总。
HISTORY = {
    "president1996": [("P0", "00", "c818e628012243a0ea7eb3c3c3b81565")],
    "president2000": [("P0", "00", "bc69efc4ab84479137e749aac2078116")],
    "president2004": [("P0", "00", "38b0ef91b5866696f58891ecf69cb3c7")],
    "president2008": [("P0", "00", "54deeba50d3cc135f45018059c0cb062")],
    "president2012": [("P0", "00", "fddf766f2a250a2e3688d644fda346d2")],
    "president2016": [("P0", "00", "61b4dda0ebac3332203ef3729a9a0ada")],
    "president2020": [("P0", "00", "1f7d9f4f6bfe06fdaf4db7df2ed4d60c")],
    "mayor1994": [("C1", "00", "81714e9f8f0072a65451bac5810796fa"), ("P9", "00", "d481d94fcff52489444d1c90a0dd304c")],
    "mayor1998": [("C1", "00", "1cc537ea416941769d8e715a4c37ee6b"), ("C2", "00", "8a062c6eb5089dceb912a02713b136d8")],
    "mayor2002": [("C1", "00", "a31daef43bd42a9613254e2d3d18fdbd"), ("C2", "00", "333346bf02c9949349a6735cebaddf4f")],
    "mayor2006": [("C1", "00", "d2ce132760640611c410338a3136e810"), ("C2", "00", "0da76d11a1f55dded2bbc358b26cd293")],
    "mayor2010": [("C1", "00", "e613c42ee1eddb1fc8c7a75a420ef033"), ("C2", "00", "ca9356e2d1cdde43ef4f7115f4898bf5")],
    "mayor2014": [("C1", "00", "45ca615ee3ff7b12238c79783524bd8f"), ("C2", "00", "4d5371ae79267a6fd9bb78199c636cfb")],
    "mayor2018": [("C1", "00", "a0222f6529a3ff2192a1a04f209eaac3"), ("C2", "00", "f75e94cad2958f8764f9d090e72b5567")],
    # 嘉义市 2022 年因候选人过世延到 12 月 18 日投票
    "mayor2022": [("C1", "00", "05cc7b904c7a30cc7c88d5b10898c98e"), ("C2", "00", "63615098f5afa8ec53159c4a86fc01d3"),
                  ("C2", "00", "1275d73551f2c0caf202e803b1766057")],
    "legislator1995": [("L0", "L1", "6237bc063b6f73a057e6fc4a0d857f54")],
    "legislator1998": [("L0", "L1", "b09574a77dbe889722955d9fd9f3cb6b")],
    "legislator2001": [("L0", "L1", "dbf33acb7a3fdbef8add05a981734a75")],
    "legislator2004": [("L0", "L1", "d36526e5df9fd2ca60c91b0efba2cbf9")],
    "legislator2008": [("L0", "L4", "a4a2d8b6a7d8aa63d053f7feded7f8c1")],
    "legislator2012": [("L0", "L4", "49aafb9a733932d689dc0373a81b3966")],
    "legislator2016": [("L0", "L4", "65210a966683a5012513f09648b9463d")],
    "legislator2020": [("L0", "L4", "e002307160cbb898376da0c9cbb9ba16")],
    "legislator2024": [("L0", "L4", "e753a8e7a7bcc09fa51d1aea0024a843")],
}
GLO30 = "https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif"
# 含陆地的 1°×1° 图幅（北纬, 东经）
TILES = [(21, 120), (21, 121), (22, 120), (22, 121), (23, 119), (23, 120), (23, 121), (24, 118),
         (24, 119), (24, 120), (24, 121), (24, 122), (25, 119), (25, 121), (25, 122), (26, 119), (26, 120)]


AGE_MONTHS = ("10711", "10812", "11111", "11212", "11511")   # 2018 县市长、2020 总统、2022 县市长、2024 总统、2026 县市长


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


def fetch_ages():
    """五次大选前一个月底（或当月）的年龄结构：各里单一年龄人口，男女相加，存成每次一个 CSV。官方接口最早到 2018 年。"""
    ages = [f"{a:03d}" for a in range(100)] + ["100up"]

    def one(ym):
        path = RAW / "D8_age" / f"{ym}.csv"
        if path.exists():   # 过去月份的资料不会再变
            return
        page = lambda p: json.loads(get(POP.format(ym=ym, page=p), ok=lambda b: b'"responseData"' in b))
        first = page(1)
        rows = [r for d in [first, *map(page, range(2, int(first["totalPage"]) + 1))] for r in d["responseData"]]
        if len(rows) != int(first["totalDataSize"]):
            sys.exit(f"{ym} 年龄数据不完整：{len(rows)} / {first['totalDataSize']}")
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["site_id", "village", "people_total", *ages])
            for r in rows:
                w.writerow([r["site_id"], r["village"], r["people_total"], *(int(r[f"people_age_{a}_m"]) + int(r[f"people_age_{a}_f"]) for a in ages)])
    with ThreadPoolExecutor(3) as ex:
        list(ex.map(one, AGE_MONTHS))
    return {"name": "村里戶數、單一年齡人口（各次选举前）", "version": "、".join(f"{int(m[:3]) + 1911}-{m[3:]}" for m in AGE_MONTHS), "url": "https://data.gov.tw/dataset/77132"}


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
        d = json.loads(get(CEC.format(subject=subject, kind="00", theme=theme, level=level, area=area), ok=lambda b: b[:1] == b"{"))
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
    return {"name": "中央選舉委員會選舉資料庫", "version": f"1994 至 2026 年總統、縣市長、立委，{time.strftime('%Y-%m-%d')} 下载",
            "url": "https://db.cec.gov.tw/"}


def fetch_history():
    """历届选举的乡镇市区得票。逐县市加总后要和官方县市合计相符，否则停下。"""
    def rows(theme, level, area, may_miss=False):
        url = CEC.format(subject=theme[0], kind=theme[1], theme=theme[2], level=level, area=area)
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                d = json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 404 and may_miss:
                return []
            d = json.loads(get(url, ok=lambda b: b[:1] == b"{"))
        except (OSError, http.client.HTTPException, ValueError):
            d = json.loads(get(url, ok=lambda b: b[:1] == b"{"))
        return [r for part in d.values() for r in part if r.get("is_vice") != "Y"]

    themes = [(key, t) for key, ts in HISTORY.items() for t in ts]
    with ThreadPoolExecutor(16) as ex:
        tops = list(ex.map(lambda kt: rows(kt[1], "C", "00_000_00_000_0000"), themes))
        # 同一个县市在不同年份的资料里代码不同，把见过的都记下来，依序试
        codes = {}
        for r in (r for top in tops for r in top):
            for a in (("prv_code", "city_code"), ("ris_prv_code", "ris_city_code")):
                codes.setdefault(r["area_name"], {})[f"{r[a[0]]}_{r[a[1]]}"] = 1

        redo = {}

        def one(job):
            (key, theme), county, want = job
            best = None
            for code in codes[county]:
                got = rows(theme, "D", f"{code}_00_000_0000", may_miss=True)
                off = sum(r["ticket_num"] for r in got) - want
                if got and off and theme[1] == "L1":
                    # 2004 年云林、台东的县市合计档重复计票，改和选区档核对
                    area = rows(theme, "A", f"{code}_00_000_0000", may_miss=True)
                    if sum(r["ticket_num"] for r in area) == off + want:
                        redo[key, county] = area
                        off = 0
                if got and (best is None or abs(off) < abs(best[0])):
                    best = off, got
                if got and not off:
                    break
            if best is None or abs(best[0]) > want * 0.002:   # 官方两份资料偶有出入，容许千分之二
                return f"{key} {county}：乡镇加总与官方合计 {want} 差 {best and best[0]}"
            if best[0]:
                print(f"  {key} {county}：乡镇加总与官方合计差 {best[0]} 票")
            return [{"key": key, "county": county, "town": r["area_name"], "cand": r.get("cand_name") or "",
                     "party": r["party_name"], "votes": r["ticket_num"]} for r in best[1]]
        jobs, tally = [], []
        for (key, theme), top in zip(themes, tops):
            sums = {}
            for r in top:
                sums[r["area_name"]] = sums.get(r["area_name"], 0) + r["ticket_num"]
                tally.append({"key": key, "county": r["area_name"], "cand": r.get("cand_name") or "", "party": r["party_name"],
                              "votes": r["ticket_num"], "won": "*" in (r.get("is_victor") or "")})
            jobs += [((key, theme), c, n) for c, n in sums.items() if n]
        parts = list(ex.map(one, jobs))
    wrong = [p for p in parts if isinstance(p, str)]
    if wrong:
        sys.exit("\n".join(wrong))
    towns = [r for part in parts for r in part]
    for (key, county), area in redo.items():
        print(f"  {key} {county}：县市合计档有误，改用选区档")
        tally = [r for r in tally if (r["key"], r["county"]) != (key, county)] + [
            {"key": key, "county": county, "cand": r["cand_name"], "party": r["party_name"], "votes": r["ticket_num"],
             "won": "*" in (r.get("is_victor") or "")} for r in area]
    for name, data in (("history_town", towns), ("history_county", tally)):
        with open(RAW / "D6_election" / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, data[0])
            w.writeheader()
            w.writerows(data)


def fetch_ballots():
    """每场选举的投票人数、选举人数，以及全国性公投的同意、不同意票，都到乡镇市区。

    逐县市加总后要和官方县市合计相符，否则停下。
    """
    base = "https://db.cec.gov.tw/static/"

    def rows(path, may_miss=False):
        for i in range(4):
            try:
                with urllib.request.urlopen(base + path, timeout=60) as r:
                    return [x for part in json.loads(r.read()).values() for x in part]
            except urllib.error.HTTPError as e:
                if e.code == 404 and may_miss:
                    return []
                err = e
            except (OSError, http.client.HTTPException, ValueError) as e:
                err = e
            time.sleep(2 ** i)
        sys.exit(f"下载失败 {base + path}：{err}")

    cases = [t for part in json.loads(get(base + "referendums/list/N.json")) for t in part["theme_items"]]
    ref = [{"key": f"ref{t['vote_date'][:4]}-{t['case_no']}", "date": t["vote_date"], "no": t["case_no"], "type": t["case_type"],
            "topic": t["topic"], "result": t["vote_result"], "theme": t["theme_id"]} for t in cases if t["has_data"]]
    with open(RAW / "D7_referendum" / "cases.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ref[0])
        w.writeheader()
        w.writerows(ref)
    themes = [(key, f"elections/data/profiles/ELC/{t[0]}/{t[1]}/{t[2]}") for key, ts in HISTORY.items() for t in ts]
    themes += [(key, f"elections/data/profiles/ELC/{s}/00/{t}") for key, ts in ELECTIONS.items() for s, t in ts]
    themes += [(r["key"], f"referendums/data/profiles/{r['type']}/{r['theme']}") for r in ref]
    cols = ["votable_population", "vote_ticket", "agree_ticket", "disagree_ticket"]
    total = lambda rs: [sum(r.get(c) or 0 for r in rs) for c in cols]
    with ThreadPoolExecutor(16) as ex:
        tops = list(ex.map(lambda t: rows(t[1] + "/C/00_000_00_000_0000.json"), themes))
        codes = {}   # 同一个县市在不同年份的资料里代码不同
        for r in (r for top in tops for r in top):
            for a in (("prv_code", "city_code"), ("ris_prv_code", "ris_city_code")):
                if r.get(a[0]):
                    codes.setdefault(r["area_name"], {})[f"{r[a[0]]}_{r[a[1]]}"] = 1

        def one(job):
            (key, path), county, want = job
            best = None
            for code in codes[county]:
                got = rows(f"{path}/D/{code}_00_000_0000.json", may_miss=True)
                off = max(abs(a - b) for a, b in zip(total(got), want))
                if got and (best is None or off < best[0]):
                    best = off, got
                if got and not off:
                    break
            if best is None or best[0] > want[0] * 0.003:
                return f"{key} {county}：乡镇加总与官方合计 {want} 差 {best and best[0]}"
            if best[0]:
                print(f"  {key} {county} 投票人数：乡镇加总与官方合计差 {best[0]}")
            return [[key, county, r["area_name"]] + [r.get(c) or 0 for c in cols] for r in best[1]]
        jobs, tally = [], []
        for theme, top in zip(themes, tops):
            for county in dict.fromkeys(r["area_name"] for r in top):
                want = total([r for r in top if r["area_name"] == county])
                if want[1]:
                    tally.append([theme[0], county] + want)
                    jobs.append((theme, county, want))
        parts = list(ex.map(one, jobs))
    wrong = [p for p in parts if isinstance(p, str)]
    if wrong:
        sys.exit("\n".join(wrong))
    for name, head, data in (("ballots_county", ["key", "county"], tally),
                             ("ballots_town", ["key", "county", "town"], [r for p in parts for r in p])):
        with open(RAW / "D7_referendum" / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(head + ["eligible", "voted", "agree", "disagree"])
            w.writerows(data)
    return {"name": "中央選舉委員會公民投票資料庫（含歷次投票率）", "version": f"2004 至 2026 年全國性公投，{time.strftime('%Y-%m-%d')} 下载",
            "url": "https://db.cec.gov.tw/Referendum"}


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
    for d in ("D1_village_boundary", "D2_dem100", "D2b_glo30", "D3_population", "D4_income", "D5_land", "D6_election", "D7_referendum", "D8_age"):
        (RAW / d).mkdir(parents=True, exist_ok=True)
    jobs = {"D1": fetch_boundary, "D2b": fetch_glo30, "D3": lambda: fetch_population(a.pop),
            "D4": lambda: fetch_income(a.income), "D6": fetch_elections, "D7": fetch_ballots, "D8": fetch_ages, "history": fetch_history, "land": fetch_land}
    with ThreadPoolExecutor(len(jobs)) as ex:
        s = {k: f.result() for k, f in {k: ex.submit(job) for k, job in jobs.items()}.items()}
    del s["land"], s["history"]
    if any(p.suffix.lower() in {".tif", ".tiff", ".grd", ".asc"} for p in (RAW / "D2_dem100").rglob("*")):
        s["D2"] = {"name": "內政部100公尺網格數值地形模型資料", "version": "2014 上架", "url": "https://data.gov.tw/dataset/7507"}
    (RAW / "sources.json").write_text(json.dumps(dict(sorted(s.items())), ensure_ascii=False, indent=2), encoding="utf-8")
    print("完成")


if __name__ == "__main__":
    main()

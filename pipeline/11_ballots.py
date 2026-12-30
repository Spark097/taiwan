"""历次投票率与全国性公投，换算到今天的乡镇市区，输出 web/packs/taiwan/data/ballots.json。

towns 是乡镇顺序；turnout[场次] 每项 [投票人数, 选举人数]，votes[案] 每项 [同意, 不同意]，都按这个顺序排。
extra 是只有县市合计、没有分区数字的投票率。
"""
import json

import pandas as pd

from common import RAW, WEB_DATA, relabel, town_locator

# 官方题目常有双重否定，这里写明「同意」和「不同意」各代表什么；ref 是拿来比较政党立场的那场选举
CASES = {
    "ref2004-1": ("强化国防", "赞成加买反飞弹装备", "反对加买", "president2004"),
    "ref2004-2": ("对等谈判", "赞成与中共协商", "反对协商", "president2004"),
    "ref2008-3": ("讨回国民党党产", "赞成立法追讨", "反对立法追讨", "legislator2008"),
    "ref2008-4": ("追究领导人责任", "赞成立法追究贪腐", "反对立法追究", "legislator2008"),
    "ref2008-5": ("以台湾名义入联合国", "赞成用「台湾」加入", "反对", "president2008"),
    "ref2008-6": ("务实名称返联合国", "赞成用弹性名称重返", "反对", "president2008"),
    "ref2018-7": ("火力发电每年减 1%", "赞成减少", "反对", "president2020"),
    "ref2018-8": ("停建燃煤电厂", "赞成停建", "反对", "president2020"),
    "ref2018-9": ("禁止日本核灾区食品", "赞成继续禁止", "反对禁止", "president2020"),
    "ref2018-10": ("民法婚姻限一男一女", "反对同婚写进民法", "不赞成这个限制", "president2020"),
    "ref2018-11": ("中小学不教同志教育", "反对中小学同志教育", "支持可以教", "president2020"),
    "ref2018-12": ("同性伴侣另立专法", "赞成用民法以外的方式保障", "反对另立", "president2020"),
    "ref2018-13": ("以台湾名义参加东奥", "赞成用「台湾」参赛", "反对改名", "president2020"),
    "ref2018-14": ("民法保障同性婚姻", "赞成同婚写进民法", "反对写进民法", "president2020"),
    "ref2018-15": ("性平教育含同志教育", "赞成写进法律", "反对", "president2020"),
    "ref2018-16": ("以核养绿", "赞成废除 2025 年停用核电的期限", "赞成保留期限", "president2020"),
    "ref2021-17": ("重启核四", "赞成启用核四", "反对启用", "president2020"),
    "ref2021-18": ("禁止莱猪进口", "赞成禁止", "反对禁止", "president2020"),
    "ref2021-19": ("公投绑大选", "赞成和选举同日", "反对绑在一起", "president2020"),
    "ref2021-20": ("三接迁离藻礁", "赞成迁走接收站", "反对迁走", "president2020"),
    "ref2022-1": ("18 岁公民权修宪", "赞成 18 岁可投票", "反对", "president2024"),
    "ref2025-21": ("重启核三", "赞成核三继续运转", "反对运转", "president2024"),
    "ref2026-22": ("废除非核家园", "赞成使用核电", "反对，保留非核家园", "president2024"),
}

# 中选会 2006 年高雄市的分区投票人数有误（例如盐埕区选举人比前后两届多六成），全市合计正常，所以只留合计
BROKEN = [("mayor2006", "高雄市")]


def main():
    names = [t["county"] + t["town"] for t in json.loads((WEB_DATA / "districts.json").read_text(encoding="utf-8"))["towns"]]
    locate = town_locator()
    t = pd.read_csv(RAW / "D7_referendum" / "ballots_town.csv")
    for c in ("county", "town"):
        t[c] = t[c].str.replace("臺", "台").str.strip()
    relabel(t)
    where = {k: "".join(locate(*k)) for k in t[["county", "town"]].drop_duplicates().itertuples(index=False, name=None)}
    t["id"] = [where[k] for k in zip(t["county"], t["town"])]
    extra = {}
    for key, county in BROKEN:
        rows = t[(t["key"] == key) & (t["county"] == county)]
        extra.setdefault(key, {})[county] = [int(rows["voted"].sum()), int(rows["eligible"].sum())]
        t = t.drop(rows.index)
    g = t.groupby(["key", "id"])[["eligible", "voted", "agree", "disagree"]].sum()

    def table(key, a, b):
        x = g.loc[key].reindex(names)
        return [None if pd.isna(v) else [int(v), int(n)] for v, n in zip(x[a], x[b])]
    raw = pd.read_csv(RAW / "D7_referendum" / "cases.csv", dtype=str).set_index("key")
    if set(raw.index) != set(CASES):
        raise SystemExit(f"公投清单有变动，请在 CASES 补上：{set(raw.index) ^ set(CASES)}")
    cases = []
    for key, (name, yes, no, ref) in CASES.items():
        r, s = raw.loc[key], g.loc[key].sum()
        passed = r["result"] == "Y"
        # 2018 年以前要过半数选举人投票；之后改成同意票达选举人四分之一且多于不同意票；修宪要过半数选举人同意
        if r["type"] == "A":
            rule, ok = "修宪要同意票超过选举人的一半", s["agree"] > s["eligible"] / 2
        elif r["date"] < "2018":
            rule, ok = "当时要一半以上的选举人投票才有效", s["voted"] > s["eligible"] / 2 and s["agree"] > s["disagree"]
        else:
            rule, ok = "同意票要多于不同意票，且达选举人的四分之一", s["agree"] > s["disagree"] and s["agree"] >= s["eligible"] / 4
        if ok != passed:
            raise SystemExit(f"{key} 按规则推算的结果和官方不同")
        cases.append({"key": key, "date": r["date"], "no": "修宪" if r["type"] == "A" else f"第 {r['no']} 案", "name": name, "yes": yes,
                      "against": no, "topic": " ".join(r["topic"].split()), "passed": passed, "rule": rule, "ref": ref})
    doc = {"towns": names, "cases": cases, "votes": {c["key"]: table(c["key"], "agree", "disagree") for c in cases},
           "turnout": {k: table(k, "voted", "eligible") for k in sorted(t["key"].unique())}, "extra": extra}
    path = WEB_DATA / "ballots.json"
    path.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"  {len(cases)} 案公投，{len(doc['turnout'])} 场投票率 → {path}（{path.stat().st_size / 1e3:.0f} KB）")


if __name__ == "__main__":
    main()

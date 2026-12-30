"""各步骤共用的路径与常量。"""
import json
from pathlib import Path

import h3
import geopandas as gpd
from shapely.geometry import Polygon

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw"
OUT = ROOT / "pipeline" / "out"
WEB_DATA = ROOT / "web" / "packs" / "taiwan" / "data"
OUT.mkdir(parents=True, exist_ok=True)
WEB_DATA.mkdir(parents=True, exist_ok=True)

H3_RES = 7
WGS84 = "EPSG:4326"
# 面积一律在以台湾为中心的等积投影上算；TM2 121 分带到金门已偏出 3 度，面积会失真
EQUAL_AREA = "+proj=laea +lat_0=24 +lon_0=120.5 +datum=WGS84 +units=m"


def hex_polygon(cell):
    return Polygon([(lng, lat) for lat, lng in h3.cell_to_boundary(cell)])


def hex_frame(cells):
    cells = list(cells)
    return gpd.GeoDataFrame({"h3": cells}, geometry=[hex_polygon(c) for c in cells], crs=WGS84)


# 旧资料的县市、乡镇名称 → 今天的名称
COUNTY = {"台北縣": "新北市", "台中縣": "台中市", "台南縣": "台南市", "高雄縣": "高雄市", "桃園縣": "桃園市"}
TOWN = {("彰化縣", "褔興鄉"): "福興鄉",   # 官方资料的错字
        ("高雄縣", "三民鄉"): "那瑪夏區", ("台南市", "中區"): "中西區", ("台南市", "西區"): "中西區",
        ("彰化縣", "員林鎮"): "員林市", ("苗栗縣", "頭份鎮"): "頭份市"}


def town_locator():
    """返回 locate(旧县市, 旧乡镇) → 今天的 (县市, 乡镇)；今天的名称里「台」「臺」混用，比对时统一。"""
    now = json.loads((WEB_DATA / "districts.json").read_text(encoding="utf-8"))["towns"]
    place = {(t["county"], t["town"].replace("臺", "台")): (t["county"], t["town"]) for t in now}

    def locate(county, town):
        c = COUNTY.get(county, county)
        for name in (TOWN.get((county, town)), town, town[:-1] + "區"):
            if (c, name) in place:
                return place[c, name]
        raise SystemExit(f"对应不到今天的乡镇：{county}{town}")
    return locate


# 中选会资料库里 1997、2001 年县市长选举，这几个县市的乡镇名称整批贴错（县市合计正确）：{资料上的名称: 真正的乡镇}。
# 对应关系由选举人数配对得出，再用 2001 年同一天投票的立委选举核对：投票率、选举人数都吻合（见 checks/verify.py）
MISLABELED = {
    "基隆市": {"七堵區": "信義區", "中山區": "仁愛區", "仁愛區": "暖暖區", "信義區": "七堵區", "安樂區": "中山區", "暖暖區": "安樂區"},
    "台中市": {"北區": "南區", "南區": "北區", "東區": "西區", "西區": "東區"},
    "苗栗縣": {"三灣鄉": "三義鄉", "三義鄉": "頭份鎮", "公館鄉": "苑裡鎮", "卓蘭鎮": "獅潭鄉", "南庄鄉": "西湖鄉", "大湖鄉": "造橋鄉", "後龍鎮": "公館鄉", "獅潭鄉": "三灣鄉", 
              "竹南鎮": "南庄鄉", "苑裡鎮": "大湖鄉", "西湖鄉": "後龍鎮", "通霄鎮": "卓蘭鎮", "造橋鄉": "銅鑼鄉", "銅鑼鄉": "竹南鎮", "頭份鎮": "頭屋鄉", "頭屋鄉": "通霄鎮"},
    "彰化縣": {"二林鎮": "芳苑鄉", "伸港鄉": "芬園鄉", "和美鎮": "秀水鄉", "大城鄉": "竹塘鄉", "大村鄉": "溪湖鎮", "永靖鄉": "田中鎮", "溪州鄉": "二林鎮", "溪湖鎮": "大村鄉", 
              "田中鎮": "永靖鄉", "福興鄉": "伸港鄉", "秀水鄉": "福興鄉", "竹塘鄉": "溪州鄉", "線西鄉": "花壇鄉", "芬園鄉": "和美鎮", "花壇鄉": "鹿港鎮", "芳苑鄉": "大城鄉", 
              "鹿港鎮": "線西鄉"},
    "嘉義縣": {"中埔鄉": "竹崎鄉", "六腳鄉": "義竹鄉", "大林鎮": "溪口鄉", "布袋鎮": "水上鄉", "新港鄉": "民雄鄉", "朴子市": "東石鄉", "東石鄉": "鹿草鄉", "梅山鄉": "六腳鄉", 
              "民雄鄉": "大林鎮", "水上鄉": "布袋鎮", "溪口鄉": "新港鄉", "竹崎鄉": "梅山鄉", "義竹鄉": "中埔鄉", "鹿草鄉": "朴子市"},
    "花蓮縣": {"吉安鄉": "新城鄉", "壽豐鄉": "吉安鄉", "富里鄉": "萬榮鄉", "新城鄉": "鳳林鎮", "玉里鎮": "秀林鄉", "瑞穗鄉": "富里鄉", "秀林鄉": "玉里鎮", "萬榮鄉": "瑞穗鄉", 
              "鳳林鎮": "壽豐鄉"},
    "金門縣": {"金寧鄉": "金沙鎮", "金沙鎮": "金寧鄉"},
}


# 台中县只有 1997 年贴错；没有同日选举可核对，由选举人数（误差 1.2% 以内）和得票分布判定，把握略低
MISLABELED_1997 = {
    "台中縣": {"后里鄉": "潭子鄉", "外埔鄉": "烏日鄉", "大安鄉": "大肚鄉", "大甲鎮": "沙鹿鎮", "大肚鄉": "霧峰鄉", "大里市": "東勢鎮",
              "大雅鄉": "石岡鄉", "太平市": "大甲鎮", "太平鄉": "大甲鎮", "新社鄉": "外埔鄉", "東勢鎮": "清水鎮", "梧棲鎮": "神岡鄉",
              "沙鹿鎮": "后里鄉", "清水鎮": "梧棲鎮", "潭子鄉": "新社鄉", "烏日鄉": "龍井鄉", "石岡鄉": "大安鄉", "神岡鄉": "大雅鄉",
              "霧峰鄉": "大里市", "龍井鄉": "太平市"},
}


def relabel(t):
    """改正贴错的乡镇名称；t 有 key、county、town 三栏，「臺」已统一成「台」。"""
    for keys, table in ((["mayor1998", "mayor2002"], MISLABELED), (["mayor1998"], MISLABELED_1997)):
        hit = t["key"].isin(keys) & t["county"].isin(table)
        t.loc[hit, "town"] = [table[c].get(n, n) for c, n in zip(t.loc[hit, "county"], t.loc[hit, "town"])]
    return t

"""各步骤共用的路径与常量。"""
from pathlib import Path

import h3
import geopandas as gpd
from shapely.geometry import Polygon

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw"
OUT = ROOT / "pipeline" / "out"
WEB_DATA = ROOT / "web" / "data"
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

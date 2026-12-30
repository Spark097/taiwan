"""欧洲 + 地中海底图：输出 web/packs/punish/data/{land.json, cells.json}。

- land.json：Natural Earth 1:50m 陆地（公有领域，取自 world-atlas 套件），裁到 VIEW，作为地图底色
- cells.json：陆地上的 H3 格（res 4，每格约 1,770 km²），以及跨海的连接：
  两格陆地之间隔着不超过 SEA_HOPS 格的海，且陆路不相邻，就算一条海路（西西里—突尼斯、克里特—伯罗奔尼撒之类）

不依赖台湾管线的原始数据，单独执行：python -I pipeline/europe.py
"""
import io
import json
import tarfile
import urllib.request
from collections import deque
from pathlib import Path

import geopandas as gpd
import h3
import shapely

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw" / "europe"
OUT = ROOT / "web" / "packs" / "punish" / "data"
LAND = "https://registry.npmjs.org/world-atlas/-/world-atlas-2.0.2.tgz"
VIEW = (-11, 30, 42, 71)       # 西、南、东、北
RES = 4
SEA_HOPS = 4                   # 最多跨几格海（res 4 格心相距约 40 km，4 格约 160 km）


def land_topo():
    path = RAW / "land-50m.json"
    if not path.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(LAND, timeout=120) as r, tarfile.open(fileobj=io.BytesIO(r.read())) as t:
            path.write_bytes(t.extractfile("package/land-50m.json").read())
    return path


def main():
    land = gpd.read_file(land_topo(), layer="land").set_crs(4326, allow_override=True)
    parts = gpd.GeoSeries(land.make_valid().clip(VIEW), crs=4326).explode(index_parts=False)
    parts = parts[parts.geom_type == "Polygon"]
    OUT.mkdir(parents=True, exist_ok=True)
    shapes = gpd.GeoSeries(shapely.set_precision(parts.simplify(0.02).values, 0.01), crs=4326)
    (OUT / "land.json").write_text(shapes[~shapes.is_empty].to_json(drop_id=True), encoding="utf-8")

    # 格心落在陆地上的格子；小岛一格都没有时，补上它重心所在的那一格
    cells = set()
    for poly in parts:
        got = h3.geo_to_cells(poly, RES)
        cells |= set(got) if got else {h3.latlng_to_cell(poly.centroid.y, poly.centroid.x, RES)}
    west, south, east, north = VIEW
    cells = {c for c in cells if (lambda p: south <= p[0] <= north and west <= p[1] <= east)(h3.cell_to_latlng(c))}

    # 海路：从每个沿海格子出发，只走海格，最多 SEA_HOPS 步，碰到的陆地格
    links = {}
    for c in cells:
        seen, todo = {c: 0}, deque([c])
        while todo:
            x = todo.popleft()
            for n in h3.grid_disk(x, 1):
                if n in seen:
                    continue
                seen[n] = seen[x] + 1
                if n in cells:
                    if seen[n] > 1 and n not in h3.grid_disk(c, 1):
                        key = tuple(sorted((c, n)))
                        links[key] = min(links.get(key, 99), seen[n] - 1)
                elif seen[n] <= SEA_HOPS:
                    todo.append(n)
    # 只留"陆路走不到或要绕很远"的海路，免得海岸线上到处是捷径
    near = {}
    def land_steps(a, b, cap=12):
        seen, todo = {a: 0}, deque([a])
        while todo:
            x = todo.popleft()
            if x == b:
                return seen[x]
            if seen[x] >= cap:
                continue
            for n in h3.grid_disk(x, 1):
                if n in cells and n not in seen:
                    seen[n] = seen[x] + 1
                    todo.append(n)
        return 99
    sea = [[a, b, s] for (a, b), s in sorted(links.items()) if land_steps(a, b) > 3 * (s + 1)]

    data = {"res": RES, "cells": sorted(cells), "sea": sea}
    (OUT / "cells.json").write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    print(f"  {len(cells)} 格陆地，{len(sea)} 条海路；land.json {(OUT / 'land.json').stat().st_size / 1e3:.0f} KB，"
          f"cells.json {(OUT / 'cells.json').stat().st_size / 1e3:.0f} KB")


if __name__ == "__main__":
    main()

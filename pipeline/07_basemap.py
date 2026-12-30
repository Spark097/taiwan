"""输出 web/packs/taiwan/data/land.json：台湾周边的陆地轮廓（Natural Earth 1:10m），作为网页自带的底图。

台湾、澎湖等由格子本身表示，所以从轮廓里去掉，避免和格子边缘对不齐。
"""
import geopandas as gpd
import shapely

from common import OUT, RAW, WEB_DATA, WGS84

VIEW = (108, 14, 132, 34)


def main():
    land = gpd.read_file(RAW / "D5_land" / "land-10m.json", layer="land").set_crs(WGS84, allow_override=True)
    parts = gpd.GeoSeries(land.make_valid().clip(VIEW), crs=WGS84).explode(index_parts=False)
    parts = parts[parts.geom_type == "Polygon"]
    grid = gpd.read_parquet(OUT / "grid.parquet").union_all()
    parts = parts[~parts.intersects(grid)]
    parts = gpd.GeoSeries(shapely.set_precision(parts.simplify(0.003).values, 0.001), crs=WGS84)
    path = WEB_DATA / "land.json"
    path.write_text(parts[~parts.is_empty].to_json(drop_id=True), encoding="utf-8")
    print(f"  {len(parts)} 块陆地 → {path}（{path.stat().st_size / 1e3:.0f} KB）")


if __name__ == "__main__":
    main()

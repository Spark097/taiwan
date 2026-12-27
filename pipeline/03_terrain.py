"""把 DEM 聚合到每一格：平均海拔、海拔标准差、平均坡度、地形类别。

主数据是 D2（内政部 100m DEM）。D2 没有覆盖到的格子（部分离岛）用 D2b
（Copernicus GLO-30，先聚合成约 100m）补上，来源记在 dem_source 字段。
只统计陆地上的像元，海面的 0 不会拉低沿海格子的海拔。
"""
import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.enums import Resampling
from rasterio.features import rasterize
from rasterio.windows import from_bounds

from common import OUT, RAW

MIN_COVER = 0.5      # 一格的陆地像元里至少一半有值，才采用该数据源
SEA_LEVEL_MIN = -50  # 低于此值视为无效


def slope_deg(z, dx, dy):
    gy, gx = np.gradient(z, dy, dx)
    return np.degrees(np.arctan(np.hypot(gx, gy)))


def zonal(path, grid, land, shrink=1):
    """返回以 h3 为索引的逐格累计量：n_land、n、sum、sum2、slope_sum、n_slope。"""
    with rasterio.open(path) as src:
        g = grid.to_crs(src.crs)
        g = g.cx[src.bounds.left:src.bounds.right, src.bounds.bottom:src.bounds.top].reset_index(drop=True)
        if g.empty:
            return None
        l, b, r, t = g.total_bounds
        l, b = max(l, src.bounds.left), max(b, src.bounds.bottom)
        r, t = min(r, src.bounds.right), min(t, src.bounds.top)
        win = from_bounds(l, b, r, t, src.transform).round_offsets().round_lengths()
        shape = (max(2, int(win.height) // shrink), max(2, int(win.width) // shrink))
        z = src.read(1, window=win, out_shape=shape, masked=True,
                     resampling=Resampling.average if shrink > 1 else Resampling.nearest)
        z = z.astype("float64").filled(np.nan)
        z[z < SEA_LEVEL_MIN] = np.nan
        tr = src.window_transform(win) * rasterio.Affine.scale(win.width / shape[1], win.height / shape[0])
        dx, dy = tr.a, -tr.e
        if src.crs.is_geographic:
            lat = (b + t) / 2
            dx, dy = dx * 111320 * np.cos(np.radians(lat)), dy * 110574
        ids = rasterize(((s, i + 1) for i, s in enumerate(g.geometry)), shape, transform=tr, dtype="int32")
        on_land = rasterize(land.to_crs(src.crs).cx[l:r, b:t].geometry, shape, transform=tr,
                            all_touched=True, dtype="uint8")
    ids[on_land == 0] = 0
    s = slope_deg(z, dx, dy)
    ok, ok_s = np.isfinite(z), np.isfinite(s)
    count = lambda mask, val=None: np.bincount(
        ids[mask], None if val is None else val[mask], minlength=len(g) + 1)[1:]
    return pd.DataFrame({
        "n_land": count(ids > 0), "n": count(ok), "sum": count(ok, z), "sum2": count(ok, z * z),
        "n_slope": count(ok_s), "slope_sum": count(ok_s, s)}, index=g["h3"])


def aggregate(paths, grid, land, shrink=1):
    frames = [f for p in paths if (f := zonal(p, grid, land, shrink)) is not None]
    if not frames:
        return pd.DataFrame(columns=["elev", "elev_std", "slope", "cover"], dtype="float64")
    a = pd.concat(frames).groupby(level=0).sum()
    a = a[a["n"] > 0]
    mean = a["sum"] / a["n"]
    return pd.DataFrame({
        "elev": mean,
        "elev_std": np.sqrt((a["sum2"] / a["n"] - mean ** 2).clip(lower=0)),
        "slope": a["slope_sum"] / a["n_slope"].where(a["n_slope"] > 0),
        "cover": a["n"] / a["n_land"]})


def classify(elev, slope):
    if pd.isna(elev):
        return None
    if elev > 1000:
        return "mountain"
    return "hill" if elev >= 200 or slope > 8 else "plain"


def rasters(folder):
    return sorted(p for p in (RAW / folder).rglob("*") if p.suffix.lower() in {".tif", ".tiff", ".grd", ".asc"})


def main():
    grid = gpd.read_parquet(OUT / "grid.parquet")[["h3", "geometry"]]
    land = gpd.read_parquet(OUT / "villages.parquet")[["geometry"]]
    main_dem = aggregate(rasters("D2_dem100"), grid, land)
    main_dem = main_dem[main_dem["cover"] >= MIN_COVER]
    rest = grid[~grid["h3"].isin(main_dem.index)]
    fill = aggregate(rasters("D2b_glo30"), rest, land, shrink=3)
    t = pd.concat([main_dem.assign(dem_source="D2"), fill.assign(dem_source="D2b")])
    t = t.reindex(grid["h3"])
    t["terrain"] = [classify(e, s) for e, s in zip(t["elev"], t["slope"])]
    t.drop(columns="cover").rename_axis("h3").reset_index().to_parquet(OUT / "terrain.parquet", index=False)
    print(f"  {t['dem_source'].value_counts(dropna=False).to_dict()}  {t['terrain'].value_counts(dropna=False).to_dict()}")


if __name__ == "__main__":
    main()

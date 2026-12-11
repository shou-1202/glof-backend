from pathlib import Path
import shutil

import numpy as np
import rasterio
import geopandas as gpd
from whitebox.whitebox_tools import WhiteboxTools

from app.pipeline.images import RUNS_DIR, fresh_dir
from app.pipeline.indices import save_png

# name, file, colour map, log scale (same colours as notebook cell 2)
DEM_PREVIEWS = [
    ("dem",      "dem.tif",               "gray",      False, False),
    ("filled",   "filled_dem.tif",        "terrain",   False, False),
    ("fdir",     "flow_direction.tif",    "viridis",   False, False),
    ("facc",     "flow_accumulation.tif", "cubehelix", True,  False),
    ("streams",  "streams.tif",           "Blues",     False, True),
    ("strahler", "strahler_order.tif",    "plasma",    False, True),
]


def pixel_area_m2(path: Path) -> float:
    """Area of one pixel in square metres, also for a DEM in degrees."""
    with rasterio.open(path) as src:
        xres, yres = src.res
        if src.crs.is_geographic:
            lat = (src.bounds.top + src.bounds.bottom) / 2
            return xres * 111320 * np.cos(np.radians(lat)) * yres * 110574
        return xres * yres


def save_preview(tif: Path, png: Path, cmap: str, log: bool, zero_is_empty: bool) -> None:
    """Coloured picture of a one-band raster; nodata (and 0 if asked) transparent."""
    with rasterio.open(tif) as src:
        a = src.read(1).astype(np.float32)
        if src.nodata is not None:
            a[a == src.nodata] = np.nan
    if zero_is_empty:
        a[a <= 0] = np.nan
    if log:
        a[a <= 0] = np.nan
        a = np.log10(a)
    if not np.isfinite(a).any():
        raise ValueError(f"{tif.name} contains no data")
    lo, hi = float(np.nanmin(a)), float(np.nanmax(a))
    if lo == hi:
        lo = hi - 1
    save_png(a, png, cmap, lo, hi)

def run_dem(report, run_id: str, stream_area_km2: float) -> None:
    """Job task for Page 2: DEM hydrology, notebook cells 2 and 4."""
    if stream_area_km2 <= 0:
        raise ValueError("The stream start area must be above 0")

    run_dir = RUNS_DIR / run_id
    dems = sorted((run_dir / "dem").glob("*.tif*"))
    if len(dems) != 1:
        raise ValueError("Exactly one DEM is needed in dem/")

    out = fresh_dir(run_dir / "dem_analysis")
    shutil.copy(dems[0], out / "dem.tif")
    threshold = int(stream_area_km2 * 1e6 / pixel_area_m2(out / "dem.tif"))
    if threshold < 1:
        raise ValueError("The stream start area is smaller than one DEM pixel")

    wbt = WhiteboxTools()
    wbt.verbose = False

    def p(name: str) -> str:
        return str((out / name).resolve())

    steps = [
        ("Filling depressions", lambda: wbt.fill_depressions(p("dem.tif"), p("filled_dem.tif"))),
        ("D8 flow direction", lambda: wbt.d8_pointer(p("filled_dem.tif"), p("flow_direction.tif"))),
        ("Flow accumulation", lambda: wbt.d8_flow_accumulation(
            p("filled_dem.tif"), p("flow_accumulation.tif"), out_type="cells")),
        (f"Extracting streams ({threshold} cells)", lambda: wbt.extract_streams(
            p("flow_accumulation.tif"), p("streams.tif"), threshold=threshold)),
        ("Strahler order", lambda: wbt.strahler_stream_order(
            p("flow_direction.tif"), p("streams.tif"), p("strahler_order.tif"))),
        ("Streams to vector", lambda: wbt.raster_streams_to_vector(
            p("strahler_order.tif"), p("flow_direction.tif"), p("streams.shp"))),
    ]

    total = len(steps) + 1
    for i, (label, run_step) in enumerate(steps):
        report(i, total, label)
        if run_step() != 0:
            raise RuntimeError(f"WhiteboxTools failed at: {label}")

    report(len(steps), total, "Saving previews")
    with rasterio.open(out / "dem.tif") as src:
        crs = src.crs
    streams = gpd.read_file(out / "streams.shp").set_crs(crs, allow_override=True)
    value_col = next(c for c in streams.columns
                     if c != "geometry" and ("val" in c.lower() or "order" in c.lower()))
    streams["order"] = streams[value_col].astype(int)
    streams[["order", "geometry"]].to_crs("EPSG:4326").to_file(
        out / "streams.geojson", driver="GeoJSON")

    for name, tif, cmap, log, zero_is_empty in DEM_PREVIEWS:
        save_preview(out / tif, out / f"{name}.png", cmap, log, zero_is_empty)
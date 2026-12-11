from pathlib import Path
import re

import numpy as np
import rasterio
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

from app.pipeline.images import RUNS_DIR, fresh_dir

# Band positions in the 10-band files: B2 B3 B4 B5 B6 B7 B8 B8A B11 B12
GREEN, NIR, SWIR1 = 2, 7, 9
NO_CLASS = 255

def normalized_difference(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """(a-b) / (a+b); pixels where both bands are 0 become null"""
    nodata = (a==0) & (b==0)
    nd = (a-b) / (a+b + 1e-10)
    nd[nodata] = np.nan
    return nd

def classify(index: np.ndarray, threshold: float) -> np.ndarray:
    """1 where index>= threshold, 0 below it, NO_CLASS where there is no data"""
    out = np.full(index.shape, NO_CLASS, dtype=np.uint8)
    ok = np.isfinite(index)
    out[ok] = (index[ok]>=threshold).astype(np.uint8)
    return out

def save_tif(array: np.ndarray, like_path: Path, out_path: Path, dtype: str, nodata) -> None:
    """Save one band on the same grid as like_path."""
    with rasterio.open(like_path) as src:
        profile = src.profile.copy()
    profile.update(count=1, dtype=dtype, nodata=nodata, compress="lzw")
    with rasterio.open(out_path, "w", **profile) as dst:
        dst.write(array.astype(dtype), 1)

def save_png(array: np.ndarray, out_path: Path, cmap, vmin: float, vmax: float) -> None:
    """Coloured picture for the map; NaN pixels are transparent"""
    plt.imsave(out_path, array, cmap=cmap, vmin=vmin, vmax= vmax)

def date_of(path: Path)-> str:
    match = re.search(r"\d{4}-\d{2}-\d{2}", path.name)
    if not match:
        raise ValueError(f"No date (YYYY-MM-DD) in the file name {path.name}")
    return match.group(0)

def compute_indices(report, run_id: str, ndsi_threshold: float, ndwi_threshold: float) -> None:
    """Job task: NDSI and NDWI maps and their classes for every date."""
    for t in (ndsi_threshold, ndwi_threshold):
        if not -1 <= t <= 1:
            raise ValueError(f"Threshold {t} is outside -1 to 1")

    run_dir = RUNS_DIR / run_id
    files = sorted((run_dir / "grid" / "sentinel2").glob("*.tif"))
    if not files:
        raise ValueError("No gridded images: run image preparation step first")

    out = fresh_dir(run_dir / "indices")
    sides = [
        ("ndsi", SWIR1, ndsi_threshold, "RdBu", ["brown", "lightblue"]),
        ("ndwi", NIR, ndwi_threshold, "BrBG", ["tan", "blue"]),
    ]

    for i, f in enumerate(files):
        report(i, len(files), f"NDSI and NDWI for {f.name}")
        date = date_of(f)
        with rasterio.open(f) as src:
            green = src.read(GREEN).astype(np.float32)
            bands = {SWIR1: src.read(SWIR1).astype(np.float32),
                     NIR: src.read(NIR).astype(np.float32)}

        for name, band, threshold, cmap, colours in sides:
            index = normalized_difference(green, bands[band])
            classes = classify(index, threshold)

            save_tif(index, f, out / f"{name}_{date}.tif", "float32", np.nan)
            save_tif(classes, f, out / f"{name}_class_{date}.tif", "uint8", NO_CLASS)

            save_png(index, out / f"{name}_{date}.png", cmap, -1, 1)
            shown = np.where(classes == NO_CLASS, np.nan, classes)
            save_png(shown, out / f"{name}_class_{date}.png",
                     ListedColormap(colours), 0, 1)


from pathlib import Path
import shutil

import numpy as np
import re
import rasterio
from rasterio.warp import reproject, Resampling, transform_bounds
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RUNS_DIR = Path("data") / "runs" #it is a relative path because server will always start from glof-backend

def date_of(path: Path)-> str:
    match = re.search(r"\d{4}-\d{2}-\d{2}", path.name)
    if not match:
        raise ValueError(f"No date (YYYY-MM-DD) in the file name {path.name}")
    return match.group(0)

def reproject_to_grid(src_path: Path, ref_path: Path, out_path: Path)-> None:
    """Put one image on the pixel grid of the reference image."""
    with rasterio.open(ref_path) as ref:
        grid = {"crs": ref.crs, "transform": ref.transform, "width": ref.width, "height": ref.height}


    with rasterio.open(src_path) as src:
        profile = src.profile.copy()
        profile.update(grid)
        with rasterio.open(out_path, "w", **profile) as dst:
            for band in range(1, src.count+1):
                reproject(
                    source = rasterio.band(src, band),
                    destination = rasterio.band(dst, band),
                    src_transform = src.transform,
                    src_crs = src.crs,
                    dst_transform = grid["transform"],
                    dst_crs = grid["crs"],
                    resampling=Resampling.bilinear
                )
            dst.descriptions = src.descriptions

def equalize(band: np.ndarray) -> np.ndarray:
    """histogram equlaization of one band, ignoring empty pixels. """
    mask = np.isfinite(band)  #true for non empty pixels and false for empty so automatically leave empty pixel values
    valid = band[mask]
    if valid.size == 0:
        return np.zeros_like(band,dtype=np.float32)

    hist, edges = np.histogram(valid, bins=256) # count the pixels in each of 256 equal brightness ranges
    cdf = hist.cumsum() / hist.sum() # gives for each range , the share of pixels at that brightness or darker. it rises from from  near 0 to 1
    out = np.zeros_like(band, dtype=np.float32) 
    out[mask] = np.interp(valid, edges[:-1], cdf) #replaces each pixel by its share. a pixel brighter than 70% of the image becomes 0.7
    return out

def equalize_image(src_path: Path, out_path: Path) -> None:
    """Equalize every band of 1 image and save it as float32"""
    with rasterio.open(src_path) as src:
        bands = src.read().astype(np.float32)
        profile = src.profile.copy()
        descriptions = src.descriptions

    stack = np.stack([equalize(b) for b in bands])
    profile.update(dtype="float32", count=stack.shape[0], compress="lzw")
    with rasterio.open(out_path, "w", **profile) as dst:
        dst.write(stack)
        dst.descriptions = descriptions

FCC_BANDS = (7, 3, 2)   # positions of B8, B4, B3: false colour, as in notebook cell 3


def save_fcc_png(he_path: Path, out_path: Path) -> None:
    """False-colour preview from the equalised bands; empty pixels transparent."""
    with rasterio.open(he_path) as src:
        rgb = np.dstack([src.read(b) for b in FCC_BANDS])
    rgb = np.nan_to_num(rgb, nan=0.0).clip(0, 1)
    alpha = (rgb.sum(axis=2) > 0).astype(np.float32)
    plt.imsave(out_path, np.dstack([rgb, alpha]))

def fresh_dir(path: Path)->Path:
    """Delete a step's output folder and create it empty"""
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True)
    return path

def prepare_images(report, run_id:str) -> None:
    """Job task: put every sentinel2 upload on the reference grid , then equalize it"""
    run_dir = RUNS_DIR / run_id

    s2_files = sorted((run_dir / "sentinel2").glob("*.tif"))
    if not s2_files:
        raise ValueError("No sentinel-2 images were uploaded for this run")

    ref_files = sorted((run_dir / "ref").glob("*.tif"))
    if len(ref_files) != 1:
        raise ValueError("Exactly one reference image is needed in ref/")
    ref = ref_files[0]

    grid_s2 = fresh_dir(run_dir / "grid" / "sentinel2")
    he_s2 = fresh_dir(run_dir / "he" / "sentinel2")

    total = 2 * len(s2_files)
    done = 0
    for f in s2_files:
        report(done, total, f"Reprojecting {f.name}")
        reproject_to_grid(f, ref, grid_s2 / f.name)
        done += 1
    for f in s2_files:
        report(done, total, f"Equalizing {f.name}")
        equalize_image(grid_s2 / f.name, he_s2 / f.name)
        save_fcc_png(he_s2 / f.name, he_s2 / f"fcc_{date_of(f)}.png")
        done += 1

def latlon_bounds(path: Path)-> list[list[float]]:
    """[[south, west], [north, east]] of a raster, in latitude/longitude."""
    with rasterio.open(path) as src:
        west, south, east, north = transform_bounds(src.crs, "EPSG:4326", *src.bounds)
    return [[south, west], [north, east]]

def count_uploads(run_id: str) -> dict[str, int]:
    """How many files of each kind were uploaded for a run."""
    run_dir = RUNS_DIR / run_id
    return {
        "sentinel2": len(list((run_dir / "sentinel2").glob("*.tif*"))),
        "reference": len(list((run_dir / "ref").glob("*.tif*"))),
        "dem": len(list((run_dir / "dem").glob("*.tif*"))),
    }
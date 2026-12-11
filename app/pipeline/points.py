from pathlib import Path
import shutil

import numpy as np
import pandas as pd
import rasterio
from rasterio.transform import xy
from rasterio.warp import transform as warp_transform

from app.pipeline.images import RUNS_DIR, date_of
from app.pipeline.indices import NO_CLASS
from app.pipeline.excel import write_excel

STEPS = ["points", "combine", "levels", "spectral"]      # Page 3 order
EXCEL_NAMES = {"points": "Computation_grid", "combine": "Combined_classes",
               "levels": "Class_levels", "spectral": "Spectral_values"}
CLASS_LEVEL = {"Glacier": 1, "Glacial Lake": 2, "Non-Glacier Land": 3}   # notebook cell 13
SPECTRAL_BANDS = {"Blue": 1, "Green": 2, "Red": 3, "NIR": 7}             # B2 B3 B4 B8, cell 15


# ---------- shared helpers ----------

def lulc_dates(run_dir: Path) -> list[str]:
    """Dates that have LULC class maps from Page 2."""
    return [date_of(f) for f in sorted((run_dir / "indices").glob("ndsi_class_*.tif"))]


def clear_from(run_dir: Path, step: str) -> None:
    """Delete the outputs of this step and every step after it."""
    for s in STEPS[STEPS.index(step):]:
        for base in ("points", "excel"):
            shutil.rmtree(run_dir / base / s, ignore_errors=True)


def step_dirs(run_dir: Path, step: str) -> tuple[Path, Path]:
    """Empty CSV and Excel folders for a step (later steps are cleared too)."""
    clear_from(run_dir, step)
    csv_dir = run_dir / "points" / step
    xl_dir = run_dir / "excel" / step
    csv_dir.mkdir(parents=True)
    xl_dir.mkdir(parents=True)
    return csv_dir, xl_dir


def base_about(lake_name: str, run_id: str, date: str) -> list[tuple[str, str | int]]:
    return [("Lake", lake_name), ("Run", run_id), ("Image date", date)]


def class_summary(classes: pd.Series) -> pd.DataFrame:
    """Points and share of each class, for a Summary sheet."""
    counts = classes.value_counts().reindex(list(CLASS_LEVEL), fill_value=0)
    total = max(len(classes), 1)
    return pd.DataFrame({"Class": counts.index,
                         "Level": [CLASS_LEVEL[c] for c in counts.index],
                         "Points": counts.to_numpy(),
                         "Share (%)": np.round(100 * counts.to_numpy() / total, 2)})


def read_band(path: Path):
    with rasterio.open(path) as src:
        return src.read(1), src.transform, src.crs


def grid_rows_cols(height: int, width: int, step: int, offset: int):
    """Row and column of every grid point, one every `step` pixels."""
    rows = np.arange(offset, height, step)
    cols = np.arange(offset, width, step)
    cc, rr = np.meshgrid(cols, rows)
    return rr.ravel(), cc.ravel()


def lon_lat(transform, crs, rows, cols):
    """Longitude and latitude of pixel centres."""
    xs, ys = xy(transform, rows, cols)
    xs, ys = np.asarray(xs), np.asarray(ys)
    if crs.to_epsg() != 4326:
        xs, ys = warp_transform(crs, "EPSG:4326", xs, ys)
        xs, ys = np.asarray(xs), np.asarray(ys)
    return xs, ys


def final_class(snow: np.ndarray, water: np.ndarray) -> np.ndarray:
    """Notebook cell 11: lake where NDSI and NDWI both pass, otherwise the NDSI class."""
    return np.where(snow & water, "Glacial Lake",
                    np.where(snow, "Glacier", "Non-Glacier Land"))


def sample(run_dir: Path, date: str, step: int, offset: int) -> pd.DataFrame:
    """Index values and classes at every grid point that has data."""
    folder = run_dir / "indices"
    ndsi, transform, crs = read_band(folder / f"ndsi_{date}.tif")
    ndwi, _, _ = read_band(folder / f"ndwi_{date}.tif")
    snow, _, _ = read_band(folder / f"ndsi_class_{date}.tif")
    water, _, _ = read_band(folder / f"ndwi_class_{date}.tif")

    rows, cols = grid_rows_cols(*ndsi.shape, step, offset)
    keep = (snow[rows, cols] != NO_CLASS) & (water[rows, cols] != NO_CLASS)
    rows, cols = rows[keep], cols[keep]
    lon, lat = lon_lat(transform, crs, rows, cols)

    return pd.DataFrame({
        "X": cols, "Y": rows, "Longitude": np.round(lon, 6), "Latitude": np.round(lat, 6),
        "NDSI_Value": np.round(ndsi[rows, cols], 4),
        "NDWI_Value": np.round(ndwi[rows, cols], 4),
        "Snow": snow[rows, cols] == 1,
        "Water": water[rows, cols] == 1,
    })


# ---------- display grid (no job) ----------

def display_points(run_id: str, date: str, across: int) -> dict | None:
    """GeoJSON of the display grid (about `across` points across), cells 7 and 8."""
    run_dir = RUNS_DIR / run_id
    first = run_dir / "indices" / f"ndsi_class_{date}.tif"
    if not first.exists():
        return None
    with rasterio.open(first) as src:
        step = max(1, src.width // across)

    df = sample(run_dir, date, step, step // 2)
    classes = final_class(df["Snow"].to_numpy(), df["Water"].to_numpy())
    features = [
        {"type": "Feature",
         "geometry": {"type": "Point", "coordinates": [round(x, 6), round(y, 6)]},
         "properties": {"Final_Class": c}}
        for x, y, c in zip(df["Longitude"], df["Latitude"], classes)
    ]
    return {"type": "FeatureCollection", "features": features}


# ---------- step 02: computation grids ----------

def run_points(report, run_id: str, compute_step_px: int, lake_name: str) -> None:
    """Job task, Page 3 step 02: computation grids, cells 9 and 10."""
    run_dir = RUNS_DIR / run_id
    dates = lulc_dates(run_dir)
    if not dates:
        raise ValueError("No LULC results: run LULC on Page 2 first")
    csv_dir, xl_dir = step_dirs(run_dir, "points")

    for i, d in enumerate(dates):
        report(i, len(dates), f"Sampling {d}")
        df = sample(run_dir, d, compute_step_px, compute_step_px)
        base = df[["X", "Y", "Longitude", "Latitude"]]
        ndsi = base.assign(NDSI_Value=df["NDSI_Value"],
                           Class=np.where(df["Snow"], "Glacier", "Non-Glacier Land"))
        ndwi = base.assign(NDWI_Value=df["NDWI_Value"],
                           Class=np.where(df["Water"], "Glacial Lake", "Non-Glacier Land"))

        ndsi.to_csv(csv_dir / f"ndsi_{d}.csv", index=False)
        ndwi.to_csv(csv_dir / f"ndwi_{d}.csv", index=False)
        write_excel(
            xl_dir / f"{EXCEL_NAMES['points']}_{d}.xlsx",
            {"NDSI grid": ndsi, "NDWI grid": ndwi},
            title=f"Computation grid · {d}",
            about=base_about(lake_name, run_id, d) + [
                ("Point spacing", f"one point every {compute_step_px} pixels"),
                ("Points", len(df)),
                ("NDSI grid", "Class = Glacier where NDSI is at or above the Page 2 threshold"),
                ("NDWI grid", "Class = Glacial Lake where NDWI is at or above the Page 2 threshold"),
                ("X, Y", "column and row of the pixel on the reference grid")])


# ---------- step 03: combine ----------

def run_combine(report, run_id: str, lake_name: str) -> None:
    """Job task, Page 3 step 03: Final_Class from NDSI and NDWI, cell 11."""
    run_dir = RUNS_DIR / run_id
    src = run_dir / "points" / "points"
    dates = lulc_dates(run_dir)
    csv_dir, xl_dir = step_dirs(run_dir, "combine")

    for i, d in enumerate(dates):
        report(i, len(dates), f"Combining {d}")
        ndsi = pd.read_csv(src / f"ndsi_{d}.csv")
        ndwi = pd.read_csv(src / f"ndwi_{d}.csv")
        df = ndsi.merge(ndwi[["X", "Y", "NDWI_Value", "Class"]], on=["X", "Y"],
                        suffixes=("_NDSI", "_NDWI"))
        df["Final_Class"] = final_class((df["Class_NDSI"] == "Glacier").to_numpy(),
                                        (df["Class_NDWI"] == "Glacial Lake").to_numpy())
        out = df[["X", "Y", "Longitude", "Latitude", "NDSI_Value", "NDWI_Value", "Final_Class"]]

        out.to_csv(csv_dir / f"{d}.csv", index=False)
        write_excel(
            xl_dir / f"{EXCEL_NAMES['combine']}_{d}.xlsx",
            {"Points": out, "Summary": class_summary(out["Final_Class"])},
            title=f"Combined classes · {d}",
            about=base_about(lake_name, run_id, d) + [
                ("Points", len(out)),
                ("Rule", "Glacial Lake where the NDSI class is Glacier and the NDWI class is "
                         "Glacial Lake; otherwise the NDSI class (Glacier or Non-Glacier Land)")])


# ---------- step 04: levels ----------

def run_levels(report, run_id: str, lake_name: str) -> None:
    """Job task, Page 3 step 04: class to level number, cell 13."""
    run_dir = RUNS_DIR / run_id
    src = run_dir / "points" / "combine"
    dates = lulc_dates(run_dir)
    csv_dir, xl_dir = step_dirs(run_dir, "levels")

    for i, d in enumerate(dates):
        report(i, len(dates), f"Levels {d}")
        df = pd.read_csv(src / f"{d}.csv")
        df["level_numerical"] = df["Final_Class"].map(CLASS_LEVEL).astype(int)

        df.to_csv(csv_dir / f"{d}.csv", index=False)
        write_excel(
            xl_dir / f"{EXCEL_NAMES['levels']}_{d}.xlsx",
            {"Points": df, "Summary": class_summary(df["Final_Class"])},
            title=f"Class levels · {d}",
            about=base_about(lake_name, run_id, d) + [
                ("Points", len(df)),
                ("Levels", "Glacier = 1, Glacial Lake = 2, Non-Glacier Land = 3")])


# ---------- step 05: spectral values ----------

def run_spectral(report, run_id: str, lake_name: str) -> None:
    """Job task, Page 3 step 05: Blue, Green, Red, NIR at every point, cell 15."""
    run_dir = RUNS_DIR / run_id
    src = run_dir / "points" / "levels"
    dates = lulc_dates(run_dir)
    csv_dir, xl_dir = step_dirs(run_dir, "spectral")

    for i, d in enumerate(dates):
        report(i, len(dates), f"Spectral values {d}")
        df = pd.read_csv(src / f"{d}.csv")
        image = next((run_dir / "grid" / "sentinel2").glob(f"*{d}*.tif"))
        rows, cols = df["Y"].to_numpy(), df["X"].to_numpy()
        with rasterio.open(image) as img:
            for name, band in SPECTRAL_BANDS.items():
                df[name] = img.read(band)[rows, cols]

        df.to_csv(csv_dir / f"{d}.csv", index=False)
        write_excel(
            xl_dir / f"{EXCEL_NAMES['spectral']}_{d}.xlsx",
            {"Points": df},
            title=f"Spectral values · {d}",
            about=base_about(lake_name, run_id, d) + [
                ("Points", len(df)),
                ("Image", image.name + " on the reference grid (real reflectance, not equalised)"),
                ("Bands", "Blue = B2, Green = B3, Red = B4, NIR = B8")])


STEP_TASKS = {"combine": run_combine, "levels": run_levels, "spectral": run_spectral}


# ---------- status and preview ----------

def step_files(run_dir: Path, step: str) -> dict[str, Path]:
    """Excel file of each date for one step."""
    folder = run_dir / "excel" / step
    if not folder.exists():
        return {}
    return {date_of(p): p for p in sorted(folder.glob("*.xlsx"))}


def steps_status(run_id: str) -> list[dict]:
    """done / ready / locked for every step, worked out from the files on disk."""
    run_dir = RUNS_DIR / run_id
    dates = lulc_dates(run_dir)
    result, previous_done = [], bool(dates)
    for s in STEPS:
        files = step_files(run_dir, s)
        done = bool(dates) and all(d in files for d in dates)
        status = "done" if done else ("ready" if previous_done else "locked")
        result.append({"step": s, "status": status, "files": files})
        previous_done = done
    return result


def step_preview(run_id: str, step: str, date: str, limit: int = 50) -> dict | None:
    """First rows of one step's table, for the preview on Page 3."""
    path = RUNS_DIR / run_id / "points" / step / f"{date}.csv"
    if not path.exists():
        return None
    df = pd.read_csv(path, nrows=limit)
    rows = df.astype(object).where(df.notna(), None).values.tolist()
    return {"file": f"{EXCEL_NAMES[step]}_{date}.xlsx", "columns": list(df.columns), "rows": rows}
import rasterio
from pathlib import Path

from app.pipeline.images import prepare_images


RUN_ID = "bcd6bb9fe5c04a4aa2ff9a40035a90df"

prepare_images(lambda d, t, l: print(d, t, l), RUN_ID)

run = Path("data/runs") / RUN_ID
for p in sorted(run.glob("*/sentinel2/*.tif")):
    with rasterio.open(p) as s:
        print(p.parent.parent.name, p.name, s.width, s.height, s.count, s.dtypes[0], s.crs)



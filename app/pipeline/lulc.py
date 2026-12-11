from app.pipeline.images import prepare_images
from app.pipeline.indices import compute_indices

def part(report, start:float, end:float):
    """A report function that maps a step's own progress into [start, end] of the whole job."""
    def inner(done: int, total: int, label: str)-> None:
        share = done / total if total else 0  #it says how far through its own step we are from 0 to 1
        report(round((start + (end - start) * share) * 100), 100, label)

    return inner

def run_lulc(report, run_id: str, ndsi_threshold: float, ndwi_threshold: float)-> None:
    """Job task for page 2: prepare the images, then NDSI and NDWI"""
    prepare_images(part(report, 0.0, 0.6), run_id)
    compute_indices(part(report, 0.6, 1.0), run_id, ndsi_threshold, ndwi_threshold)


from pathlib import Path

from app.pipeline.indices import compute_indices

RUN_ID = "bcd6bb9fe5c04a4aa2ff9a40035a90df"

compute_indices(lambda d, t, l: print(d, t, l), RUN_ID, 0.4, 0.4)

for p in sorted((Path("data/runs") / RUN_ID / "indices").iterdir()):
    print(p.name)
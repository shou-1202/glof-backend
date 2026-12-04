import time

STEPS = [
    "Reading inputs",
    "Fill depressions",
    "D8 flow direction",
    "Flow accumulation",
    "Extract streams",
    "Strahler order",
]


def fake_task(report, run_id: str, seconds_per_step: float = 3):
    total = len(STEPS)
    for i, label in enumerate(STEPS):
        report(i, total, label)
        time.sleep(seconds_per_step)
    report(total, total, "Finishing")
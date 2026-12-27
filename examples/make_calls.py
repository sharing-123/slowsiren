"""Write calls.csv, SYNTHETIC calls with a known answer: drives are 40 s longer like for like, and calls shift to the far zone."""
from pathlib import Path

import numpy as np
import pandas as pd

rng, rows = np.random.default_rng(7), []
for year, far, slower in ((2019, 0.3, 0), (2026, 0.5, 40)):
    n = 3000
    zone = np.where(rng.random(n) < far, "far", "near")
    t = pd.Timestamp(f"{year}-01-01") + pd.to_timedelta(rng.integers(0, 270 * 86400, n), unit="s")
    a = t + pd.to_timedelta(rng.gamma(4, 7, n).round(), unit="s")
    r = a + pd.to_timedelta(rng.gamma(4, 4, n).round(), unit="s")
    drive = rng.gamma(36, 1, n) * np.where(zone == "far", 10, 6.5) + slower
    rows.append(pd.DataFrame({"created": t, "assigned": a, "rolling": r, "arrived": r + pd.to_timedelta(drive.round(), unit="s"), "zone": zone}))
pd.concat(rows).sort_values("created").to_csv(Path(__file__).with_name("calls.csv"), index=False)

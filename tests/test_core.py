import json

import numpy as np
import pandas as pd
import pytest

from slowsiren import Stage, load, split
from slowsiren.cli import main

S = [Stage("dispatch", "created", "assigned"), Stage("drive", "assigned", "arrived")]


def calls(year, n, dispatch, drive, zone="a", seed=0, spread=0.0):
    g = np.random.default_rng(seed + year)
    t = pd.Timestamp(f"{year}-01-01") + pd.to_timedelta(g.integers(0, 365 * 86400, n), unit="s")
    a = t + pd.to_timedelta(dispatch + spread * g.normal(size=n), unit="s")
    return pd.DataFrame({"created": t, "assigned": a, "arrived": a + pd.to_timedelta(drive + spread * g.normal(size=n), unit="s"), "zone": zone})


def test_added_seconds_land_in_the_right_stage():
    r = split(pd.concat([calls(2019, 500, 30, 300), calls(2026, 500, 35, 372)]), S, 2019, 2026)
    got = {s["name"]: s["change"] for s in r.stages}
    assert got == pytest.approx({"dispatch": 5, "drive": 72}) and r.change == pytest.approx(77)
    assert not r.warnings


def test_pure_case_mix_is_not_called_slowing():
    d = pd.concat([calls(2019, 800, 30, 200, "near"), calls(2019, 200, 30, 500, "far", 1), calls(2026, 200, 30, 200, "near", 2), calls(2026, 800, 30, 500, "far", 3)])
    s = split(d, S, 2019, 2026, by=["zone"]).stages[1]
    assert s["within"] == pytest.approx(0) and s["mix"] == pytest.approx(180)


def test_split_is_exact_and_reverses():
    d = pd.concat([calls(y, n, 30, m, z, i, 20) for i, (y, n, m, z) in enumerate([(2019, 300, 250, "a"), (2019, 90, 400, "b"), (2026, 150, 300, "a"), (2026, 260, 420, "b")])])
    f, b = split(d, S, 2019, 2026, by=["zone", "hour"], reps=0), split(d, S, 2026, 2019, by=["zone", "hour"], reps=0)
    assert sum(s["within"] + s["mix"] for s in f.stages) == pytest.approx(f.change)
    for x, y in zip(f.stages, b.stages):
        assert x["within"] == pytest.approx(-y["within"]) and x["mix"] == pytest.approx(-y["mix"])


def test_matches_a_hand_calculation():
    # weights 0.8/0.2 then 0.5/0.5, means 100/300 then 120/360
    d = pd.concat([calls(2019, 8, 0, 100, "a"), calls(2019, 2, 0, 300, "b", 1), calls(2026, 5, 0, 120, "a", 2), calls(2026, 5, 0, 360, "b", 3)])
    s = split(d, S, 2019, 2026, by=["zone"], months=range(1, 13), reps=0).stages[1]
    assert s["within"] == pytest.approx(0.65 * 20 + 0.35 * 60) and s["mix"] == pytest.approx(-0.3 * 110 + 0.3 * 330)


def test_interval_covers_the_truth():
    hit = 0
    for i in range(120):
        d = pd.concat([calls(2019, 150, 60, 300, seed=i, spread=20), calls(2026, 150, 60, 310, seed=1000 + i, spread=20)])
        lo, hi = split(d, S, 2019, 2026, reps=0, months=range(1, 13)).change_ci
        hit += lo <= 10 <= hi
    assert 0.88 <= hit / 120 <= 1


def test_bad_times_are_dropped_and_counted():
    d = pd.concat([calls(2019, 100, 30, 300), calls(2026, 100, 30, 300)]).reset_index(drop=True)
    d.loc[0, "arrived"] = pd.NaT
    d.loc[1, "arrived"] = d.loc[1, "assigned"] - pd.Timedelta(seconds=5)
    d.loc[2, "arrived"] = d.loc[2, "assigned"] + pd.Timedelta(hours=9)
    x = split(d, S, 2019, 2026).dropped["2019"]
    assert (x["missing_time"], x["negative_stage"], x["outside_valid"]) == (1, 1, 1)


@pytest.mark.parametrize("change, word", [("missing", "record time"), ("count", "other patients"), ("months", "only months")])
def test_warnings_fire(change, word):
    b = calls(2026, 1000 if change != "count" else 1800, 30, 300)
    if change == "missing":
        b.loc[b.index[:200], "arrived"] = pd.NaT
    if change == "months":
        b = b[b.created.dt.month <= 9]
    r = split(pd.concat([calls(2019, 1000, 30, 300), b]), S, 2019, 2026)
    assert any(word in w for w in r.warnings)


def test_errors_are_plain():
    d = pd.concat([calls(2019, 50, 30, 300), calls(2026, 50, 30, 300)])
    with pytest.raises(KeyError, match="column not found: nope"):
        split(d, [Stage("x", "created", "nope")], 2019, 2026)
    with pytest.raises(ValueError, match="join up"):
        split(d, S[::-1], 2019, 2026)
    with pytest.raises(ValueError, match="no calls in period 2020"):
        split(d, S, 2020, 2026)
    with pytest.raises(ValueError, match="overlap"):
        split(d, S, 2019, 2019)
    with pytest.raises(ValueError, match="at least one"):
        split(d, [], 2019, 2026)


def test_date_ranges_missing_strata_and_input_untouched():
    d = pd.concat([calls(2019, 200, 30, 300), calls(2026, 200, 30, 330)])
    d.iloc[:5, d.columns.get_loc("zone")] = None
    keep = d.copy()
    r = split(d, S, ("2019-01-01", "2019-07-01"), ("2026-01-01", "2026-07-01"), by=["zone", "weekend"], reps=20)
    assert r.change == pytest.approx(30) and r.before == "2019-01-01..2019-07-01"
    pd.testing.assert_frame_equal(d, keep)


def test_cli(tmp_path, capsys):
    f = tmp_path / "calls.csv"
    pd.concat([calls(2019, 80, 30, 300), calls(2026, 80, 35, 520)]).to_csv(f, index=False)
    a = [str(f), "--stage", "dispatch=created:assigned", "--stage", "drive=assigned:arrived", "--before", "2019", "--after", "2026", "--where", "zone=a", "--reps", "20"]
    assert main(a) == 0 and "case mix" in capsys.readouterr().out
    assert main(a + ["--json"]) == 0 and json.loads(capsys.readouterr().out)["late_after"] == 1
    assert main(a[:-4] + ["--where", "zone=zzz"]) == 2 and "no calls" in capsys.readouterr().err
    assert len(load(f, S)) == 160

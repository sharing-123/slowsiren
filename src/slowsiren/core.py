"""Split a change in response time between two periods into stages and case mix.

The mean response is the sum of its stages, so the change in the mean is the sum
of the stage changes. Within each stage the change is divided into the part that
happened inside strata (same place, same hour) and the part caused by a different
mix of strata. Each part takes the average of the two periods as its weight, which
makes the split exact and gives the same answer when the periods are swapped.
"""
from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from itertools import pairwise

import numpy as np
import pandas as pd

Z = 1.959963984540054


@dataclass(frozen=True)
class Stage:
    """One leg of the response, from the ``start`` column to the ``end`` column."""

    name: str
    start: str
    end: str


@dataclass
class Result:
    before: str
    after: str
    n_before: int
    n_after: int
    mean_before: float
    mean_after: float
    change: float
    change_ci: tuple[float, float]
    stages: list[dict]
    late_after_seconds: float
    late_before: float
    late_after: float
    late_change_ci: tuple[float, float]
    by: list[str]
    strata: int
    unmatched_share: float
    dropped: dict = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    def __str__(self) -> str:
        pct = 100 * self.late_before, 100 * self.late_after
        out = [
            f"{self.before} to {self.after}: {self.n_before:,} and {self.n_after:,} calls",
            (f"mean response {self.mean_before:.0f} s to {self.mean_after:.0f} s, change {self.change:+.1f} s "
            f"(95% CI {self.change_ci[0]:+.1f} to {self.change_ci[1]:+.1f})"),
            (f"later than {self.late_after_seconds:.0f} s: {pct[0]:.1f}% to {pct[1]:.1f}%, change {pct[1] - pct[0]:+.1f} points "
            f"(95% CI {100 * self.late_change_ci[0]:+.1f} to {100 * self.late_change_ci[1]:+.1f})"),
            "",
            f"{'stage':<14}{'change, s':>11}{'like for like':>15}{'case mix':>11}{'share':>9}",
        ]
        for s in self.stages:
            share = "n/a" if s["share"] is None else f"{100 * s['share']:.0f}%"
            out.append(f"{s['name']:<14}{s['change']:>+11.1f}{s['within']:>+15.1f}{s['mix']:>+11.1f}{share:>9}")
        for w in self.warnings:
            out.append(f"warning: {w}")
        return "\n".join(out)


def load(path, stages: Sequence[Stage], **read_csv) -> pd.DataFrame:
    """Read a CSV and parse the time columns that the stages use."""
    df = pd.read_csv(path, low_memory=False, **read_csv)
    _need(df, [c for s in stages for c in (s.start, s.end)])
    for c in {c for s in stages for c in (s.start, s.end)}:
        df[c] = pd.to_datetime(df[c], errors="coerce")
    return df


def _need(df: pd.DataFrame, cols) -> None:
    missing = sorted({c for c in cols if c not in df.columns})
    if missing:
        raise KeyError(f"column not found: {', '.join(missing)}. The data has: {', '.join(map(str, df.columns))}")


def _chain(stages: Sequence[Stage]) -> None:
    if not stages:
        raise ValueError("give at least one stage")
    if len({s.name for s in stages}) != len(stages):
        raise ValueError("stage names must be unique")
    for a, b in pairwise(stages):
        if a.end != b.start:
            raise ValueError(f"stages must join up: '{a.name}' ends at {a.end} but '{b.name}' starts at {b.start}")


def _parts(sec: np.ndarray, code: np.ndarray, late: np.ndarray, k: int):
    n = np.bincount(code, minlength=k).astype(float)
    with np.errstate(invalid="ignore"):
        m = np.column_stack([np.bincount(code, sec[:, j], k) / n for j in range(sec.shape[1])])
    return n / n.sum(), m, sec.mean(0), late.mean()


def _split(a, b):
    wa, ma, ta, _ = a
    wb, mb, tb, _ = b
    ma, mb = np.where(np.isnan(ma), mb, ma), np.where(np.isnan(mb), ma, mb)
    ma, mb = np.nan_to_num(ma), np.nan_to_num(mb)
    within = ((wa + wb)[:, None] / 2 * (mb - ma)).sum(0)
    mix = ((ma + mb) / 2 * (wb - wa)[:, None]).sum(0)
    return within, mix, tb - ta


def split(
    df: pd.DataFrame,
    stages: Sequence[Stage],
    before,
    after,
    *,
    by: Sequence[str] = (),
    late: float = 480,
    months: Sequence[int] | None = None,
    valid: tuple[float, float] = (0, 3600),
    reps: int = 400,
    seed: int = 0,
) -> Result:
    """Compare two calendar years, or two ``(start, end)`` date pairs with an open end.

    ``by`` names the columns that define like for like. ``hour`` and ``weekend`` are
    built from the first time column when the data has no column of that name.
    Two years are compared over the months that both contain unless ``months`` is given.
    """
    _chain(stages)
    t0 = stages[0].start
    _need(df, [c for s in stages for c in (s.start, s.end)] + [c for c in by if c not in ("hour", "weekend")])
    if not 0 < late < math.inf:
        raise ValueError("late must be a positive number of seconds")
    d = df.reset_index(drop=True)
    times = {c: pd.to_datetime(d[c], errors="coerce") for c in dict.fromkeys(c for s in stages for c in (s.start, s.end))}
    when = times[t0]
    warn: list[str] = []

    def mask(p):
        if isinstance(p, (tuple, list)):
            lo, hi = map(pd.Timestamp, p)
            return (when >= lo) & (when < hi), f"{lo:%Y-%m-%d}..{hi:%Y-%m-%d}"
        return when.dt.year == int(p), str(p)

    (ma, la), (mb, lb) = mask(before), mask(after)
    if (ma & mb).any():
        raise ValueError("the two periods overlap")
    years = not isinstance(before, (tuple, list)) and not isinstance(after, (tuple, list))
    if months is None and years:
        months = sorted(set(when[ma].dt.month) & set(when[mb].dt.month))
        if 0 < len(months) < 12:
            warn.append(f"only months {', '.join(map(str, map(int, months)))} are present in both years, so only those are compared")
    if months is not None:
        keep = when.dt.month.isin(list(months))
        ma, mb = ma & keep, mb & keep
    sec = np.column_stack([(times[s.end] - times[s.start]).dt.total_seconds().to_numpy(float) for s in stages])
    total = sec.sum(1)
    missing = np.isnan(sec).any(1)
    with np.errstate(invalid="ignore"):
        negative = ~missing & (sec < 0).any(1)
        outside = ~missing & ~negative & ((total < valid[0]) | (total > valid[1]))
    good = ~(missing | negative | outside)
    dropped = {}
    for m, name in ((ma, la), (mb, lb)):
        k = int(m.sum())
        if not k:
            raise ValueError(f"no calls in period {name}")
        dropped[name] = {"calls": k, "missing_time": int((m & missing).sum()), "negative_stage": int((m & negative).sum()), "outside_valid": int((m & outside).sum())}
    ra, rb = (float(good[m.to_numpy()].mean()) for m in (ma, mb))
    if abs(ra - rb) > 0.05:
        warn.append(f"usable calls went from {100 * ra:.0f}% to {100 * rb:.0f}%, so the periods may not record time in the same way")
    use = good & (ma | mb).to_numpy()
    keys = {}
    for c in by:
        if c in d.columns:
            keys[c] = d[c]
        else:
            keys[c] = when.dt.hour if c == "hour" else when.dt.dayofweek >= 5
    if keys:
        k = pd.DataFrame(keys)[use]
        lost = k.isna().any(axis=1).to_numpy()
        if lost.any():
            warn.append(f"{int(lost.sum()):,} calls have no value for {', '.join(by)} and form their own stratum")
        code = k.groupby(list(k.columns), dropna=False, sort=False, observed=True).ngroup().to_numpy()
    else:
        code = np.zeros(int(use.sum()), int)
    is_b = mb.to_numpy()[use]
    sec, total = sec[use], total[use]
    if is_b.all() or not is_b.any():
        raise ValueError("one period has no usable calls")
    k = int(code.max()) + 1
    A, B = (sec[~is_b], code[~is_b], (total[~is_b] > late).astype(float)), (sec[is_b], code[is_b], (total[is_b] > late).astype(float))
    na, nb = len(A[0]), len(B[0])
    ca, cb = np.bincount(A[1], minlength=k), np.bincount(B[1], minlength=k)
    alone = (ca[cb == 0].sum() + cb[ca == 0].sum()) / (na + nb)
    if alone > 0.05:
        warn.append(f"{100 * alone:.0f}% of calls sit in strata seen in one period only, so use fewer strata")
    if max(na, nb) > 1.5 * min(na, nb) and years:
        warn.append(f"calls went from {na:,} to {nb:,}, which can mean that the code now covers other patients")
    within, mix, raw = _split(_parts(*A, k), _parts(*B, k))
    change = float(raw.sum())
    rng = np.random.default_rng(seed)
    bw, bx = np.empty((reps, len(stages))), np.empty((reps, len(stages)))
    for r in range(reps):
        i, j = rng.integers(0, na, na), rng.integers(0, nb, nb)
        bw[r], bx[r], _ = _split(_parts(*(x[i] for x in A), k), _parts(*(x[j] for x in B), k))
    q = lambda x: tuple(map(float, np.percentile(x, [2.5, 97.5]))) if reps else (math.nan, math.nan)
    ta, tb = A[0].sum(1), B[0].sum(1)
    se = math.sqrt(ta.var(ddof=1) / na + tb.var(ddof=1) / nb) if min(na, nb) > 1 else math.nan
    pa, pb = float(A[2].mean()), float(B[2].mean())
    sp = math.sqrt(pa * (1 - pa) / na + pb * (1 - pb) / nb)
    rows = [
        {"name": s.name, "before": float(A[0][:, j].mean()), "after": float(B[0][:, j].mean()), "change": float(raw[j]),
         "within": float(within[j]), "within_ci": q(bw[:, j]), "mix": float(mix[j]), "mix_ci": q(bx[:, j]),
         "share": float(raw[j] / change) if abs(change) > 1e-9 else None}
        for j, s in enumerate(stages)
    ]
    return Result(la, lb, na, nb, float(ta.mean()), float(tb.mean()), change, (change - Z * se, change + Z * se), rows, float(late),
                  pa, pb, (pb - pa - Z * sp, pb - pa + Z * sp), list(by), k, float(alone), dropped, warn)



"""Calendar and signed-contract conventions used by Texas retail adapters."""
from datetime import date, timedelta

import numpy as np
import pandas as pd


def iso_date(value, label):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Supply a documented ISO date for {label}.") from exc


def fixed_term_end(start, offer):
    return (pd.Timestamp(start) + pd.DateOffset(months=offer["term_months"])).date() - timedelta(days=1)


def coverage_windows(months):
    windows = []
    for start, end in months:
        if windows and date.fromisoformat(windows[-1]["end"]) + timedelta(days=1) == start:
            windows[-1]["end"] = end.isoformat()
        else:
            windows.append(dict(start=start.isoformat(), end=end.isoformat()))
    return windows


def has_reference(a, field):
    v = a.get(field)
    return isinstance(v, str) and 0 < len(v.strip()) <= 500


def calendar_cycle(a, index, utility):
    idx = pd.DatetimeIndex(index)
    step = pd.Timedelta(minutes=15)
    if (len(idx) < 2 or str(idx.tz) != "America/Chicago" or idx.hasnans
            or not np.all(idx[1:] - idx[:-1] == step) or idx[0] != idx[0].normalize()
            or idx[0].day != 1 or idx[-1] + step != idx[0] + pd.offsets.MonthBegin()):
        raise ValueError(f"{utility} requires one complete calendar month of consecutive America/Chicago 15-minute intervals.")
    first, last = idx[0].date(), idx[-1].date()
    if a.get("billing_month") != first.isoformat() or a.get("cycle_kind") != "regular":
        raise ValueError(f"{utility} requires an ordinary full monthly meter cycle.")
    bill = iso_date(a.get("bill_date"), "REP bill")
    return first, last, bill

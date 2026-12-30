# پیدا کردن فرصت های CTR
# عبارتهایی که ایمپرشن بالایی دارند ولی کلیک پایین
# سی تی آر پایین ممکن است به عنوان و توضیحات صفحه،
# رتبه، قصد جستجو یا ویژگی‌های سرپ مرتبط باشد.
import math
from numbers import Real

import numpy as np
import pandas as pd

from aggregate import aggregate

PEER_CONFIDENCE = "مقایسه با هم‌رتبه"
LOW_CONFIDENCE = "کم‌اطمینان (سقف ثابت)"

def _position_group(position):
    """گروه رتبه: رتبه‌های ۱ تا ۱۰ جدا، سپس ۱۱-۱۵، ۱۶-۲۰ و ۲۱ به بعد."""
    if position < 10.5:
        return str(max(1, int(position + 0.5)))
    if position < 15.5:
        return "11-15"
    if position < 20.5:
        return "16-20"
    return "21+"


def _check_number(name, value, low=0, high=None):
    if isinstance(value, bool) or not isinstance(value, Real):
        raise TypeError(f"{name} must be a real number")
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite")
    if value < low or (high is not None and value > high):
        raise ValueError(f"{name} is out of range")


def low_ctr(df, by="query", min_impr=200, max_ctr=0.02, *, method="fixed",
            min_cohort=3, ratio=0.7, min_gap=3.0, bench_min_impr=50):
    """
    عبارت‌های پرنمایشی که CTR آن‌ها پایین است.

    method="fixed":    CTR کمتر از max_ctr.
    method="position": CTR کمتر از ratio برابر میانه CTR عبارت‌های دیگرِ همان
                       گروه رتبه، به‌شرط حداقل min_cohort عبارت دیگر (هر کدام با
                       حداقل bench_min_impr نمایش) و فاصله حداقل min_gap کلیک.
                       اگر هم‌گروه کافی نباشد، عبارت با سقف ثابت max_ctr سنجیده
                       و در ستون confidence «کم‌اطمینان» علامت می‌خورد.
    تعداد عبارت‌هایی که به‌دلیل کمبود هم‌گروه با سقف ثابت سنجیده شده‌اند
    (چه فرصت شناخته شده باشند چه نه) در result.attrs["fallback"] ثبت می‌شود.
    """
    _check_number("max_ctr", max_ctr, 0, 1)
    _check_number("min_impr", min_impr)
    _check_number("min_cohort", min_cohort, 1)
    _check_number("ratio", ratio, 0, 1)
    _check_number("min_gap", min_gap)
    _check_number("bench_min_impr", bench_min_impr)
    if method not in ("fixed", "position"):
        raise ValueError("method must be 'fixed' or 'position'")

    keys = [by] if isinstance(by, str) else list(by)
    g = aggregate(df, keys)
    fallback = 0

    if method == "fixed":
        g["expected_ctr"] = float(max_ctr)
        selected = (g["impressions"] >= min_impr) & (g["ctr"] < max_ctr)
    else:
        groups = g["position"].map(_position_group) if len(g) else g["position"]
        reliable = g["impressions"] >= bench_min_impr
        expected = pd.Series(float("nan"), index=g.index)
        size = pd.Series(0, index=g.index)

        for i in g.index:
            # خود عبارت در معیار مقایسه‌اش شرکت نمی‌کند
            peers = g.loc[reliable & (groups == groups[i]) & (g.index != i), "ctr"]
            size[i] = len(peers)
            if len(peers) >= min_cohort:
                expected[i] = peers.median()

        g["expected_ctr"] = expected
        g["cohort_size"] = size
        enough = g["impressions"] >= min_impr
        no_peers = expected.isna()
        fallback = int((enough & no_peers).sum())
        gap = (expected - g["ctr"]) * g["impressions"]
        by_peers = (g["ctr"] < expected * ratio) & (gap >= min_gap)
        by_ceiling = no_peers & (g["ctr"] < max_ctr)
        selected = enough & (by_peers | by_ceiling)
        g.loc[no_peers, "expected_ctr"] = float(max_ctr)
        g["confidence"] = np.where(no_peers, LOW_CONFIDENCE, PEER_CONFIDENCE)

    out = g[selected].copy()
    out["potential_click_gap"] = (out["expected_ctr"] - out["ctr"]) * out["impressions"]
    out = out.sort_values("potential_click_gap", ascending=False)
    if method == "position":
        # نتایج مقایسه با هم‌رتبه‌ها پیش از نتایج کم‌اطمینان
        out = out.sort_values(
            "confidence", key=lambda s: s == LOW_CONFIDENCE, kind="stable"
        )
    out.attrs["fallback"] = fallback
    return out

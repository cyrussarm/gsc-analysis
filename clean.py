
from load_csv import normalize_fa
import pandas as pd
import numpy as np


def clean(df, dimension="query"):
    """
    پاک‌سازی داده‌های GSC، ثبت کیفیت داده و محاسبه مجدد CTR.
    """

    df = df.copy()

    if dimension not in df.columns:
        raise ValueError(f"{dimension} is not in df columns")

    # حفظ متن اصلی
    if dimension in ("query", "page"):
        df[dimension + "_raw"] = df[dimension]

    # استانداردسازی متن
    if dimension == "query":
        df[dimension] = df[dimension].map(normalize_fa)

    # تبدیل ستون‌های عددی
    numeric_cols = ("clicks", "impressions", "position", "ctr")

    for col in numeric_cols:
        if col not in df.columns:
            df[col] = np.nan

        df[col] = pd.to_numeric(df[col], errors="coerce")

        # تبدیل inf و -inf به NaN
        df[col] = df[col].replace([np.inf, -np.inf], np.nan)

    # گزارش کیفیت اولیه
    dimension_missing = (
        df[dimension].isna()
        | df[dimension].astype("string").str.strip().eq("").fillna(True)
    )

    dimension_keys = [
        col for col in ("query", "page", "device", "date")
        if col in df.columns
    ]

    quality = {
        "input_rows": len(df),

        "duplicate_dimension_rows": int(
            df.duplicated(dimension_keys).sum()
        ),

        "missing_dimension": int(dimension_missing.sum()),

        "missing_metrics": int(
            df[["clicks", "impressions", "position"]]
            .isna().any(axis=1).sum()
        ),

        "negative_metrics": int(
            (df[["clicks", "impressions", "position"]] < 0)
            .any(axis=1).sum()
        ),

        "clicks_over_impressions": int(
            (df["clicks"] > df["impressions"]).sum()
        ),

        "zero_impressions": int(
            (df["impressions"] == 0).sum()
        ),

        "zero_position": int(
            (df["position"] == 0).sum()
        ),

        "negative_ctr": int(
            (df["ctr"] < 0).sum()
        ),

        "ctr_above_100_percent": int(
            (df["ctr"] > 1).sum()
        ),
    }

    # اعتبارسنجی ردیف‌ها
    valid = (
        ~dimension_missing
        & df["clicks"].notna()
        & df["impressions"].notna()
        & df["position"].notna()
        & (df["clicks"] >= 0)
        & (df["impressions"] > 0)
        & (df["position"] > 0)
    )

    cleaned = df.loc[valid].copy()

    # حفظ CTR گزارش‌شده
    cleaned["ctr_reported"] = cleaned["ctr"]

    # محاسبه مجدد CTR
    cleaned["ctr"] = (
        cleaned["clicks"] / cleaned["impressions"]
    )

    # تکمیل گزارش کیفیت
    quality["output_rows"] = len(cleaned)
    quality["excluded_rows"] = len(df) - len(cleaned)

    quality["ctr_recomputed_rows"] = int(
        (
            cleaned["ctr_reported"].notna()
            & ~np.isclose(
                cleaned["ctr_reported"],
                cleaned["ctr"],
                rtol=0.02,
                atol=0.001,
            )
        ).sum()
    )

    cleaned.attrs["quality"] = quality

    return cleaned


import pandas as pd


def query_page_performance(df):
    """
    آماده‌سازی داده‌های عملکرد Query و Page از Google Search Console.

    هر ردیف نشان‌دهنده عملکرد یک عبارت جستجو در یک صفحه است.
    تمام ردیف‌ها حفظ می‌شوند و هیچ تحلیل تفسیری انجام نمی‌شود.
    """

    required_columns = [
        "query",
        "page",
        "clicks",
        "impressions",
        "ctr",
        "position",
    ]

    missing = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"ستون‌های ضروری در دیتافریم وجود ندارند: {missing}"
        )

    result = df[required_columns].copy()

    result = result.sort_values(
        by=["query", "clicks"],
        ascending=[True, False],
        kind="stable"
    ).reset_index(drop=True)

    return result

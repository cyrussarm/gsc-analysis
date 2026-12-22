
import pandas as pd


def analyze_query_pages(query_page_df):
    """
    شناسایی Queryهایی که در داده‌های GSC به بیش از یک Page متصل‌اند.

    خروجی:
        multi_page_queries: خلاصه عملکرد هر Query
        multi_page_details: جزئیات عملکرد Pageهای مرتبط
    """

    if not isinstance(query_page_df, pd.DataFrame):
        raise TypeError("ورودی تابع باید از نوع pandas DataFrame باشد.")

    required_columns = [
        "query", "page", "clicks", "impressions", "ctr", "position"
    ]

    missing = [
        col for col in required_columns
        if col not in query_page_df.columns
    ]

    if missing:
        raise ValueError(f"ستون‌های ضروری وجود ندارند: {missing}")

    df = query_page_df.copy()

    if df.empty:
        return pd.DataFrame(), pd.DataFrame()

    # تعداد Pageهای یکتای مرتبط با هر Query
    page_counts = (
        df.groupby("query")["page"]
        .nunique()
    )

    multi_page_names = page_counts[page_counts > 1].index

    details = df[df["query"].isin(multi_page_names)].copy()

    if details.empty:
        return pd.DataFrame(), pd.DataFrame()

    # تجمیع عملکرد Query-Page
    summary = (
        details.groupby("query")
        .agg(
            page_count=("page", "nunique"),
            clicks=("clicks", "sum"),
            impressions=("impressions", "sum"),
        )
        .reset_index()
    )

    summary = summary.sort_values(
        by=["impressions", "query"],
        ascending=[False, True],
        kind="stable"
    ).reset_index(drop=True)

    # CTR مجموع از نسبت کلیک به نمایش
    summary["ctr"] = (
        summary["clicks"] / summary["impressions"]
    ).where(summary["impressions"] > 0)

    # رتبه میانگین وزنی بر اساس نمایش
    weighted_position = (
        details.assign(
            weighted_position=(
                details["position"] * details["impressions"]
            )
        )
        .groupby("query")
        .agg(
            weighted_position_sum=("weighted_position", "sum"),
            position_impressions=("impressions", "sum"),
        )
    )

    summary = summary.merge(
        weighted_position,
        on="query",
        how="left"
    )

    summary["position"] = (
        summary["weighted_position_sum"]
        / summary["position_impressions"]
    ).where(summary["position_impressions"] > 0)

    summary = summary.drop(
        columns=["weighted_position_sum", "position_impressions"]
    )

    details = details.sort_values(
        by=["query", "impressions"],
        ascending=[True, False],
        kind="stable"
    ).reset_index(drop=True)

    return summary, details

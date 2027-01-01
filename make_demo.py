
import numpy as np
import pandas as pd
from aggregate import aggregate


def make_demo(seed=42):
    rng = np.random.default_rng(seed)

    topics = [
        "دیابت", "فشار خون", "کمردرد", "میگرن", "آلرژی",
        "آسم", "سنگ کلیه", "کم خونی", "افسردگی", "ریفلاکس"
    ]

    modifiers = [
        "علائم", "درمان", "علت", "دکتر متخصص", "قیمت",
        "بهترین دکتر", "چیست", "رژیم غذایی", "عوارض", "داروی"
    ]

    queries = [
        f"{m} {t}"
        for t in topics
        for m in modifiers
    ]

    base = []

    for query in queries:
        pos = float(np.clip(rng.gamma(3, 4), 1, 60))
        impr = int(rng.lognormal(6, 1))

        ctr = float(
            np.clip(
                (
                    .32 * np.exp(-.28 * (pos - 1))
                    + .005
                ) * rng.uniform(.3, 1.2),
                0,
                1
            )
        )

        clicks = int(impr * ctr)

        base.append({
            "query": query,
            "clicks": clicks,
            "impressions": impr,
            "ctr": clicks / impr if impr else 0.0,
            "position": pos
        })

    previous = pd.DataFrame(base)

    current = previous.copy()

    affected = current.index[:12]

    current.loc[affected, "clicks"] = (
        current.loc[affected, "clicks"] * .65
    ).astype(int)

    current.loc[affected, "position"] += 2.0

    current.loc[affected, "impressions"] = (
        current.loc[affected, "impressions"] * 1.05
    ).astype(int)

    current["ctr"] = (
        current["clicks"] / current["impressions"]
    )

    # تولید داده Query-Page برای هر دوره
    def build_query_page(data):
        query_page_rows = []

        for i, row in data.iterrows():
            query = row["query"]

            if "سنگ کلیه" in query:
                page = "/articles/kidney-stone/"

            elif query == "علائم دیابت":
                page = "/articles/diabetes-symptoms/"

            elif query == "درمان دیابت":
                page = "/articles/diabetes-treatment/"

            else:
                page = f"/articles/{i + 1}/"

            clicks = int(row["clicks"])
            impressions = int(row["impressions"])
            position = float(row["position"])

            # یک Query با دو صفحه متفاوت
            if query == "علائم دیابت" and impressions > 1:

                extra_impressions = min(40, impressions - 1)
                extra_clicks = min(2, clicks)

                main_clicks = clicks - extra_clicks
                main_impressions = impressions - extra_impressions

                query_page_rows.append({
                    "query": query,
                    "query_raw": query,
                    "page": page,
                    "clicks": main_clicks,
                    "impressions": main_impressions,
                    "ctr": main_clicks / main_impressions,
                    "position": position,
                })

                query_page_rows.append({
                    "query": query,
                    "query_raw": query,
                    "page": "/articles/diabetes-general/",
                    "clicks": extra_clicks,
                    "impressions": extra_impressions,
                    "ctr": extra_clicks / extra_impressions,
                    "position": position,
                })

            else:
                query_page_rows.append({
                    "query": query,
                    "query_raw": query,
                    "page": page,
                    "clicks": clicks,
                    "impressions": impressions,
                    "ctr": row["ctr"],
                    "position": position,
                })

        return pd.DataFrame(query_page_rows)

    # داده‌های Query-Page دو دوره
    query_page_current = build_query_page(current)
    query_page_previous = build_query_page(previous)

    # داده‌های مستقل Page برای هر دو دوره
    # در Demo، داده‌های مصنوعی Query-Page مبنای ساخت Page هستند.
    page_current = aggregate(query_page_current, "page")
    page_previous = aggregate(query_page_previous, "page")

    return (
        current,
        previous,
        query_page_current,
        page_current,
        page_previous
    )

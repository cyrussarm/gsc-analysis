import numpy as np
import pandas as pd

def make_demo(seed=42):
    rng = np.random.default_rng(seed)
    topics = ["دیابت", "فشار خون", "کمردرد", "میگرن", "آلرژی", "آسم", "سنگ کلیه", "کم خونی", "افسردگی", "ریفلاکس"]
    modifiers = ["علائم", "درمان", "علت", "دکتر متخصص", "قیمت", "بهترین دکتر", "چیست", "رژیم غذایی", "عوارض", "داروی"]
    queries = [f"{m} {t}" for t in topics for m in modifiers]
    base = []
    for query in queries:
        pos = float(np.clip(rng.gamma(3, 4), 1, 60))
        impr = int(rng.lognormal(6, 1))
        ctr = float(np.clip((.32 * np.exp(-.28 * (pos - 1)) + .005) * rng.uniform(.3, 1.2), 0, 1))
        base.append({"query": query, "clicks": int(impr * ctr), "impressions": impr, "ctr": ctr, "position": pos})
    previous = pd.DataFrame(base)
    current = previous.copy()
    affected = current.index[:12]
    current.loc[affected, "clicks"] = (current.loc[affected, "clicks"] * .65).astype(int)
    current.loc[affected, "position"] += 2.0
    current.loc[affected, "impressions"] = (current.loc[affected, "impressions"] * 1.05).astype(int)
    current["ctr"] = current["clicks"] / current["impressions"]

        # تولید داده آزمایشی عملکرد Query و Page
    query_page_rows = []

    for i, row in current.iterrows():
        query = row["query"]

        # هر Query حداقل یک صفحه دارد.
        if "سنگ کلیه" in query:
            page = "/articles/kidney-stone/"
        elif query == "علائم دیابت":
            page = "/articles/diabetes-symptoms/"
        elif query == "درمان دیابت":
            page = "/articles/diabetes-treatment/"
        else:
            page = f"/articles/{i + 1}/"

        query_page_rows.append({
            "query": query,
            "query_raw": query,
            "page": page,
            "clicks": row["clicks"],
            "impressions": row["impressions"],
            "ctr": row["ctr"],
            "position": row["position"],
        })

        # شبیه‌سازی یک Query که به دو Page مختلف می‌رسد.
        if query == "علائم دیابت":
            query_page_rows.append({
                "query": query,
                "query_raw": query,
                "page": "/articles/diabetes-general/",
                "clicks": 2,
                "impressions": 40,
                "ctr": 0.05,
                "position": 12.0,
            })

    query_page = pd.DataFrame(query_page_rows)
    return current, previous, query_page
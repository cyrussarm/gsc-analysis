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
    return current, previous
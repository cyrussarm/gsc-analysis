#  عباراتی که با کمی بهبود می‌توانند به صفحه اول برسند
import pandas as pd
from aggregate import aggregate

def near_page_one(df, by="query", min_impr=100, lo=8, hi=20):
    keys = [by] if isinstance(by, str) else list(by) 
    g = aggregate(df, keys)
    if g.empty: 
        return g.assign(pos_bucket=pd.Series(dtype=str), 
                        bench_ctr=pd.Series(dtype=float), 
                        potential_click_gap=pd.Series(dtype=float)) 

    result = g[(g["position"] >= lo) & (g["position"] <= hi) & (g["impressions"] >= min_impr)]
    return result.sort_values("impressions", ascending=False)
  
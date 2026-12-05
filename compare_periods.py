# این تابع دو بازه (جاری و قبلی) را مقایسه می‌کند و تغییر کلیک، نمایش، سی‌تی‌آر و رتبه را حساب می‌کند
import pandas as pd 
import numpy as np
from aggregate import aggregate

def compare_periods(cur, prev, by="query"):
    keys = [by] if isinstance(by, str) else list(by) 
    a = aggregate(cur, keys)
    b = aggregate(prev, keys)
    m = a.merge(b, on=keys, how="outer", suffixes=("_cur", "_prev"), indicator=True)
    # ایندیکیتور یک ستون میسازد به نام merge_ 
    # این ستون نشان میدهد هر کوئری از کجا آمده
    m["observed_both_periods"] = m["_merge"] == "both"
    m = m.drop(columns="_merge")
         
    for col in ("clicks", "impressions"):
        m[f"{col}_cur"] = m[f"{col}_cur"].fillna(0)
        m[f"{col}_prev"] = m[f"{col}_prev"].fillna(0)
        m[f"{col}_change"] = m[f"{col}_cur"] - m[f"{col}_prev"]

    
    m["ctr_change"] = np.where(m["observed_both_periods"], m["ctr_cur"] - m["ctr_prev"], np.nan)
    m["position_change"] = np.where(m["observed_both_periods"], m["position_cur"] - m["position_prev"], np.nan)
    m["clicks_change_pct"] = np.where(m["clicks_prev"] > 0, m["clicks_change"] / m["clicks_prev"] * 100, np.nan)
    
    return m
    



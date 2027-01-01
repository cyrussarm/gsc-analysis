#  وظیفه تابع: شناسایی و مرتب‌سازی کوئری  یا صفحه ای که در بازه جایگاه تعریف‌ شده قرار دارند
# و حداقل ایمپرشن لازم را کسب کرده‌اند.
import pandas as pd
import numpy as np
from aggregate import aggregate
import math
from numbers import Real

# تعریف pos_bucket:
#  بر اساس رتبه میانگین کوئری یا صفحه (توجه: رتبه میانگین لزوما جایگاه ثابت را نشان نمی دهد)
# از 8 تا 10  → انتهای صفحه اول
# بیشتر از 10 تا 20 → صفحه دوم

# اگر کاربر بازه سفارشی بدهد،
# دسته‌بندی همچنان بر اساس مرزهای ثابت ۸ تا ۱۰ و بیشتر از ۱۰ تا ۲۰ انجام میشود و
# موقعیت‌های خارج از این دو بازه با برچسب «سایر» مشخص شوند.

def near_page_one(df, by="query", min_impr=100, lo=8, hi=20):

    if not isinstance(df, pd.DataFrame):
        raise TypeError("df must be a pandas DataFrame")
    keys = [by] if isinstance(by, str) else list(by)
    missing = set(keys) - set(df.columns)
    if missing:
        raise ValueError(f"تمام ستون‌های ضروری باید داخل دیتافریم باشند: {missing}")
    if isinstance(min_impr, bool) or not isinstance(min_impr, Real):
        raise TypeError("min_impr must be a real number")

    if min_impr<0 or not math.isfinite(min_impr):
        raise ValueError("min_impr must be finite and non-negative")

    if isinstance(lo, bool) or not isinstance(lo, Real):
        raise TypeError("lo must be a real number")

    if lo<=0 or not math.isfinite(lo):
        raise ValueError("lo must be finite and positive")

    if isinstance(hi, bool) or not isinstance(hi, Real):
        raise TypeError("hi must be a real number")

    if not math.isfinite(hi):
        raise ValueError("hi must be finite")

    if hi<lo:
        raise ValueError("hi must be greater than or equal to lo")

    g = aggregate(df, keys)

    result = g[(g["position"] >= lo) & (g["position"] <= hi) & (g["impressions"] >= min_impr)].copy()
    conditions = [
    result["position"].between(8, 10, inclusive="both"),
    (result["position"] > 10) & (result["position"] <= 20)
                 ]

    choices = ["میانگین رتبه ۸ تا ۱۰", "میانگین رتبه بین ۱۰ تا ۲۰"]

    result["pos_bucket"] = np.select(
    conditions,
    choices,
    default="سایر")

    return result.sort_values("impressions", ascending=False)

# پیدا کردن فرصت های CTR
# عبارتهایی که ایمپرشن بالایی دارند ولی کلیک پایین
# معمولا بخاطر عنوان یا دیسکرپشن نامناسب صفحات سایت

import pandas as pd
from aggregate import aggregate

def low_ctr(df, by="query", min_impr=200, max_ctr=0.02):
    keys = [by] if isinstance(by, str) else list(by)
    g = aggregate(df, keys)
    if g.empty:
        return g.assign(potential_click_gap=pd.Series(dtype=float))
    
    out = g[(g["impressions"] >= min_impr) & (g["ctr"] < max_ctr)].copy()
    out["potential_click_gap"] = (max_ctr - out["ctr"]) * out["impressions"]
    return out.sort_values("potential_click_gap", ascending=False)
    
# این کد با فرض توزیع نرمال داده ها نوشته شده. برای تعداد کلیک های زیاد خوبه.
#  برای سایت تازه ساخت کد دیگری نوشته شده
# import pandas as pd
# from aggregate import aggregate

# def low_ctr(df, by="query", min_impr=200, ratio=0.5, min_cohort=5):
#     keys = [by] if isinstance(by, str) else list(by) 
#     g = aggregate(df, keys)
#     if g.empty: 
#         return g.assign(pos_bucket=pd.Series(dtype=str), 
#                         bench_ctr=pd.Series(dtype=float), 
#                         potential_click_gap=pd.Series(dtype=float))
#     # دسته‌بندی رتبه
#     #  سی‌تی‌آر طبیعی در رتبه‌های مختلف متفاوت است. 
#     #  سی‌تی‌آر ۵٪ در رتبه ۲ پایین است، اما در رتبه ۱۵ ممکن است طبیعی باشد.
#     #  مقایسه باید درون هر دسته انجام شود، نه در کل.
#     #  هر ردیف را بر اساس پوزیشن در یک دسته قرار می‌دهیم
#     g["pos_bucket"] = pd.cut(g["position"], 
#                              bins=[0, 3, 5, 10, 20, 1000], 
#                              labels=["1-3", "3-5", "5-10", "10-20", "20+"])

#     # محاسبه میانه سی‌تی‌آر در هر گروه
#     # سی‌تی‌آر موبایل با میانه موبایل مقایسه می‌شود، نه با میانه دسکتاپ
#     cohort_keys = [col for col in keys if col != "query"] + ["pos_bucket"]
#     # فقط دسته‌هایی که واقعاً داده دارند را نگه می‌دارد
#     stats = g.groupby(cohort_keys, observed=True)["ctr"].agg(["median", "count"])
#     stats = stats.rename(columns={"median": "bench_ctr", "count": "cohort_size"}).reset_index()
#     g = g.merge(stats, on=cohort_keys, how="left")

#     out = g[
#     (g["impressions"] >= min_impr) &
#     (g["cohort_size"] >= min_cohort) &
#     (g["ctr"] < ratio * g["bench_ctr"])].copy()

#     # اگر سی‌تی‌آر این عبارت به میانه گروه برسد، چقدر کلیک اضافه می‌شود؟ 
#     # این یک تخمین است، نه پیش‌بینی قطعی. 
#     # برای اولویت‌بندی استفاده می‌شود.
#     out["potential_click_gap"] = (out["bench_ctr"] - out["ctr"]) * out["impressions"]

#     return out.sort_values("potential_click_gap", ascending=False)
    
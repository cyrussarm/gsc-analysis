# پیدا کردن فرصت های CTR
# عبارتهایی که ایمپرشن بالایی دارند ولی کلیک پایین
# سی تی آر پایین ممکن است به عنوان و توضیحات صفحه،
# رتبه، قصد جستجو یا ویژگی‌های سرپ مرتبط باشد.
import math
from numbers import Real

from aggregate import aggregate

def low_ctr(df, by="query", min_impr=200, max_ctr=0.02):    
    if isinstance(max_ctr, bool) or not isinstance(max_ctr, Real):
        raise TypeError("max_ctr must be a real number")

    if isinstance(min_impr, bool) or not isinstance(min_impr, Real):
        raise TypeError("min_impr must be a real number")

    if not math.isfinite(max_ctr):
        raise ValueError("max_ctr must be finite")

    if not math.isfinite(min_impr):
        raise ValueError("min_impr must be finite")

    if not 0 <= max_ctr <= 1:
        raise ValueError("max_ctr must be between 0 and 1")

    if min_impr < 0:
        raise ValueError("min_impr must be non-negative")
 
    keys = [by] if isinstance(by, str) else list(by)
    g = aggregate(df, keys)
    if g.empty:
        return g.assign(potential_click_gap=pd.Series(dtype=float))
    
    out = g[(g["impressions"] >= min_impr) & (g["ctr"] < max_ctr)].copy()
    out["potential_click_gap"] = (max_ctr - out["ctr"]) * out["impressions"]
    return out.sort_values("potential_click_gap", ascending=False)


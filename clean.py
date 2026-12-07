from load_csv import normalize_fa
import pandas as pd
import numpy as np

# کنترل کیفیت، ثبت علت حذف داده‌ها و محاسبه مجدد سی تی آر
    # دریافت DataFrame
    # کپی داده‌ها و بررسی ستون کلیدی
    # استانداردسازی کوئری و تبدیل داده‌های عددی
    # ثبت شاخص‌های کیفیت داده قبل از حذف
    # فیلتر ردیف‌های نامعتبر
    # محاسبه مجدد سی‌تی‌آر و ذخیره گزارش کیفیت
def clean(df, dimension = "query"):
    # نگه‌داشتن متن اصلی برای مقایسه
    df = df.copy()    
    if dimension not in df.columns:
        raise ValueError("dimension is not in df columns")
    if dimension in ("query", "page"):
        df[dimension + "_raw"] = df[dimension]

    # یکسان‌سازی متن برای تحلیل
    if dimension == "query":
        df[dimension] = df[dimension].map(normalize_fa)

    # اطمینان از اینکه ستون‌های عددی واقعاً عدد هستند، نه رشته
    for col in ("clicks", "impressions", "position", "ctr"):
        if col not in df.columns:
            df[col]=float("nan")
        df[col]=pd.to_numeric(df[col], errors="coerce")
    

    ## قبل از حذف، بدانیم چه چیزی حذف می‌شود و چرا
    # input_rows : تعداد کل ردیف‌های ورودی
    # duplicate_dimension_rows: ردیف‌هایی که در همه ستون‌های موجود (query/page/device/date) یکسان‌اند
    # missing_dimension: ردیف‌هایی که ستون کلیدی (query) خالی دارند
    # missing_metrics: ردیف‌هایی که clicks، impressions یا position ندارند
    # negative_metrics: ردیفهایی که مقدار منفی دارند
    # clicks_over_impressions: ردیف‌هایی که کلیک بیشتر از نمایش دارند
    # zero_impressions: ردیف‌هایی با نمایش صفر
    # negative_ctr: ردیف‌هایی با CTR منفی
    # ctr_above_100_percent: ردیف‌هایی با CTR بالای ۱

    dimension_keys = [col for col in ("query", "page", "device", "date") if col in df.columns]
    quality = {"input_rows": len(df),
            "duplicate_dimension_rows" : int(df.duplicated(dimension_keys).sum()),
            "missing_dimension" : int(df[dimension].isna().sum()), 
            "missing_metrics" : int(df[["clicks", "impressions", "position"]].isna().any(axis=1).sum()),
            "negative_metrics" : int((df[["clicks", "impressions", "position"]]<0).any(axis=1).sum()),
            "clicks_over_impressions" : int((df["clicks"]>df["impressions"]).sum()),
            "zero_impressions": int((df["impressions"]==0).sum()),
            "negative_ctr": int((df["ctr"]<0).sum()),
            "ctr_above_100_percent": int((df["ctr"]>1).sum())
            }

    ## فیلتر ردیف‌های نامعتبر
    # هر ردیف باید همه شرط‌ها را داشته باشد :
        # ستون کلیدی خالی نباشد
        #  کلیک مقدار داشته باشد
        #  ایمپرشن مقدار داشته باشد
        #  رتبه مقدار داشته باشد
        #  کلیک منفی نباشد
        #  ایمپرشن منفی نباشد
        #  رتبه منفی نباشد
    valid = (
        df[dimension].notna()
        & df["clicks"].notna()
        & df["impressions"].notna()
        & df["position"].notna()
        & (df["clicks"] >= 0)
        & (df["impressions"] > 0)
        & (df["position"] >= 0)
    )
    # فقط ردیف‌هایی را که مجاز هستند انتخاب می‌کند و یک کپی می‌سازد
    cleaned = df.loc[valid].copy()
    #  ذخیره ctr اولیه در یک ستون جهت مقایسه احتمالی
    cleaned["ctr_reported"] = cleaned["ctr"]
    # محاسبه مجدد ctr بر اساس کلیک و ایمپرشن کلین
    cleaned["ctr"] = cleaned["clicks"] / cleaned["impressions"]

    ## تکمیل کنترل کیفیت
    #  اضافه کردن اعداد نهایی به گزارش
    # چند ردیف حذف شد؟
    input_rows = len(df)
    output_rows = len(cleaned)
    quality["output_rows"] = int(len(cleaned))
    excluded_rows = input_rows - output_rows
    quality["excluded_rows"] = int(input_rows - output_rows)

    # تعداد ردیف‌هایی که ctr_reported با ctr محاسبه‌شده بیش از ۲٪ اختلاف دارند
    # np.isclose با یک  تلرانس مقایسه می‌کند.
    quality["ctr_recomputed_rows"] = int(
        (cleaned["ctr_reported"].notna() &
         ~np.isclose(cleaned["ctr_reported"], cleaned["ctr"], rtol=0.02, atol=0.001)).sum()
    )
    # گزارش را در attrs (یک دیکشنری مخصوص DataFrame) ذخیره می‌کند
    cleaned.attrs["quality"] = quality
    # گزارش کیفیت داخل cleaned.attrs است
    return cleaned




    



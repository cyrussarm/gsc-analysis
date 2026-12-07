# این تابع دو بازه (جاری و قبلی) را مقایسه می‌کند و تغییر کلیک، نمایش، سی‌تی‌آر و رتبه را حساب می‌کند
# هر شاخص وضعیت مستقل دارد؛ یک Query می‌تواند هم‌زمان رشد کلیک، افت CTR و افت رتبه داشته باشد.
# قرارداد علائم:
#   clicks_change, impressions_change, ctr_change : مثبت = بهتر
#   position_change = cur - prev                  : منفی = بهبود رتبه (عدد کمتر بهتر است)
#
# توجه: آستانه‌های پیش‌فرض پارامترهای تحلیلی این ابزار هستند، نه قوانین عمومی گوگل
# یا استانداردهای سئو. بسته به نوع سایت و حجم داده باید قابل تنظیم باشند.
import pandas as pd 
import numpy as np
from aggregate import aggregate


# مقادیر ممکن برای ستون‌های وضعیت
STATUS_GROWTH = "رشد"
STATUS_DECLINE = "افت"
STATUS_UNCHANGED = "بدون تغییر"
STATUS_INSUFFICIENT = "داده ناکافی"
STATUS_ONE_PERIOD = "فقط یک دوره"

STATUS_IMPROVED = "بهبود"
STATUS_WORSENED = "بدتر"


def _status_for_delta(change, pct, prev_value, delta_threshold, pct_threshold,
                      sufficient, observed_both):
    """وضعیت یک شاخص را بر اساس تغییر مطلق و نسبی تعیین می‌کند.

    قواعد:
      - اگر Query فقط در یک دوره باشد => "فقط یک دوره"
      - اگر کفایت داده نباشد       => "داده ناکافی"
      - اگر مقدار قبلی > 0 باشد    => هم آستانه مطلق و هم نسبی لازم است
      - اگر مقدار قبلی == 0 باشد   => فقط آستانه مطلق بررسی می‌شود (درصد تعریف‌نشده)
    """
    if not observed_both:
        return STATUS_ONE_PERIOD
    if not sufficient:
        return STATUS_INSUFFICIENT

    if prev_value > 0:
        grew = (change >= delta_threshold) and (pct is not None) and (pct >= pct_threshold)
        fell = (change <= -delta_threshold) and (pct is not None) and (pct <= -pct_threshold)
    else:
        # درصد قابل محاسبه نیست؛ فقط آستانه مطلق
        grew = change >= delta_threshold
        fell = change <= -delta_threshold

    if grew:
        return STATUS_GROWTH
    if fell:
        return STATUS_DECLINE
    return STATUS_UNCHANGED


def compare_periods(
    cur, prev, by="query",
    # --- آستانه‌های تغییر (keyword-only) ---
    *,
    min_clicks_delta=1,
    min_clicks_pct=10.0,
    min_impr_delta=10,
    min_impr_pct=10.0,
    min_ctr_delta=0.005,
    min_pos_delta=0.5,
    # --- آستانه‌های کفایت داده (keyword-only) ---
    min_clicks_total=5,
    min_impr_total=100,
    min_impr_for_ctr=100,
    min_impr_for_pos=10,
):
    """مقایسه دو دوره زمانی با وضعیت مستقل برای هر شاخص.

    پارامترها
    ----------
    cur, prev : DataFrame
        داده‌های دوره جاری و قبلی (پس از clean).
    by : str | list
        ستون(های) کلیدی برای گروه‌بندی.

    آستانه‌های تغییر
    ---------------
    min_clicks_delta : حداقل تغییر مطلق کلیک برای تشخیص رشد/افت.
    min_clicks_pct   : حداقل درصد تغییر کلیک (فقط وقتی prev > 0).
    min_impr_delta   : حداقل تغییر مطلق نمایش.
    min_impr_pct     : حداقل درصد تغییر نمایش (فقط وقتی prev > 0).
    min_ctr_delta    : حداقل تغییر مطلق CTR (واحد نسبی، 0.005 = 0.5 واحد درصد).
    min_pos_delta    : حداقل تغییر مطلق Position (کاهش = بهبود).

    آستانه‌های کفایت داده
    --------------------
    min_clicks_total   : حداقل مجموع کلیک دو دوره برای تحلیل رشد/افت کلیک.
    min_impr_total     : حداقل مجموع نمایش دو دوره برای تحلیل رشد/افت نمایش.
    min_impr_for_ctr   : حداقل نمایش هر دوره برای تحلیل CTR.
    min_impr_for_pos   : حداقل نمایش هر دوره برای تحلیل Position.

    خروجی
    -----
    DataFrame با ستون‌های *_cur، *_prev، *_change، *_change_pct،
    وضعیت مستقل هر شاخص (clicks_status، impressions_status، ctr_status،
    position_status)، ستون‌های data_sufficient_*، و position_improved (boolean nullable).

    نکته: این آستانه‌ها پارامترهای تحلیلی ابزار هستند، نه قوانین عمومی گوگل.
    """
    keys = [by] if isinstance(by, str) else list(by)
    a = aggregate(cur, keys)
    b = aggregate(prev, keys)
    m = a.merge(b, on=keys, how="outer", suffixes=("_cur", "_prev"), indicator=True)
    # ایندیکیتور یک ستون می‌سازد به نام merge_
    # این ستون نشان می‌دهد هر کوئری از کجا آمده
    m["observed_both_periods"] = m["_merge"] == "both"
    m = m.drop(columns="_merge")


# اطمینان از عددی بودن ستون‌ها، حتی در دیتافریم خالی
    for col in ("clicks_cur", "clicks_prev",
                "impressions_cur", "impressions_prev",
                "ctr_cur", "ctr_prev",
                "position_cur", "position_prev"):
        m[col] = pd.to_numeric(m[col], errors="coerce")


    for col in ("clicks", "impressions"):
        m[f"{col}_cur"] = m[f"{col}_cur"].fillna(0)
        m[f"{col}_prev"] = m[f"{col}_prev"].fillna(0)
        m[f"{col}_change"] = m[f"{col}_cur"] - m[f"{col}_prev"]

    # ---------- محاسبه تغییرها با محافظت از inf/NaN ----------
    m["ctr_change"] = np.where(m["observed_both_periods"], m["ctr_cur"] - m["ctr_prev"], np.nan)
    m["position_change"] = np.where(m["observed_both_periods"], m["position_cur"] - m["position_prev"], np.nan)

# اگر نتیجه inf یا NaN شد، آن را NaN نگه دار (نه inf)
    m["ctr_change"] = np.where(np.isfinite(m["ctr_change"]), m["ctr_change"], np.nan)
    m["position_change"] = np.where(np.isfinite(m["position_change"]), m["position_change"], np.nan)

    # درصد تغییر کلیک: فقط وقتی مقدار قبلی > 0 تعریف می‌شود
    m["clicks_change_pct"] = np.where(
        m["observed_both_periods"] & (m["clicks_prev"] > 0),
        m["clicks_change"] / m["clicks_prev"] * 100,
        np.nan,
    )
    # درصد تغییر نمایش: همان قاعده
    m["impressions_change_pct"] = np.where(
        m["observed_both_periods"] & (m["impressions_prev"] > 0),
        m["impressions_change"] / m["impressions_prev"] * 100,
        np.nan,
    )

    # ---------- کفایت داده با اعتبارسنجی مقدار ----------
# CTR معتبر: finite و در بازه [0, 1]
    valid_ctr = (
        np.isfinite(m["ctr_cur"]) & np.isfinite(m["ctr_prev"])
        & (m["ctr_cur"] >= 0) & (m["ctr_cur"] <= 1)
        & (m["ctr_prev"] >= 0) & (m["ctr_prev"] <= 1)
    )
# Position معتبر: finite و > 0 (میانگین رتبه صفر بی‌معناست)
    valid_pos = (
        np.isfinite(m["position_cur"]) & np.isfinite(m["position_prev"])
        & (m["position_cur"] > 0) & (m["position_prev"] > 0)
    )
# کلیک و نمایش معتبر: finite و >= 0
    valid_clicks = (
        np.isfinite(m["clicks_cur"]) & np.isfinite(m["clicks_prev"])
        & (m["clicks_cur"] >= 0) & (m["clicks_prev"] >= 0)
    )
    valid_impr = (
        np.isfinite(m["impressions_cur"]) & np.isfinite(m["impressions_prev"])
        & (m["impressions_cur"] >= 0) & (m["impressions_prev"] >= 0)
    )

    m["data_sufficient_clicks"] = (
        m["observed_both_periods"]
        & valid_clicks
        & ((m["clicks_prev"] + m["clicks_cur"]) >= min_clicks_total)
    )
    m["data_sufficient_impressions"] = (
        m["observed_both_periods"]
        & valid_impr
        & ((m["impressions_prev"] + m["impressions_cur"]) >= min_impr_total)
    )
    m["data_sufficient_ctr"] = (
        m["observed_both_periods"]
        & valid_ctr
        & (m["impressions_prev"] >= min_impr_for_ctr)
        & (m["impressions_cur"] >= min_impr_for_ctr)
    )
    m["data_sufficient_position"] = (
        m["observed_both_periods"]
        & valid_pos
        & (m["impressions_prev"] >= min_impr_for_pos)
        & (m["impressions_cur"] >= min_impr_for_pos)
    )
    # خلاصه: اگر حداقل یکی از شاخص‌ها کفایت داشته باشد
    m["data_sufficient"] = (
        m["data_sufficient_clicks"]
        | m["data_sufficient_impressions"]
        | m["data_sufficient_ctr"]
        | m["data_sufficient_position"]
    )

    # ---------- وضعیت کلیک ----------
    m["clicks_status"] = [
        _status_for_delta(
            change=row["clicks_change"],
            pct=row["clicks_change_pct"] if pd.notna(row["clicks_change_pct"]) else None,
            prev_value=row["clicks_prev"],
            delta_threshold=min_clicks_delta,
            pct_threshold=min_clicks_pct,
            sufficient=row["data_sufficient_clicks"],
            observed_both=row["observed_both_periods"],
        )
        for _, row in m.iterrows()
    ]

    # ---------- وضعیت نمایش ----------
    m["impressions_status"] = [
        _status_for_delta(
            change=row["impressions_change"],
            pct=row["impressions_change_pct"] if pd.notna(row["impressions_change_pct"]) else None,
            prev_value=row["impressions_prev"],
            delta_threshold=min_impr_delta,
            pct_threshold=min_impr_pct,
            sufficient=row["data_sufficient_impressions"],
            observed_both=row["observed_both_periods"],
        )
        for _, row in m.iterrows()
    ]

    # ---------- وضعیت CTR ----------
    # ctr_change مثبت = بهبود
    ctr_status = []
    for _, row in m.iterrows():
        if not row["observed_both_periods"]:
            ctr_status.append(STATUS_ONE_PERIOD)
        elif not row["data_sufficient_ctr"]:
            ctr_status.append(STATUS_INSUFFICIENT)
        elif row["ctr_change"] >= min_ctr_delta:
            ctr_status.append(STATUS_GROWTH)
        elif row["ctr_change"] <= -min_ctr_delta:
            ctr_status.append(STATUS_DECLINE)
        else:
            ctr_status.append(STATUS_UNCHANGED)
    m["ctr_status"] = ctr_status

    # ---------- وضعیت Position (جهت معکوس) ----------
    # position_change = cur - prev ؛ منفی = بهبود
    position_status = []
    position_improved = []
    for _, row in m.iterrows():
        if not row["observed_both_periods"]:
            position_status.append(STATUS_ONE_PERIOD)
            position_improved.append(pd.NA)
        elif not row["data_sufficient_position"]:
            position_status.append(STATUS_INSUFFICIENT)
            position_improved.append(pd.NA)
        elif row["position_change"] <= -min_pos_delta:
            position_status.append(STATUS_IMPROVED)
            position_improved.append(True)
        elif row["position_change"] >= min_pos_delta:
            position_status.append(STATUS_WORSENED)
            position_improved.append(False)
        else:
            position_status.append(STATUS_UNCHANGED)
            position_improved.append(False)
    m["position_status"] = position_status
    m["position_improved"] = pd.array(position_improved, dtype="boolean")

    return m
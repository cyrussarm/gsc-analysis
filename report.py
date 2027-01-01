import base64
import re
from pathlib import Path
import pandas as pd
from urllib.parse import urlsplit
from html import escape
from page_titles import get_page_title
from low_ctr import LOW_CONFIDENCE

COLUMN_LABELS = {
    # ابعاد داده
    "query": "عبارت جستجو",
    "page": "آدرس صفحه",
    "device": "نوع دستگاه",
    "country": "کشور",
    "period": "بازه زمانی",

    # شاخص‌های اصلی
    "clicks": "کلیک",
    "impressions": "نمایش",
    "ctr": "نرخ کلیک (CTR)",
    "position": "رتبه متوسط",

    # فرصت CTR
    "potential_click_gap": "ظرفیت نظری افزایش کلیک",
    "expected_ctr": "CTR مورد انتظار",

    # دسته‌بندی رتبه
    "pos_bucket": "دسته‌بندی رتبه",

    # تغییرات عملکرد
    "clicks_change": "تغییر تعداد کلیک",
    "impressions_change": "تغییر تعداد نمایش",
    "ctr_change": "تغییر نرخ کلیک",
    "position_change": "تغییر رتبه متوسط",

    # وضعیت تغییرات
    "clicks_status": "وضعیت تغییر کلیک",
    "impressions_status": "وضعیت تغییر نمایش",
    "ctr_status": "وضعیت تغییر نرخ کلیک",
    "position_status": "وضعیت تغییر رتبه",
    "status": "وضعیت",

    # کنترل کیفیت
    "quality_status": "وضعیت کیفیت داده‌ها",
    "missing_query": "عبارت جستجوی خالی",
    "missing_page": "آدرس صفحه خالی",
    "invalid_clicks": "کلیک نامعتبر",
    "invalid_impressions": "نمایش نامعتبر",
    "invalid_ctr": "نرخ کلیک نامعتبر",
    "invalid_position": "رتبه نامعتبر",
    "duplicate_rows": "ردیف تکراری",
    "inf_rows": "ردیف دارای مقدار بی‌نهایت",
    "ctr_recomputed_rows": "ردیف‌های دارای اختلاف نرخ کلیک",
    "duplicate_dimension_rows": "ردیف‌های تکراری در ابعاد",
    "missing_dimension": "ابعاد فاقد مقدار",
    "missing_metrics": "شاخص‌های فاقد مقدار",
    "negative_metrics": "شاخص‌های دارای مقدار منفی",
    "clicks_over_impressions": "کلیک بیشتر از نمایش",
    "zero_impressions": "نمایش برابر صفر",
    "zero_position": "رتبه برابر صفر",
    "negative_ctr": "نرخ کلیک منفی",
    "ctr_above_100_percent": "نرخ کلیک بیشتر از ۱۰۰٪",
    "infinite_metrics": "شاخص‌های دارای مقدار بی‌نهایت",
    "missing_clicks": "کلیک فاقد مقدار",
    "missing_impressions": "نمایش فاقد مقدار",
    "missing_position": "رتبه فاقد مقدار",
    "negative_clicks": "کلیک منفی",
    "negative_impressions": "نمایش منفی",
    "negative_position": "رتبه منفی",

    # اطلاعات بازه‌های مقایسه
    "current": "بازه جاری",
    "previous": "بازه قبلی",
    "input_rows": "تعداد ردیف‌های ورودی",
    "output_rows": "تعداد ردیف‌های خروجی",
    "excluded_rows": "تعداد ردیف‌های حذف‌شده",

    # شاخص‌های هر دوره
    "clicks_cur": "کلیک بازه جاری",
    "impressions_cur": "نمایش بازه جاری",
    "ctr_cur": "نرخ کلیک بازه جاری",
    "position_cur": "رتبه متوسط بازه جاری",
    "clicks_prev": "کلیک بازه قبلی",
    "impressions_prev": "نمایش بازه قبلی",
    "ctr_prev": "نرخ کلیک بازه قبلی",
    "position_prev": "رتبه متوسط بازه قبلی",

    # تغییرات نسبی
    "clicks_change_pct": "درصد تغییر کلیک",
    "impressions_change_pct": "درصد تغییر نمایش",

    # کفایت و مقایسه داده
    "observed_both_periods": "مشاهده در هر دو دوره",
    "data_sufficient_clicks": "کفایت داده کلیک",
    "data_sufficient_impressions": "کفایت داده نمایش",
    "data_sufficient_ctr": "کفایت داده نرخ کلیک",
    "data_sufficient_position": "کفایت داده رتبه",
    "data_sufficient": "کفایت کلی داده",

    # وضعیت بهبود رتبه
    "position_improved": "بهبود رتبه",

    "normalization_collision_rows": "ردیف‌های درگیر برخورد نرمال‌سازی",

    "duplicate_raw_dimension_rows": "ردیف‌های دارای ابعاد خام تکراری",
    "duplicate_dimension_rows": "ردیف‌های دارای ابعاد نرمال‌شده تکراری",

    "page_count": "تعداد صفحه",
    "confidence": "مبنای مقایسه",
    "cohort_size": "تعداد عبارت هم‌رتبه",
    "query_raw": "عبارت جستجوی خام",
    "page_raw": "آدرس صفحه خام",
    "intent": "قصد جستجو",
    "intent_subtype": "زیرنوع قصد",
    "intent_signals": "نشانه‌های قصد",
    "intent_rule_strength": "قوت قاعده",
    "intent_manual_review": "نیاز به بررسی دستی",


}

STATUS_LABELS = {
    "complete": "کامل",
    "missing": "وارد نشده",
    "partial": "ناقص",
    "invalid": "نامعتبر",
}

SOURCE_LABELS = {
    "user_input": "تاریخ واردشده توسط کاربر",
    "not_provided": "تاریخی ارائه نشده است",
    "api_request": "بازه درخواست‌شده از API",
    "file_data": "استخراج‌شده از داده‌های فایل",
}

API_LIMITATIONS = [
    "Google Search Console برای رعایت حریم خصوصی، برخی عبارت‌های جستجوی ناشناس را به‌صورت ردیف مستقل در خروجی گزارش‌ها نمایش نمی‌دهد.",
    "Search Analytics API تضمین نمی‌کند تمام ردیف‌های داده را برگرداند و ممکن است فقط بخشی از ردیف‌ها را ارائه کند.",
    "تفکیک داده‌ها بر اساس Query و Page نیز ممکن است با محدودیت پوشش داده همراه باشد.",
    "استفاده از Pagination این محدودیت‌ها را برطرف نمی‌کند. بنابراین تعداد ردیف‌های دریافتی یا باقی‌مانده پس از پاک‌سازی، معادل تعداد کل عبارت‌های جستجوی ثبت‌شده در Search Console نیست.",
]


def period_warning(date_source):
    """هشدار تأییدنشدن پوشش زمانی داده؛ مشترک بین HTML و Excel."""
    if date_source == "user_input":
        return "فایل CSV فاقد بُعد تاریخ است؛ بنابراین بازه اعلام‌شده توسط کاربر از روی داده‌ها قابل تأیید نیست."
    if date_source == "api_request":
        return "این بازه، بازه درخواست‌شده از API است و لزوماً به معنای تأیید پوشش واقعی داده‌ها نیست."
    return "پوشش زمانی واقعی داده‌ها از اطلاعات موجود قابل تأیید نیست."


def translate_columns(df):
    return df.rename(columns=COLUMN_LABELS)

def format_report_table(df):
    df = df.copy()

    for col in df.columns:
        if col in ["ctr", "ctr_cur", "ctr_prev", "expected_ctr"]:
            df[col] = df[col].apply(
                lambda x: f"{x * 100:.2f}٪" if pd.notna(x) else "—"
            )

        elif col in ["position", "position_cur", "position_prev"]:
            df[col] = df[col].apply(
                lambda x: f"{x:.2f}" if pd.notna(x) else "—"
            )

        elif col in ["position_change"]:
            df[col] = df[col].apply(
                lambda x: f"\u200e{x:.2f}" if pd.notna(x) else "—"
            )

        elif col == "potential_click_gap":
            df[col] = df[col].apply(
                lambda x: f"{x:.1f}" if pd.notna(x) else "—"
            )

        elif col in [
        "clicks_cur",
        "clicks_prev",
        "clicks_change",
        "impressions_cur",
        "impressions_prev", ]:
            df[col] = df[col].apply(
                lambda x: f"{x:,.0f}" if pd.notna(x) else "—" )

        elif col == "impressions_change":
            df[col] = df[col].apply(lambda x: f"\u200e{x:,.0f}" if pd.notna(x) else "—")

    return translate_columns(df)

def ltr_dates(text):
    """تاریخ‌های YYYY-MM-DD را در متن راست‌به‌چپ وارونه نمایش نمی‌دهد."""
    return re.sub(
        r"\d{4}-\d{2}-\d{2}", r'<bdi dir="ltr">\g<0></bdi>', escape(str(text))
    )

def is_allowed_page_url(url, site_url):
    if not isinstance(url, str) or not isinstance(site_url, str):
        return False

    try:
        page = urlsplit(url.strip())
        site = urlsplit(site_url.strip())

        if page.scheme.lower() not in ("http", "https"):
            return False

        if site.scheme.lower() not in ("http", "https"):
            return False

        if not page.hostname or not site.hostname:
            return False

        if page.username or page.password:
            return False

        if page.port not in (None, 80, 443):
            return False

        page_host = page.hostname.lower().rstrip(".")
        site_host = site.hostname.lower().rstrip(".")

        return (
            page_host == site_host
            or page_host.endswith("." + site_host)
        )

    except ValueError:
        return False

def render_page_link(url, site_url=None):
    # فقط آدرس‌های وب لینک می‌شوند
    if not url.strip().lower().startswith(("http://", "https://")):
        return escape(url)

    title = get_page_title(url) if is_allowed_page_url(url, site_url) else None
    title = title or url

    return (
        f'<a href="{escape(url, quote=True)}" '
        f'target="_blank" rel="noopener noreferrer">'
        f'{escape(title)}</a>'
    )

def generate_html_report(out_dir,
    title="گزارش تحلیل Search Console",
    blog_name="روند دیجیتال", blog_url="https://ravanddigital.ir",
    github_url="https://github.com/cyrussarm/gsc-analysis", metadata=None,
    multi_page_queries=None, multi_page_details=None):

    metadata = metadata or {}
    data_source = metadata.get("data_source", "نامشخص")
    current_period = metadata.get("current_period", "نامشخص")
    previous_period = metadata.get("previous_period", "نامشخص")
    site_url = metadata.get("site_url")
    current_rows = metadata.get("current_rows")
    previous_rows = metadata.get("previous_rows")
    min_impr = metadata.get("min_impr")
    max_ctr = metadata.get("max_ctr", 0.02)
    compare_settings = metadata.get("compare_settings", {})
    near_page_one_settings = metadata.get("near_page_one_settings", {})

    out_dir = Path(out_dir)

    # خواندن خروجی‌ها
    low_ctr = pd.read_csv(out_dir / "low_ctr_opportunities.csv", encoding="utf-8-sig", keep_default_na=False, na_values=[""]) if (out_dir / "low_ctr_opportunities.csv").exists() else pd.DataFrame()
    near_page_one = pd.read_csv(out_dir / "near_page_one.csv", encoding="utf-8-sig", keep_default_na=False, na_values=[""]) if (out_dir / "near_page_one.csv").exists() else pd.DataFrame()
    growth = pd.read_csv(out_dir / "growth.csv", encoding="utf-8-sig", keep_default_na=False, na_values=[""]) if (out_dir / "growth.csv").exists() else pd.DataFrame()
    declines = pd.read_csv(out_dir / "declines.csv", encoding="utf-8-sig", keep_default_na=False, na_values=[""]) if (out_dir / "declines.csv").exists() else pd.DataFrame()
    quality = pd.read_csv(out_dir / "data_quality.csv", encoding="utf-8-sig", keep_default_na=False, na_values=[""]) if (out_dir / "data_quality.csv").exists() else pd.DataFrame()
    # داده‌های عملکرد صفحات
    pages_summary_path = out_dir / "pages_summary.csv"
    pages_comparison_path = out_dir / "pages_comparison.csv"

    pages_summary = (
        pd.read_csv(pages_summary_path, encoding="utf-8-sig", keep_default_na=False, na_values=[""])
        if pages_summary_path.exists()
        else pd.DataFrame()
    )

    pages_comparison = (
        pd.read_csv(pages_comparison_path, encoding="utf-8-sig", keep_default_na=False, na_values=[""])
        if pages_comparison_path.exists()
        else pd.DataFrame()
    )

    # شاخص‌های عملکرد صفحات
    page_metrics = {}

    if not pages_summary.empty:
        total_page_clicks = pages_summary["clicks"].sum()
        total_page_impressions = pages_summary["impressions"].sum()

        top_pages = pages_summary.nlargest(5, "clicks").copy()

        top_page_clicks = (
            top_pages.iloc[0]["clicks"]
            if not top_pages.empty
            else 0
        )

        top_page_share = (
            top_page_clicks / total_page_clicks * 100
            if total_page_clicks > 0
            else None
        )

        top_3_clicks = top_pages.head(3)["clicks"].sum()

        top_3_share = (
            top_3_clicks / total_page_clicks * 100
            if total_page_clicks > 0
            else None
        )

        page_metrics = {
            "total_clicks": total_page_clicks,
            "total_impressions": total_page_impressions,
            "page_count": len(pages_summary),
            "top_pages": top_pages,
            "top_page_share": top_page_share,
            "top_3_share": top_3_share,
        }

        # تحلیل تغییرات کلیک صفحات
    page_changes = pd.DataFrame()

    if not pages_comparison.empty:
        comparable_pages = pages_comparison[
            pages_comparison["observed_both_periods"] == True
        ].copy()

        page_changes = comparable_pages[
            comparable_pages["clicks_status"].isin(["رشد", "افت"])
        ].copy()

        page_growth = page_changes[
            page_changes["clicks_status"] == "رشد"
        ].sort_values("clicks_change", ascending=False)

        page_declines = page_changes[
            page_changes["clicks_status"] == "افت"
        ].sort_values("clicks_change")

        pages_without_previous_data = pages_comparison[
            pages_comparison["observed_both_periods"] == False
        ].copy()
    else:
        page_growth = pd.DataFrame()
        page_declines = pd.DataFrame()
        pages_without_previous_data = pd.DataFrame()

    # محاسبه عملکرد کلی صفحات در دو دوره
    page_period_metrics = None

    period_columns = [
        "clicks_cur",
        "clicks_prev",
        "impressions_cur",
        "impressions_prev",
    ]

    if (
        not pages_comparison.empty
        and all(col in pages_comparison.columns for col in period_columns)
    ):
        period_data = pages_comparison[period_columns].apply(
            pd.to_numeric,
            errors="coerce"
        )

        # فقط در صورت کامل بودن مقادیر، مجموع‌ها محاسبه شوند
        if period_data.notna().all().all():

            current_clicks = period_data["clicks_cur"].sum()
            previous_clicks = period_data["clicks_prev"].sum()

            current_impressions = period_data["impressions_cur"].sum()
            previous_impressions = period_data["impressions_prev"].sum()

            page_period_metrics = {
                "current_clicks": current_clicks,
                "previous_clicks": previous_clicks,
                "clicks_change": current_clicks - previous_clicks,
                "clicks_change_pct": (
                    (current_clicks - previous_clicks)
                    / previous_clicks * 100
                    if previous_clicks > 0
                    else None
                ),
                "current_impressions": current_impressions,
                "previous_impressions": previous_impressions,
                "impressions_change": (
                    current_impressions - previous_impressions
                ),
                "impressions_change_pct": (
                    (current_impressions - previous_impressions)
                    / previous_impressions * 100
                    if previous_impressions > 0
                    else None
                ),
            }

    # کنترل تطابق مجموع داده‌های دو فایل صفحات
    page_summary_consistent = None

    if page_period_metrics is not None and page_metrics:
        page_summary_consistent = (
            page_period_metrics["current_clicks"]
            == page_metrics["total_clicks"]
            and
            page_period_metrics["current_impressions"]
            == page_metrics["total_impressions"]
        )

    # شناسایی مهم‌ترین صفحات دارای رشد و افت
    top_page_growth = (
        page_growth.iloc[0]
        if not page_growth.empty
        else None
    )

    top_page_decline = (
        page_declines.iloc[0]
        if not page_declines.empty
        else None
    )

    if page_summary_consistent is None:
        print("تطابق داده‌های صفحات: قابل بررسی نیست (داده صفحات موجود نیست)")
    elif page_summary_consistent:
        print("تطابق داده‌های صفحات: تأیید شد")
    else:
        print("تطابق داده‌های صفحات: مغایرت دارد")

    # محاسبه میزان تمرکز رشد کلیک صفحات
    growth_concentration = None

    if (
        page_period_metrics is not None
        and page_summary_consistent
        and page_period_metrics["clicks_change"] > 0
        and top_page_growth is not None
    ):
        total_clicks_growth = page_period_metrics["clicks_change"]

        growth_concentration = (
            top_page_growth["clicks_change"]
            / total_clicks_growth
            * 100
        )

    # محاسبه میزان تمرکز افت خالص کلیک صفحات
    decline_concentration = None

    if (
            page_period_metrics is not None
            and page_summary_consistent
            and page_period_metrics["clicks_change"] < 0
            and top_page_decline is not None
        ):

        total_clicks_decline = abs(page_period_metrics["clicks_change"])

        decline_concentration = (
            abs(top_page_decline["clicks_change"])
            / total_clicks_decline
            * 100
            )

    # آماده‌سازی یافته‌های اصلی گزارش
    executive_findings = []

    if page_period_metrics is not None and page_summary_consistent:

        # تغییر کلیک صفحات
        executive_findings.append({
            "type": "overall",
            "current": page_period_metrics["current_clicks"],
            "previous": page_period_metrics["previous_clicks"],
            "change": page_period_metrics["clicks_change"],
            "change_pct": page_period_metrics["clicks_change_pct"],
        })

        # مهم‌ترین صفحه دارای رشد کلیک
        if top_page_growth is not None:
            executive_findings.append({
                "type": "growth",
                "page": top_page_growth["page"],
                "change": top_page_growth["clicks_change"],
                "current": top_page_growth["clicks_cur"],
                "previous": top_page_growth["clicks_prev"],
            })

        # مهم‌ترین صفحه دارای افت کلیک
        if top_page_decline is not None:
            executive_findings.append({
                "type": "decline",
                "page": top_page_decline["page"],
                "change": top_page_decline["clicks_change"],
                "current": top_page_decline["clicks_cur"],
                "previous": top_page_decline["clicks_prev"],
            })

    # --- تولید پیشنهادها ---
    recommendations = []

    if not low_ctr.empty:
        top_ctr = low_ctr.iloc[0]
        recommendations.append(
            f"<li><strong>بررسی فرصت CTR:</strong> "
            f"عبارت «{escape(str(top_ctr['query']))}» با "
            f"{int(top_ctr['impressions'])} نمایش و CTR برابر با "
            f"{top_ctr['ctr']*100:.1f}٪، یکی از فرصت‌های قابل بررسی است. "
            f"با فرض CTR هدف {top_ctr.get('expected_ctr', max_ctr) * 100:.1f}٪، ظرفیت نظری افزایش کلیک حدود "
            f"{top_ctr['potential_click_gap']:.1f} کلیک برآورد می‌شود. "
            f"این مقدار پیش‌بینی قطعی نیست و به رتبه و ویژگی‌های صفحه نتایج جستجو وابسته است."
            + (
                " این مورد کم‌اطمینان است: عبارت هم‌رتبه کافی وجود نداشت و با سقف ثابت سنجیده شد."
                if top_ctr.get("confidence") == LOW_CONFIDENCE else ""
            )
            + "</li>"
            )

        if len(low_ctr) > 1:
            recommendations.append(
            f"<li><strong>سایر فرصت‌های CTR:</strong> "
            f"{len(low_ctr)-1} عبارت دیگر (مانند «{escape(str(low_ctr.iloc[1]['query']))}») "
            f"نیز شرایط بررسی CTR را دارند. برای تشخیص علت CTR پایین، "
            f"رتبه، عنوان و توضیحات صفحه، قصد جستجو و ویژگی‌های SERP را بررسی کنید.</li>"
            )

    if not near_page_one.empty:
        top_near = near_page_one.iloc[0]

        recommendations.append(
            f"<li><strong>بررسی فرصت بهبود رتبه:</strong> "
            f"عبارت «{escape(str(top_near['query']))}» در رتبه متوسط "
            f"{top_near['position']:.1f} قرار دارد. "
            f"صفحه مرتبط و نتایج رقبا را از نظر کیفیت محتوا، تطابق با قصد جستجو، "
            f"پوشش موضوعی و لینک‌سازی داخلی بررسی کنید. "
            f"پیش از این بررسی نمی‌توان درباره امکان یا میزان بهبود رتبه قضاوت کرد.</li>"
        )


    # رشد
    if not growth.empty:
        top_growth = growth.iloc[0]

        previous_impressions = top_growth["impressions_prev"]

        growth_note = ""

        if pd.notna(previous_impressions) and previous_impressions < 100:
            growth_note = (
                " با این حال، به دلیل نمایش کمتر از ۱۰۰ در دوره قبلی، "
                "خط پایه مقایسه محدود است و برای ارزیابی پایداری این رشد "
                "به داده بیشتری نیاز است."
            )

        recommendations.append(
            f"<li><strong>بررسی روند رشد:</strong> "
            f"عبارت «{escape(str(top_growth['query']))}» "
            f"{int(top_growth['clicks_change'])} کلیک رشد داشته است."
            f"{growth_note} "
            f"این تغییر را در کنار نمایش، CTR و رتبه بررسی کنید.</li>"
        )


    if not declines.empty:
        top_decline = declines.iloc[0]

        recommendations.append(
            f"<li><strong>بررسی روند افت:</strong> "
            f"عبارت «{escape(str(top_decline['query']))}» "
            f"{abs(int(top_decline['clicks_change']))} کلیک افت داشته است. "
            f"صفحه مرتبط و تغییرات سایر شاخص‌ها را بررسی کنید.</li>"
        )

    if not quality.empty and "ctr_recomputed_rows" in quality.columns:
        period_names = {
            "current": "بازه جاری",
            "previous": "بازه قبلی",
            "current_query_page": "داده Query-Page بازه جاری",
        }
        for _, record in quality.iterrows():
            count = record["ctr_recomputed_rows"]
            if pd.notna(count) and count > 0:
                name = period_names.get(record["period"], str(record["period"]))
                recommendations.append(
                    f"<li><strong>هشدار کیفیت داده:</strong> در {escape(name)}، "
                    f"{int(count)} ردیف دارای CTR "
                    f"گزارش‌شده متفاوت با CTR محاسبه‌شده بودند. "
                    f"تحلیل‌های CTR را با احتیاط بیشتری تفسیر کنید.</li>"
                )

    # --- ساخت HTML (یک بار!) ---
    html = f"""
    <!DOCTYPE html>
    <html dir="rtl" lang="fa">
    <head>
        <meta charset="UTF-8">
        <title>{escape(str(title))}</title>
        <style>
            body {{ font-family: Tahoma, sans-serif; margin: 0; padding: 0; background: #f9f9f9; line-height: 1.6; }}
            .content {{ padding: 2rem; }}
            h1 {{ color: #1a1a1a; border-bottom: 3px solid #2c7be5; padding-bottom: 0.5rem; }}
            h2 {{ color: #2c7be5; margin-top: 2rem; }}
            table {{ border-collapse: collapse; width: 100%; margin: 1rem 0; background: white; font-size: 0.9rem; }}
            th, td {{ border: 1px solid #ddd; padding: 8px; text-align: right; }}
            th {{ background: #2c7be5; color: white; }}
            tr:nth-child(even) {{ background: #f2f2f2; }}
            img {{ max-width: 100%; margin: 1rem 0; border: 1px solid #ddd; border-radius: 4px; }}
            .recommendation-box {{ background: white; border-right: 5px solid #2c7be5; padding: 1rem; margin: 1rem 0; border-radius: 4px; box-shadow: 0 2px 4px rgba(0,0,0,0.05); }}
            .recommendation-box ul {{ margin: 0; padding-right: 1.5rem; }}
            .recommendation-box li {{ margin-bottom: 0.8rem; }}

            /* هدر جدید */
            .site-header {{ background: white; padding: 1rem 2rem; box-shadow: 0 2px 4px rgba(0,0,0,0.1); display: flex; justify-content: space-between; align-items: center; }}
            .site-header .brand {{ font-size: 1.5rem; font-weight: bold; color: #2c7be5; text-decoration: none; }}
            .site-header .links a {{ margin-right: 1rem; color: #555; text-decoration: none; font-size: 0.9rem; }}
            .site-header .links a:hover {{ color: #2c7be5; }}

            .period {{ color: #555; }}

            /* بخش عملکرد صفحات */
            .page-kpi-grid {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
                gap: 1rem;
                margin: 1.5rem 0;
            }}

            .page-kpi {{
                background: white;
                padding: 1rem;
                border-radius: 8px;
                border: 1px solid #e5e7eb;
            }}

            .page-kpi .value {{
                font-size: 1.6rem;
                font-weight: bold;
                color: #1d4ed8;
            }}

            .page-kpi .label {{
                color: #666;
                font-size: 0.9rem;
            }}

            .page-kpi strong,
            .page-kpi span,
            .page-kpi small {{
                display: block;
            }}

            .page-kpi span {{
                font-size: 1.6rem;
                font-weight: bold;
                color: #1d4ed8;
                margin: 0.3rem 0;
            }}

            .page-kpi small {{
                color: #666;
                font-size: 0.85rem;
            }}

            .page-chart-grid {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
                gap: 1.2rem;
                margin: 1.5rem 0;
            }}

            .page-chart {{
                background: white;
                padding: 1.2rem;
                border: 1px solid #e5e7eb;
                border-radius: 8px;
                min-width: 0;
            }}

            .page-chart h3 {{
                margin-top: 0;
                color: #333;
            }}

            .bar-row {{
                display: grid;
                grid-template-columns: minmax(90px, 1fr) 2fr auto;
                gap: 0.6rem;
                align-items: center;
                margin: 0.8rem 0;
                font-size: 0.85rem;
            }}

            .bar-track {{
                background: #edf0f5;
                height: 13px;
                border-radius: 10px;
                overflow: hidden;
            }}

            .bar-fill {{
                height: 100%;
                border-radius: 10px;
                background: #2563EB;
            }}

            .bar-fill.positive {{
                background: #16A34A;
            }}

            .bar-fill.negative {{
                background: #E05252;
            }}

            .chart-note {{
                color: #666;
                font-size: 0.85rem;
                margin-top: 1rem;
            }}

            .donut-layout {{
                display: flex;
                align-items: center;
                justify-content: center;
                flex-wrap: wrap;
                gap: 1.5rem;
            }}

            .donut-chart {{
                width: 170px;
                height: 170px;
                border-radius: 50%;
                flex-shrink: 0;
            }}

            .donut-legend {{
                font-size: 0.9rem;
            }}

            .legend-item {{
                margin: 0.5rem 0;
            }}

            .legend-color {{
                display: inline-block;
                width: 11px;
                height: 11px;
                border-radius: 3px;
                margin-left: 6px;
            }}

            @media (max-width: 600px) {{
                .content {{
                    padding: 1rem;
                }}

                .bar-row {{
                    grid-template-columns: 90px 1fr auto;
                    font-size: 0.78rem;
                }}

                .site-header {{
                    flex-wrap: wrap;
                    gap: 0.5rem;
                }}
            }}

            @media print {{
                body {{
                    background: white;
                }}

                .page-chart, .page-kpi {{
                    break-inside: avoid;
                    box-shadow: none;
                }}

                .site-header {{
                    box-shadow: none;
                }}
            }}

            .change-track {{
                display: flex;
                direction: ltr;
                height: 14px;
                background: #edf0f5;
                border-radius: 8px;
                overflow: hidden;
            }}

            .change-half {{
                width: 50%;
                display: flex;
                align-items: stretch;
            }}

            .change-negative {{
                justify-content: flex-end;
                border-right: 1px solid #999;
            }}

            .change-positive {{
                justify-content: flex-start;
                border-left: 1px solid #999;
            }}

            .change-bar {{
                height: 100%;
                border-radius: 3px;
            }}

            .change-bar.positive {{
                background: #16A34A;
            }}

            .change-bar.negative {{
                background: #E05252;
            }}
        </style>
    </head>
    <body>
        <!-- هدر -->
        <header class="site-header">
            <a href="{escape(str(blog_url), quote=True)}" class="brand">{escape(str(blog_name))}</a>
            <div class="links">
                <a href="{escape(str(blog_url), quote=True)}" target="_blank" rel="noopener noreferrer">وبلاگ</a>
                <a href="{escape(str(github_url), quote=True)}" target="_blank" rel="noopener noreferrer">گیت‌هاب پروژه</a>
            </div>
        </header>
        <div class="content">
            <h1>{escape(str(title))}</h1>
            <p>تاریخ تولید: <bdi dir="ltr">{pd.Timestamp.now().strftime('%Y-%m-%d %H:%M')}</bdi></p>
    """
    if "current_period" in metadata and not metadata.get("periods"):
        html += (
            f'<p class="period"><strong>بازه جاری:</strong> {ltr_dates(current_period)}<br>'
            f"<strong>بازه قبلی:</strong> {ltr_dates(previous_period)}</p>"
        )
        # وضعیت اطلاعات بازه‌های زمانی
    periods = metadata.get("periods", {})

    if periods:
        html += "<h2>اطلاعات بازه‌های زمانی و منبع تاریخ</h2>"

        for period_key, period_label in [
            ("current", "بازه جاری"),
            ("baseline", "بازه مبنا"),
        ]:

            period_info = periods.get(period_key)
            if not period_info:
                continue

            has_data = period_info.get("has_data", True)
            error = period_info.get("error")
            html += f"<h3>{period_label}</h3>"

            if not has_data:
                html += (
                    "<p>برای این دوره داده‌ای ارائه نشده است؛ "
                    "بنابراین اطلاعات بازه زمانی آن قابل نمایش نیست.</p>"
                )
                continue

            if error:
                html += (
                    f"<p class='chart-note'>"
                    f"<strong>توضیح وضعیت تاریخ:</strong> {escape(str(error))}"
                    f"</p>"
                )

            declared = period_info.get("declared") or {}

            start_date = declared.get("start_date")
            end_date = declared.get("end_date")

            input_status = period_info.get("input_status")
            date_source = period_info.get("date_source")

            html += (
                f"<p><strong>وضعیت ورود تاریخ:</strong> "
                f"{STATUS_LABELS.get(input_status, 'نامشخص')}</p>"
            )

            html += (
                f"<p><strong>منبع تاریخ:</strong> "
                f"{SOURCE_LABELS.get(date_source, 'نامشخص')}</p>"
            )

            if start_date and end_date:
                html += (
                    f"<p><strong>بازه {'درخواست‌شده' if date_source == 'api_request' else 'اعلام‌شده'}:</strong> "
                    f"{ltr_dates(start_date)} تا {ltr_dates(end_date)}</p>"
                )
            else:
                html += (
                    "<p>بازه زمانی کامل و معتبری برای این دوره اعلام نشده است.</p>"
                )

            if period_info.get("observed") is None:
                html += f"<p class='chart-note'>{period_warning(date_source)}</p>"
    page_source = {
        "Google Search Console API": "Search Console API",
        "CSV": "فایل CSV",
        "Demo": "داده آزمایشی",
    }.get(data_source, "ورودی")

    print("pages_summary.csv exists:", pages_summary_path.exists())
    print("pages_summary rows:", len(pages_summary))
    print("pages_comparison.csv exists:", pages_comparison_path.exists())
    print("pages_comparison rows:", len(pages_comparison))
    print("page_period_metrics:", page_period_metrics)
    print("page_summary_consistent:", page_summary_consistent)

    # --- خلاصه مدیریتی ---
    html += "<h2>خلاصه مدیریتی</h2>"

    if page_period_metrics is not None and page_summary_consistent:

        current_clicks = page_period_metrics["current_clicks"]
        previous_clicks = page_period_metrics["previous_clicks"]
        clicks_change = page_period_metrics["clicks_change"]
        clicks_pct = page_period_metrics["clicks_change_pct"]

        current_impressions = page_period_metrics["current_impressions"]
        previous_impressions = page_period_metrics["previous_impressions"]
        impressions_change = page_period_metrics["impressions_change"]
        impressions_pct = page_period_metrics["impressions_change_pct"]

        clicks_pct_text = (
            f"{clicks_pct:+.1f}%"
            if clicks_pct is not None
            else "قابل محاسبه نیست"
        )

        impressions_pct_text = (
            f"{impressions_pct:+.1f}%"
            if impressions_pct is not None
            else "قابل محاسبه نیست"
        )

        html += f"""
        <div class="page-kpi-grid">
            <div class="page-kpi">
                <strong>کلیک صفحات در دوره جاری</strong>
                <span>{current_clicks:,.0f}</span>
                <small>
                    دوره قبل: {previous_clicks:,.0f}
                    | تغییر: {clicks_change:+,.0f} ({clicks_pct_text})
                </small>
            </div>

            <div class="page-kpi">
                <strong>نمایش صفحات در دوره جاری</strong>
                <span>{current_impressions:,.0f}</span>
                <small>
                    دوره قبل: {previous_impressions:,.0f}
                    | تغییر: {impressions_change:+,.0f} ({impressions_pct_text})
                </small>
            </div>
        </div>
        """

        html += "<div class='recommendations'>"
        html += "<h3>مهم‌ترین تغییرات</h3><ul>"

        if top_page_growth is not None:
            html += f"""
            <li>
                <strong>بیشترین رشد کلیک:</strong>
                صفحه {render_page_link(str(top_page_growth['page']), site_url)}
                با افزایش {top_page_growth['clicks_change']:+,.0f} کلیک.
            </li>
            """

        if top_page_decline is not None:
            html += f"""
            <li>
                <strong>بیشترین افت کلیک:</strong>
                صفحه {render_page_link(str(top_page_decline['page']), site_url)}
                با کاهش {abs(top_page_decline['clicks_change']):,.0f} کلیک.
            </li>
            """

        if top_page_growth is None and top_page_decline is None:
            html += """
            <li>
                در صفحات دارای داده قابل مقایسه، رشد یا افت کلیک
                مطابق معیارهای تحلیل شناسایی نشد.
            </li>
            """

        html += "</ul></div>"

        # برداشت مدیریتی پویا
        html += """
        <div class="page-chart">
            <h3>برداشت مدیریتی</h3>
        """

        if page_period_metrics is None or page_summary_consistent is None:
            html += """
            <p>
                به دلیل نبود داده کافی برای بررسی عملکرد صفحات،
                امکان ارائه برداشت قابل اتکا از تغییرات کلی صفحات وجود ندارد.
            </p>
            """

        elif not page_summary_consistent:
            html += """
            <p>
                بین مجموع داده‌های عملکرد صفحات و داده‌های مقایسه‌ای
                مغایرت وجود دارد؛ بنابراین برداشت مدیریتی از تغییرات کلی صفحات ارائه نمی‌شود.
            </p>
            """

        else:
            total_change = page_period_metrics["clicks_change"]

            if total_change > 0:
                html += f"""
                <p>
                    مجموع کلیک صفحات نسبت به دوره قبل
                    {total_change:,.0f} کلیک افزایش یافته است.
                </p>
                """

                if growth_concentration is not None and growth_concentration > 100:
                    top_change = top_page_growth["clicks_change"]
                    html += f"""
                    <p>
                        صفحه
                        {render_page_link(str(top_page_growth['page']), site_url)}
                        به‌تنهایی {top_change:,.0f} کلیک رشد داشته است؛
                        سایر صفحات در مجموع {top_change - total_change:,.0f} کلیک افت داشته‌اند
                        و رشد خالص {total_change:,.0f} کلیک شده است.
                    </p>
                    """

                elif growth_concentration is not None:
                    concentration_text = f"{growth_concentration:.1f}%"

                    html += f"""
                    <p>
                        صفحه
                        {render_page_link(str(top_page_growth['page']), site_url)}
                        به‌تنهایی معادل {concentration_text}
                        از رشد خالص کلیک صفحات را ایجاد کرده است.
                    </p>
                    """

                    if growth_concentration == 100:
                        html += """
                        <p>
                            افزایش کلیک این صفحه دقیقاً برابر با رشد خالص کل صفحات است.
                            تغییرات سایر صفحات در مجموع اثر خالصی بر میزان رشد نداشته‌اند.
                        </p>
                        """

            elif total_change < 0:
                html += f"""
                <p>
                    مجموع کلیک صفحات نسبت به دوره قبل
                    {abs(total_change):,.0f} کلیک کاهش یافته است.
                </p>
                """

                if decline_concentration is not None and decline_concentration > 100:
                    top_drop = abs(top_page_decline["clicks_change"])
                    html += f"""
                    <p>
                        صفحه
                        {render_page_link(str(top_page_decline['page']), site_url)}
                        به‌تنهایی {top_drop:,.0f} کلیک افت داشته است؛
                        سایر صفحات در مجموع {top_drop - abs(total_change):,.0f} کلیک رشد داشته‌اند
                        و افت خالص {abs(total_change):,.0f} کلیک شده است.
                    </p>
                    """

                elif decline_concentration is not None:
                    html += f"""
                    <p>
                        صفحه
                        {render_page_link(str(top_page_decline['page']), site_url)}
                        به‌تنهایی معادل {decline_concentration:.1f}%
                        از افت خالص کلیک صفحات را به خود اختصاص داده است.
                    </p>
                    """

                if decline_concentration == 100:
                    html += """
                    <p>
                        میزان افت این صفحه دقیقاً برابر با افت خالص کل صفحات است.
                        تغییرات سایر صفحات در مجموع اثر خالصی بر میزان افت نداشته‌اند.
                    </p>
                    """

            else:
                html += """
                <p>
                    مجموع کلیک صفحات نسبت به دوره قبل تغییری نداشته است.
                </p>
                """

            if top_page_decline is not None:
                html += f"""
                <p>
                    بیشترین افت کلیک مربوط به صفحه
                    {render_page_link(str(top_page_decline['page']), site_url)}
                    با {abs(top_page_decline['clicks_change']):,.0f}
                    کلیک کاهش است.
                </p>
                """

        html += "</div>"


    else:
        html += """
        <p>
            داده کافی یا سازگار برای محاسبه عملکرد کلی صفحات در دو دوره وجود ندارد.
            بنابراین خلاصه تغییرات عملکرد کلی ارائه نمی‌شود.
        </p>
        """


    # بخش پیشنهادها
    html += "<h2>پیشنهادهای اجرایی (اولویت‌بندی شده)</h2>"
    if recommendations:
        html += "<div class='recommendation-box'><ul>" + "".join(recommendations) + "</ul></div>"
    else:
        html += "<p>داده کافی برای تولید پیشنهادهای مشخص وجود ندارد. لطفاً بازه زمانی بزرگ‌تری را تحلیل کنید.</p>"

    # عملکرد صفحات
    html += "<h2>عملکرد صفحات سایت</h2>"
    html += f"""
    <p class="chart-note">
     آمار این بخش بر اساس داده‌های صفحات از {page_source}
     محاسبه شده است و لزوماً معادل کل عملکرد ارگانیک سایت نیست.
     مجموع داده‌های Page ممکن است با گزارش‌های Query و Query-Page تفاوت داشته باشد.
    </p>
    """

    if page_metrics:
        total_clicks = page_metrics["total_clicks"]
        total_impressions = page_metrics["total_impressions"]
        top_pages = page_metrics["top_pages"]

        # کارت‌های شاخص
        html += "<div class='page-kpi-grid'>"

        kpis = [
            ("کلیک صفحات", f"{total_clicks:,.0f}"),
            ("نمایش صفحات", f"{total_impressions:,.0f}"),
            ("تعداد صفحات دارای داده", f"{page_metrics['page_count']}"),
            (
                "سهم پربازدیدترین صفحه",
                f"{page_metrics['top_page_share']:.1f}%"
                if page_metrics["top_page_share"] is not None
                else "نامشخص"
            ),
        ]

        for label, value in kpis:
            html += f"""
            <div class="page-kpi">
                <div class="value">{value}</div>
                <div class="label">{label}</div>
            </div>
            """

        html += "</div>"

        # نمودار صفحات برتر
        html += """
        <div class="page-chart">
            <h3>۵ صفحه برتر از نظر تعداد کلیک</h3>
        """

        max_clicks = top_pages["clicks"].max()

        for _, row in top_pages.iterrows():
            page_url = str(row["page"])
            clicks = row["clicks"]

            width = (
                clicks / max_clicks * 100
                if max_clicks > 0
                else 0
            )

            html += f"""
            <div class="bar-row">
                <span title="{escape(page_url, quote=True)}">
                    {render_page_link(str(row["page"]), site_url)}
            </span>
                <div class="bar-track">
                    <div class="bar-fill" style="width:{width:.1f}%"></div>
                </div>
                <strong>{clicks:,.0f}</strong>
            </div>
            """

        html += "</div>"

        # نمودار تمرکز ترافیک
        top_3_share = page_metrics["top_3_share"]

        if top_3_share is not None:
            html += f"""
            <div class="page-chart">
                <h3>تمرکز کلیک در سه صفحه برتر</h3>
                <div class="donut-layout">
                    <div class="donut-chart"
                         style="background:conic-gradient(
                            #8B5CF6 0 {top_3_share:.2f}%,
                            #14B8A6 {top_3_share:.2f}% 100%
                         )">
                    </div>
                    <div class="donut-legend">
                        <div class="legend-item">
                            <span class="legend-color"
                                  style="background:#8B5CF6"></span>
                            سه صفحه برتر: {top_3_share:.1f}٪
                        </div>
                        <div class="legend-item">
                            <span class="legend-color"
                                  style="background:#14B8A6"></span>
                            سایر صفحات: {100 - top_3_share:.1f}٪
                        </div>
                    </div>
                </div>
                <p class="chart-note">
                    مبنا: مجموع کلیک تمام صفحات دارای داده در دوره جاری.
                </p>
            </div>
            """

        # نمودار تغییرات کلیک صفحات
        html += """
        <div class="page-chart">
            <h3>صفحات دارای رشد یا افت کلیک</h3>
            <p class="chart-note">
                مقایسه فقط برای صفحاتی انجام شده که در هر دو دوره داده دارند
                و تغییر کلیک آن‌ها معیارهای تشخیص رشد یا افت را برآورده کرده است.
            </p>
        """

        if not pages_comparison.empty:
            chart_pages = pd.concat([
                page_growth.head(5),
                page_declines.head(5)
            ])

            if not chart_pages.empty:
                max_change = chart_pages["clicks_change"].abs().max()

                for _, row in chart_pages.iterrows():
                    page_url = str(row["page"])
                    change = float(row["clicks_change"])

                    width = (
                        abs(change) / max_change * 100
                        if max_change > 0
                        else 0
                    )

                    if change > 0:
                        negative_width = 0
                        positive_width = width
                        change_label = f"+{change:,.0f}"
                    else:
                        negative_width = width
                        positive_width = 0
                        change_label = f"{change:,.0f}"

                    html += f"""
                    <div class="bar-row">
                        <span title="{escape(page_url, quote=True)}">
                            {render_page_link(page_url, site_url)}
                        </span>
                        <div class="change-track">
                            <div class="change-half change-negative">
                                <div class="change-bar negative"
                                     style="width:{negative_width:.1f}%">
                                </div>
                            </div>
                            <div class="change-half change-positive">
                                <div class="change-bar positive"
                                     style="width:{positive_width:.1f}%">
                                </div>
                            </div>
                        </div>
                        <strong>{change_label}</strong>
                    </div>
                    """

            else:
                html += """
                <p>
                    در صفحات دارای داده قابل مقایسه،
                    موردی با شرایط لازم برای تشخیص رشد یا افت کلیک شناسایی نشد.
                </p>
                """

            if not pages_without_previous_data.empty:
                html += f"""
                <p class="chart-note">
                    برای {len(pages_without_previous_data)} صفحه،
                    داده قابل مقایسه در هر دو دوره وجود ندارد؛
                    بنابراین تغییرات آن‌ها قابل ارزیابی نیست.
                </p>
                """

        else:
            html += """
            <p>
                داده‌ای برای مقایسه عملکرد صفحات در دو دوره وجود ندارد.
            </p>
            """

        html += "</div>"

    else:
        html += "<p>داده‌ای برای تحلیل عملکرد صفحات در دسترس نیست.</p>"

    # خلاصه کیفیت داده
    if not quality.empty:
        quality_summary = quality.copy()

        # شاخص‌هایی که وجود مقدار مثبت در آن‌ها
        # وضعیت کیفیت داده را به «نیازمند بررسی» تغییر می‌دهد
        issue_columns = [
            col for col in [
                "missing_dimension",
                "missing_metrics",
                "negative_metrics",
                "clicks_over_impressions",
                "zero_impressions",
                "zero_position",
                "negative_ctr",
                "ctr_above_100_percent",
                "infinite_metrics",
                "missing_clicks",
                "missing_impressions",
                "missing_position",
                "negative_clicks",
                "negative_impressions",
                "negative_position",
                "excluded_rows",
                "ctr_recomputed_rows",
                "duplicate_dimension_rows",
                "duplicate_raw_dimension_rows",
                "normalization_collision_rows",
            ]
            if col in quality.columns
        ]

        def get_quality_status(row):
            has_issues = False

            for col in issue_columns:
                value = pd.to_numeric(row.get(col, 0), errors="coerce")

                if pd.notna(value) and value > 0:
                    has_issues = True
                    break

            return "نیازمند بررسی" if has_issues else "موردی شناسایی نشد"

        quality_summary["quality_status"] = quality_summary.apply(
            get_quality_status,
            axis=1
        )

        quality_display_columns = [
            "period",
            "input_rows",
            "output_rows",
            "excluded_rows",
            "normalization_collision_rows",
            "ctr_recomputed_rows",
            "quality_status",
            "duplicate_dimension_rows",
            "duplicate_raw_dimension_rows",
        ]

        quality_summary = quality_summary[
            [col for col in quality_display_columns if col in quality_summary.columns]
        ]

        # ترجمه نام ستون‌ها
        quality_summary = translate_columns(quality_summary)

        # ترجمه مقادیر بازه زمانی
        quality_summary["بازه زمانی"] = quality_summary["بازه زمانی"].replace({
            "current": "جاری",
            "previous": "قبلی",
            "current_query_page": "جاری (عبارت و صفحه)",
        })

        html += "<h2>خلاصه کیفیت داده</h2>"
        html += quality_summary.to_html(
            index=False,
            classes="table"
        )


    # تحلیل Queryهای متصل به چند Page
    multi_page_queries = (
        multi_page_queries
        if multi_page_queries is not None
        else pd.DataFrame()
    )

    multi_page_details = (
        multi_page_details
        if multi_page_details is not None
        else pd.DataFrame()
    )

    if not multi_page_queries.empty:
        html += "<h2>تحلیل عبارت‌های متصل به چند صفحه</h2>"

        html += """
        <p>
            این بخش عبارت‌هایی را نشان می‌دهد که در داده‌های
            Query-Page به بیش از یک صفحه متصل هستند.
            وجود چند صفحه برای یک عبارت به‌تنهایی به معنای
            هم‌نوع‌خواری کلمات کلیدی (Cannibalization) نیست
            و نیازمند بررسی بیشتر است.
        </p>
        """

        summary_display = multi_page_queries[
            [
                col for col in [
                    "query",
                    "page_count",
                    "clicks",
                    "impressions",
                    "ctr",
                    "position",
                ]
                if col in multi_page_queries.columns
            ]
        ].copy()

        summary_display = summary_display.head(20)

        html += "<h3>خلاصه عبارت‌های چندصفحه‌ای</h3>"
        html += format_report_table(summary_display).to_html(
            index=False,
            classes="table"
        )

        # جزئیات صفحات مربوط به Queryهای نمایش‌داده‌شده
        selected_queries = summary_display["query"].tolist()

        details_display = multi_page_details[
            multi_page_details["query"].isin(selected_queries)
        ].copy()

        details_display = details_display[
            [
                col for col in [
                    "query",
                    "page",
                    "clicks",
                    "impressions",
                    "ctr",
                    "position",
                ]
                if col in details_display.columns
            ]
        ]

        html += "<h3>جزئیات عملکرد صفحات</h3>"
        html += format_report_table(details_display).to_html(
            index=False,
            classes="table"
        )

        html += """
        <p>
            <strong>نکته:</strong>
            مجموع کلیک و نمایش این بخش از ردیف‌های
            Query-Page محاسبه شده است و الزاماً با آمار
            تجمیعی Query در گزارش اصلی Search Console برابر نیست.
            برای تشخیص علت حضور چند صفحه، بررسی دستی نتایج جستجو
            و محتوای صفحات ضروری است.
        </p>
        """

    # فرصت‌های CTR
    html += "<h2>فرصت‌های بررسی CTR پایین</h2>"
    if low_ctr.empty:
        limit = f" با حداقل {int(min_impr)} نمایش" if min_impr is not None else ""
        html += (
            f"<p>در این بازه، هیچ عبارتی{limit} شرایط CTR پایین را نداشت. "
            "این به‌معنای نبود مشکل نیست؛ بازه طولانی‌تر داده بیشتری برای ارزیابی می‌دهد.</p>"
        )
    else:
        if "confidence" in low_ctr.columns and (low_ctr["confidence"] == LOW_CONFIDENCE).any():
            html += (
                "<p>ردیف‌های «کم‌اطمینان» عبارت هم‌رتبه کافی نداشتند و فقط با سقف ثابت "
                f"{max_ctr * 100:g}٪ سنجیده شده‌اند. در رتبه‌های پایین، CTR کم طبیعی است؛ "
                "پیش از اقدام، رتبه و نتایج جستجو را بررسی کنید.</p>"
            )

        low_ctr_display_columns = [
            "query",
            "impressions",
            "clicks",
            "ctr",
            "position",
            "expected_ctr",
            "potential_click_gap",
            "confidence",
        ]

        low_ctr_display = low_ctr[
            [col for col in low_ctr_display_columns if col in low_ctr.columns]
        ].copy()

        html += format_report_table(low_ctr_display.head(20)).to_html(
            index=False,
            classes="table"
        )

    # فرصت‌های صفحه اول
    lo = near_page_one_settings.get("lo", 8)
    hi = near_page_one_settings.get("hi", 20)

    html += (
        f"<h2>عبارات با رتبه متوسط بین "
        f"{lo} تا {hi}</h2>"
    )

    if near_page_one.empty:
        near_min = near_page_one_settings.get("min_impr", 100)
        html += (
            f"<p>در این بازه، عبارتی با رتبه متوسط {lo} تا {hi} و حداقل "
            f"{near_min} نمایش شناسایی نشد.</p>"
        )
    else:
        near_page_one_display_columns = [
            "query",
            "impressions",
            "clicks",
            "ctr",
            "position",
            "pos_bucket",
        ]

        near_page_one_display = near_page_one[
            [
                col for col in near_page_one_display_columns
                if col in near_page_one.columns
            ]
        ].copy()

        html += format_report_table(near_page_one_display.head(20)).to_html(
            index=False,
            classes="table"
        )

        html += (
        "<p class='chart-note'>"
        "رتبه نمایش‌داده‌شده، میانگین جایگاه عبارت در بازه مورد بررسی است "
        "و لزوماً نشان‌دهنده جایگاه ثابت آن در نتایج جستجو نیست. "
        "دسته‌بندی رتبه نیز بر اساس همین میانگین انجام شده است."
        "</p>"
    )

    # ستون‌های موردنیاز برای مقایسه رشد و افت
    comparison_display_columns = [
        "query",
        "clicks_cur",
        "clicks_prev",
        "clicks_change",
        "impressions_cur",
        "impressions_prev",
        "impressions_change",
        "position_cur",
        "position_prev",
        "position_change",
        "position_status",
        "clicks_status",
    ]

    # رشد
    if not growth.empty:
        html += "<h2>عبارات در حال رشد</h2>"

        growth_display = growth[
            [col for col in comparison_display_columns if col in growth.columns]
        ].copy()

        html += format_report_table(growth_display.head(10)).to_html(
            index=False,
            classes="table"
        )
    else:
        html += "<h2>عبارات در حال رشد</h2>"
        html += "<p>در این بازه، عبارتی با شرایط لازم برای تشخیص رشد کلیک شناسایی نشد.</p>"

    # افت
    if not declines.empty:
        html += "<h2>عبارات در حال افت</h2>"
        declines_display = declines[
            [col for col in comparison_display_columns if col in declines.columns]
        ].copy()

        html += format_report_table(declines_display.head(10)).to_html(
            index=False,
            classes="table"
        )
    else:
        html += "<h2>عبارات در حال افت</h2>"
        html += "<p>در این بازه، عبارتی با شرایط لازم برای تشخیص افت کلیک شناسایی نشد.</p>"

    # توضیح نحوه تفسیر تغییر رتبه
    html += """
    <p>
        <strong>نکته درباره تفسیر تغییر رتبه:</strong>
        تغییر رتبه متوسط، اختلاف محاسباتی رتبه دو دوره است.
        نمایش یک مقدار عددی به‌معنای تأیید بهبود یا افت نیست.
        وضعیت تغییر رتبه بر اساس کفایت داده و حداقل آستانه تغییر تعیین می‌شود.
        در صورت ناکافی بودن داده، نتیجه قابل اتکا نیست.
    </p>
    """
    # نمودارها
    html += "<h2>نمودارها</h2>"

    chart_titles = {
        "ctr_vs_position.png": "رابطه نرخ کلیک و رتبه متوسط",
        "low_ctr_top.png": "عبارات دارای CTR پایین",
        "near_page_one_top.png": "عبارات نزدیک صفحه اول",
        "intent.png": "توزیع نوع قصد جستجو",
    }

    for img_name, chart_title in chart_titles.items():
        img_path = out_dir / img_name

        if img_path.exists():
            # نمودار داخل فایل HTML قرار می‌گیرد تا گزارش به‌تنهایی قابل ارسال باشد
            data = base64.b64encode(img_path.read_bytes()).decode("ascii")
            html += (
                f"<h3>{chart_title}</h3>"
                f'<img src="data:image/png;base64,{data}" '
                f'alt="{escape(chart_title)}">'
            )

    # مبانی تحلیل، فرض‌ها و محدودیت‌ها
    html += "<h2>مبانی تحلیل، فرض‌ها و محدودیت‌ها</h2>"
    html += "<div class='methodology'>"

    html += "<p>در این بخش، منبع داده، تنظیمات تحلیل و محدودیت‌های مؤثر بر تفسیر نتایج گزارش ارائه می‌شود.</p>"

    html += f"<p><strong>منبع داده:</strong> {escape(str(data_source))}</p>"

    search_type = metadata.get("search_type")

    if search_type is None:
        search_type_label = (
            "برای داده آزمایشی اعمال نمی‌شود"
            if data_source == "Demo"
            else "نامشخص"
        )
    else:
        search_type_label = str(search_type)

    html += (
        f"<p><strong>نوع جستجو (Search Type):</strong> "
        f"{escape(search_type_label)}</p>"
    )

    periods = metadata.get("periods", {})

    if periods:
        for period_key, period_label in [
            ("current", "بازه جاری"),
            ("baseline", "بازه قبلی"),
        ]:
            period_info = periods.get(period_key)

            if not period_info:
                continue

            if not period_info.get("has_data", True):
                continue

            declared = period_info.get("declared") or {}
            start_date = declared.get("start_date")
            end_date = declared.get("end_date")

            if start_date and end_date:
                html += (
                    f"<p><strong>{period_label} "
                    f"({'درخواست‌شده' if period_info.get('date_source') == 'api_request' else 'اعلام‌شده'}):</strong> "
                    f"{ltr_dates(start_date)} تا "
                    f"{ltr_dates(end_date)}</p>"
                )
    else:
        html += (
            f"<p><strong>بازه جاری:</strong> "
            f"{ltr_dates(current_period)}</p>"
        )
        html += (
            f"<p><strong>بازه قبلی:</strong> "
            f"{ltr_dates(previous_period)}</p>"
        )

    if current_rows is not None:
        html += f"<p><strong>تعداد ردیف‌های باقی‌مانده پس از پاک‌سازی در بازه جاری:</strong> {int(current_rows)}</p>"

    if previous_rows is not None:
        html += f"<p><strong>تعداد ردیف‌های باقی‌مانده پس از پاک‌سازی در بازه قبلی:</strong> {int(previous_rows)}</p>"

    if min_impr is not None:
        html += (
            f"<p><strong>حداقل تعداد نمایش برای بررسی فرصت CTR:</strong> "
            f"{int(min_impr)}</p>"
        )

    if metadata.get("ctr_method") == "position":
        html += (
            "<p><strong>معیار CTR پایین:</strong> کمتر از "
            f"{metadata['ctr_ratio'] * 100:g}٪ِ میانه CTR عبارت‌های هم‌رتبه همین سایت "
            f"(حداقل {metadata['min_cohort']} عبارت دیگر) و فاصله حداقل "
            f"{metadata['min_gap']:g} کلیک. عبارت‌های برند از بقیه جدا نشده‌اند.</p>"
            "<p><strong>عبارت‌های سنجیده‌شده با سقف ثابت "
            f"{max_ctr * 100:g}٪ (کمبود هم‌رتبه، کم‌اطمینان):</strong> "
            f"{int(metadata.get('ctr_fallback', 0))}</p>"
        )
    elif max_ctr is not None:
        html += (
            f"<p><strong>آستانه CTR برای شناسایی فرصت:</strong> "
            f"{max_ctr * 100:.1f}٪</p>"
        )

    # تنظیمات فرصت بهبود رتبه
    if near_page_one_settings:
        html += "<h3>تنظیمات شناسایی عبارات نزدیک صفحه اول</h3>"

        html += (
            f"<p><strong>حداقل تعداد نمایش:</strong> "
            f"{near_page_one_settings['min_impr']}</p>"
        )

        html += (
            f"<p><strong>محدوده رتبه متوسط:</strong> "
            f"{near_page_one_settings['lo']} تا "
            f"{near_page_one_settings['hi']}</p>"
        )

    # آستانه‌های تشخیص رشد و افت
    if compare_settings:
        html += "<h3>آستانه‌های تشخیص تغییرات</h3>"

        html += (
            f"<p><strong>کلیک:</strong> حداقل تغییر مطلق "
            f"{compare_settings['min_clicks_delta']} کلیک و "
            f"{compare_settings['min_clicks_pct']}٪ تغییر نسبی</p>"
        )

        html += (
            f"<p><strong>نمایش:</strong> حداقل تغییر مطلق "
            f"{compare_settings['min_impr_delta']} نمایش و "
            f"{compare_settings['min_impr_pct']}٪ تغییر نسبی</p>"
        )

        html += (
            f"<p><strong>CTR:</strong> حداقل تغییر "
            f"{compare_settings['min_ctr_delta'] * 100:.1f} واحد درصد</p>"
        )

        html += (
            f"<p><strong>رتبه متوسط:</strong> حداقل تغییر "
            f"{compare_settings['min_pos_delta']} جایگاه</p>"
        )

        html += "<h3>آستانه‌های کفایت داده</h3>"

        html += (
            f"<p><strong>کلیک:</strong> مجموع کلیک دو دوره حداقل "
            f"{compare_settings['min_clicks_total']}</p>"
        )

        html += (
            f"<p><strong>نمایش:</strong> مجموع نمایش دو دوره حداقل "
            f"{compare_settings['min_impr_total']}</p>"
        )

        html += (
            f"<p><strong>CTR:</strong> حداقل "
            f"{compare_settings['min_impr_for_ctr']} نمایش در هر دوره</p>"
        )

        html += (
            f"<p><strong>رتبه متوسط:</strong> حداقل "
            f"{compare_settings['min_impr_for_pos']} نمایش در هر دوره</p>"
        )

        html += "<h3>محدودیت‌های تفسیر نتایج مقایسه</h3>"
        html += "<ul>"

        html += (
            "<li>اگر یک Query فقط در یکی از دو دوره مشاهده شود، "
            "وضعیت آن «فقط یک دوره» خواهد بود و رشد یا افت آن قابل مقایسه نیست.</li>"
        )

        html += (
            "<li>اگر مقدار قبلی کلیک یا نمایش صفر باشد، "
            "درصد تغییر تعریف نمی‌شود و تشخیص رشد یا افت فقط بر اساس "
            "آستانه تغییر مطلق انجام می‌شود.</li>"
        )

        html += (
            "<li>تغییر رتبه متوسط به‌تنهایی علت بهبود یا افت عملکرد را مشخص نمی‌کند؛ "
            "برای تفسیر آن باید سایر شاخص‌ها و نتایج جستجو نیز بررسی شوند.</li>"
        )

        html += (
            "<li>در محاسبه تغییر رتبه متوسط، مقدار منفی نشان‌دهنده "
            "بهبود و مقدار مثبت نشان‌دهنده بدتر شدن رتبه است.</li>"
        )

        html += "</ul>"

    # محدودیت پوشش داده‌های API
    if data_source == "Google Search Console API":
        html += "<h3>محدودیت پوشش داده‌های API</h3>"
        html += "<ul>" + "".join(f"<li>{item}</li>" for item in API_LIMITATIONS) + "</ul>"

    html += "</div>"

    # بستن تگ‌ها
    html += """
        </div>
    </body>
    </html>
    """

    # ذخیره
    report_path = out_dir / "report.html"
    report_path.write_text(html, encoding="utf-8")
    print(f"گزارش HTML با پیشنهادها ذخیره شد: {report_path}")
    return report_path
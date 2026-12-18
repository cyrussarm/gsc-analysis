from pathlib import Path
import pandas as pd
from html import escape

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


}

def translate_columns(df):
    return df.rename(columns=COLUMN_LABELS)

def format_report_table(df):
    df = df.copy()

    for col in df.columns:
        if col in ["ctr", "ctr_cur", "ctr_prev"]:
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

def generate_html_report(out_dir,
    title="گزارش تحلیل Search Console",
    blog_name="روند دیجیتال", blog_url="https://ravanddigital.ir",
    github_url="https://github.com/cyrussarm/gsc-analysis", metadata=None):

    metadata = metadata or {}
    data_source = metadata.get("data_source", "نامشخص")
    current_period = metadata.get("current_period", "نامشخص")
    previous_period = metadata.get("previous_period", "نامشخص")
    current_rows = metadata.get("current_rows")
    previous_rows = metadata.get("previous_rows")
    min_impr = metadata.get("min_impr")
    max_ctr = metadata.get("max_ctr", 0.02)
    compare_settings = metadata.get("compare_settings", {})
    near_page_one_settings = metadata.get("near_page_one_settings", {})

    out_dir = Path(out_dir)

    # خواندن خروجی‌ها
    low_ctr = pd.read_csv(out_dir / "low_ctr_opportunities.csv", encoding="utf-8-sig") if (out_dir / "low_ctr_opportunities.csv").exists() else pd.DataFrame()
    near_page_one = pd.read_csv(out_dir / "near_page_one.csv", encoding="utf-8-sig") if (out_dir / "near_page_one.csv").exists() else pd.DataFrame()
    growth = pd.read_csv(out_dir / "growth.csv", encoding="utf-8-sig") if (out_dir / "growth.csv").exists() else pd.DataFrame()
    declines = pd.read_csv(out_dir / "declines.csv", encoding="utf-8-sig") if (out_dir / "declines.csv").exists() else pd.DataFrame()
    quality = pd.read_csv(out_dir / "data_quality.csv", encoding="utf-8-sig") if (out_dir / "data_quality.csv").exists() else pd.DataFrame()

    # --- تولید پیشنهادها ---
    recommendations = []

    if not low_ctr.empty:
        top_ctr = low_ctr.iloc[0]
        recommendations.append(
            f"<li><strong>بررسی فرصت CTR:</strong> "
            f"عبارت «{escape(str(top_ctr['query']))}» با "
            f"{int(top_ctr['impressions'])} نمایش و CTR برابر با "
            f"{top_ctr['ctr']*100:.1f}٪، یکی از فرصت‌های قابل بررسی است. "
            f"با فرض CTR هدف {max_ctr * 100:.1f}٪، ظرفیت نظری افزایش کلیک حدود "
            f"{top_ctr['potential_click_gap']:.1f} کلیک برآورد می‌شود. "
            f"این مقدار پیش‌بینی قطعی نیست و به رتبه و ویژگی‌های صفحه نتایج جستجو وابسته است.</li>"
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

    if not quality.empty:
        prev = quality[quality["period"] == "previous"]
        if (
            not prev.empty
            and "ctr_recomputed_rows" in prev.columns
            and int(prev.iloc[0]["ctr_recomputed_rows"]) > 0
        ):
            recommendations.append(
                f"<li><strong>هشدار کیفیت داده:</strong> در بازه قبلی، "
                f"{int(prev.iloc[0]['ctr_recomputed_rows'])} ردیف دارای CTR "
                f"گزارش‌شده متفاوت با CTR محاسبه‌شده بودند. "
                f"تحلیل‌های CTR را با احتیاط بیشتری برای بازه قبلی تفسیر کنید.</li>"
            )

    # --- ساخت HTML (یک بار!) ---
    html = f"""
    <!DOCTYPE html>
    <html dir="rtl" lang="fa">
    <head>
        <meta charset="UTF-8">
        <title>{title}</title>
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
        </style>
    </head>
    <body>
        <!-- هدر -->
        <header class="site-header">
            <a href="{blog_url}" class="brand">{blog_name}</a>
            <div class="links">
                <a href="{blog_url}" target="_blank">وبلاگ</a>
                <a href="{github_url}" target="_blank">گیت‌هاب پروژه</a>
            </div>
        </header>

        <div class="content">
            <h1>{title}</h1>
            <p>تاریخ تولید: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M')}</p>
    """

    # بخش پیشنهادها
    html += "<h2>پیشنهادهای اجرایی (اولویت‌بندی شده)</h2>"
    if recommendations:
        html += "<div class='recommendation-box'><ul>" + "".join(recommendations) + "</ul></div>"
    else:
        html += "<p>داده کافی برای تولید پیشنهادهای مشخص وجود ندارد. لطفاً بازه زمانی بزرگ‌تری را تحلیل کنید.</p>"

    # خلاصه کیفیت داده
    if not quality.empty:
        quality_summary = quality.copy()

        # ستون‌هایی که وجود هر مقدار مثبت در آن‌ها نیازمند توجه است
        issue_columns = [
            col for col in quality.columns
            if col not in [
                "period",
                "input_rows",
                "output_rows",
                "excluded_rows",
            ]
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
            "quality_status",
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
        })

        html += "<h2>خلاصه کیفیت داده</h2>"
        html += quality_summary.to_html(
            index=False,
            classes="table"
        )


    # فرصت‌های CTR
    if not low_ctr.empty:
        html += "<h2>فرصت‌های بررسی CTR پایین</h2>"

        low_ctr_display_columns = [
            "query",
            "impressions",
            "clicks",
            "ctr",
            "position",
            "potential_click_gap",
        ]

        low_ctr_display = low_ctr[
            [col for col in low_ctr_display_columns if col in low_ctr.columns]
        ].copy()

        html += format_report_table(low_ctr_display.head(20)).to_html(
            index=False,
            classes="table"
        )

    # فرصت‌های صفحه اول
    if not near_page_one.empty:
        lo = near_page_one_settings.get("lo", 8)
        hi = near_page_one_settings.get("hi", 20)

        html += (
            f"<h2>عبارات با رتبه متوسط بین "
            f"{lo} تا {hi}</h2>"
        )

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
            html += (
                f"<h3>{chart_title}</h3>"
                f'<img src="{escape(img_name)}" '
                f'alt="{escape(chart_title)}">'
            )

    # مبانی تحلیل، فرض‌ها و محدودیت‌ها
    html += "<h2>مبانی تحلیل، فرض‌ها و محدودیت‌ها</h2>"
    html += "<div class='methodology'>"

    html += "<p>در این بخش، منبع داده، تنظیمات تحلیل و محدودیت‌های مؤثر بر تفسیر نتایج گزارش ارائه می‌شود.</p>"

    html += f"<p><strong>منبع داده:</strong> {escape(str(data_source))}</p>"
    html += f"<p><strong>بازه جاری:</strong> {escape(str(current_period))}</p>"
    html += f"<p><strong>بازه قبلی:</strong> {escape(str(previous_period))}</p>"
    if current_rows is not None:
        html += f"<p><strong>تعداد ردیف‌های باقی‌مانده پس از پاک‌سازی در بازه جاری:</strong> {int(current_rows)}</p>"

    if previous_rows is not None:
        html += f"<p><strong>تعداد ردیف‌های باقی‌مانده پس از پاک‌سازی در بازه قبلی:</strong> {int(previous_rows)}</p>"

    if min_impr is not None:
        html += (
            f"<p><strong>حداقل تعداد نمایش برای بررسی فرصت CTR:</strong> "
            f"{int(min_impr)}</p>"
        )

    if max_ctr is not None:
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
        html += """
        <ul>
            <li>
                Google Search Console برای رعایت حریم خصوصی،
                برخی عبارت‌های جستجوی ناشناس را به‌صورت ردیف مستقل
                در خروجی گزارش‌ها نمایش نمی‌دهد.
            </li>
            <li>
                Search Analytics API تضمین نمی‌کند تمام ردیف‌های داده
                را برگرداند و ممکن است فقط بخشی از ردیف‌ها را ارائه کند.
            </li>
            <li>
                تفکیک داده‌ها بر اساس Query و Page نیز ممکن است
                با محدودیت پوشش داده همراه باشد.
            </li>
            <li>
                استفاده از Pagination این محدودیت‌ها را برطرف نمی‌کند.
                بنابراین تعداد ردیف‌های دریافتی یا باقی‌مانده پس از پاک‌سازی،
                معادل تعداد کل عبارت‌های جستجوی ثبت‌شده در Search Console نیست.
            </li>
        </ul>
        """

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
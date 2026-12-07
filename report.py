from pathlib import Path
import pandas as pd

def generate_html_report(out_dir, title="گزارش تحلیل Search Console", 
                         blog_name="روند دیجیتال", 
                         blog_url="https://ravanddigital.ir", 
                         github_url="https://github.com/username/gsc-analyzer"):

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
                f"<li><strong>بهبود عنوان و توضیحات:</strong> عبارت «{top_ctr['query']}» با {int(top_ctr['impressions'])} نمایش و CTR فقط {top_ctr['ctr']*100:.1f}٪، بزرگ‌ترین فرصت CTR است. با بازنویسی عنوان و متا دیسکریپشن، می‌توانید تا {int(top_ctr['potential_click_gap'])} کلیک بیشتر در این بازه جذب کنید.</li>"
            )
        if len(low_ctr) > 1:
            recommendations.append(
                f"<li><strong>سایر فرصت‌های CTR:</strong> {len(low_ctr)-1} عبارت دیگر (مانند «{low_ctr.iloc[1]['query']}») نیز نمایش بالایی دارند اما کلیک کمی می‌گیرند. این‌ها نیاز به بازبینی عنوان دارند.</li>"
            )

    if not near_page_one.empty:
        top_near = near_page_one.iloc[0]
        recommendations.append(
            f"<li><strong>جهش به صفحه اول:</strong> عبارت «{top_near['query']}» در رتبه {top_near['position']:.1f} قرار دارد. با غنی‌سازی محتوا (افزودن FAQ، تصاویر، یا لینک‌های داخلی)، شانس رسیدن به ۳ نتیجه اول و افزایش چشمگیر کلیک را دارد.</li>"
        )

    if not growth.empty:
        real_growth = growth[growth["clicks_change"] > 0]
        if not real_growth.empty:
            top_growth = real_growth.iloc[0]
            recommendations.append(
                f"<li><strong>تقویت محتوای در حال رشد:</strong> عبارت «{top_growth['query']}» رشد {int(top_growth['clicks_change'])} کلیکی داشته است. این موضوع را به عنوان یک سیگنال مثبت در نظر بگیرید و محتوای مرتبط با آن را گسترش دهید.</li>"
            )

    if not declines.empty:
        real_decline = declines[declines["clicks_change"] < 0]
        if not real_decline.empty:
            top_decline = real_decline.iloc[0]
            recommendations.append(
                f"<li><strong>بازبینی محتوای در حال افت:</strong> عبارت «{top_decline['query']}» با افت {abs(int(top_decline['clicks_change']))} کلیک مواجه شده است. محتوای صفحه مربوطه را بررسی کنید.</li>"
            )

    if not quality.empty:
        prev = quality[quality["period"] == "previous"]
        if not prev.empty and int(prev.iloc[0]["ctr_recomputed_rows"]) > 0:
            recommendations.append(
                f"<li><strong>هشدار کیفیت داده:</strong> در بازه قبلی، {int(prev.iloc[0]['ctr_recomputed_rows'])} ردیف دارای CTR گزارش‌شده متفاوت با CTR محاسبه‌شده بودند. تحلیل‌های CTR را با احتیاط بیشتری برای بازه قبلی تفسیر کنید.</li>"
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

    # خلاصه کیفیت
    if not quality.empty:
        html += "<h2>کنترل کیفیت داده</h2><table><tr>"
        for col in quality.columns:
            html += f"<th>{col}</th>"
        html += "</tr>"
        for _, row in quality.iterrows():
            html += "<tr>"
            for val in row:
                html += f"<td>{val}</td>"
            html += "</tr>"
        html += "</table>"
    
    # فرصت‌های CTR
    if not low_ctr.empty:
        html += "<h2>فرصت‌های CTR (نمایش بالا، کلیک پایین)</h2>"
        html += low_ctr.head(20).to_html(index=False, classes="table")
    
    # فرصت‌های صفحه اول
    if not near_page_one.empty:
        html += "<h2>عبارات نزدیک صفحه اول (رتبه ۸ تا ۲۰)</h2>"
        html += near_page_one.head(20).to_html(index=False, classes="table")
    
    # رشد
    if not growth.empty:
        html += "<h2>عبارات در حال رشد</h2>"
        html += growth.head(10).to_html(index=False, classes="table")
    
    # افت
    if not declines.empty:
        html += "<h2>عبارات در حال افت</h2>"
        html += declines.head(10).to_html(index=False, classes="table")
    
    # نمودارها
    html += "<h2>نمودارها</h2>"
    for img_name in ["ctr_vs_position.png", "low_ctr_top.png", "near_page_one_top.png", "intent.png"]:
        img_path = out_dir / img_name
        if img_path.exists():
            html += f'<h3>{img_name}</h3><img src="{img_name}" alt="{img_name}">'
    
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
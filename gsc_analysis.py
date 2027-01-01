import json
from pathlib import Path
from load_csv import load_csv
from clean import clean
from aggregate import aggregate
from low_ctr import low_ctr
from near_page_one  import near_page_one
from compare_periods import compare_periods
from make_demo import make_demo
from report import generate_html_report
from datetime import date, timedelta
from classify_intent_details import classify_intent_details
from plots import plot_barh, plot_intent, plot_ctr_vs_position
from query_page_performance import query_page_performance
from gsc_api import get_service, get_search_analytics
from query_page_analysis import analyze_query_pages
from excel_report import generate_excel_report
import pandas as pd
import argparse
from urllib.parse import urlsplit


def validate_site_url(value):
    if not value:
        raise ValueError("آدرس سایت باید مشخص شود.")

    try:
        parsed = urlsplit(value.strip())

        if (
            parsed.scheme not in ("http", "https")
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.port not in (None, 80, 443)
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError

        return value.strip().rstrip("/") + "/"

    except ValueError:
        raise ValueError(
            "آدرس سایت باید URL-prefix معتبر باشد؛ "
            "مثلاً https://example.com/ . "
            "Property از نوع sc-domain پشتیبانی نمی‌شود."
        )

parser = argparse.ArgumentParser(description="تحلیل Google Search Console")
parser.add_argument("--demo", action="store_true", help="اجرای آزمایشی")
parser.add_argument("--csv", help="CSV بازه جاری")
parser.add_argument("--csv-prev", help="CSV بازه قبلی")
parser.add_argument("--site", help="آدرس property در GSC")
parser.add_argument("--api", action="store_true", help="دریافت داده از GSC API")
parser.add_argument("--credentials", default="credentials.json")
parser.add_argument("--days", type=int, default=90)
parser.add_argument("--min-impr", type=int, default=200, help="حداقل نمایش برای فرصت‌های CTR")
parser.add_argument("--max-ctr", type=float, default=0.02, help="حداکثر CTR قابل قبول برای فرصت‌ها (مثلا 0.02 یعنی ۲٪)")
parser.add_argument("--lag-days", type=int, default=3)
parser.add_argument("--end-date")
parser.add_argument("--all-reports", action="store_true")
parser.add_argument("--out", default="output")
parser.add_argument("--min-cohort", type=int, default=3, help="حداقل تعداد عبارت هم‌رتبه برای محاسبه CTR مورد انتظار")
parser.add_argument("--ctr-method", choices=["position", "fixed"], default="position", help="روش تشخیص CTR پایین")
parser.add_argument("--ctr-ratio", type=float, default=0.7, help="CTR کمتر از این نسبتِ مقدار مورد انتظار، پایین است")
parser.add_argument("--min-gap", type=float, default=3.0, help="حداقل فاصله کلیک در روش position")
parser.add_argument("--page-csv", help="مسیر فایل Pages.csv از GSC")
parser.add_argument("--device-csv", help="مسیر فایل Devices.csv از GSC")
parser.add_argument("--current-start")
parser.add_argument("--current-end")
parser.add_argument("--previous-start")
parser.add_argument("--previous-end")
parser.add_argument("--site-url", help="دامنه وب‌سایت مجاز برای دریافت عنوان صفحات")
args = parser.parse_args()


def serialize_date_input(date_input, has_data=True):
    return {
        "input_status": date_input["input_status"],
        "date_source": date_input["date_source"],
        "declared": {
            "start_date": (
                date_input["start_date"].isoformat()
                if date_input["start_date"] else None
            ),
            "end_date": (
                date_input["end_date"].isoformat()
                if date_input["end_date"] else None
            ),
        },
        "observed": None,
        "error": date_input["error"],
        "has_data": has_data,
    }


def parse_csv_period(start_value, end_value):
    raw_values = [start_value, end_value]

    values = [
        value.strip() if value and value.strip() else None
        for value in raw_values
    ]

    if all(value is None for value in values):
        return {
            "input_status": "missing",
            "date_source": "not_provided",
            "start_date": None,
            "end_date": None,
            "error": None,
        }

    if any(value is None for value in values):
        return {
            "input_status": "partial",
            "date_source": "user_input",
            "start_date": None,
            "end_date": None,
            "error": "هر دو تاریخ شروع و پایان باید وارد شوند.",
        }

    try:
        start_date = date.fromisoformat(values[0])
        end_date = date.fromisoformat(values[1])

    except ValueError:
        return {
            "input_status": "invalid",
            "date_source": "user_input",
            "start_date": None,
            "end_date": None,
            "error": "فرمت تاریخ باید YYYY-MM-DD باشد.",
        }

    if start_date > end_date:
        return {
            "input_status": "invalid",
            "date_source": "user_input",
            "start_date": None,
            "end_date": None,
            "error": "تاریخ شروع نباید بعد از تاریخ پایان باشد.",
        }

    return {
        "input_status": "complete",
        "date_source": "user_input",
        "start_date": start_date,
        "end_date": end_date,
        "error": None,
    }

current_date_input = parse_csv_period(
    args.current_start,
    args.current_end,
)

baseline_date_input = parse_csv_period(
    args.previous_start,
    args.previous_end,
)
if args.days < 1 or args.lag_days < 0:
    parser.error("--days باید مثبت و --lag-days نامنفی باشد")

page_quality = None
pages_agg = None
devices_agg = None

# تعیین روش دریافت داده
modes = [args.demo, bool(args.csv), args.api]

if sum(modes) != 1:
    parser.error("دقیقاً یکی از --demo، --csv یا --api را مشخص کن")

if args.csv_prev and not args.csv:
    parser.error("--csv-prev فقط همراه --csv قابل استفاده است")

if args.api and not args.site:
    parser.error("در حالت API باید --site را مشخص کنی")

if args.api and args.page_csv:
    parser.error("--page-csv همراه --api قابل استفاده نیست")

# فایل‌هایی که خود برنامه در پوشه خروجی می‌سازد
OUTPUT_FILES = (
    "data_quality.csv", "pages_summary.csv", "pages_comparison.csv",
    "pages_top_clicks.csv",
    "pages_current.csv", "pages_previous.csv",
    "query_current.csv", "query_previous.csv",
    "query_page_current_raw.csv", "query_page_previous_raw.csv",
    "query_page_performance.csv",
    "period_comparison_all.csv", "growth.csv", "declines.csv",
    "low_ctr_opportunities.csv", "near_page_one.csv",
    "intent_classification.csv", "devices_summary.csv",
    "ctr_vs_position.png", "low_ctr_top.png",
    "near_page_one_top.png", "intent.png",
    "report.html", "gsc_analysis_report.xlsx",
)

# فایل ورودی نباید با خروجی هم‌مسیر باشد، وگرنه در پاک‌سازی حذف می‌شود
output_paths = [Path(args.out) / name for name in OUTPUT_FILES]
for input_file in (args.csv, args.csv_prev, args.page_csv, args.device_csv):
    if input_file and Path(input_file).exists() and any(
        path.exists() and path.samefile(input_file) for path in output_paths
    ):
        parser.error(f"فایل ورودی {input_file} داخل خروجی‌های --out است؛ --out دیگری انتخاب کنید")

if args.api:
    site_url = validate_site_url(args.site)
elif args.csv:
    site_url = validate_site_url(args.site_url)
else:
    site_url = None

if args.demo:
    (
        cur,
        prev,
        page_data,
        page_current,
        page_previous
    ) = make_demo()

    page_quality = page_data.attrs.get("quality", {}).copy()

elif args.csv:
    cur = load_csv(args.csv)
    prev = load_csv(args.csv_prev) if args.csv_prev else None

elif args.api:
    service = get_service(args.credentials)

    # تعیین بازه زمانی
    end_date = (
        date.fromisoformat(args.end_date)
        if args.end_date
        else date.today() - timedelta(days=args.lag_days)
    )

    start_date = end_date - timedelta(days=args.days - 1)

    prev_end_date = start_date - timedelta(days=1)
    prev_start_date = prev_end_date - timedelta(days=args.days - 1)

    # دریافت داده‌های جاری بر اساس Query
    cur = get_search_analytics(
        service,
        start_date.isoformat(),
        end_date.isoformat(),
        ["query"],
        args.site
    )

    # دریافت عملکرد مستقل Page در بازه جاری
    page_current = get_search_analytics(
        service,
        start_date.isoformat(),
        end_date.isoformat(),
        ["page"],
        args.site
    )

    # دریافت عملکرد مستقل Page در بازه قبلی
    page_previous = get_search_analytics(
        service,
        prev_start_date.isoformat(),
        prev_end_date.isoformat(),
        ["page"],
        args.site
)

    # دریافت داده‌های بازه قبلی برای مقایسه
    prev = get_search_analytics(
        service,
        prev_start_date.isoformat(),
        prev_end_date.isoformat(),
        ["query"],
        args.site
    )


    # دریافت جداگانه عملکرد Query و Page در بازه جاری
    page_data = get_search_analytics(
        service,
        start_date.isoformat(),
        end_date.isoformat(),
        ["query", "page"],
        args.site
    )

    # دریافت عملکرد Query و Page در بازه قبلی
    query_page_previous = get_search_analytics(
        service,
        prev_start_date.isoformat(),
        prev_end_date.isoformat(),
        ["query", "page"],
        args.site
    )

    # بررسی ترکیب‌های ابعادی تکراری در داده‌های Query-Page
    duplicate_rows = page_data[
        page_data.duplicated(
            subset=["query", "page"],
            keep=False
        )
    ].sort_values(
        by=["query", "page"]
    )

    print("\nردیف‌های دارای ترکیب Query-Page تکراری:")
    print(duplicate_rows.to_string(index=False))


    page_quality = page_data.attrs.get("quality", {}).copy()

    print(
        f"بازه جاری: {start_date} تا {end_date}"
    )
    print(
        f"بازه قبلی: {prev_start_date} تا {prev_end_date}"
    )

    print(f"داده‌های جاری: {len(cur)} ردیف")
    print(f"داده‌های قبلی: {len(prev)} ردیف")


# مسیر خروجی
out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)

# حذف خروجی‌های اجرای قبلی تا داده کهنه وارد گزارش نشود
for name in OUTPUT_FILES:
    (out / name).unlink(missing_ok=True)

# ذخیره عملکرد مستقل Page در بازه جاری
if args.api:
    page_current.to_csv(
        out / "pages_current.csv",
        index=False,
        encoding="utf-8-sig"
    )
    print(f"عملکرد Page در بازه جاری: {len(page_current)} ردیف")

    page_previous.to_csv(
        out / "pages_previous.csv",
        index=False,
        encoding="utf-8-sig"
    )
    print(f"عملکرد Page در بازه قبلی: {len(page_previous)} ردیف")

    # ذخیره داده خام Query-Page در بازه جاری
    page_data.to_csv(
        out / "query_page_current_raw.csv",
        index=False,
        encoding="utf-8-sig"
    )

    # ذخیره داده خام Query-Page در بازه قبلی
    query_page_previous.to_csv(
        out / "query_page_previous_raw.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print(
        f"عملکرد Query و Page در بازه قبلی: "
        f"{len(query_page_previous)} ردیف"
    )

    # ذخیره داده‌های خام Query برای هر دو دوره
    cur.to_csv(
        out / "query_current.csv",
        index=False,
        encoding="utf-8-sig"
    )

    prev.to_csv(
        out / "query_previous.csv",
        index=False,
        encoding="utf-8-sig"
    )

# نگهداری نسخه خام برای ساخت Query-Page
query_page_source = cur.copy() if "page" in cur.columns else None

# پاک‌سازی داده‌های Query-Page
if args.api or args.demo:
    page_data = clean(page_data, "query")
    page_quality = page_data.attrs.get("quality", {}).copy()

# پاکسازی + گزارش کیفیت
cur = clean(cur, "query")
prev = clean(prev, "query") if prev is not None else None

if args.api or args.demo:
    query_page_df = query_page_performance(page_data)
else:
    if query_page_source is not None:
        query_page_clean = clean(query_page_source, "query")
        page_quality = query_page_clean.attrs.get("quality", {}).copy()
        query_page_df = query_page_performance(query_page_clean)
    else:
        query_page_df = None

duplicate_query_rows = cur[
    cur.duplicated(
        subset=["query"],
        keep=False
    )
].sort_values("query")

print("\nردیف‌های دارای Query تکراری پس از نرمال‌سازی:")
print(duplicate_query_rows.to_string(index=False))

# عملکرد Query و Page
# عملکرد Query و Page
if query_page_df is not None:
    query_page_df.to_csv(
        out / "query_page_performance.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print(f"عملکرد Query و Page: {len(query_page_df)} ردیف")

    multi_page_queries, multi_page_details = analyze_query_pages(
        query_page_df
    )

else:
    print(
        "هشدار: داده Query و Page موجود نیست؛ "
        "گزارش عملکرد Query و Page تولید نشد."
    )

    multi_page_queries = pd.DataFrame()
    multi_page_details = pd.DataFrame()


quality_rows = [{"period": "current", **cur.attrs.get("quality", {})}]
if prev is not None:
    quality_rows.append({"period": "previous", **prev.attrs.get("quality", {})})
if page_quality is not None:
    quality_rows.append({
        "period": "current_query_page",
        **page_quality
    })
pd.DataFrame(quality_rows).to_csv(out / "data_quality.csv", index=False, encoding="utf-8-sig")
print("کنترل کیفیت:", cur.attrs.get("quality", {}))

compare_settings = {
    # آستانه‌های تغییر
    "min_clicks_delta": 1,
    "min_clicks_pct": 10.0,
    "min_impr_delta": 10,
    "min_impr_pct": 10.0,
    "min_ctr_delta": 0.005,
    "min_pos_delta": 0.5,

    # آستانه‌های کفایت داده
    "min_clicks_total": 5,
    "min_impr_total": 100,
    "min_impr_for_ctr": 100,
    "min_impr_for_pos": 10,
}

near_page_one_settings = {
    "by": "query",
    "min_impr": 100,
    "lo": 8,
    "hi": 20,
}
# تحلیل‌ها
q = aggregate(cur, "query")
low_ctr_result = low_ctr(
    cur, min_impr=args.min_impr, max_ctr=args.max_ctr, method=args.ctr_method,
    min_cohort=args.min_cohort, ratio=args.ctr_ratio, min_gap=args.min_gap,
)
results = {
    "low_ctr_opportunities": low_ctr_result,
    "near_page_one": near_page_one(cur, **near_page_one_settings),
}
report_metadata = {
    "min_impr": args.min_impr,
    "max_ctr": args.max_ctr,
    "ctr_method": args.ctr_method,
    "ctr_ratio": args.ctr_ratio,
    "min_gap": args.min_gap,
    "min_cohort": args.min_cohort,
    "ctr_fallback": low_ctr_result.attrs.get("fallback", 0),
    "compare_settings": compare_settings,
    "near_page_one_settings": near_page_one_settings,
    "site_url": site_url,
}


if args.csv:
    report_metadata["periods"] = {
        "current": serialize_date_input(
            current_date_input,
            has_data=True,
        ),
        "baseline": serialize_date_input(
            baseline_date_input,
            has_data=args.csv_prev is not None,
        ),
    }

if args.api:
    report_metadata["periods"] = {
        key: serialize_date_input({
            "input_status": "complete",
            "date_source": "api_request",
            "start_date": first_day,
            "end_date": last_day,
            "error": None,
        })
        for key, first_day, last_day in (
            ("current", start_date, end_date),
            ("baseline", prev_start_date, prev_end_date),
        )
    }

# اطلاعات منبع داده
if args.demo:
    report_metadata["data_source"] = "Demo"
    report_metadata["search_type"] = None

elif args.csv:
    report_metadata["data_source"] = "CSV"
    report_metadata["search_type"] = "نامشخص / تأییدنشده"

elif args.api:
    report_metadata["data_source"] = "Google Search Console API"
    report_metadata["search_type"] = "web"

# اطلاعات بازه تحلیل
if args.api:
    report_metadata["current_period"] = (
        f"{start_date} تا {end_date}"
    )
    report_metadata["previous_period"] = (
        f"{prev_start_date} تا {prev_end_date}"
    )

else:
    report_metadata["current_period"] = "از اطلاعات اجرای CSV یا Demo قابل تعیین نیست"
    report_metadata["previous_period"] = (
        "موجود نیست" if prev is None else "از اطلاعات اجرای CSV یا Demo قابل تعیین نیست"
    )

# تعداد ردیف‌های داده
report_metadata["current_rows"] = len(cur)
report_metadata["previous_rows"] = (
    len(prev) if prev is not None else None
)

report_metadata["query_page_rows"] = (
    len(query_page_df) if query_page_df is not None else None
)


# تحلیل صفحات (اختیاری)

# تحلیل صفحات
if args.page_csv:
    # ورودی CSV
    pages = clean(load_csv(args.page_csv), "page")
    pages_agg = aggregate(pages, "page")

    pages_agg.to_csv(
        out / "pages_summary.csv",
        index=False,
        encoding="utf-8-sig"
    )
    print(f"pages_summary: {len(pages_agg)} ردیف")

    # ۱۰ صفحه برتر بر اساس کلیک
    pages_agg.nlargest(10, "clicks").to_csv(
        out / "pages_top_clicks.csv",
        index=False,
        encoding="utf-8-sig"
    )

elif args.api or args.demo:
    # ورودی API
    if args.demo:
        page_current.to_csv(
            out / "pages_current.csv",
            index=False,
            encoding="utf-8-sig"
        )

        page_previous.to_csv(
            out / "pages_previous.csv",
            index=False,
            encoding="utf-8-sig"
        )
    pages_cur_clean = clean(page_current, "page")
    pages_prev_clean = clean(page_previous, "page")

    pages_agg = aggregate(pages_cur_clean, "page")

    pages_agg.to_csv(
        out / "pages_summary.csv",
        index=False,
        encoding="utf-8-sig"
    )
    print(f"pages_summary: {len(pages_agg)} ردیف")

    # ۱۰ صفحه برتر بر اساس کلیک
    pages_agg.nlargest(10, "clicks").to_csv(
        out / "pages_top_clicks.csv",
        index=False,
        encoding="utf-8-sig"
    )

    # مقایسه عملکرد صفحات در دو دوره
    pages_comparison = compare_periods(
        pages_cur_clean,
        pages_prev_clean,
        by="page",
        **compare_settings
    )

    print("pages_summary exists:", (out / "pages_summary.csv").exists())
    print("pages_comparison exists:", (out / "pages_comparison.csv").exists())

    print("pages_summary rows:", len(pages_agg))
    print("pages_comparison rows:", len(pages_comparison))

    print(
        "Current clicks:",
        pages_cur_clean["clicks"].sum()
    )

    print(
        "Summary clicks:",
        pages_agg["clicks"].sum()
    )

    print(
        "Comparison current clicks:",
        pages_comparison["clicks_cur"].sum()
    )

    print(
        "Comparison previous clicks:",
        pages_comparison["clicks_prev"].sum()
    )

    pages_comparison.to_csv(
        out / "pages_comparison.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print(f"pages_comparison: {len(pages_comparison)} ردیف")


# تحلیل دستگاه‌ها (اختیاری)
if args.device_csv:
    devices = clean(load_csv(args.device_csv), "device")
    devices_agg = aggregate(devices, "device")
    devices_agg.to_csv(out / "devices_summary.csv", index=False, encoding="utf-8-sig")
    print(f"devices_summary: {len(devices_agg)} ردیف")

    # مقایسه CTR موبایل و دسکتاپ
    print(devices_agg[["device", "clicks", "impressions", "ctr", "position"]].to_string())


if prev is not None:
    comparison = compare_periods(cur, prev, **compare_settings)

    # فقط Queryهایی که در هر دو دوره مشاهده شده‌اند
    comparable = comparison[
        comparison["observed_both_periods"]
    ]

    # انتخاب رشد و افت بر اساس وضعیت تحلیلی
    results["declines"] = (
        comparable[
            comparable["clicks_status"] == "افت"
        ]
        .sort_values("clicks_change")
        .head(50)
    )

    results["growth"] = (
        comparable[
            comparable["clicks_status"] == "رشد"
        ]
        .sort_values("clicks_change", ascending=False)
        .head(50)
    )

    comparison.to_csv(
        out / "period_comparison_all.csv",
        index=False,
        encoding="utf-8-sig"
    )


# طبقه بندی نیت
intent_rows = [{"query": query, **classify_intent_details(query)} for query in q["query"]]
intent_df = pd.DataFrame(intent_rows)
intent_df.to_csv(out / "intent_classification.csv", index=False, encoding="utf-8-sig")

# ذخیره خروجی ها
for name, frame in results.items():
    frame.to_csv(out / f"{name}.csv", index=False, encoding="utf-8-sig")
    print(f"{name}: {len(frame)} ردیف")

# نمودارها
plot_ctr_vs_position(q, out / "ctr_vs_position.png")
plot_barh(results["low_ctr_opportunities"], "query", "potential_click_gap", ("شکاف کلیک تا CTR مورد انتظار" if args.ctr_method == "position" else f"شکاف بالقوه کلیک تا CTR هدف ({args.max_ctr * 100:g}٪)"), out / "low_ctr_top.png")
plot_barh(results["near_page_one"], "query", "impressions", "عبارت‌های رتبه ۸ تا ۲۰", out / "near_page_one_top.png")
plot_intent(q, out / "intent.png")

# خلاصه
if args.ctr_method == "position":
    print(f"سنجیده‌شده با سقف ثابت (هم‌رتبه کافی نیست، کم‌اطمینان): {low_ctr_result.attrs.get('fallback', 0)}")
print(f"عبارت‌ها: {len(q)} | کلیک: {int(q.clicks.sum())} | نمایش: {int(q.impressions.sum())}")
print(f"خروجی در {out.resolve()} ذخیره شد.")


print(json.dumps(report_metadata, ensure_ascii=False, indent=2))

generate_html_report(
    out,
    blog_name="روند دیجیتال",
    blog_url="https://ravanddigital.ir",
    github_url="https://github.com/cyrussarm/gsc-analysis",
    metadata=report_metadata,
    multi_page_queries=multi_page_queries,
    multi_page_details=multi_page_details
)

excel_path = generate_excel_report(
    output_dir=out,
    metadata=report_metadata,
    summary=q,
    quality=pd.DataFrame(quality_rows),
    results=results,
    intent=intent_df,
    query_page=query_page_df,
    pages=pages_agg,
    devices=devices_agg,
)

print(f"گزارش Excel: {excel_path}")
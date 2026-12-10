
from pathlib import Path
from load_csv import load_csv
from clean import clean
from aggregate import aggregate
from low_ctr import low_ctr
from near_page_one  import near_page_one
from compare_periods import compare_periods
from make_demo import make_demo
from report import generate_html_report
from classify_intent_details import classify_intent_details
from plots import plot_barh, plot_intent, plot_ctr_vs_position
import pandas as pd 

import argparse
parser = argparse.ArgumentParser(description="تحلیل Google Search Console")
parser.add_argument("--demo", action="store_true", help="اجرای آزمایشی")
parser.add_argument("--csv", help="CSV بازه جاری")
parser.add_argument("--csv-prev", help="CSV بازه قبلی")
parser.add_argument("--site", help="آدرس property در GSC")
parser.add_argument("--credentials", default="client_secret.json")
parser.add_argument("--days", type=int, default=90)
parser.add_argument("--min-impr", type=int, default=200, help="حداقل نمایش برای فرصت‌های CTR")
parser.add_argument("--max-ctr", type=float, default=0.02, help="حداکثر CTR قابل قبول برای فرصت‌ها (مثلا 0.02 یعنی ۲٪)")
parser.add_argument("--lag-days", type=int, default=3)
parser.add_argument("--end-date")
parser.add_argument("--all-reports", action="store_true")
parser.add_argument("--out", default="output")
parser.add_argument("--min-cohort", type=int, default=3)
parser.add_argument("--page-csv", help="مسیر فایل Pages.csv از GSC")
parser.add_argument("--device-csv", help="مسیر فایل Devices.csv از GSC")
args = parser.parse_args()

if args.days < 1 or args.lag_days < 0:
    parser.error("--days باید مثبت و --lag-days نامنفی باشد")

if args.demo:
    cur, prev = make_demo()
elif args.csv:
    cur = load_csv(args.csv)
    prev = load_csv(args.csv_prev) if args.csv_prev else None
elif args.site:
    parser.error("حالت API هنوز پیاده‌سازی نشده")  
else:
    parser.error("یکی از --demo، --csv یا --site لازم است")

# مسیر خروجی
out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)

# پاکسازی + گزارش کیفیت
cur = clean(cur, "query")
prev = clean(prev, "query") if prev is not None else None
quality_rows = [{"period": "current", **cur.attrs.get("quality", {})}]
if prev is not None:
    quality_rows.append({"period": "previous", **prev.attrs.get("quality", {})})
pd.DataFrame(quality_rows).to_csv(out / "data_quality.csv", index=False, encoding="utf-8-sig")
print("کنترل کیفیت:", cur.attrs.get("quality", {}))


# تحلیل‌ها
q = aggregate(cur, "query")
results = {
    "low_ctr_opportunities": low_ctr(cur, min_impr=args.min_impr, max_ctr=args.max_ctr),
    "near_page_one": near_page_one(cur),
}

# تحلیل صفحات (اختیاری)
if args.page_csv:
    pages = clean(load_csv(args.page_csv), "page")
    pages_agg = aggregate(pages, "page")
    pages_agg.to_csv(out / "pages_summary.csv", index=False, encoding="utf-8-sig")
    print(f"pages_summary: {len(pages_agg)} ردیف")
    
    # ۱۰ صفحه برتر بر اساس کلیک
    pages_agg.nlargest(10, "clicks").to_csv(out / "pages_top_clicks.csv", index=False, encoding="utf-8-sig")

# تحلیل دستگاه‌ها (اختیاری)
if args.device_csv:
    devices = clean(load_csv(args.device_csv), "device")
    devices_agg = aggregate(devices, "device")
    devices_agg.to_csv(out / "devices_summary.csv", index=False, encoding="utf-8-sig")
    print(f"devices_summary: {len(devices_agg)} ردیف")
    
    # مقایسه CTR موبایل و دسکتاپ
    print(devices_agg[["device", "clicks", "impressions", "ctr", "position"]].to_string())

if prev is not None:
    comparison = compare_periods(cur, prev)
    comparable = comparison[comparison["observed_both_periods"]]
    results["declines"] = comparable[comparable["clicks_prev"] >= 5].sort_values("clicks_change").head(50)
    results["growth"] = comparable.sort_values("clicks_change", ascending=False).head(50)
    comparison.to_csv(out / "period_comparison_all.csv", index=False, encoding="utf-8-sig")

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
plot_barh(results["low_ctr_opportunities"], "query", "potential_click_gap", "شکاف بالقوه CTR نسبت به میانه گروه", out / "low_ctr_top.png")
plot_barh(results["near_page_one"], "query", "impressions", "عبارت‌های رتبه ۸ تا ۲۰", out / "near_page_one_top.png")
plot_intent(q, out / "intent.png")

# خلاصه
print(f"عبارت‌ها: {len(q)} | کلیک: {int(q.clicks.sum())} | نمایش: {int(q.impressions.sum())}")
print(f"خروجی در {out.resolve()} ذخیره شد.")
generate_html_report(
    out, 
    blog_name="روند دیجیتال", 
    blog_url="https://ravanddigital.ir", 
    github_url="https://github.com/your-username/gsc-analyzer"
)


queries = [
    "کلینیک ترک سیگار در غرب تهران",
    "افسردگی بعد ترک سیگار چقدر طول می‌کشد",
    "دکتر ترک سیگار",
    "مشاور ترک سیگار",
    "روانپزشک یا روانشناس",
    "علایم ترک سیگار",
]

for query in queries:
    result = classify_intent_details(query)
    print(query, result)

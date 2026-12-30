# GSC Analyzer | ابزار تحلیل داده‌های Google Search Console

ابزاری خط‌فرمانی با Python و Pandas برای کنترل کیفیت داده‌های Google Search Console، مقایسه بازه‌ها و یافتن فرصت‌های بررسی در جستجوی ارگانیک.

> **وضعیت: در حال توسعه.** خروجی‌ها سرنخ بررسی‌اند، نه حکم قطعی. آستانه‌ها پارامترهای این ابزارند، نه قوانین گوگل.

## قابلیت‌ها

- ورودی از فایل CSV خروجی Search Console یا مستقیم از Search Console API
- اجرای آزمایشی با داده ساختگی
- نرمال‌سازی متن فارسی و ثبت شاخص‌های کیفیت داده
- محاسبه دوباره CTR و میانگین وزنی Position بر اساس Impressions
- یافتن عبارت‌های پرنمایشی که CTR آن‌ها از عبارت‌های هم‌رتبه پایین‌تر است، و عبارت‌های رتبه ۸ تا ۲۰
- مقایسه دو دوره با وضعیت مستقل برای کلیک، نمایش، CTR و رتبه
- تحلیل هم‌زمان Query و Page (عبارت‌هایی که چند صفحه برای آن‌ها نمایش داده می‌شود)
- دسته‌بندی قاعده‌محور Search Intent
- خروجی CSV، نمودار و گزارش HTML

## شروع سریع

```bash
git clone https://github.com/cyrussarm/gsc-analysis.git
cd gsc-analysis
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python gsc_analysis.py --demo
```

سپس فایل `output/report.html` را باز کنید. داده حالت `--demo` ساختگی است.

## روش‌های اجرا

دقیقاً یکی از `--demo`، `--csv` یا `--api` را انتخاب کنید.

### فایل CSV

```bash
python gsc_analysis.py --csv current.csv --csv-prev previous.csv
```

ستون‌ها با سرستون‌های انگلیسی خروجی Search Console خوانده می‌شوند: `Top queries` (یا `query`)، `Clicks`، `Impressions`، `CTR` (به‌صورت درصد، مانند `2.5%`) و `Position`. فایل صفحه‌ها را می‌توان با `--page-csv Pages.csv` اضافه کرد. تحلیل Query و Page در حالت CSV فقط وقتی انجام می‌شود که فایل ورودی هر دو ستون `query` و `page` را داشته باشد.

### Search Console API

1. در Google Cloud، ‏Search Console API را فعال کنید.
2. یک OAuth Client از نوع Desktop app بسازید و فایل آن را با نام `credentials.json` در پوشه پروژه بگذارید.
3. برنامه را اجرا کنید. در اجرای اول مرورگر برای ورود باز می‌شود و `token.json` ساخته می‌شود.

```bash
python gsc_analysis.py --api --site "sc-domain:example.com" --days 90
```

بازه قبلی، هم‌طول بازه جاری و بلافاصله پیش از آن است. سطح دسترسی فقط خواندنی است. فایل‌های `credentials.json` و `token.json` را هرگز commit نکنید.

برای آزمایش مستقیم ماژول API، متغیر محیطی `GSC_SITE_URL` را تنظیم و `python gsc_api.py` را اجرا کنید. بازه این آزمایش داخل کد ثابت است.

### گزینه‌ها

| گزینه | پیش‌فرض | توضیح |
|---|---|---|
| `--csv` / `--csv-prev` | — | فایل بازه جاری / قبلی |
| `--page-csv` | — | فایل صفحه‌ها |
| `--device-csv` | — | فایل دستگاه‌ها (سرستون `Device` یا `device`) |
| `--site` | — | آدرس property (در حالت API الزامی) |
| `--credentials` | `credentials.json` | فایل OAuth |
| `--days` | `90` | طول هر بازه |
| `--lag-days` | `3` | فاصله پایان بازه از امروز |
| `--end-date` | — | تاریخ پایان دلخواه (`YYYY-MM-DD`) |
| `--min-impr` | `200` | حداقل نمایش برای فرصت CTR |
| `--ctr-method` | `position` | `position`: مقایسه با هم‌رتبه‌ها؛ `fixed`: سقف ثابت |
| `--min-cohort` | `3` | حداقل تعداد عبارت دیگر در همان گروه رتبه |
| `--ctr-ratio` | `0.7` | پایین‌تر از این نسبتِ CTR مورد انتظار، فرصت است |
| `--min-gap` | `3` | حداقل فاصله کلیک |
| `--max-ctr` | `0.02` | سقف CTR در روش `fixed` و برای عبارت‌های بدون هم‌رتبه کافی |
| `--out` | `output` | پوشه خروجی |

## خروجی‌ها

| فایل | محتوا | زمان تولید |
|---|---|---|
| `report.html` | گزارش کامل (نمودارها داخل همین فایل‌اند) | همیشه |
| `data_quality.csv` | کنترل کیفیت | همیشه |
| `low_ctr_opportunities.csv`، `near_page_one.csv` | فرصت‌ها | همیشه |
| `intent_classification.csv` | قصد جستجو | همیشه |
| `ctr_vs_position.png`، `low_ctr_top.png`، `near_page_one_top.png`، `intent.png` | نمودارها | همیشه |
| `period_comparison_all.csv`، `growth.csv`، `declines.csv` | مقایسه دوره‌ها | با بازه قبلی |
| `query_page_performance.csv` | عملکرد Query و Page | API، demo یا CSV دارای هر دو ستون |
| `pages_summary.csv`، `pages_top_clicks.csv` | صفحه‌ها | API یا `--page-csv` |
| `pages_comparison.csv` | مقایسه صفحه‌ها | API |
| `devices_summary.csv` | دستگاه‌ها | `--device-csv` |
| `*_current*.csv`، `*_previous*.csv` | داده خام دریافتی | API |

## روش محاسبه

- **CTR:** مجموع کلیک تقسیم بر مجموع نمایش (نه میانگین ساده CTRها)
- **Position تجمیعی:** ‏`Σ(position × impressions) / Σ impressions`
- **CTR مورد انتظار:** میانه CTR عبارت‌های دیگرِ همان گروه رتبه (۱ تا ۱۰ جداگانه، ۱۱ تا ۱۵، ۱۶ تا ۲۰، ۲۱ به بعد) با حداقل ۵۰ نمایش. اگر هم‌رتبه کافی نباشد، عبارت با سقف ثابت `--max-ctr` سنجیده و در ستون `confidence` «کم‌اطمینان» علامت می‌خورد (شرط‌های `--ctr-ratio` و `--min-gap` روی آن اعمال نمی‌شود).
- **potential_click_gap:** ‏`(expected_ctr − ctr) × impressions`؛ فاصله نظری، نه پیش‌بینی کلیک
- **ردیف‌های حذف‌شده:** عبارت خالی، شاخص گم‌شده یا منفی، نمایش یا رتبه صفر، و کلیک بیشتر از نمایش
- ردیف‌های تکراری شمرده و گزارش می‌شوند، اما حذف نمی‌شوند.

## محدودیت‌ها

- CTR مورد انتظار از خود سایت محاسبه می‌شود. اگر کل یک گروه رتبه ضعیف باشد دیده نمی‌شود، و عبارت‌های برند ممکن است معیار را بالا ببرند.
- نتایج «کم‌اطمینان» رتبه را در نظر نمی‌گیرند؛ در رتبه‌های پایین، CTR کم طبیعی است.
- Search Console همه داده را برنمی‌گرداند: کوئری‌های ناشناس حذف می‌شوند و API سقف ردیف دارد.
- داده روزهای آخر ممکن است نهایی نباشد.
- دسته‌بندی Intent با الگوی متنی است و موارد مبهم بازبینی دستی می‌خواهند.
- گزارش HTML برای نمایش عنوان صفحه‌ها ممکن است به نشانی آن‌ها درخواست وب بفرستد.
- گزارش و فایل‌های خروجی داده سایت شما را دارند؛ پیش از اشتراک‌گذاری بررسی‌شان کنید.

## تست

```bash
python -m pip install pytest
python -m pytest
```

## ساختار پروژه

| فایل | وظیفه |
|---|---|
| `gsc_analysis.py` | نقطه ورود |
| `gsc_api.py` | احراز هویت و دریافت از API |
| `load_csv.py`، `clean.py`، `aggregate.py` | خواندن، پاک‌سازی و تجمیع |
| `low_ctr.py`، `near_page_one.py`، `compare_periods.py` | تحلیل فرصت‌ها و دوره‌ها |
| `query_page_performance.py`، `query_page_analysis.py` | تحلیل Query و Page |
| `classify_intent_details.py` | قصد جستجو |
| `plots.py`، `report.py`، `rtl_helper.py`، `page_titles.py` | نمودار و گزارش |
| `make_demo.py` | داده آزمایشی |
| `tests/` | تست‌ها |

محدوده محصول در [PRODUCT_SCOPE.md](PRODUCT_SCOPE.md) آمده است.

## مشارکت و مجوز

گزارش خطا و Pull Request پذیرفته می‌شود. این پروژه با مجوز [MIT](LICENSE) منتشر شده است.

توسعه‌دهنده: سیروس سرمستی — [روند دیجیتال](https://ravanddigital.ir)

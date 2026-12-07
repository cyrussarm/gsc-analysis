markdown
# GSC Analyzer

یک ابزار پایتونی متن‌باز برای تحلیل داده‌های Google Search Console (GSC). این ابزار داده‌های خام را پاک‌سازی، تجمیع و تحلیل می‌کند تا فرصت‌های پنهان سئو را پیدا کنید.

> **وضعیت:** در حال توسعه فعال. نسخه فعلی روی تحلیل داده‌های کوئری (Queries) تمرکز دارد.

---

## فهرست

- [GSC Analyzer](#gsc-analyzer)
  - [فهرست](#فهرست)
  - [چرا این ابزار؟](#چرا-این-ابزار)
  - [قابلیت‌ها](#قابلیتها)
  - [الگوریتم ساده](#الگوریتم-ساده)
    - [مرحله ۱: خواندن داده (`load_csv.py`)](#مرحله-۱-خواندن-داده-load_csvpy)
- [۱. کلون کردن مخزن](#۱-کلون-کردن-مخزن)
- [۲. ساخت محیط مجازی](#۲-ساخت-محیط-مجازی)
- [ویندوز:](#ویندوز)
- [لینوکس / macOS:](#لینوکس--macos)
- [۳. نصب وابستگی‌ها](#۳-نصب-وابستگیها)

---

## چرا این ابزار؟

Google Search Console داده‌های ارزشمندی می‌دهد، اما داده خام به‌تنهایی تصمیم‌ساز نیست. شما یک جدول با صدها کوئری می‌بینید و نمی‌دانید کدام صفحه را اول بهینه کنید.

این ابزار سه کار انجام می‌دهد:

1. **پاک‌سازی داده:** حذف ردیف‌های نامعتبر، یکسان‌سازی متن فارسی، محاسبه مجدد CTR.
2. **تجمیع هوشمند:** محاسبه رتبه وزن‌دار (بر اساس نمایش)، نه میانگین ساده.
3. **تحلیل و پیشنهاد:** پیدا کردن فرصت‌های CTR، فرصت‌های صفحه اول، و تولید گزارش HTML با پیشنهادهای اجرایی.

خروجی نهایی، یک فایل CSV و یک گزارش HTML است که مستقیماً به شما می‌گوید **چه کاری انجام دهید**، نه فقط **چه اتفاقی افتاده**.

---

## قابلیت‌ها

- ✅ خواندن داده از CSV (خروجی GSC) یا API
- ✅ پاک‌سازی داده و گزارش کنترل کیفیت (`data_quality.csv`)
- ✅ نرمال‌سازی متن فارسی (`ي` → `ی`، ارقام فارسی → لاتین، حذف فاصله اضافی)
- ✅ محاسبه مجدد CTR از `clicks / impressions`
- ✅ تجمیع وزن‌دار رتبه
- ✅ مقایسه دو بازه (جاری و قبلی)
- ✅ شناسایی فرصت‌های CTR (نمایش بالا، کلیک کم)
- ✅ شناسایی فرصت‌های صفحه اول (رتبه ۸–۲۰)
- ✅ طبقه‌بندی نیت جستجو (تراکنشی، ناوبری، اطلاعاتی)
- ✅ تولید چهار نمودار (CTR vs Position، فرصت‌های CTR، فرصت‌های صفحه اول، توزیع نیت)
- ✅ تولید گزارش HTML با پیشنهادهای اجرایی
- ✅ تست واحد برای توابع اصلی

---

## الگوریتم ساده

این ابزار در پنج مرحله کار می‌کند. هر مرحله در یک فایل جداگانه پیاده‌سازی شده است.

### مرحله ۱: خواندن داده (`load_csv.py`)

```text
ورودی: فایل CSV از GSC
خروجی: DataFrame با ستون‌های استاندارد (query, clicks, impressions, ctr, position)

۱. فایل را با انکودینگ UTF-8-SIG بخوان.
۲. نام ستون‌ها را استاندارد کن (Top queries → query, Clicks → clicks, ...).
۳. بررسی کن ستون‌های ضروری (clicks, impressions, position) وجود دارند.
۴. اگر ستون CTR وجود داشت، از رشته (مثل "42.31%") به عدد (0.4231) تبدیل کن.
مرحله ۲: پاک‌سازی (clean.py)
text
ورودی: DataFrame خام
خروجی: DataFrame پاک‌شده + گزارش کیفیت در df.attrs["quality"]

۱. کپی بگیر (داده اصلی دست‌نخورده بماند).
۲. متن query را نرمال کن (حروف عربی، ارقام، فاصله‌ها).
۳. ستون‌های عددی را به نوع عددی تبدیل کن (errors="coerce").
۴. گزارش کیفیت بساز:
   - تعداد ردیف‌های ورودی
   - ردیف‌های تکراری
   - مقادیر گم‌شده
   - مقادیر منفی
   - CTR بالای ۱۰۰٪ (هشدار)
۵. ردیف‌های نامعتبر را حذف کن:
   - query خالی
   - clicks/impressions/position گم‌شده
   - clicks منفی
   - impressions صفر یا منفی (تقسیم بر صفر)
۶. CTR را دوباره محاسبه کن: clicks / impressions.
۷. گزارش کیفیت را در attrs ذخیره کن.
مرحله ۳: تجمیع (aggregate.py)
text
ورودی: DataFrame پاک‌شده + ستون(های) گروه‌بندی
خروجی: DataFrame تجمیع‌شده

۱. اگر DataFrame خالی بود، DataFrame خالی با ستون‌های مورد انتظار برگردان.
۲. ستون وزن‌دار بساز: position_weight = position × impressions
۳. گروه‌بندی کن بر اساس ستون‌های داده‌شده:
   - clicks = sum
   - impressions = sum
   - position_weight = sum
۴. محاسبه مجدد:
   - ctr = clicks / impressions
   - position = position_weight / impressions   ← میانگین وزن‌دار
۵. ستون کمکی را حذف کن.
چرا وزن‌دار؟ فرض کن یک query دو ردیف دارد: رتبه ۲ با ۱۰ نمایش، رتبه ۸ با ۱۰۰ نمایش. میانگین ساده = ۵. میانگین وزن‌دار = (۲×۱۰ + ۸×۱۰۰) / ۱۱۰ ≈ ۷.۴۵. دومی واقعی‌تر است.

مرحله ۴: تحلیل (low_ctr.py, near_page_one.py, compare_periods.py)
فرصت‌های CTR (low_ctr.py):

text
ورودی: DataFrame + آستانه‌ها (min_impr=200, max_ctr=0.02)
خروجی: DataFrame فرصت‌ها

۱. تجمیع بر اساس query.
۲. فیلتر کن: impressions >= 200 و ctr < 2%.
۳. potential_click_gap = (0.02 - ctr) × impressions
۴. مرتب‌سازی نزولی بر اساس potential_click_gap.
فرصت‌های صفحه اول (near_page_one.py):

text
ورودی: DataFrame + بازه (lo=8, hi=20, min_impr=100)
خروجی: DataFrame فرصت‌ها

۱. تجمیع بر اساس query.
۲. فیلتر کن: position بین ۸ و ۲۰، impressions >= 100.
۳. مرتب‌سازی نزولی بر اساس impressions.
مقایسه دو بازه (compare_periods.py):

text
ورودی: DataFrame جاری + DataFrame قبلی
خروجی: DataFrame مقایسه

۱. هر دو را تجمیع کن.
۲. merge کن (outer) با indicator=True.
۳. observed_both_periods = (_merge == "both")
۴. برای clicks و impressions:
   - مقادیر گم‌شده را صفر کن.
   - تغییر = جاری - قبلی.
۵. برای ctr و position:
   - تغییر فقط اگر observed_both_periods == True.
   - بقیه NaN.
۶. درصد تغییر کلیک = تغییر / قبلی × ۱۰۰ (اگر قبلی > ۰).
مرحله ۵: گزارش (report.py)
text
ورودی: پوشه خروجی (شامل CSVها و نمودارها)
خروجی: فایل report.html

۱. همه CSVها را بخوان.
۲. بر اساس داده‌ها، پیشنهادهای اجرایی بساز:
   - بهترین فرصت CTR
   - بهترین فرصت صفحه اول
   - محتوای در حال رشد
   - محتوای در حال افت
   - هشدار کیفیت داده
۳. HTML بساز با:
   - هدر برند (نام وبلاگ، لینک گیت‌هاب)
   - بخش پیشنهادها
   - جدول کنترل کیفیت
   - جدول فرصت‌ها
   - نمودارها
۴. ذخیره کن.
نصب
bash
# ۱. کلون کردن مخزن
git clone https://github.com/cyrussarm/gsc-analysis.git
cd gsc-analysis

# ۲. ساخت محیط مجازی
python -m venv .venv

# ویندوز:
.venv\Scripts\activate
# لینوکس / macOS:
source .venv/bin/activate

# ۳. نصب وابستگی‌ها
pip install -r requirements.txt
وابستگی‌ها:

pandas — پردازش داده

numpy — محاسبات عددی

matplotlib — نمودار

arabic-reshaper و python-bidi — نمایش درست فارسی در نمودار

(اختیاری) google-auth-oauthlib و google-api-python-client — برای اتصال به API

استفاده
اجرای آزمایشی (بدون داده واقعی)
bash
python gsc_analysis.py --demo --out output
داده ساختگی می‌سازد و همه تحلیل‌ها و نمودارها را تولید می‌کند. برای تست سریع.

با فایل CSV از GSC
bash
python gsc_analysis.py --csv current.csv --csv-prev previous.csv --out output
نکته: فایل‌های CSV باید از بخش Queries در GSC اکسپورت شده باشند (ستون Top queries).

با پارامترهای سفارشی
bash
python gsc_analysis.py \
  --csv current.csv \
  --csv-prev previous.csv \
  --min-impr 200 \
  --max-ctr 0.02 \
  --out output
با API (در حال توسعه)
bash
python gsc_analysis.py \
  --site "sc-domain:example.com" \
  --credentials client_secret.json \
  --days 90 \
  --out output
توجه: حالت API هنوز پیاده‌سازی نشده است. فعلاً از CSV استفاده کنید.

ساختار پروژه
text
gsc-analysis/
├── gsc_analysis.py           # نقطه ورود (CLI)
├── load_csv.py               # خواندن CSV + normalize_fa
├── clean.py                  # پاک‌سازی + گزارش کیفیت
├── aggregate.py              # تجمیع وزن‌دار
├── low_ctr.py                # فرصت‌های CTR
├── near_page_one.py          # فرصت‌های صفحه اول
├── compare_periods.py        # مقایسه دو بازه
├── classify_intent_details.py # طبقه‌بندی نیت جستجو
├── make_demo.py              # داده ساختگی
├── report.py                 # گزارش HTML
├── plots.py                  # نمودارها
├── rtl_helper.py             # نمایش درست فارسی
├── tests/
│   └── test_gsc_analysis.py  # تست‌های واحد
├── requirements.txt
├── .gitignore
└── README.md
فلسفه طراحی: هر تابع در یک فایل جداگانه. این کار تست، نگهداری و توسعه را ساده می‌کند.

تست
bash
python -m unittest tests.test_gsc_analysis -v
تست‌های فعلی:

test_normalize_fa — نرمال‌سازی متن فارسی

test_clean — پاک‌سازی و گزارش کیفیت

test_aggregate — تجمیع وزن‌دار

test_compare_periods — مقایسه دو بازه

test_classify_intent — طبقه‌بندی نیت

test_low_ctr — فرصت‌های CTR

خروجی‌ها
پس از اجرا، در پوشه output/:

فایل	توضیح
data_quality.csv	گزارش کنترل کیفیت داده
low_ctr_opportunities.csv	فرصت‌های CTR (نمایش بالا، کلیک کم)
near_page_one.csv	کوئری‌های رتبه ۸–۲۰
declines.csv	کوئری‌های در حال افت
growth.csv	کوئری‌های در حال رشد
period_comparison_all.csv	مقایسه کامل دو بازه
intent_classification.csv	طبقه‌بندی نیت هر کوئری
ctr_vs_position.png	نمودار CTR در برابر رتبه
low_ctr_top.png	نمودار فرصت‌های CTR
near_page_one_top.png	نمودار فرصت‌های صفحه اول
intent.png	نمودار توزیع نیت
report.html	گزارش کامل با پیشنهادهای اجرایی
محدودیت‌ها
داده‌های روزهای آخر نهایی نیستند. GSC داده‌ها را با تأخیر ۲–۳ روز منتشر می‌کند. برای تحلیل، از داده‌های کامل استفاده کنید.

طبقه‌بندی نیت قاعده‌محور (regex) است. برای کوئری‌های مبهم، برچسب «نامشخص» یا «ترکیبی/مبهم» می‌زند. این برچسب‌ها را باید دستی بازبینی کنید.

CSV محدود به ۱۰۰۰ ردیف است. برای داده بیشتر، از API استفاده کنید (در حال توسعه).

حالت API هنوز پیاده‌سازی نشده است. فعلاً فقط CSV و دمو پشتیبانی می‌شوند.

ابزار فقط داده سایت شما را می‌بیند. برای تحلیل رقبا، باید SERP را دستی بررسی کنید.

مشارکت
مشارکت خوش‌آمد است. لطفاً:

Fork کنید.

یک branch جدید بسازید (git checkout -b feature/amazing-feature).

تغییرات را commit کنید (git commit -m 'Add amazing feature').

Push کنید (git push origin feature/amazing-feature).

Pull Request باز کنید.

ایده‌های توسعه:

□ پیاده‌سازی حالت API (--site)
□ تحلیل صفحات (Pages.csv)
□ تحلیل دستگاه‌ها (Devices.csv)
□ بهبود طبقه‌بندی نیت با مدل زبانی
□ گزارش تعاملی (HTML با فیلتر)
مجوز
این پروژه تحت مجوز MIT منتشر شده است. استفاده، تغییر و توزیع آن آزاد است.


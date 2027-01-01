import unicodedata
import re
import pandas as pd

def load_csv(filename):
    # یکسان سازی نام ستونها
    # تبدیل نام ستون‌های خروجی کنسول به نام‌های قابل استفاده در برنامه تبدیل شوند
    normal_names = {
    "Top pages": "page", "Clicks":"clicks",
    "Impressions":"impressions", "CTR":"ctr", "Position":"position",
    "Top queries":"query", "Device":"device"}

    # کنترل ستونهای ضروری
    # عبارت‌هایی مثل null و NA متن واقعی‌اند؛ فقط خانه خالی مقدار گمشده است
    df = pd.read_csv(filename, encoding="utf-8-sig", keep_default_na=False, na_values=[""])
    df = df.rename(columns=normal_names)

    # آیا همه ستونهای ضروری در فایل داده ها حضور دارند؟
    required = {"clicks", "impressions", "position"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"ستون‌های ضروری نیستند: {missing}")

    # تبدیل سی تی آر به عدد (حذف علامت درصد و تبدیل نوع )
    if "ctr" in df.columns:
        text = df["ctr"].map(
            lambda v: v.strip() if isinstance(v, str) else v
        )

        text = text.replace("", float("nan"))

        valid = text.isna() | text.astype(str).str.fullmatch(
            r"\d+(?:\.\d+)?%"
        )

        if not valid.all():
            raise ValueError(
                "مقادیر ستون CTR باید عدد معتبر همراه با علامت درصد باشند؛ "
                "مثلاً 2.5%. مقادیر نامعتبر یا بدون درصد پذیرفته نمی‌شوند."
            )

        df["ctr"] = (
            text.map(lambda v: v[:-1] if isinstance(v, str) else v)
            .astype(float) / 100
        )
    else:
        df["ctr"] = float("nan")
    return df

num_fa_en = {
    "۰":"0", "۱":"1", "۲":"2", "۳":"3", "۴":"4",
    "۵":"5", "۶":"6", "۷":"7", "۸":"8", "۹":"9",
    "٠":"0", "١":"1", "٢":"2", "٣":"3", "٤":"4",
    "٥":"5", "٦":"6", "٧":"7", "٨":"8", "٩":"9" }

# نرمال سازی کوئری های فارسی برای تحلیل
# کوئری‌هایی که فقط تفاوت نوشتاری دارند، یکسان شوند
# استانداردسازی متن نباید باعث ادغام کوئری‌هایی شود که واقعاً تفاوت معنایی دارند
# توضیح: نیم‌فاصله فارسی حذف نمیشود. نیم فاصله به عنوان یک کوئری جدید در نظر گرفته شده
def normalize_fa(in_str):
    if not isinstance(in_str,str):
        return in_str
    # Unicode normalization
    in_str = unicodedata.normalize("NFC", in_str)
    # یکسان‌سازی حروف عربی و فارسی
    in_str = in_str.replace("ك", "ک")
    in_str = in_str.replace("ي", "ی")
    # حذف کشیدگی
    in_str = in_str.replace("ـ", "")
    in_str = in_str.lower()
    # یکسان‌سازی فاصله‌ها
    # چند فاصله متوالی را به یک فاصله تبدیل می‌کند و فاصله‌های ابتدا و انتها را حذف می‌کند
    in_str = re.sub(r"\s+", " ", in_str).strip()
    # تبدیل اعداد فارسی و عربی
    for k, v in num_fa_en.items():
        in_str = in_str.replace(k, v)
    return in_str
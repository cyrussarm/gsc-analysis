import unicodedata
import re
import pandas as pd

def load_csv(filename):
    normal_names = {
    "Top pages": "page", "Clicks":"clicks",
    "Impressions":"impressions", "CTR":"ctr", "Position":"position",
    "Top queries":"query"}

    df = pd.read_csv(filename , encoding="utf-8-sig")
    df = df.rename(columns=normal_names)
    # آیا همه ستونهای ضروری در فایل داده ها حضور دارند؟
    required = {"clicks", "impressions", "position"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"ستون‌های ضروری نیستند: {missing}")
    if 'ctr' in df.columns:
        df['ctr'] = df['ctr'].str.rstrip("%").astype(float)/100
    else:
        df['ctr'] =  float("nan")
    return df

num_fa_en = {
    "۰":"0", "۱":"1", "۲":"2", "۳":"3", "۴":"4",
    "۵":"5", "۶":"6", "۷":"7", "۸":"8", "۹":"9",
    "٠":"0", "١":"1", "٢":"2", "٣":"3", "٤":"4",
    "٥":"5", "٦":"6", "٧":"7", "٨":"8", "٩":"9" }

def normalize_fa(in_str):
    if not isinstance(in_str,str):
        return in_str
    in_str = unicodedata.normalize("NFC", in_str)   
    in_str = in_str.replace("ك", "ک")
    in_str = in_str.replace("ي", "ی")
    in_str = in_str.replace("ـ", "")
    in_str = in_str.lower()  
    in_str = re.sub(r"\s+", " ", in_str).strip()  
    for k, v in num_fa_en.items():
        in_str = in_str.replace(k, v)   
    return in_str
import pandas as pd
from pathlib import Path

root_path = Path.cwd()
sample_path = root_path / 'data'/ 'sample'
sample_path_out = root_path / 'output'/ 'sample'
sample_path_out.mkdir(parents=True, exist_ok=True)

files = sample_path.rglob('*.csv')

normal_names = {
    "Top pages": "page", "Clicks":"clicks",
    "Impressions":"impressions", "CTR":"ctr", "Position":"position",
    "Top queries":"query"
}

for f in files:
    df = pd.read_csv(f , encoding="utf-8-sig")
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
       
    print(df.head())
    
    # df.to_csv(sample_path_out / f.name, index=False, encoding="utf-8-sig")
    




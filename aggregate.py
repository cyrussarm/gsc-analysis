import pandas as pd 

def aggregate(df,by):
    # اگر بای یک رشته باشد یک لیست یک تایی ازش میسازد در غیر این صورت از هر کدام یک لیست
    keys = [by] if isinstance(by, str) else list(by)    
    if df.empty:        
        return pd.DataFrame(columns=[*keys, "clicks", "impressions", "ctr", "position"])

    
    work = df.copy()    
    work["_position_weight"] = work["position"]*work["impressions"]
    
    result = work.groupby(keys, as_index=False, dropna=False).agg(
    clicks=("clicks", "sum"),
    impressions=("impressions", "sum"),
    _position_weight=("_position_weight", "sum"),
    )
    result["ctr"] = result["clicks"] / result["impressions"]
    result["position"] = result["_position_weight"] / result["impressions"]
    result = result.drop(columns="_position_weight")
    return result
 
    

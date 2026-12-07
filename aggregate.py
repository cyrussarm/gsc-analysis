import pandas as pd
import numpy as np


def aggregate(df, by):
    keys = [by] if isinstance(by, str) else list(by)

    if df.empty:
        return pd.DataFrame(
            columns=[*keys, "clicks", "impressions", "ctr", "position"]
        )

    work = df.copy()
    work["_position_weight"] = work["position"] * work["impressions"]

    result = work.groupby(
        keys, as_index=False, dropna=False
    ).agg(
        clicks=("clicks", "sum"),
        impressions=("impressions", "sum"),
        _position_weight=("_position_weight", "sum"),
    )

    impressions = result["impressions"].to_numpy(dtype=float)
    clicks = result["clicks"].to_numpy(dtype=float)
    position_weight = result["_position_weight"].to_numpy(dtype=float)

    result["ctr"] = np.divide(
        clicks,
        impressions,
        out=np.full(len(result), np.nan),
        where=impressions > 0,
    )

    result["position"] = np.divide(
        position_weight,
        impressions,
        out=np.full(len(result), np.nan),
        where=impressions > 0,
    )

    result = result.drop(columns="_position_weight")

    return result




from rtl_helper import rtl
from classify_intent_details import classify_intent_details
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

def plot_barh(df, label_col, value_col, title, path, n=15):
    fig, ax = plt.subplots(figsize=(9, 6))
    d = df.head(n).iloc[::-1]

    if d.empty:
        ax.text(0.5, 0.5, rtl("داده‌ای برای نمایش وجود ندارد"), ha="center", va="center", transform=ax.transAxes)
    else:
        ax.barh([rtl(x) for x in d[label_col]], d[value_col])

    ax.set_title(rtl(title))
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)

# رابطه بین رتبه و نرخ کلیک  
def plot_ctr_vs_position(q, path):
    fig, ax = plt.subplots(figsize=(9, 6))
    q_ = q[q["position"]<= 50]
    # برای هر نقطه در نمودار، اندازه‌اش را بر اساس ایمپرشن تعیین کن (تقسیم بر ۲۰) 
    # اما مطمئن شو اندازه هیچ نقطه‌ای کمتر از ۸ یا بیشتر از ۳۰۰ نباشد
    if not q_.empty:
        ax.scatter(q_["position"], q_["ctr"] * 100, s=np.clip(q_["impressions"] / 20, 8, 300), alpha=0.5)

    ax.set_xlabel(rtl("میانگین رتبه"))
    ax.set_ylabel(rtl("CTR (درصد)"))
    ax.set_title(rtl("رابطه رتبه و CTR؛ اندازه نقطه = نمایش"))
    ax.invert_xaxis()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)

def plot_intent(q,path):
    fig, ax = plt.subplots(figsize=(9, 6))
    classified = pd.DataFrame([classify_intent_details(x) for x in q["query"]])
    t = q.assign(intent=classified["intent"].values).groupby("intent", as_index=False)[["clicks", "impressions"]].sum()
    x = np.arange(len(t))
    if len(t):
        ax.bar(x - 0.2, t["impressions"], 0.4, label=rtl("نمایش"))
        ax.bar(x + 0.2, t["clicks"], 0.4, label=rtl("کلیک"))
        ax.set_xticks(x)
        ax.set_xticklabels([rtl(v) for v in t["intent"]])
        ax.legend()
    ax.set_title(rtl("نمایش و کلیک بر اساس قصد جست‌وجو"))
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)








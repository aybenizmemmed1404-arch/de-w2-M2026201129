import json
import sys
import time
import unicodedata
from pathlib import Path
import numpy as np
import pandas as pd

CITY_MAP = {
    "bakı": "Bakı",
    "baki": "Bakı",
    "baku": "Bakı",
    "gəncə": "Gəncə",
    "gence": "Gəncə",
    "ganja": "Gəncə",
    "sumqayıt": "Sumqayıt",
    "sumgait": "Sumqayıt",
    "lənkəran": "Lənkəran",
    "lankaran": "Lənkəran",
}

def norm_city(val):
    if pd.isna(val):
        return val
    s = unicodedata.normalize("NFC", str(val)).strip()
    return CITY_MAP.get(s.lower(), s)

def run_pandas(sid: int, ref_date: str = "2026-12-19"):
    t0 = time.perf_counter()
    with open(f"customers_{sid}.jsonl", "r", encoding="utf-8") as f:
        customers_raw = pd.DataFrame([json.loads(line) for line in f])
    orders_raw = pd.read_csv(f"orders_{sid}.csv")

    print("=== CUSTOMERS SHAPE & NULLS ===")
    print(customers_raw.shape)
    print(customers_raw.isna().sum())
    print("\n=== ORDERS SHAPE & NULLS ===")
    print(orders_raw.shape)
    print(orders_raw.isna().sum())

    logs = []
    c = customers_raw.copy()
    before = len(c)
    c = c.drop_duplicates(subset=["customer_id"], keep="first")
    logs.append(("dedup_customers", before, len(c), before - len(c), "Təkrarlanan customer_id sətirləri silindi"))
    c["city_clean"] = c["city"].apply(norm_city)

    o = orders_raw.copy()
    before = len(o)
    o = o.drop_duplicates()
    logs.append(("dedup_orders_exact", before, len(o), before - len(o), "Tam dublikat sifariş sətirləri silindi"))

    o["status_clean"] = o["status"].astype(str).str.strip().str.lower()
    o["order_date_dt"] = pd.to_datetime(o["order_date"], format="%d.%m.%Y", errors="coerce")
    o["amount_num"] = pd.to_numeric(o["amount"], errors="coerce")

    before = len(o)
    na_amt = int(o["amount_num"].isna().sum())
    o = o.dropna(subset=["amount_num"]).copy()
    logs.append(("drop_non_numeric_amount", before, len(o), na_amt, "Rəqəmə çevrilməyən amount (N/A) silindi"))

    before = len(o)
    neg_amt = int((o["amount_num"] < 0).sum())
    o = o[o["amount_num"] >= 0].copy()
    logs.append(("drop_negative_amount", before, len(o), neg_amt, "Mənfi məbləğli sətirlər silindi"))

    ref_dt = pd.Timestamp(ref_date)
    future_mask = o["order_date_dt"] > ref_dt
    future_cnt = int(future_mask.sum())
    before = len(o)
    o = o[~future_mask].copy()
    logs.append(("drop_future_dates", before, len(o), future_cnt, f"{ref_date} tarixindən sonrakı sifarişlər çıxarıldı"))

    merged = o.merge(c[["customer_id", "city_clean"]], on="customer_id", how="left", validate="m:1", indicator=True)
    unmatched_cnt = int((merged["_merge"] == "left_only").sum())
    matched = merged[merged["_merge"] == "both"].copy()
    logs.append(("drop_unmatched_orders", len(merged), len(matched), unmatched_cnt, "Müştəri cədvəlində tapılmayan sifarişlər çıxarıldı"))

    matched["year_month"] = matched["order_date_dt"].dt.to_period("M").astype(str)
    completed = matched[matched["status_clean"] == "completed"].copy()

    pivot_4a = completed.pivot_table(index="city_clean", columns="year_month", values="amount_num", aggfunc="sum", fill_value=0.0)
    ordered_dates = matched.sort_values(["customer_id", "order_date_dt", "order_id"]).groupby("customer_id")["order_date_dt"].apply(lambda s: s.drop_duplicates().nsmallest(2).tolist())
    diffs = [(d[1] - d[0]).days for d in ordered_dates if len(d) == 2]
    median_days_4b = float(np.median(diffs)) if diffs else np.nan
    top_4c = completed.groupby(["year_month", "city_clean"])["amount_num"].sum().reset_index(name="revenue").sort_values("revenue", ascending=False).iloc[0].to_dict()

    log_df = pd.DataFrame(logs, columns=["addım", "əvvəl_sətir", "sonra_sətir", "təsir_edən_sətir", "səbəb"])
    log_df.to_csv("cleaning_log.csv", index=False, encoding="utf-8")

    print("\n=== CLEANING LOG ===")
    print(log_df.to_string(index=False))
    print("\n=== 4(a) PIVOT (completed) ===")
    print(pivot_4a.round(2))
    print("\n=== 4(b) MEDIAN DAYS (1st -> 2nd order) ===", median_days_4b)
    print("=== 4(c) TOP MONTH & CITY ===", top_4c)
    print(f"\nPandas elapsed: {time.perf_counter() - t0:.4f}s")

if __name__ == "__main__":
    run_pandas(int(sys.argv[1]))

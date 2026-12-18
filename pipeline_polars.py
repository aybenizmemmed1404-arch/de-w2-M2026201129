import statistics
import time
import polars as pl

CITY_MAP = {
    "bakı": "Bakı", "baki": "Bakı", "baku": "Bakı",
    "gəncə": "Gəncə", "gence": "Gəncə", "ganja": "Gəncə",
    "sumqayıt": "Sumqayıt", "sumgait": "Sumqayıt",
    "lənkəran": "Lənkəran", "lankaran": "Lənkəran",
}

def build_lazy(sid: int, ref_date: str = "2026-12-19") -> pl.LazyFrame:
    customers = (
        pl.scan_ndjson(f"customers_{sid}.jsonl", ignore_errors=True)
        .with_columns(
            pl.col("city").cast(pl.Utf8).str.strip_chars().str.to_lowercase()
            .replace(CITY_MAP).alias("city_clean")
        )
        .unique(subset=["customer_id"], keep="first", maintain_order=True)
        .select(["customer_id", "city_clean"])
    )

    orders = (
        pl.scan_csv(
            f"orders_{sid}.csv",
            null_values=["N/A", "na", ""],
            infer_schema_length=10000,
            ignore_errors=True,
        )
        .unique(maintain_order=True)
        .with_columns([
            pl.col("status").cast(pl.Utf8).str.strip_chars().str.to_lowercase().alias("status_clean"),
            pl.col("order_date").cast(pl.Utf8).str.strptime(pl.Date, format="%d.%m.%Y", strict=False).alias("order_date_dt"),
            pl.col("amount").cast(pl.Float64, strict=False).alias("amount_num"),
        ])
        .filter(
            pl.col("amount_num").is_not_null()
            & (pl.col("amount_num") >= 0)
            & pl.col("order_date_dt").is_not_null()
            & (pl.col("order_date_dt") <= pl.lit(ref_date).str.strptime(pl.Date, format="%Y-%m-%d"))
            & (pl.col("status_clean") == "completed")
        )
    )

    return (
        orders.join(customers, on="customer_id", how="inner")
        .with_columns(pl.col("order_date_dt").dt.strftime("%Y-%m").alias("year_month"))
        .group_by(["city_clean", "year_month"])
        .agg(pl.col("amount_num").sum().alias("revenue"))
        .sort(["city_clean", "year_month"])
    )

if __name__ == "__main__":
    sid = 2026201129
    lf = build_lazy(sid)
    print("=== POLARS EXPLAIN (OPTIMIZED) ===")
    print(lf.explain(optimized=True))

    times = []
    out = None
    for i in range(3):
        t0 = time.perf_counter()
        out = lf.collect()
        dt = time.perf_counter() - t0
        times.append(dt)
        print(f"Run {i+1}: {dt:.4f}s")

    print(f"Polars mean (3 runs): {statistics.mean(times):.4f}s")
    print(out.pivot(index="city_clean", on="year_month", values="revenue").fill_null(0.0))

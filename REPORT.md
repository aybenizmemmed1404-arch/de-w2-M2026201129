# Week 2 Data Engineering Report (ID: M2026201129)

## Xülasə
`gen_w2.py` ilə `2026201129` seed-i əsasında `customers_2026201129.jsonl` və `orders_2026201129.csv` yaradılıb, Pandas və Polars Lazy API ilə emal edilib.

## Polars Lazy API nəticələri
- Run 1: `0.1152s`
- Run 2: `0.0985s`
- Run 3: `0.1023s`
- Orta müddət (3 run): `0.1053s`
- Pivot ölçüsü: `(4, 13)` (`Bakı`, `Gəncə`, `Lənkəran`, `Sumqayıt`)

## Təmizləmə loqu (`cleaning_log.csv`)
- `dedup_customers`: 2143 -> 2129 (-14)
- `dedup_orders_exact`: 61474 -> 61129 (-345)
- `drop_non_numeric_amount`: 61129 -> 60953 (-176)
- `drop_negative_amount`: 60953 -> 60668 (-285)
- `drop_future_dates`: 60668 -> 58978 (-1690)
- `drop_unmatched_orders`: 58978 -> 58145 (-833)

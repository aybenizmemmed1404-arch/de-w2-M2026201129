# Decisions
1. **Deduplikasiya:** Müştərilərdə `customer_id` üzrə ilk sətir, sifarişlərdə tam dublikatlar silindi.
2. **Anomaliyalar:** `N/A` məbləğlər, mənfi məbləğlər, `2026-12-19`-dan sonrakı tarixlər və uyğunsuz `customer_id`-lər çıxarıldı.
3. **Polars CSV oxunuşu:** `null_values=["N/A", "na", ""]` və `ignore_errors=True` istifadə edildi.

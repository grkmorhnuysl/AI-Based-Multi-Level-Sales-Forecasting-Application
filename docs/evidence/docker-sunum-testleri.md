# Docker ve Chrome test kayıtları · 20 Aralık 2026

İlk Docker çalıştırmasından backend ve servis durumları, ardından mobil senaryo düzeltmesi sonrası tam Chrome koşusu.

```text
159 passed, 1 warning in 20.26s
Container bitirme-sunum-check-db-1 Healthy
Container bitirme-sunum-check-api-1 Healthy
Container bitirme-sunum-check-frontend-1 Healthy
Container bitirme-sunum-check-worker-1 Healthy
{"status":"ready"}

Running 23 tests using 1 worker

[1/23] [public] › tests\account-preview.spec.ts:3:1 › new account can compare two scenarios and switch from units to revenue
[2/23] [public] › tests\lab-live.spec.ts:3:1 › synthetic preview opens saved history and reuses the same dataset
[3/23] [authenticated] › tests\automl-live.spec.ts:4:1 › long demo compares five years and keeps the final year separate
[4/23] [authenticated] › tests\automl-live.spec.ts:22:1 › upload, compare, forecast, reopen and monitor an AutoML run
[5/23] [authenticated] › tests\automl-rollback.spec.ts:5:1 › manual experiment preserves the active model until explicit activation and supports rollback
[6/23] [authenticated] › tests\automl-ui.spec.ts:13:1 › a saved forecast opens manual training for the same series
[7/23] [authenticated] › tests\automl-ui.spec.ts:36:1 › manual training submits the chosen parameter and hides unavailable algorithms from selection
[8/23] [authenticated] › tests\automl-ui.spec.ts:54:1 › comparison distinguishes winner and fallback, keeps missing scores last and filters failures
[9/23] [authenticated] › tests\company-flow.spec.ts:10:1 › UC-01–UC-11 walkthrough against the live API
[10/23] [authenticated] › tests\company-flow.spec.ts:189:1 › keyboard navigation and narrow upload layout
[11/23] [authenticated] › tests\day21-flow.spec.ts:3:1 › updates month-end revenue from a ready dataset and an uploaded baseline
[12/23] [authenticated] › tests\forecast-growth.spec.ts:12:3 › forecast growth with full fiscal year
[13/23] [authenticated] › tests\forecast-growth.spec.ts:12:3 › forecast growth with zero denominator
[14/23] [authenticated] › tests\forecast-growth.spec.ts:12:3 › forecast growth with partial month
[15/23] [authenticated] › tests\month-explorer.spec.ts:3:1 › opens a real demo run and explores individual months and validation years
[16/23] [authenticated] › tests\presentation-live.spec.ts:3:1 › presentation follows the live demo through evaluation and forecast
[17/23] [authenticated] › tests\presentation.spec.ts:11:1 › guided notes highlight controls, persist, and leave form selections intact
[18/23] [authenticated] › tests\presentation.spec.ts:26:1 › tour supports keys, direct steps and returning to the live page
[19/23] [authenticated] › tests\presentation.spec.ts:45:1 › small screen, all slides and closed details
[20/23] [authenticated] › tests\run-polling.spec.ts:6:1 › saved forecasts distinguish a gateway outage from an empty list
[21/23] [authenticated] › tests\run-polling.spec.ts:31:3 › training stops polling when the run is Completed
[22/23] [authenticated] › tests\run-polling.spec.ts:31:3 › forecast stops polling when the run is Failed
[23/23] [authenticated] › tests\run-polling.spec.ts:47:1 › leaving a pending run cancels its next poll
  23 passed (49.9s)
```

## Asıl veritabanı · salt okunur sorgu

```text
BEGIN
 datasets |  sales  | models | completed | points
----------+---------+--------+-----------+--------
        7 | 1042591 |     34 |        29 |    348
(1 row)

 linked_forecasts | readable_points
------------------+-----------------
               29 |             348
(1 row)

ROLLBACK
```

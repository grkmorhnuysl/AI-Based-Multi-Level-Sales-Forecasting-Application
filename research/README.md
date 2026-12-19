# Yedinci gün deneyleri

Bu altı komut uygulama sunucusundan bağımsız çalışır. Yollar depo köküne göredir. Girdi sırası, seçenekler ve ölçümler için [deney günlüğünü](../docs/evidence/aylik-ciro-guncellemesi.md) açın. Bağımlılıkları ortak olan diğer deneyler scripts altında birlikte kaldı.

- [day_seven_apply_conditional_shares.py](day_seven/day_seven_apply_conditional_shares.py) — Transfer a selection-chosen product-share adjustment onto the calibrated forecast.
- [day_seven_group_share_selection.py](day_seven/day_seven_group_share_selection.py) — Select demand-share corrections by volume and first-week activity.
- [day_seven_low_probability.py](day_seven/day_seven_low_probability.py) — Use sale probabilities to limit overprediction of products likely to stay inactive.
- [day_seven_product_effect.py](day_seven/day_seven_product_effect.py) — Estimate persistent product effects from closed-month forecast residuals.
- [day_seven_service_revenue.py](day_seven/day_seven_service_revenue.py) — Forecast manual and postage line items from the rest of the order book.
- [day_seven_uncertainty_calibration.py](day_seven/day_seven_uncertainty_calibration.py) — Calibrate uncertainty-scaled day-seven forecasts using closed months.

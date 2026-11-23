# D04 — Basit aday karşılaştırması

23 Kasım 2026. Araştırma backtest'i sekiz sabit yöntem kullanıyor: naive,
seasonal naive, median-12, %50/%50 ve %25/%75 seasonal/median karışımları,
son 3/6 ay ortalamaları ve mevcut TSB. Seasonal naive ile karşılaştırma
eşleşen satırlarda yapılır. Rapor MAE, RMSE, WAPE ve bias ile seri ve
ufuk kırılımlarını ve origin toplam hatasını içerir.

Sentetik sabit seride sekiz aday da aynı 12 satırı skorladı ve beklenen
sıfır hatayı verdi. Backend paketinde 69 test geçti. PostgreSQL bağlantısı
gerektiren 22 test atlandı. Değişen Python dosyalarında Ruff geçti.

Gerçek veri aday sıralaması, segment seçimi ve kalibrasyon açık.

`validation_policy` isteğe bağlı bir fold alanıdır. Örnek anahtarlar
`incumbent: "seasonal_naive"`, `min_mae_gain: 0.05`, `max_wape: 30`
ve `max_absolute_bias: 10`. Bu değerler yalnız ürün/yıllık validation
örneğidir. Aday tüm sayısal kontrolleri geçmezse yürürlükteki yöntem
seçilir. Bu seçim bir yayın kararı değildir. Gerçek doğrulama ve segment
toleranslarının yayın kapısına bağlanması açık.

23 Kasım ikinci oturumu. `compare_scope_candidates` aynı fold üzerinde
seasonal naive'a karşı şirket/ülke için sabit katsayılı sönümlü Holt ve
ürün için SBA ile mevcut TSB'yi skorlar. Yeni katsayı taraması yapılmadı.

`fold.json` içinde isteğe bağlı `later_comparison` nesnesine sonraki
`fit` ve `scoring` pencereleri, ayrıca `minimum_entities` verilebilir.
CLI hacim/seyreklik segmentlerini ilk eğitimde sabitler. Validation'da
global ve segment yöntemleri ile [0.5, 1.5] aralığında tek ölçek öğrenilir.
Küçük segment global yöntemi kullanır. Sonraki sonuçlarda yöntem ve ölçek
ayarlanmaz. Sentetik testte zaman ayrımı, küçük segment fallback'i ve
çarpan sınırı doğrulandı. Gerçek aday karşılaştırması açık.

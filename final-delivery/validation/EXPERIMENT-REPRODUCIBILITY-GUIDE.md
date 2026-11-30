# Deney ve final denetimi tekrar üretimi

Deep verify ile kaynak hash'leri karşılaştırılır. Kısmi ve özel arşivler manifestteki erişim türüne göre temin edilir. Tarihsel araştırma tamamen korunur. Özgün araştırmayı tekrar koşma komutları ayrı kılavuzdadır. Görülmüş holdout'lara yeni makbuz yazmadan bu denetim için salt okunur doğrulamayı kullanın. [Veri kurulumu](../../docs/reproducibility/data-sources.md) · [Araştırma kayıtları](../../docs/reproducibility/research-replay.md)

## Salt okunur final doğrulaması

1. Depoyu ve ekibin yerel korunan araştırma paketini hazır edin. Paket, özgün proje köküne göre aynı göreli dosya düzenini korumalıdır.
2. Finalizasyon öncesi Iowa denetiminin `audit.py`, `results.json` ve `product-context.json` kayıtları özel araştırma paketinde bulunmalı. Denetim betikleri plan, mühür veya veri dosyalarını açıp kaydeden resmî araştırma değerlendirme komutunu çağırmaz.
3. Python 3.12, NumPy ve pandas ile `tools/science_evidence.py <kanıt-kökü> <yeni-çıktı.json>` çalıştırın. Girdileri SHA-256 açısından denetler ve eski yayınlanmış metriklerle karşılaştırır. Var olan çıktı yolunu seçmeyin.
4. `tools/integrity.py <kanıt-kökü> <başlangıç.json>` ile izlenen kapsamı kaydedin. Son koşuya `--compare <başlangıç.json>` verin. Her iki koşu özgün dosyaları sadece okur.

## Performans tekrar koşusu

`tools/multiyear_input.py <kaynak-kökü> <yeni-zip> <yeni-makbuz.json>` yalnız 2019 ve 2020 ham satırlarını doğrular ve yedi gerekli alana yansıtır. Yeni test DB'sinde `ENABLE_IOWA=1` ile API'yi açın. `tools/multiyear_check.py <localhost-portu> <zip> <makbuz.json> <development-source.json> <yeni-sonuç.json>` aktarımı ve aylık hedefleri denetler. Tarihsel `development-source.json` dosyası önceki `iowa-long-history` kayıtlarındadır. Yazımlar geçici DB ile sınırlıdır. Bu yol model eğitmez.

[Nihai bilimsel doğrulama](FINAL-SCIENTIFIC-VALIDATION.md) · [Performans raporu](FINAL-PERFORMANCE-REPORT.md)

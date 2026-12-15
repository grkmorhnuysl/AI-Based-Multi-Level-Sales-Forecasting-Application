# AutoML v1 doğrulama kaydı

## 16 Aralık 2026 · GitHub kopyasındaki tekrar

GitHub main dalından b99ffe4 sürümü yeni dizine klonlandı. Önce eski 18 Chrome testi geçti. Uzun demo ve kontrol betiği düzeltmeleri bu kopyaya uygulandı. Temiz ortamda PostgreSQL ile 151 backend testi, 6 sözleşme testi ve Chrome'da 19 test geçti. Ruff kod ve biçim denetimi 93 Python dosyasında başarılı oldu. TestClient bağımlılığı için bir kullanım dışı kalma uyarısı var. Önceki yerel 156 sayısı çalışma ağacındaki ek açık sipariş testlerini de içerir.

Yeni hazır demo, 2016–2023 arasında 96 sentetik ay ve üç ürün içerir. Otomatik modda 2018–2022 doğrulama yıllarıdır. 2023 seçimden sonra değerlendirilir. Tarayıcı testi seçim bitişini, ayrılan yılın başlangıcını ve 12 aylık hata bandını doğrular. Kısa şirket demosu değişmedi.

## 15 Aralık 2026 · İlk çalışma ağacı

15 Aralık 2026 · Araştırma temel sürümü 40968d4. Aşağıdaki ölçümler yerel çalışma ağacındadır. GitHub'a gönderim yapılmadı.

## Sistem doğrulaması

| Kontrol | Sonuç |
|---|---|
| PostgreSQL 16, FastAPI, worker, kuyruk, model dosyası ve backend | 156 test geçti. TestClient için bir bağımlılık kullanım dışı kalma uyarısı |
| AutoML motoru | 9 test geçti. 20 adayın tamamı aynı seyrek ürün serisinde kapsamlı modda çalıştı |
| TypeScript ve Vite | Docker frontend aşamasında npm ci ve npm run build başarılı |
| Chrome ve Playwright | 18 test geçti. Son temiz Docker kurulumunda 45,7 saniye. Paket hem canlı hem taklit API testleri içeriyor |
| Kurulum | Uygulama dosyaları ve depodaki küçük örnekler ayrı dizine kopyalandı. Yerel model, büyük veri, node_modules veya sanal ortam taşınmadı. Yeni Compose projesi ve boş volume'larla kurulum betiği çalıştı |
| UCI hazırlama | Yerel arşivden geçici dizinde Excel ve CSV doğrulandı. İkinci çalıştırma sağlam çıktıyı kullandı. Uzak sunucudan sıfırdan indirme bu testte yapılmadı |

Tarayıcıda 96 aylık artan sentetik CSV ve JSON yüklendi. Veri profili açıldı, otomatik eğitim başladı, sıralanabilir karşılaştırma görüntülendi. Beş başlangıçta drift seçildi. Son 12 ay ayrılmıştı. Tahmin açıldı, listeden yeniden görüntülendi. Üç yeni yüksek satış ayı eklenen aynı kaynakta izleme, yeniden eğitim önerdi. Ayrı testte manuel SES etkinleştirildi ve önceki sürüme dönüldü. Bu doğrusal örnek bir işlev testidir.

[Motor testleri](../backend/tests/test_automl_engine.py) her kesimden sonraki satış ve adetleri değiştirerek aynı 12 tahminin üretildiğini kontrol eder. Ayrılmış blok değişince öneri değişmez. Sıfır payda, dönem boşluğu, uyumsuz algoritma, aday hatası ve yeniden başlama da sınanır. [Veritabanı testleri](../backend/tests/test_automl_store.py) aynı isteğin tekrarını, süresi dolan işi, elle seçimi, bozuk dosyayı ve geri dönüşü sınar. [İzleme testi](../backend/tests/test_automl_monitor.py) farklı kaynağı ve geçmiş düzeltmesini reddeder, eksik ayı düşer. Canlı testler [uçtan uca akışı](../frontend/tests/automl-live.spec.ts) ve [geri dönüşü](../frontend/tests/automl-rollback.spec.ts) kapsar.

## Gerçek veri

Online Retail II, 1.041.670 geçerli satır, 4.916 ürün, 5.878 müşteri, 43 ülke. Kanonik SHA-256 değeri `417bf65ca7dd5db6b53e7360de3ac6890a9c1aa8dddeb13e731fa698296c6deb`. Ayrı Docker kurulumunda dosya HTTP ile yüklendi. İlk denemede kontrol noktası SQL biçimlendirme hatası yaşandı. Süslü parantez kaçışı düzeltildikten sonra yeniden derleme ve eğitim başarılı oldu.

Aralık 2009–Kasım 2010 eğitim, Aralık 2010–Kasım 2011 tek doğrulama. Aralık 2011 kısmi. Son eğitim 24 tam ay, gelecek Aralık 2011–Kasım 2012. Dört işte de 12 kayıt üretildi. Hiçbirinde başarısız aday yoktu.

| Tek seri | Aday | En düşük WAPE | Korunan mevsimsel naif WAPE |
|---|---:|---|---:|
| Şirket | 11 | seasonal_naive %11,46 | %11,46 |
| United Kingdom | 11 | seasonal_naive %12,69 | %12,69 |
| Ürün 85123A | 12 | quantity_price %43,21 | %44,01 |
| Müşteri 17850 | 14 | naive %100,00 | %387,46 |

Tek başlangıçta güvenilir yeni öneri yoktur. Ürün ve müşteri sonuçları hata sınırını açıkça aşar. Referansın korunması onun güvenilir olduğunu kanıtlamaz. Bu kimlikler sadece entegrasyon örnekleridir. Tarihsel havuzlanmış ülke, ürün veya müşteri yüzdeleriyle doğrudan kıyas yapılamaz. Yeni, bağımsız performans sonucu yoktur.

## Araştırma çapraz kontrolü

CER-PHASE-36 own tahminleri ve CER-RIVAL-33 gerçekleşmeleri kayıtlı NPZ dosyalarından yeniden puanlandı. Her başlangıç 194 × 12, 29 örtüşen başlangıç, 52.938 ölçülebilir hücre. Ortalama WAPE %31,99245, toplam bias −%11,20093, MAE 4.886,05 USD ve RMSE 12.822,71 USD. local için ortalama %32,12661. own, WAPE açısından 28, Brier açısından 29 başlangıçta daha iyi ve iki ölçü birlikte 28 başlangıçta iyileşti. Orijinal model yeniden eğitilmedi. Bu hesap GBP uygulaması için terfi kanıtı değildir. [Önceki araştırma kaydı](ASTRA_PHASE36_RESULTS.md).

Bu çalışma uzun süreli canlı izleme, eşzamanlı yüksek yük, bağımsız pazar genellemesi, kapsama garantili olasılıksal tahmin veya bütün ürün kataloğunun D01 kabulünü doğrulamaz.

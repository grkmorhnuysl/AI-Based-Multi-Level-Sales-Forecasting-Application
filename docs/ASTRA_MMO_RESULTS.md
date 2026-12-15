# Birleşik Krallık ilk satış verisi ve deneyleri · 14 Aralık 2026

[MMO yayını](https://www.gov.uk/government/statistics/ad-hoc-statistical-release-of-effort-and-landings-data-uk-2012-to-2025) ve [sözlük](https://assets.publishing.service.gov.uk/media/6b192ef7b9d0604554dc727a/Data_dictionary__Ad-hoc_Statistical_Release_of_Effort_and_Landings_data_2012-2025.csv). Contains public sector information licensed under the Open Government Licence v3.0.

## UK-MMO-01

[Kaynaklar ve SHA-256](contracts/uk-mmo-sources.json) · [veri protokolü](ASTRA_MMO_PROTOCOL.md). Yerel data/raw/uk-mmo altında üç ana CSV, sözlük ve ayrı 2020–24 ODS arşivi bulunur. ODS çakışır, modelde kullanılmadı. 2012–2025 boyunca 168 takvim ayı mevcut. Ay karaya çıkarma ayıdır. Tür kodu bazında nominal GBP ilk satış değeri ve tonaj vardır. Revize edilmiş tarihsel kesit gerçek zamanlı veri sürümlerini garanti etmez. Mağaza, müşteri ve perakende SKU davranışı bu deneyle doğrulanamaz.

Gelecek geliştirmelerde yalnız development/monthly_2012_2023.csv kullan. 2.488.422 satırdan 267 kod ve 17.594 gözlenen tür-ay. 9 negatif ve 15.205 sıfır ham tutar korundu. Birleşik negatif hücre yok. Kayıtsız tür-ay CSV'de bulunmaz. Değerlendirmede kayıtlı değer toplamı sıfır kabul edildi. Bu varsayım raporlama açığını gerçek sıfırdan kesin ayıramaz. source_rows gözlem sayısını taşır. Panel SHA-256 554780080911b6299e002949f26a57dca41118b196169bfdf27dad167bf99292.

**2024 kullanıldı. 2025 kapalı.** Ham 2020–25 dosyasında iki yıl birlikte yer alır. Ayrım okuyucuda uygulanır. audit.json içindeki closed ve kaynak sözleşmesindeki reserved_validation ilk hazırlık aşamasını gösterir. Güncel durum için docs/contracts/seen-periods-v2.json geçerlidir.

## UK-MMO-02 ve UK-MMO-03

[Geliştirme planı](ASTRA_MMO_MODEL_PROTOCOL.md) · [doğrulama kilidi](ASTRA_MMO_LOCK.md). Ocak 2012 kaydı ve ilk yıl ≥6 pozitif ay ile 114 tür sabitlendi. Her Ocak tek başlangıçtan 12 ay. Eşit ağırlıklı üç yıllık aynı ay medyanı ve ortak Tweedie XGBoost. Referans geçen yıl aynı ay. WAPE geliştirmede sekiz yılın aritmetik ortalaması, bias ve parasal hatalar tüm hücreler üzerinden.

| Dönem | Model | WAPE % | Bias % | MAE £ | RMSE £ |
|---|---|---:|---:|---:|---:|
| 2016–23 | Mevsimsel | 28,55 | −4,11 | 201.679 | 1.254.876 |
| 2016–23 | Karma | 26,62 | −5,27 | 187.982 | 1.178.991 |
| 2024 | Mevsimsel | 20,90 | −4,84 | 175.370 | 1.342.061 |
| 2024 | Karma | 20,21 | −8,75 | 169.632 | 1.368.378 |

Geliştirmede MAE %6,79 düştü. 7/8 WAPE geçişi, standart sapma 5,53 puan, en kötü 2020 %39,78. Dört yılda mutlak bias %10 üzerinde. Medyan tek başına %28,55, ciro modeli %27,70, miktar ve fiyat eklenince %28,08. Karma modelin kazancını tek başına bu özelliklere atfedemeyiz. İki modelin bir başlangıçta eğitim ve tahmini yaklaşık 0,47–1,33 saniye.

2024 kapsamı kayıtlı cironun %99,08'i. 1.368 hücrenin 254'ünde kayıt yok. MAE kazancı %3,27 ile %5 eşiğinin altında, RMSE arttı. Üst %20 MAE değişimi −%3,21, ilk on hariç −%0,79. Seyrek 20 türde 30.749 £ → 47.993 £ (+%56,08). 1–3, 4–6 ve 7–12. ay WAPE sırasıyla referansta %21,61 / %17,71 / %21,46 ve adayda %17,88 / %15,84 / %22,51. Adayın kazancı ikinci yarıya taşınmadı.

2.000 eşleşmiş tür yolu örneklemesinde WAPE farkının %95 aralığı geliştirmede [−2,78, −0,87], doğrulamada [−2,19, +1,36] puan. Ortak piyasa şokları ve yeni yıllardaki belirsizlik kapsanmaz. Aday elendi. 2024 ile yeniden ayar yapma. 2025 tutarları açılmadı. Bu sonuç D01 kapsamında perakende yayın onayı sağlamaz.

## Yeniden üretim

Proje kökünde backend sanal ortamındaki Python ile sırayla çalıştır. fetch_uk_mmo yalnız eksik dosyaları indirir, mevcut beş dosyanın özetlerini denetler. score önceki sonuçla uyuşmazsa durur. verify bağımsız pandas hesabıyla aynı tahminleri kontrol eder.

    python scripts/fetch_uk_mmo.py
    python scripts/astra_mmo_data.py
    python scripts/astra_mmo.py
    python scripts/astra_mmo_lock.py score
    python scripts/astra_mmo_verify.py

Yerel çıktı artifacts/evaluations/astra/uk-mmo/62e68ecd5efe6a74/validation2024. İlk raporlama hatası a18655b137ae96de sayılmadı. Yeni kurulumda mühür yoksa score öncesi astra_mmo_lock.py seal gerekir. Tekrar üretmek dönemi bağımsız yapmaz. Orijinal seal.json SHA-256 b30019b25013220c48b14ad62376ed11bba8ad910ae8ba04871eb54d9630dcd4 ve issue.npz SHA-256 9b6789e89c782027ce5b4ee239f5b0642d9c83335672d2ae3fba3e0cf96dc616.

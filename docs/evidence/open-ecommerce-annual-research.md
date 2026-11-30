# Açık alışveriş panelinde ayrılmış 12 aylık ürün ve müşteri deneyi

**29 Kasım 2026 · Open e-commerce 1.0 · USD · Çevrimdışı dış karşılaştırma**

Harvard Dataverse’de yayımlanan, onamla toplanmış Amazon satın alma panelinin `amazon-purchases.csv` dosyası kullanıldı. Kaynak sürümü 1.0, lisans CC0 1.0, dosya kimliği `7616235`. SHA-256 `6efb098a6e01a9acb6e215402a450f4a848ed1b102ca016f9be6c4f03c585e1e`. Ürün ASIN/ISBN, müşteri rastgele katılımcı kimliğidir. Ölçülen miktar paneldeki USD harcamasıdır. Bu karşılaştırma Online Retail II perakendecisinin GBP cirosu ve projenin D01 üretim protokolünden ayrı yürütüldü. [Kaynak arşivi](https://doi.org/10.7910/DVN/YGLYDY) · [Veri makalesi](https://pmc.ncbi.nlm.nih.gov/articles/PMC11091104/) · [D01 üretim protokolü](../decisions/D01-evaluation-policy.md)

## Önceden belirlenen dönemler ve model seçimi

- Eğitim Ocak 2018–Ekim 2020. Doğrulama Kasım 2020–Ekim 2021. Test Kasım 2021–Ekim 2022. Kaynak yayın Kasım 2022’de başlayan veri toplama nedeniyle Ekim 2022’yi güvenli son ay olarak kullanıyor. [Panel kapsamının belgelendiği çalışma](https://doi.org/10.1371/journal.pone.0336571)
- Seri uygunluğu Ekim 2020 sonunda sabitlendi. İlk gözlemden itibaren en az 12 kapsanan ay ve bunlardan en az altısında pozitif harcama gerekli. Fiyat ve miktar pozitif olmalı. Kimliği eksik satır sadece ilgili kapsamdan çıkarıldı. Veri satırı başına fiyat × miktar dört ondalık USD sabit duyarlığıyla toplandı. Anket veya demografi dosyası kullanılmadı. Yıl sonundaki gerçekleşmelere göre katılımcı seçilmedi. Panelin katılımcı bazında dışarıdan denetlenmiş eksiksiz işlem kapsamı bilinmiyor.
- Dört sabit aday seasonal naive, aktif medyan, geçmiş iki sezondaki değerleri seviyeye göre ayarlayan analog ve havuzlanmış analog medyan regresyonu. Öğrenen aday son yıllardaki karşılık gelen ayları ve daha yakın gerçekleşen düzeyi girdi alır. Eğitim etiketleri eğitimin son ayından ileriye geçmez. Seçim koşulu seasonal naive’a göre en az %5 göreli MAE kazanımı ve RMSE’de kötüleşmeme. %25 WAPE ayrıca sonuçta kontrol edildi. [Ön kayıt sözleşmesi](../contracts/open-ecommerce-annual-research.json)
- Önce doğrulama fiyat ve miktarları Ekim 2021’e kadar ayrıştırıldı. Ürün ve müşteri adayları seçildi. Kasım 2021–Ekim 2022 tahminleri tek başlangıçtan, kapanan aylarla güncellenmeden üretildi. İki kapsamın seçim, tahmin ve kod hash’leri tek kilide bağlandı. Ayrı test süreci kilidi doğrulayıp test aralığını bir kez açtı. Ham tahmin ve katılımcı kimlikleri Git’e eklenmedi.

## Doğrulama seçimi

Geliştirmede 12.048 ürün ve 4.238 müşteri uygun. Bunlar gözlenen geliştirme harcamasının üründe %20,03, müşteride %98,82’sini karşılıyordu. Seçilen yöntem her iki kapsamda analog medyan regresyonu oldu.

| Kapsam | Yöntem | 12 ay WAPE % | MAE USD | RMSE USD | Bias % |
| --- | --- | ---: | ---: | ---: | ---: |
| Ürün | Seasonal naive | 140,91 | 12,87 | 67,07 | +27,45 |
| Ürün | Aktif medyan | 98,57 | 9,00 | 53,46 | −26,85 |
| Ürün | Seviyeye göre ayarlı analog | 113,60 | 10,37 | 55,15 | −3,75 |
| Ürün | Seçilen analog medyan regresyonu | 88,70 | 8,10 | 52,27 | −77,87 |
| Müşteri | Seasonal naive | 85,87 | 176,33 | 352,76 | −17,33 |
| Müşteri | Aktif medyan | 68,68 | 141,04 | 295,97 | −34,71 |
| Müşteri | Seviyeye göre ayarlı analog | 69,77 | 143,26 | 297,13 | −32,00 |
| Müşteri | Seçilen analog medyan regresyonu | 67,06 | 137,71 | 290,21 | −31,62 |

Seçim SHA-256 `3e3ee96dba1208526ab912cd182e49c6831e02091c1b33b0880c6d7f8af24a3e`. Üründe yüksek negatif sapma, WAPE kazanımının toplam planlama doğruluğuyla aynı anlama gelmediğini gösteriyor. Hiçbir doğrulama adayı %25 WAPE’yi karşılamadı.

## Ayrılmış test sonucu

6 ve 12 aylık sayılar aynı sabit başlangıçtan üretilen tahminlerin ilk altı ve tüm on iki ayıdır. Üründe 144.576, müşteride 50.856 seri-ay satırı 12 aylık skora girdi.

| Kapsam | Yöntem | Ufuk | WAPE % | MAE USD | RMSE USD | Bias % |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Ürün | Seasonal naive | 6 | 156,75 | 11,19 | 96,10 | +42,11 |
| Ürün | Seçilen analog medyan regresyonu | 6 | 91,73 | 6,55 | 28,80 | −80,30 |
| Ürün | Seasonal naive | 12 | 150,96 | 10,20 | 85,80 | +35,13 |
| Ürün | Seçilen analog medyan regresyonu | 12 | **92,76** | 6,27 | 28,12 | −80,34 |
| Müşteri | Seasonal naive | 6 | 89,06 | 183,45 | 373,74 | +4,39 |
| Müşteri | Seçilen analog medyan regresyonu | 6 | 64,95 | 133,79 | 283,29 | −19,87 |
| Müşteri | Seasonal naive | 12 | 88,21 | 181,38 | 367,17 | −0,13 |
| Müşteri | Seçilen analog medyan regresyonu | 12 | **66,83** | 137,41 | 284,09 | −17,94 |

Testte iki kapsamda da WAPE, MAE ve RMSE düştü. %25 hedefi iki kapsamda da açık. Ürün tahmini toplam harcamayı yaklaşık %80 eksik verdi. Ürün kohortu testte ilgili kimliği olan harcamanın %8,80’ini karşıladı. Harcamanın %73,60’ı Ekim 2020 bitimine kadar görülmemiş ürünlerden ve %17,60’ı yetersiz geçmişi olan ürünlerden geldi. Müşteri kohortu test harcamasının %94,19’unu karşıladı. Bu kapsama farkı, iki kapsamın WAPE’sini bütün panelin performansı olarak yorumlamayı sınırlar. Online Retail II’ye ait 2.403 ürün ve 395 müşteri değerlendirmesi kendi verisinde duruyor.

## Sızıntı kontrolü ve yeniden üretim

Doğrulama fiyatı ve miktarını ayrıştıran kod, Ekim 2021 sonrasını atlar. Mühür tahmin matrisini, doğrulama raporunu, veri kaynağını, protokolü ve kod/bağımlılık hash’lerini bağlar. Birim testlerde uygunsuz test alanları doğrulamayı etkilemedi, değiştirilen doğrulama dosyası test açılmadan reddedildi ve aynı test ikinci kez açılamadı. Test bitiminde bu dönem görülmüş dönemler kaydına işlendi. [Çalıştırıcı](../../backend/app/open_ecommerce_research.py) · [Kesim ve kilit testleri](../../backend/tests/test_open_ecommerce_research.py) · [Görülmüş dönemler](../contracts/seen-periods-v2.json)

PostgreSQL 16.16 ile 151 backend testi, canlı FastAPI, worker ve React ile 9 Chrome testi geçti. Ruff kontrolleri geçti. RAD ve SDD’deki dört kapsam, GBP çıktıları, varsayılan model ve API sözleşmeleri bu dış araştırma kapsamında korundu. Yeni model yayınlanmadı. [RAD ve SDD izlenebilirliği](rad-sdd-izlenebilirlik.md)

Orijinal koşu `artifacts/evaluations/open-ecommerce-annual-v1` altında. `test.json` SHA-256 `1fa17668655b8cbb88ea6447d060e868d9903e94f08f06293b406b92715df4ac`. Doğrulama, seçim, mühürlü tahminler, test makbuzları, kullanılan plan ve test öncesi dönem kaydı aynı dizinde. Bu dönem yeni model seçimi için bağımsız test olarak tekrar açılamaz.

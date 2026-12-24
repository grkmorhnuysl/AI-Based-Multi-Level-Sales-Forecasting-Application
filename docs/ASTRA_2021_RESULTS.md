# IA-LOCK-17 · 14 Aralık 2026

**Karar — aday reddedildi.** [Ön kayıt](ASTRA_2021_PROTOCOL.md) ve [geliştirme deneyleri](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/ASTRA_RECURRENCE_RESULTS.md). 2012–2020 Iowa USD geçmişinden 2021 Ocak–Aralık için tek başlangıç. Sonuçlara göre ayar veya yeniden seçim yapılmadı. Aynı kaynağın görülmemiş bir yılı, farklı işletme genellemesi ve %80 dönem istikrarı kanıtlanmadı. Projenin resmi GBP kabul kararı değişmedi.

## Karşılaştırma

9.905 bilinen kod, sıfırlar dahil 118.860 ürün-ay. MAE ve RMSE dolar, WAPE ve bias yüzde. Pozitif bias fazla tahmin.

| Model | WAPE | Bias | MAE | RMSE | MASE | RMSSE | WAPE 1–3 / 4–6 / 7–12 |
|---|---:|---:|---:|---:|---:|---:|---|
| risk_mix | 33,40 | −4,97 | 1163,25 | 9054,71 | 2,320 | 0,889 | 28,79 / 34,07 / 35,07 |
| repeat_tw | 33,80 | −0,54 | 1177,04 | 9247,89 | 2,320 | 0,884 | 28,54 / 32,46 / 36,71 |
| Geçen yıl aynı ay | 39,34 | −4,17 | 1369,91 | 10269,21 | 2,988 | 1,140 | 36,34 / 42,13 / 39,28 |

Birincil referansa göre MAE %1,18 ve RMSE %2,13 arttı. Mevsimsele karşı MAE %14,08 düştü. Adayın WAPE farkı +0,396 puan. 2.000 eşleştirilmiş ürün yolu bootstrap %95 aralığı [−0,553, +1,433] puan. Ortak şoklar ve ürünler arası bağımlılık hesaba katılmadı. Üstünlük gösterilemedi. Önceki yıl ilk %20 hacimde MAE 5514,30 → 5583,19, seyrek grupta 155,60 → 155,60. İki koruma koşulu geçti. En büyük 10 hariç MAE 1024,16 → 1028,93. Medyan imzalı hata yaklaşık sıfır.

Sabit 2.166 kodda WAPE %28,80 → %29,41, kalan 7.739 kodda %46,03 → %45,84. Düzenli 2.029 ürünün 1.049'unda MAE azaldı, 980'inde arttı. Diğer 7.876 kod iki yöntemde aynı. Düzenli ürünlerde nominal %80 aralık kapsaması %69,26, üst sınırı aşan %14,61, ortalama genişlik 13.258,93 USD. Aralık güvenilirliği yetersiz.

## Hata ayrıştırması

Ocak–Haziran mutlak hata toplamı 1.914.272 USD azaldı, Temmuz–Aralık 3.552.620 USD arttı. Adayın en kötü ayı Kasım %39,08, aylık WAPE standart sapması 3,73 puan. 3/12 ay %30 altında. Aylık oran, yıllık başlangıç başarı oranı yerine geçmez.

Her ürünün 12 aylık imzalı hatasını toplayıp mutlak değerlerini aldık. Bu toplamın bilinen ciroya oranı %19,95 → %21,92. Aylık WAPE ile arasındaki fark, aynı ürün içinde ters yönlü hataların birbirini götüren kısmı, 13,45 → 11,88 puan. Yıllık ürün toplamlarında kayıp 1,97 puan. Bu ayrım nedensellik göstermez. Şirket düzeyinde düşük bias, ürünler arasında birbirini götüren hataları saklıyor.

## Veri ve doğrulama

[State of Iowa, Alcohol Operations Bureau](https://catalog.data.gov/dataset/iowa-liquor-sales-2021), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Class E lisanslı işletmelerin ürün bazlı alımları. [Ham arşiv](https://idh-be.iowa.gov/api/v1/datasets/1258/rows.csv?download=true) data/raw/iowa/2021.zip, SHA-256 3da9c37b27a9e8b116f242654728532c26439a99b1de9deac3fd1e27002403b2. Git dışında. Beş CSV'de 526.119 birebir tekrar tekilleştirildi. 2.622.712 benzersiz satır, çelişen kimlik ve zorunlu alan eksiği yok. Aylık işlem günü 20, 20, 24, 24, 27, 28, 26, 26, 25, 26, 27, 27. Eksik ay yok, günlük tamlık garanti edilemez. Pozitif bilinen kod sayısı Ocakta 2.528, Eylülde 2.248, Aralıkta 2.324. Kayıtsız hücreler sıfır ciro, stok bilgisi yok.

Toplam 428.123.535,40 USD. Bilinen kodların payı %96,68. Yeni 986 kod 14.217.901,27 USD. Bunlara sıfır yazılırsa WAPE referansta %35,62, adayda %36,00. Bu tanı ana kohortu değiştirmez.

## Tekrar denetimi

Yerel klasör artifacts/evaluations/astra/iowa/catalog/lock17. Tahmin öncesi 2020 yeniden üretiminde iki toplama sırasının sayısal farkı 28 hücreyi etkiledi. Sabit grupta orijinal defterle referans yeniden doğrulandı. astra_issue_2021.py çalışması 167,84 sn. Model regular.ubj. Tahmin issue.npz SHA-256 4f6189c3f8d68a584f5602b355935fe3200683c8aff5371989a9fd40aca8f8c2. seal.json SHA-256 10dc5005d732abf942a9facfd484be865b5b0750ef7378e0fabd1b372cecfb57. Yerel özetler harici zaman damgası sağlamaz.

Proje kökünde PYTHONPATH=backend;scripts ile astra_score_2021.verify() kilitleri denetler. scripts/astra_audit_2021.py CSV ve Decimal ile tüm hücreleri ve üç modelin dört ana metriğini yeniden hesapladı. crosscheck.json ve scores.csv yerel klasörde. scripts/astra_diagnose_2021.py products.csv ile months.csv üretir. Yeniden eğitim ya da yeni mühür gerekmez.

Sonraki çalışma yalnız 2020 sonuna kadar kapanan geliştirme pencerelerinde yıllık ürün toplamı hatasını ayrı ölçmeli. 2021 üzerinde seçim yapma. 2022 ve sonrası kapalı.

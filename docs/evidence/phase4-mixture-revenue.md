# Ürün ve müşteri cirosu için iki parçalı kantil deneyi

30 Kasım 2026 · Online Retail II canonical v1

## Deney

Üçüncü aşamanın segment deneyi, grup satışı bilinse bile tekil ciro paylarının yüksek hata ürettiğini gösterdi. Bu çalışmada her ürün ve müşteri doğrudan tahmin edildi. Önceki RFM deneyinden farklı olarak satış olasılığı ortalama veya medyan ciroyla çarpılmadı. Pozitif ciro dağılımına sıfır satış olasılığı eklendi ve oluşan dağılımdan nokta tahmini hesaplandı. Bir ayda satış olasılığı %50 veya altındaysa bu dağılımın medyanı sıfır. Satış olasılığı `p` ve hedef kantil `τ` için pozitif ciro kantili `1 − (1 − τ)/p`. Satış yoksa ciro sıfır. Üst kantil karışımı, medyanın %65’ini ve 75. kantilin %35’ini kullanıyor. [İki parçalı kantil modeli](https://pmc.ncbi.nlm.nih.gov/articles/PMC9640181/) · [Üçüncü aşama](phase3-academic-results.md)

Tahmin girdileri kesim öncesinde bilinen ciro, fatura sayısı, adet, fatura başına adet, adet başına gelir ve satış görülen ayların yakınlığı. Tek aşamalı medyan aynı girdilerle iki sabit başlangıçta karşılaştırma için eğitildi. GBP etkisi ve yakın ufukları dengelemek için eğitim ağırlığı geçmiş pozitif ortalama ciro ve ufukla ölçeklendi. Kasım 2010 eğitiminde en uzun öğrenilmiş doğrudan ufuk sekiz ay. Daha ileride ufuk girdisi sekizde tutuldu. Erken ve geç başlangıçta sınıf olasılıklarının ortalaması ve Brier skoru da kaydedildi. [Deney betiği](../../scripts/phase4_mixture_revenue.py)

## Ay başı performansı

Her ay çıkışta model, o tarihe kadar erişilebilir işlemlerden eğitildi. Tekil dağılım adayı, doğrudan karşılaştırmayı geçmedi. Yeni üst kantil karışımının %25’ini mevcut tahmine ekleyen aday aynı ağırlıkla iki dönemde değerlendirildi.

| Kapsam ve dönem | Referans WAPE % | Karışım WAPE % | MAE GBP, önceki → yeni | RMSE GBP, önceki → yeni | Bias %, önceki → yeni |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ürün · Aralık 2010–Mayıs 2011 | 51,19 | 52,32 | 92,06 → 94,09 | 414,89 → 412,15 | 0,00 → +3,33 |
| Ürün · Haziran–Kasım 2011 | 43,08 | 42,92 | 79,26 → 78,96 | 336,33 → 351,76 | −3,80 → −6,70 |
| Müşteri · Aralık 2010–Mayıs 2011 | 75,67 | 76,18 | 467,83 → 470,99 | 1.517,58 → 1.536,19 | +0,40 → +4,64 |
| Müşteri · Haziran–Kasım 2011 | 66,18 | 65,83 | 503,88 → 501,14 | 1.924,78 → 1.922,71 | −22,40 → −23,94 |

Müşteri karışımı Haziran–Kasım 2011’de WAPE’yi 0,36 yüzde puanı ve MAE’yi göreli %0,54 düşürdü. Önceki dönemde iki hata ölçüsü de yükseldi, geç dönemde toplam ciro eksik tahmini büyüdü. Ürün karışımında geç dönemdeki WAPE düşüşüne daha yüksek RMSE eşlik etti. MAPE her dört satırda sıfır gerçekleşmeler nedeniyle tanımsız. [Aylık ve sabit deney çıktısı](../../artifacts/evaluations/goal-academic/phase4-mixture-revenue.json)

## Sabit 6 ve 12 ay

İki parçalı modelin en düşük sabit 12 ay WAPE’si ürün **%75,18**, müşteri **%82,39**. Aynı girdili tek aşamalı medyan sırasıyla **%73,20** ve **%73,71**. Mayıs 2011 başlangıcındaki sabit 6 ayda iki parçalı üst kantil karışımı **%57,12** ve **%67,97** verdi. Dönem için önceki en iyi tarihsel değerler **%53,24** ve **%65,41**. [Önceki sabit sonuçlar](weighted-quantile-revenue.md)

Kasım eğitiminden üretilen 12 aylık tahminde müşterilerin ay başına satış olasılığı tahmin ortalaması **%64,90**, gözlenen oran **%52,74**. Mayıs başlangıcında ortalama **%43,70**, gözlenen **%53,04**. Üründe aynı karşılaştırma **%76,94 / %65,68** ve **%58,50 / %62,68**. Hatanın yönü kesime göre değiştiği için, bütün aylara aynı olasılık düzeltmesini uygulamak için kanıt yok. [Olasılık ölçümleri](../../artifacts/evaluations/goal-academic/phase4-mixture-revenue.json)

İkinci koşuda aynı girdili tek aşamalı medyan, önceki yıllık yönteme %25 ağırlıkla eklendi. Ürün referansı pooled medyan, müşteri referansı 12 haftalık faktör bileşeni ve etkinlik karışımı. Her iki tarih kesiminde aynı karışım uygulandı.

| Kapsam ve ufuk | Referans WAPE % | Karışım WAPE % | MAE GBP, önceki → yeni | RMSE GBP, önceki → yeni | Bias %, önceki → yeni |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ürün · Kasım 2010, ilk 6 ay | 68,28 | 69,25 | 122,78 → 124,53 | 511,34 → 512,74 | +3,65 → +6,15 |
| Ürün · Kasım 2010, 12 ay | 70,07 | 70,71 | 127,46 → 128,62 | 538,19 → 536,41 | +1,66 → +4,16 |
| Ürün · Mayıs 2011, 6 ay | 62,43 | 61,53 | 114,85 → 113,21 | 618,38 → 608,86 | −42,74 → −41,88 |
| Müşteri · Kasım 2010, ilk 6 ay | 74,08 | 73,84 | 458,01 → 456,52 | 1.488,60 → 1.496,24 | −23,46 → −22,43 |
| Müşteri · Kasım 2010, 12 ay | 72,51 | **71,92** | 500,19 → 496,10 | 1.780,35 → 1.764,59 | −26,05 → −26,47 |
| Müşteri · Mayıs 2011, 6 ay | 72,44 | 73,50 | 551,49 → 559,61 | 2.292,70 → 2.309,99 | −50,95 → −56,08 |

**%71,92**, Kasım 2010’dan başlayan 12 ayda müşteri araştırmasının yeni tarihsel en düşük WAPE’si. Aynı seriler ve aylar kullanıldığında MAE göreli %0,82 düştü. Altı aylık Mayıs sınamasında bozulma var. Ürün için önceki en iyi 12 ay WAPE’si **%70,07**. Tek aşamalı yeni ürün medyanı, yıllık referansın ilk adımını Kasım kesiminde **%58,03’ten %56,84’e**, Mayıs kesiminde **%52,92’den %50,58’e** düşürdü. Bu iki tek adım aynı sabit deneylerin başlangıcı. Ayrı kayan ay başı ürünü referansının üzerinde güvenilir bir kazanım doğrulanmadı. [Yıllık karışım çıktısı](../../artifacts/evaluations/goal-academic/phase4-annual-reference-blend.json)

Kasım 2010 başlangıcında ürün için en iyi tarihsel yıllık yöntem, müşteri için yeni karışım gösteriliyor. Hücre sırası **ay WAPE / ilk h ayın birleşik aylık WAPE’si / her seride h ayın toplam cirosu üzerinden WAPE**. Son hücredeki son değer, yıllık toplamın hatasıdır.

| Ay | Ürün % | Müşteri % |
| ---: | ---: | ---: |
| 1 | 58,03 / 58,03 / 58,03 | 75,81 / 75,81 / 75,81 |
| 2 | 71,73 / 62,80 / 50,12 | 81,48 / 77,57 / 58,19 |
| 3 | 77,13 / 65,88 / 46,96 | 74,95 / 76,98 / 50,98 |
| 4 | 62,99 / 65,23 / 44,01 | 59,02 / 73,30 / 45,43 |
| 5 | 85,52 / 68,23 / 44,80 | 103,95 / 76,81 / 43,70 |
| 6 | 68,54 / 68,28 / 44,37 | 60,15 / 73,84 / 41,90 |
| 7 | 77,00 / 69,34 / 44,65 | 67,54 / 72,91 / 40,70 |
| 8 | 73,61 / 69,81 / 44,52 | 75,59 / 73,23 / 38,87 |
| 9 | 76,35 / 70,45 / 44,92 | 81,13 / 74,13 / 37,03 |
| 10 | 64,87 / 69,83 / 43,97 | 66,15 / 73,10 / 37,35 |
| 11 | 71,30 / 69,98 / 43,51 | 76,33 / 73,50 / 37,56 |
| 12 | 70,74 / 70,07 / 43,84 | 59,69 / 71,92 / 37,57 |

[Şirket ve ülke için aynı başlangıcın sonuçları](phase3-academic-results.md#dört-kapsamın-metrikleri)

## Kapsam ve doğrulama

Aralık 2009–Kasım 2011 arasındaki 24 tam ay kullanıldı. Değerlendirme kohortu 2.403 ürün ve 395 müşteri. Sabit 12 ay başlangıcı Kasım 2010 sonu, ikinci sabit 6 ay başlangıcı Mayıs 2011 sonu. Kayan ay başı sonuçları Aralık 2010–Mayıs 2011 ve Haziran–Kasım 2011 için ayrı. Ürün referansı arşivdeki sipariş tekrarı tahmini, müşteri referansı etkinlik düzeltmeli tahmin. Dönemlerin tamamı önceki çalışmalarda görüldü.

Fatura panelinin aylık cirosu canonical serilere, ürün ay başı gerçekleşmeleri arşiv referansına eşleşti. Tahmin kesiminden sonraki satışları ve ilk kez gelecek dönemde görünen kimlikleri değiştirerek eğitim gözlemlerinin ve sentetik model çıktılarının değişmediği kontrol edildi. Kantil ters dönüşümü ve sıfır olasılık kuralı sayısal örneklerle sınandı. Yıllık karışım koşusundaki tek aşamalı medyan metrikleri ilk koşuyla birebir eşleşti. İlgili dokuz Python testi geçti.

%25 hedefi iki kapsamda da açık. Müşteri adayının iyileşmesi %5 göreli MAE kabul eşiğinin altında ve ikinci kesime taşınmadı. Online Retail II’de ayrı yıllık test dönemi bulunmadığından sonuç tarihsel kanıt olarak kaydedildi. Deney betiği canlı tahmin akışına bağlanmadı. [Değerlendirme kuralları](../decisions/D01-evaluation-policy.md) · [RAD/SDD izlenebilirliği](rad-sdd-izlenebilirlik.md)

Son başarılı iki koşu XGBoost 3.4.1 ile **231,83 saniye** ve **61,06 saniye** sürdü. Sonuçlar toplam **358.560 bayt**. Aşağıdaki komut dağılım karşılaştırmasını üretir. Yıllık karışım için komutun sonuna `--annual-blend` eklenir ve farklı bir çıktı adı seçilir.

```powershell
$dir = 'artifacts/evaluations'
$env:PYTHONPATH = 'backend'
uv run --project backend --locked --extra forecasting python scripts/phase4_mixture_revenue.py data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json docs/contracts/experiment-v1.json "$dir/selection-repeat-reference.csv" "$dir/control-repeat-reference.csv" "$dir/goal-academic/phase4-repeat.json"
```

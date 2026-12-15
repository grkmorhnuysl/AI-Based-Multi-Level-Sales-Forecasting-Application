# Iowa · Aylık adet ve eğitim takvimi

14 Aralık 2026. [IA-QUANTITY-26](ASTRA_QUANTITY_PROTOCOL.md) ve [IA-PHASE-27](ASTRA_PHASE_PROTOCOL.md). Iowa USD, 2012–2020 görülmüş geliştirme verileri. 2021 kullanılmadı, 2022 ve sonrası kapalı. Her başlangıçta geçmiş veriyle tek seferde 12 aylık ürün cirosu. Sonuçlar bağımsız test veya resmi GBP kabulü değildir.

## Fiyat bilgisinin kullanılabilirliği

[Iowa ABD duyurusu](https://publications.iowa.gov/15437/1/1113_Promos.pdf) elektronik fiyat yayınlarının ay içinde güncellenebildiğini belirtiyor. [2014 fiyat kitabı örneği](https://publications.iowa.gov/18099/1/1214_Price_Book.pdf) ve [ürün listeleme süreci](https://revenue.iowa.gov/alcohol/brokers-and-suppliers/listing-your-product-iowa) incelendi. 2018–2020 kesimlerinden önce erişilebilen, sürümü ve ürün kapsamı doğrulanmış ileri fiyat ve dağıtım planı elde edilmedi. Arşivden model girdisi alınmadı. Yürürlük tarihi tek başına yayım kanıtı değildir.

Sonradan bilgi değeri hesabında direct tahmininin aylık adedini sabit tuttuk. Pozitif adetli hücrelerde geçmiş etkin fiyatı o ay gerçekleşen ciro/adet ile değiştirdik. Satışsız hücrelerde geçmiş fiyatı koruduk. Üç Ocakta ortalama WAPE %25,328 → %25,279, ek dokuz başlangıçta %24,863 → %24,819. Bu işlem gerçek bir tahmin değildir. Fiyatın adede etkisini veya kampanya takviminin değerini ölçmez. Yalnız satış adedini paraya çevirme aşamasındaki farkı gösterir.

## Önceki adet modeline göre değişim

price3 yıllık şişe tahminini geçmiş üç ayın ağırlıklı fiyatıyla çarpıp aylara repeat_tw ciro profiliyle dağıtıyordu. quantity aylık profili doğrudan şişe paylarından öğrenir. phase Ocak, Şubat ve Marttan başlayan üç çeyreklik eğitim takviminin eşit ağırlıklı ortalamasıdır. Her ikisi de her ürünün yıllık price3 toplamını korur. Bu yüzden toplam bias aynıdır. direct yıllık toplamı serbest bırakan tanıdır. Referans risk_mix ve önceki aylık model repeat_tw ayrıca raporlandı.

| Ocak | price3 WAPE | quantity WAPE | phase WAPE | Üçünde bias | quantity WAPE 1–3 / 4–6 / 7–12 | quantity MASE / RMSSE |
|---|---:|---:|---:|---:|---|---|
| 2018 | 21,022 | 21,062 | 21,128 | −4,55 | 18,71 / 19,99 / 22,54 | 1,445 / 0,630 |
| 2019 | 23,413 | 23,416 | 23,320 | −2,69 | 20,62 / 23,80 / 24,36 | 1,252 / 0,571 |
| 2020 | 31,216 | 31,088 | 31,107 | −11,38 | 22,58 / 37,41 / 31,44 | 3,457 / 0,932 |

WAPE ve bias yüzde. 7.497 / 8.244 / 8.991 bilinen ürün, 296.784 ürün-ay. Sıfır satışlar korundu. İlk kez hedef yılda görülenlere sıfır verilirse quantity WAPE %23,14 / %25,72 / %33,22. Üç Ocakta quantity WAPE standart sapması 4,28 puan. Yüksek hacim MAE price3 karşısında %0,14 düştü, seyrek grupta değişmedi.

## Karar

**İki aday da elendi.** Ana karşılaştırma price3. WAPE üç başlangıcın basit ortalaması, MAE ve RMSE birleşik ürün-ay USD. Her iki aday için WAPE ≤ %30 koşulu 2/3. İlk referans risk_mix karşısında phase MAE kazancı %5,85 olmasına rağmen price3 karşısında yalnız %0,15. Önceki araştırma modelinin yerine geçecek güvenilir bir kazanım görülmedi.

| Model | Ortalama WAPE % | MAE | RMSE | Bias % |
|---|---:|---:|---:|---:|
| risk_mix | 26,7514 | 956,68 | 7989,78 | −6,82 |
| repeat_tw | 25,3617 | 907,03 | 7758,10 | −6,65 |
| price3 | 25,2171 | 902,03 | 7687,50 | −6,45 |
| direct | 25,3281 | 905,55 | 7795,74 | −6,35 |
| quantity | 25,1887 | 900,84 | 7695,64 | −6,45 |
| Şubat eğitim takvimi | 25,2438 | 902,72 | 7728,34 | −6,45 |
| Mart eğitim takvimi | 25,2274 | 902,25 | 7735,44 | −6,45 |
| phase | 25,1848 | 900,71 | 7710,48 | −6,45 |

phase eksi price3 WAPE farkı −0,0323 puan, %95 aralık [−0,1003, +0,0381]. quantity eksi price3 [−0,0940, +0,0362]. phase eksi quantity [−0,0409, +0,0296]. Önceki repeat_tw karşısında phase fark aralığı [−0,3301, −0,0332]. 2.000 eşleştirilmiş ürün yolu örneklemesi aynı kodun yıllarını birlikte tuttu. Ortak zaman şokları, ürünler arası bağımlılık ve tekrarlı model seçimi belirsizliği dahil değil.

Ek 9 başlangıç 2017–2019 Nisan, Temmuz, Ekim. Pencereler örtüşür. Ana hesapta risk_mix, burada geçen yıl aynı ay ortak yedek olduğu için bu tablo Ocak tablosuyla birleştirilmez.

| Model | Ortalama WAPE % | RMSE | price3 / repeat_tw karşısında WAPE kazanılan başlangıç |
|---|---:|---:|---:|
| repeat_tw | 24,8582 | 6868,87 | 7 / — |
| price3 | 24,8959 | 6878,04 | — / 2 |
| quantity | 24,8662 | 6884,84 | 5 / 4 |
| phase | 24,8537 | 6892,56 | 5 / 5 |

Ön kayıtlı sınır her iki karşılaştırmada en az 8/9 ve RMSE artmamasıydı. Üç takvim birleşimi ile fiyat ve yıllık toplam sabitken zamanlama hatası kısmen azalıyor. Büyük hatalar artıyor.

### Sonradan yapılan hata incelemesi

Her kesim öncesindeki 12 aylık ciroya göre bilinen ürünlerin en yüksek %1'i, sayı yukarı yuvarlandı. Ocaklarda phase ile price3 arasındaki net kare hata toplamı artışının %97,06'sı bu gruptan geldi. Bu oran toplam hatanın payı değildir. Ek kesimlerde bu grupta mutlak hata toplamı 142.048 USD artarken tüm kodlarda 1.306.049 USD düştü. Ek kesim toplamı örtüşen pencereleri içerdiğinden işletme tasarrufu anlamına gelmez. Hiçbir kod çıkarılmadı. Bu tanı sonrasında aynı dönemlere göre hacim eşiği seçilmemeli. Sonraki hipotez, kapanmış iç tahminlerden öğrenilen hata varyansı ile aylık dağılımı ne kadar değiştireceğini belirlemek. Yıllık tutarı tutan dağılım düzeltmeleri toplam bias problemini çözemez.

## Denetim ve devam

Kök artifacts/evaluations/astra/iowa/catalog. Kayıtlı IA-VOLUME-19 ve IA-OFFSET-20 tahminleri gerekli. manifest.json kaynak SHA-256 değerleri, sürümler, 42 tohumu ve parametreleri içerir. Yıl ve eğitim takvimi bazında model, tahmin, doğrulama özeti ve yeniden başlatma kaydı bulunur. origins.csv, products.csv, board.csv ve checks.csv ayrı sonuçları içerir. phase kararları decision.json içinde. İki CPU iş parçacığı. Tepe bellek ölçülmedi.

- quantity/003389d22ad42764. Ocak eğitimleri 3,72 / 4,47 / 5,64 sn, çıkarım ve özellikler 55–63 ms.
- phase/6311165d782328ce. Ocak toplam model süreleri 10,58 / 13,00 / 16,67 sn. price3 üretimi hariç.

~~~powershell
$env:PYTHONPATH='backend;scripts'
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='2'
$py='backend/.venv/Scripts/python.exe'
& $py scripts/astra_quantity.py
& $py scripts/astra_quantity_check.py
& $py scripts/astra_phase.py
& $py scripts/astra_phase_check.py
& $py -m pytest -q scripts backend/tests/test_experiment_v2.py
~~~

128 test geçti. Kesim sonrasındaki değerler NaN yapıldığında üç takvimin de tahminleri değişmedi. İlk takvim özgün tahminleri yeniden üretti. Ayrı kontrolde defter, kod sırası, yedek tahminler, yıllık toplam, eşit ağırlık ve hata ölçüleri doğrulandı. Kaynak kod değişirse yeni koşu dizini üretildiğinden denetim betiklerinin dizin sabitlerini manifestle eşleştir.

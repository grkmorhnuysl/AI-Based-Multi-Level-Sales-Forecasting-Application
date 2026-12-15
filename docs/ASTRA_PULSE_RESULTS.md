# Iowa · Büyük siparişler, takvim ve grup düzeltmeleri

14 Aralık 2026. **Üç aday da elendi.** [IA-PULSE-23](ASTRA_PULSE_PROTOCOL.md), [IA-DAYS-24](ASTRA_DAYS_PROTOCOL.md) ve [IA-GROUP-25](ASTRA_GROUP_PROTOCOL.md). Ocak 2018, 2019 ve 2020 için tek başlangıçtan 12 aylık toptan USD tahmini. 2012'den itibaren genişleyen geçmiş. 7.497, 8.244 ve 8.991 bilinen kod, 296.784 ürün-ay. Önceki 12 ayda en az 9 pozitif ayı olanlarda aday, diğerlerinde risk_mix sabit. 2021 kullanılmadı. 2022+ açılmadı. Bunlar önceden görülmüş geliştirme yılları, GBP kabul kararı değişmedi.

## Karar tablosu

WAPE üç ayrı yıllık başlangıcın basit ortalaması. Bias, MAE ve RMSE birleşik. MAE ve RMSE ürün-ay başına USD. Aralık repeat_tw karşısındaki WAPE farkının 2.000 eşleştirilmiş ürün yolu ile %95 bootstrap aralığı, yüzde puan. Aynı ürünün yılları birlikte. Ortak dönem şokları, ürünler arası bağlılık ve önceki deneylerin seçim etkisi dahil değil.

| Model | WAPE % | Bias % | MAE | RMSE | Fark aralığı |
|---|---:|---:|---:|---:|---|
| risk_mix | 26,751 | −6,82 | 956,68 | 7989,78 | +1,046 … +1,743 |
| repeat_tw | 25,362 | −6,65 | 907,03 | 7758,10 | — |
| Son sipariş durumu | 25,388 | −6,66 | 907,94 | 7788,19 | −0,044 … +0,100 |
| Büyük alım ve geçmiş takvimi | 25,385 | −6,55 | 907,80 | 7759,69 | −0,047 … +0,092 |
| Yalnız haftanın günü | 25,376 | −6,41 | 907,48 | 7750,94 | −0,042 … +0,065 |
| Haftanın günü ve tatil | 25,347 | −6,02 | 906,46 | 7734,49 | −0,100 … +0,056 |
| Yalnız kategori | 25,373 | −6,70 | 907,24 | 7781,45 | −0,059 … +0,088 |
| Yalnız tedarikçi | 25,416 | −6,39 | 908,88 | 7801,34 | −0,016 … +0,131 |
| İki grup düzeltmesi | 25,342 | −6,54 | 906,19 | 7781,35 | −0,078 … +0,042 |

| Başlangıç | repeat_tw | Büyük alım | Takvim ve tatil | Grup | Grup 1–3 / 4–6 / 7–12 |
|---|---:|---:|---:|---:|---|
| 2018 | 21,159 | 21,137 | 21,167 | 21,194 | 18,98 / 19,91 / 22,71 |
| 2019 | 23,638 | 23,738 | 23,625 | 23,629 | 20,58 / 23,76 / 24,80 |
| 2020 | 31,288 | 31,278 | 31,248 | 31,202 | 22,56 / 37,44 / 31,64 |

Her adayda WAPE ≤ %30 oranı 2/3. Eski risk_mix karşısında MAE en az %5 azaldı ve birleşik RMSE düşüyor. Bu kazanımın çoğunu önceki repeat_tw zaten sağlıyor. Üç adayın da ek katkı aralığı sıfırı kapsıyor. 2020'de üçünde de mutlak bias %10'u aşıyor.

## Bulgular

1. 2014 Ocak–2017 Eylül arasındaki 297.414 büyük mağaza-ürün alım ayından 272.159'u aynı ürün, ay ve geçmiş alım sıklığında olağan alımla eşleşti. Büyük alım en az iki kat, olağan alım geçmiş pozitif ay ortalamasının %75–125'i. Sonraki ay tekrar %47,67 ve %62,03. İzleyen üç ayda aylık ortalama adet, önceki 12 aylık ortalamaya oranla 1,386 ve 1,124. Bunlar olay başına oran ortalamalarıdır. Küçük tabanlar yüksek oran üretebilir. Sipariş sıklığı düşse de ciro düşüşü veya nedensel stoklama sonucu çıkarılamaz. Referans [Desai ve Purohit](https://business.columbia.edu/faculty/research/forward-buying-retailers).
2. Gün ağırlıkları geçmiş 36 aydan öğrenildi. Tatil sınıfı önceden tanımlı altı tarih kuralıdır, fiili kapanış varsayılmadı. IA-OFFSET-20 ek kesimlerinde 6/9 WAPE kazancı, ortalama fark −0,028 puan. Birleşik RMSE 6868,87 → 6874,07. Koşul 8/9 ve RMSE artmamasıydı. Örtüşen dokuz pencere bağımsız değildir. Bu kesimlerde ortak yedek geçen yılın aynı ayıdır.
3. Grup düzeltmesi için 2015–2019 Ocak tahminleri geçmişten yeniden kuruldu. Her yıl yalnız önceki üç tamamlanmış Ocak tahmini kullanıldı. Geçmişte en son görülen etiketlerle 1.505 / 1.589 / 1.878 ürünün tahmini değişti. Küçük ortalama kazanım 2018'de korunmadı ve birleşik RMSE 23,25 USD yükseldi.

## Tahmin edilebilirlik tanısı

Yalnız puanlama sonrasında ay ve grup başına tek bir katsayının ulaşabileceği minimum WAPE hesaplandı. Her ay gerçekleşme/tahmin oranının tahmin ağırlıklı medyanı mutlak hatayı en aza indirir. Sıfır tahmin değişmez. Düzenli ürünler dışında referans sabit, boş etiket veya 10'dan az düzenli kod içeren grup da sabit. Kategori ve tedarikçi grupları ayrı senaryolar.

| Yıl | Tek ortak katsayı | Kategori başına | Tedarikçi başına |
|---|---:|---:|---:|
| 2018 | 20,84 | 19,50 | 19,34 |
| 2019 | 22,98 | 21,38 | 21,52 |
| 2020 | 30,68 | 28,30 | 28,31 |

Bunlar yalnız bu düzeltme ailesi için matematiksel sınırlar. Gerçek tahmin başarısı değildir. 2020'de aynı ayın diğer ürünlerinin gerçekleşmelerinden oran hesaplanırsa kategori %31,29, tedarikçi %30,84. Bu kullanım dışı senaryo bile kusursuz geriye dönük katsayıya yaklaşmıyor. Takvim veya grup çarpanı taramasını sürdürmek için yeterli dayanak yok. Sonraki araştırmada tedarikçinin tarihli fiyat ve dağıtım duyurularının kesimden önce erişilebilirliğini ve ürün kodu kapsamını doğrula. Fiili işlem tarihini duyuru tarihi kabul etme.

## Yeniden üretim

Yerel kök artifacts/evaluations/astra/iowa/catalog. Her deneyde manifest.json, SHA-256 doğrulamalı ara kayıtlar, origins.csv, products.csv ve board.csv var. Ürün başına hata, MASE/RMSSE, ufuklar ve yeni kodlar için sıfır senaryosu bu tablolarda. Parametreler ve kaynaklar protokollerde. İki CPU iş parçacığı, tepe bellek ölçülmedi.

- pulse/2407976167d98bab. Aday eğitimi 3,62–6,25 sn, sorgu 16–17 ms. Ortak veri hazırlığı hariç. pulse/matched.csv ve signals.json geçmiş mağaza hesabı.
- days/39d212502bb3e3f2. Ek hesap Ocak başına 28–40 ms, günlük veri okuma hariç. sensitivity.csv ve retrospective.csv.
- group/f10e6dabd721023f. Kalibrasyon ve referans okuma 34–50 ms. Yeniden eğitilen yıllık geçmişler closed.npz. Önceki pulse/5fdceafe165bac08 ve days/f5f6380a6bddb54f kod temizliği öncesi yinelenen koşular, ayrı kanıt sayılmaz.

~~~powershell
$env:PYTHONPATH='backend;scripts'
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='2'
$py='backend/.venv/Scripts/python.exe'
& $py scripts/astra_pulse_data.py
& $py scripts/astra_pulse.py
& $py scripts/astra_days.py
& $py scripts/astra_pulse_check.py
& $py scripts/astra_group.py
& $py -m pytest -q scripts backend/tests/test_experiment_v2.py
~~~

Önceki IA-RECURRENCE-15, IA-OFFSET-20, günlük ve aylık mağaza kayıtları, kategori ve tedarikçi önbellekleri gerekli. Yeni koşu kimliği değişirse tanı betiğindeki yolları ilgili manifestlerle karşılaştır. Üç deneyde referans tahminleri aynı, dosya özetleri ve dört ana ölçü yeniden doğrulandı. 124 test geçti. Kesim sonrası panel ve günlük adet değişimi, mağaza kayıtları, geçmiş etiketler, grup kalibrasyonu ve sınır hesabı test edildi.

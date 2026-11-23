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

### Gerçek veri karşılaştırması — D04.02–04

Online Retail II'nin daha önce incelenmiş dönemlerinde, ilk 12 tam ayda
kohort ve segmentler sabitlendi. 2010 Aralık–2011 Mayıs yöntem ve ölçek
seçiminde, 2011 Haziran–Kasım sonuçların karşılaştırılmasında kullanıldı.
İkinci pencere tek origin'den altı aylık tahmindir. Bu koşu bağımsız
yıllık test veya terfi kanıtı sayılmaz.

| Kapsam | Seri | Yöntem | MAE GBP | WAPE % | Bias % |
| --- | ---: | --- | ---: | ---: | ---: |
| Şirket | 1 | Seasonal naive | 53.971,18 | 5,43 | −5,08 |
| Şirket | 1 | Sönümlü trend | 286.058,45 | 28,78 | −28,77 |
| Düzenli ülke | 16 | Seasonal naive | 7.491,32 | 12,29 | −4,40 |
| Düzenli ülke | 16 | Sönümlü trend | 19.144,02 | 31,41 | −28,88 |
| Seyrek ürün | 466 | Seasonal naive | 45,46 | 173,98 | +71,53 |
| Seyrek ürün | 466 | SBA | 74,86 | 286,51 | +194,36 |
| Seyrek ürün | 466 | TSB | 30,62 | 117,20 | +24,35 |

Ülke için eğitimde en az 10 aktif ay, seyrek ürün için 6–8 aktif ay
gerekti. TSB mevcut bir adaydır. Bu karşılaştırmada MAE daha düşük olsa
da WAPE ve bias yüksek kaldı. Şirket ve ülkede sönümlü trend kötüleşti.

| Kapsam | Yöntem | MAE GBP | RMSE GBP | WAPE % | Bias % |
| --- | --- | ---: | ---: | ---: | ---: |
| Ürün, 2.403 seri | Global medyan | 113,25 | 547,89 | 61,56 | −9,33 |
| Ürün | Segment seçimi | 114,64 | 529,79 | 62,31 | −0,43 |
| Ürün | Kalibre medyan | 115,32 | 606,13 | 62,69 | −41,56 |
| Müşteri, 395 seri | Global medyan | 525,79 | 1.942,86 | 69,06 | −23,33 |
| Müşteri | Segment seçimi | 530,83 | 1.942,39 | 69,72 | −21,84 |
| Müşteri | Kalibre medyan | 556,31 | 2.182,40 | 73,07 | −46,95 |

Dört hacim/seyreklik segmenti için asgari eşik 25 seri olarak önceden
tanımlandı. Her segment eşiği karşıladı; küçük segment fallback'i
sentetik regresyonda doğrulandı. Segment seçimi her iki kapsamda da
MAE'yi yükseltti. Medyan çarpanı doğrulamadan öğrenildi (ürün 0,6445;
müşteri 0,6919) ve sonraki pencerede sabit tutuldu. Her iki kapsamda
eksik tahmin ve MAE arttı. Bu sonuçlar varsayılan yöntem değişimini
desteklemiyor.

Tekrar çalıştırma: `python -m app.historical_baselines CSV PROFILE OUTPUT`.
Kanonik hash `417bf65ca7dd5db6b53e7360de3ac6890a9c1aa8dddeb13e731fa698296c6deb`.
Profil hash `0e8373113e0cffd1dedaa183415b204aad121df13c246a9e362b7def60793678`.
Rapor hash `abda0c3d1dc801eeac183e2ebf0378ea36accf9947b6f2f223c77dabddc5a9ff`.
Sekiz ortak aday, artı ayrı sönümlü trend ve SBA adayları.
Yöntemler deterministik; koşu süresi yaklaşık 7 saniye.

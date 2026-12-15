# Veri sızıntısı ve değerlendirme denetimi

13 Aralık 2026 · Yerel çalışma ağacı, HEAD `95d89ca` ve commit edilmemiş araştırma betikleri. İnceleme eski GBP ve WCER deneylerini kapsıyor. Üretime geçiş onayı verilmedi.

## Karar

**Bütün bu sonuçlar geliştirme kanıtıdır.** İleri tarihli satırları eğitimden ayırmak, daha önce sonuçlarına bakılan bir dönemi bağımsız yapmıyor. WCER için sonuçlara tekrar tekrar bakıldı. Başlangıçların seçimi de arşivdeki boşluklardan etkileniyor. İlk 21 ve son 8 başlangıç arasında zaman, kohort yaşı ve ölçüm kapsamı birlikte değişiyor. Başarı farkı tek bir etkene bağlanamaz.

- [V1](contracts/experiment-v1.json) 12 aylık ilk eğitim, 6 aylık doğrulama ve 6 aylık tarihsel test kullanır. Aralık 2011 kısmi. 12 aylık demo için gerçekleşme yok. Kasım 2010 kesiminden sonraki 12 ayın yeniden değerlendirilmesi V1'in iki ölçüm bölümünü birlikte kullanır.
- [D01](decisions/D01-evaluation-policy.md) ve [V2](contracts/experiment-v2.json) sabit başlangıçlı yıllık ciro için ayrı 12+12+12 tam ay, dondurulmuş kohort, mevsimsel referans, seçim kilidi ve görülmemiş son yıl gerektirir. WAPE ≤ %30, |bias| ≤ %10, yürürlükteki modele göre MAE azalması ≥ %5, RMSE artışı yok. Yüksek hacim ve seyrek segmentlerinde göreli MAE kötüleşmesi sırasıyla en çok %5 ve %10. Tanımsız metrikle terfi yok. Başlangıçların %80'inde WAPE ≤ %30 ek araştırma ölçütüdür.
- `backend/app/experiment_v2.py::readiness` ciro birimi olarak yalnız GBP kabul ediyor. USD ve hafta bitişine dayalı WCER için ayrı sürüm ve veri tanımı gerekiyor. Doğrulayıcı her iki mevcut taslakta da veri kimliği, kohort hash'i, bağımsızlık beyanı ve dönemler eksik uyarısı verdi.
- [Görülmüş dönemler](contracts/seen-periods-v2.json) Online Retail II, M5 ve Dominick's günlük kasa verisini kapsıyor. WCER, WTBR ve WBAT burada kayıtlı değil. WCER arşivinin 1–399. haftalarını yeni bir test için ayırmayın. WTBR ve WBAT aktarım deneylerinin kaynak soyunu da yeni kilitten önce kayda alın. Kaynak ismi veya dosya formatı değişikliği bağımsızlık sağlamaz. Bu denetim mevcut kilitlerin hash'lerini değiştirmedi.

## Online Retail II

`data/canonical/online_retail_II.csv` SHA-256 değeri `417bf65ca7dd5db6b53e7360de3ac6890a9c1aa8dddeb13e731fa698296c6deb` ile [özellik sözleşmesi](contracts/feature-availability-v1.json) eşleşti. `repeat_gbp.read_sales()` 24 tam ayda 1.016.558 satır okudu. İşlem zamanı var, sisteme geliş zamanı bilinmiyor. Geçmiş işlemlerin kesimde hazır olduğu varsayılıyor. Gelecekteki fiyat, kampanya, stok ve ürünün satıştan kalkış tarihi kullanılamaz. Sıfır kayıtlı satışın nedeni bilinmiyor.

Kasım 2010 sonunda tek tahmin, Aralık 2010–Kasım 2011 için 12 ayrı çıktı. `artifacts/evaluations/forward-gbp.csv` üzerinde başlangıç filtresiyle mutlak hata toplamını gerçekleşen toplama böldüm. Ardından ürün ve müşteride `repeat_gbp.issue(..., 12, 12, scope)` ile ham girdiden yeniden eğittim. Kimlik kümeleri ve XGBoost tahminleri kayıtla birebir eşleşti. `calendar` sonuçları `repeat-gbp/scores.csv` içindeki 12 ay, lead 0 özetiyle aynı.

| Kapsam | Seri | Mevsimsel WAPE | forward WAPE | calendar WAPE | calendar bias | MAE / RMSE (GBP) |
|---|---:|---:|---:|---:|---:|---:|
| Şirket | 1 | %11,46 | %11,46 | — | — | — |
| Ülke | 21 | %18,91 | %18,91 | — | — | — |
| Ürün | 2.403 | %93,55 | %69,89 | %66,20 | −%9,84 | 120,43 / 513,27 |
| Müşteri | 395 | %93,25 | %82,42 | %76,08 | −%13,65 | 524,80 / 1.734,47 |

Şirket ve ülke için 12 aylık eğitimde `forward_gbp.forecast` doğrudan mevsimsel tahmin döndürüyor. Ürün kohortunun ölçüm dönemindeki payı şirket cirosunun %50,11'i, müşterilerin payı %31,24. Bunlar yalnız geriye dönük kapsam tanısı. Toplamları şirkete zorlamak yanlış olur.

`backend/app/model_series.py::covered_series` ilk satıştan önceki ayları geçmiş saymıyor. `pooled_features.prepare_pooled_features` uygunluğu ilk 12 ay ve ≥6 pozitif ayla sabitliyor. `repeat_gbp.issue` ilk ay satışı ve aynı pozitif ay kuralıyla bu veri üzerinde aynı kimlikleri verdi. `fit` içinde hedef ay şirket cirosu sadece geçmişte kapanmış eğitim etiketinin ölçeği ve ağırlığında kullanılıyor. Dört aylık geçmişle 12 aylık eğitimde en uzak öğrenilmiş ufuk 8 ay. 9–12. aylar için doğrudan eğitim örneği yok. `best_rescale` ve `known_sales_mask` gerçekleşmeye bağlı tanılar, model seçimi ve canlı tahmin için yasak. `hurdle_gbp.blocks` dört haftalık bloklar kullanıyor, bunları takvim aylarıyla birleştirmeyin.

## Dominick's Cereals

`data/raw/dominicks/wcer-csv.zip` SHA-256 değeri `2d4a59f88e4b97257c566f7c62fcccfdf9d5971891a617316ab21ea61c8d24c2`. [James M. Kilts Center, University of Chicago Booth School of Business veri kılavuzu](https://www.chicagobooth.edu/research/kilts/research-data/-/media/enterprise/centers/kilts/datasets/dominicks-dataset/dominicks-manual-and-codebook_kiltscenter) akademik araştırma kullanımı ve atıf şartını belirtiyor. Ticari kullanım izni varsayılmamalı.

- `cereal_stores.store_panel()` ile arşivden tekrar oluşturuldu. 6.602.582 satırdan 6.461.297 geçerli, bunların 1.753.521'inde MOVE sıfır. Geçerli mağaza–UPC–hafta anahtarlarında tekrar yok. Ciro USD olarak PRICE × MOVE / QTY. OK bayrağının yayın zamanı bilinmiyor. Geriye dönük temizleme etkisi dışlanamadı.
- İlk hafta 14–20 Eylül 1989. `cereal_pace.calendar` haftayı bitiş ayına yazıyor. Aylar arasında taşan günler var. Bu sonuçlar birebir günlük takvim ayı cirosuna eşit kabul edilemez. 219. haftadaki 16.971 satırın tamamı OK=0. 262–265, 284–309, 370–371 haftalarında hiç kayıt yok. Eksik hafta içeren ürün-ay değerlendirilmez. Bazı mağazalar eksikken başka mağaza kaydı varsa ürün haftası gözlenmiş sayılır. Bu, tam mağaza kapsaması garantisi vermez.
- SALE boşken promosyon bulunabilir. Kılavuz B/C/S tanımlıyor. Geçerli satırlarda ayrıca 11.061 G ve 1 L var. Betikler her dolu kodu işaret sayıyor. Dolayısıyla kampanya payları gözlenen işaretlere dayanır, eksiksiz kampanya takvimi veya nedensel etki ölçmez.
- 490 UPC içinden Ocak 1990–Aralık 1991 boyunca tüm ayları ölçülen, en az 6 ay pozitif 194 UPC sabit. İlk dış hedef Ocak 1992. Gelecek satışlar bu kurala girmiyor. İç doğrulama başlangıcı 1992 öncesine taşınırsa aynı kohortla yapılan seçimde ileriye bakma riski var. O tarihteki uygunluğu yeniden hesaplayın.
- Yeni panelin biçimi (6, 194, 399). Yerel `repeat-gbp/store-panel.npy` biçimi (7, 194, 399). Yeni kanallar sırayla eski 0, 1, 2, 3, 4, 6 ile NaN konumları dahil aynı. İlk altıyı kesmek yanlış kanal verir. Kaynaktan yeniden üretin ve şema sürümünü kilitleyin.

### Kapsam ve eski sonuçlar

`cereal_stability.starts` içindeki altı aylık grup çıkarıldı. `cereal_pace.monthly` ile 29 × 194 × 12 = 67.512 aday gözlemden 52.938'i (%78,41) ölçülebilir, 7.520'si sıfır. Örtüşme kaldırıldığında 51 hedef ayında 7.640 benzersiz ölçülebilir ürün-ay kalıyor. İlk 21 başlangıçta ortalama kapsam %84,69, son 8'de %61,93. Geç grupta başlangıç başına 59–61 ürünün 12 ayının hiçbiri ölçülemiyor. Eksikler rastgele varsayılmamalı. Başlangıç bazında kapsam %60,05–94,07 arasında. Sadece hayatta kalan ürünlerden oluşan yeni bir alt küme ile başarı ilan edilemez.

`artifacts/evaluations/repeat-gbp/` altındaki `cereal.csv`, `cereal-pace.csv`, `stability/origins.csv`, `cereal-bias.csv` ve `cereal-spike-diagnostics.csv` özetlerini yeniden hesapladım. Eski WCER modellerinin tümünü yeniden eğitmedim.

- Ocak 1993 başlangıcında 1.871 ürün-ayda mevsimsel %46,38, medyan %33,82, promo %31,83. Bu dönem yöntem seçiminde kullanıldı. Temmuz 1992 için %29,56 yalnız trim modelinin tek başlangıç sonucu.
- 21 başlangıçta partial %31,57, middle %31,75. 29 başlangıçta middle her seferinde promo'yu geçti. Başlangıçların eşit ağırlıklı ortalaması WAPE %32,42, bias −%11,77. En düşük middle WAPE %30,56. Pooled %34,64 / −%2,02 ve targeted %33,13 / −%6,89. Bu bias değerleri tüm satırlar birleştirilerek hesaplanan toplam bias ile karıştırılmamalı.
- `cereal_spikes.diagnose` yalnız geçmiş medyanı pozitif, ölçülebilen 48.138 tahmini kullanıyor. Başlangıç yüzdelerinin ortalaması olarak sıçrama sıklığı %12,73, mutlak hata payı %54,99, eksik tahmin payı %80,98. SALE yoğunluğu hata payı %53,04, kesişim %47,15. Sıçrama Brier ortalaması 0,10451, sabit 0,11127. 25/29 kazanım bağımsız 29 tekrar sayılmaz. Ana puanda kalan 4.800 gözlem bu tanının dışında.
- `cereal_stability.summarize` ürün geçmişini birlikte yeniden örnekliyor. Ürünler arası ortak şokları ve yeni zaman dönemlerine genellemeyi bu aralık tek başına ölçmez. Aynı hedef ayındaki ürünleri ve örtüşen tahminleri birlikte koruyan zaman bloklarıyla duyarlılık analizi yapın. İki kısa tarihsel parçadan güçlü anlamlılık iddiası çıkarmayın.

## Çalıştırılan kontroller

Proje kökünde aşağıdaki seçili testlerde 69 geçti. FastAPI test istemcisi bağımlılık uyarısı verdi. Bu kapsam canlı sisteme geliş gecikmelerini veya tüm uygulamayı doğrulamaz.

```powershell
$env:PYTHONPATH='backend;scripts'
$tests=(Get-ChildItem scripts/test_cereal*.py).FullName
backend/.venv/Scripts/python.exe -m pytest -p no:cacheprovider -q backend/tests/test_experiment_v2.py backend/tests/test_pooled_features.py backend/tests/test_model_series.py scripts/test_hurdle_gbp.py scripts/test_repeat_gbp.py @tests
backend/.venv/Scripts/python.exe -m app.experiment_v2 docs/contracts/experiment-v2.json docs/contracts/seen-periods-v2.json
```

Son komut mevcut taslaklar için beklendiği gibi hazırlık engelleri bildiriyor. `test_repeat_gbp.py` geleceğin tutar ve karşı tarafını değiştiriyor. `test_cereal_spikes.py` gelecekteki bütün kanalları NaN yapıp tahmin, olasılık ve geçmiş ölçeğinin değişmediğini kontrol ediyor. Yeni model, kohort, normalizasyon ve karışım ağırlıkları için de bu kontroller ayrıca uygulanmalı.

## Iowa · IA-REV-01 geliştirme verisi

[Iowa Department of Revenue yıllık ürün siparişleri](https://data.iowa.gov/catalog/dataset/1251), mağazaların toptan alımlarını temsil ediyor. [Kaynak kaydı](ASTRA_IOWA.md) ve [önceden belirlenen deney](ASTRA_FOLLOWUP.md) ayrı tutuldu. İleri yıllar açılmadı. 2012–2016 arasındaki 60 ay artık geliştirme verisidir. Ürün cirosu `ordered_on` ayına göre USD cinsinden `sales_dollars` toplamıdır. Tarihsel kayıtların ilgili kapanışta erişilebilir olduğu varsayılıyor. Sonradan düzeltme veya yayın gecikmesi gözlenemiyor.

Proje kökünden `backend/.venv/Scripts/python.exe scripts/astra_iowa_data.py 2012 2013 2014 2015 2016` çalıştırıldı. Tek yıl da verilebilir. Betik bu beş yılın dışındaki girdileri reddeder. Her ZIP içindeki dört CSV parçası birlikte gruplandı. 2014'ün yarım indirmeleri kullanılmadı. `artifacts/evaluations/astra/iowa/YYYY.csv` ve `YYYY.json` üretilir. JSON içinde kaynak, çıktı ve betik SHA-256 değerleri, parça CRC32 ve satır sayıları, ay başına sipariş günü, boş alan ve anahtar kontrolleri var. CSV'ler tekrar okunup hash, benzersiz anahtar ve tutar maskesi kontrol edildi.

| Yıl | Kaynak satır | Ürün | Kayıtlı ürün-ay | Tutarı bilinmeyen ürün-ay | Kohortta kayıtsız ürün-ay | Kohort ciro payı |
|---|---:|---:|---:|---:|---:|---:|
| 2012 | 2.082.059 | 3.146 | 21.066 | 2 | 7.194 | %98,98 |
| 2013 | 2.063.763 | 3.359 | 22.345 | 0 | 5.960 | %98,38 |
| 2014 | 2.097.796 | 3.592 | 24.796 | 0 | 8.086 | %94,24 |
| 2015 | 2.184.483 | 3.595 | 24.945 | 0 | 10.197 | %90,66 |
| 2016 | 2.279.893 | 3.724 | 25.008 | 0 | 11.195 | %88,80 |

Toplam 10.707.994 işlem satırı, 6.608 farklı ürün ve 118.160 kayıtlı ürün-ay. `item` tüm yıllarda metin okunmalı. 2016'da alfasayısal kimlik de var. Ürün, mağaza, işlem kimliği ve şişe miktarı boş değil. Yıl içinde yinelenen `invoice_id` yok. Her ay 16–23 farklı sipariş tarihi var. Tüm ayların bulunması tek tek her işlemin kaynakta olduğunun kanıtı değildir.

- `gross` bilinen pozitif tutarların toplamı, `returns` negatiflerin mutlak tutarı. Bu yıllarda hiç negatif tutar yok. İade bilgisinin bütünüyle raporlandığı çıkarılamaz. `stores` o ay satırı olan tekil mağaza sayısı. Geleceğin mağaza, birim, sipariş günü ve tutar bilgileri sadece sonuç incelemesinde kullanılabilir.
- Ocak 2012'de 35920 ve 38180 ürünlerinde sırasıyla 3 ve 7 tutar boş. En az bir eksik tutarlı işlem içeren ürün-ayda `cash` bilinmiyor. Eksik tutarlı işlem sıfıra çevrilmedi. Çıktı CSV'si yalnız kayıtlı ürün-ayları içeriyor.
- İlk 24 ayda hiç eksik tutarı olmayan ve en az 6 pozitif ayı olan 2.166 ürün sabitlendi. Paylar ilgili yılın bilinen cirosundan geriye dönük hesaplandı. Sabit kohort dışındaki satışlar zamanla artıyor. Tüm şirket toplamına eşitlemek uygun olmaz.
- 2014–2016 boyunca kohortta açıkça kayıtlı tek bir sıfır ürün-ay var. Deneyin sıfırlarının neredeyse tümü aylık sipariş defterinde o ürün için satır bulunmamasından geliyor. Kayıtsız ayda sıfır sipariş varsayımı satıştan çekilme, stok yokluğu, kod değişikliği ve veri kaybını ayıramaz. Bağımsız doğrulama öncesinde raporlama kapsamı ve kimlik devamlılığı teyit edilmeli. Ürünler değerlendirme sonrası ayıklanmamalı.

## 13 Aralık son kontrol

- WCER ve Iowa için gelecek değerlerini bozma testleri geçti. OOF karışımı mevcut hedefi okumuyor. İç eğitim örneklerinin ürün havuzu dış başlangıçta bilinen sabit kohort. İç erken yıllardaki hayatta kalma koşullanması yeni ürünlere aktarım riski taşır.
- IA-TEST-01 seçimi ilk geliştirme başlangıcına bakıldıktan sonra yazıldı. 2017 açılmadan önce tahmin, kod ve model kilidi oluşturuldu. Sonraki tasarıma başarısızlığın bilgisi girdi. 2017 bağımsız test olarak tekrar kullanılmadı.
- IA-FWD-03 için [protokol](ASTRA_FORWARD_PROTOCOL.md) önceden yazıldı. Üç arşiv sırayla indirildi. İlk tahmin indirmelerden önce, diğer tahminler ilgili dosyanın satırları okunmadan önce kaydedildi. Yalnız tamamlanmış geçmiş yıllar bir sonraki modelin eğitimine katıldı. Veri dosyalarının fiziksel erişimi ayrık güvenlik alanıyla engellenmedi. Yerel hash kayıtları dış zaman damgası veya kriptografik imza değildir.
- 2020'de ilk okuma satır doğrulamasında durdu. Önceden kilitli kodu ve tahminleri koruyup [tam satır eşitliği denetiminden](../scripts/astra_verify_export.py) geçen türetilmiş arşivi ayrı bir giriş yönlendiricisiyle verdik. 416.410 aynı satırın ikinci kopyası çıkarıldı. Tarih veya ürün seçimi yapılmadı. [Ham veriden yeniden puanlama](ASTRA_REPLICATION.md) aynı sonucu verdi.
- Görülmüş dönem listesine dominicks-wcer ile iowa-liquor-sales eklendi. Alternatif kaynak adlarında da aynı fiziksel arşivler tüketilmiş sayılmalı. 2021 için yalnız tahmin var. Hiçbir 2021 gerçekleşmesi okunmadı.

## 14 Aralık · IA-CATALOG-04 / IA-REPEAT-05

Satırı olan ürünler yalnız başlangıç öncesinden belirlenir. Eğitim örneklerinin içinde de ek ürünün ilk kaydı iç başlangıçtan öncedir. Ek ürün tanımı dış tahmin tarihinde bilinen 2012–13 çekirdek listesinin tümleyenidir. İlk iç eğitim yıllarında bu koşullanma nedeniyle iç örnekler bağımsız geriye dönük test olarak kullanılamaz. Mağaza özetleri yalnız geçmiş 12 aylık kesimden gelir. Hedef yıl mağaza devamlılığı ve en iyi çarpanlar salt tanıdır. Kapsam ve gelecek değişmezliği otomatik sınandı. Önceki dört tahmin kilidi eşleşti. Çekirdeğin tüm tahminleri, iki koşunun gerçekleri ve başlangıç ürün kümeleri ayrı betikle kontrol edildi. Üç tarih daha önce tüketildi. 2021 açılmadı.

## 14 Aralık · IA-TIMING-06, IA-RISK-07 ve GBP-MIX-08

Aylık kategori ve tedarikçi kayıtları 2012–2019 ile sınırlı, her eğitim ve çıkarım başlangıcından önce filtreleniyor. Geçmiş kimlikleri güncel sınıflandırmaya göre geriye dönük yeniden etiketleme riski kaynakta dışlanamıyor. Akran toplamından ürünün kendisi çıkarılıyor. Sıfır satış olasılığı ve miktar modellerinde gelecek işlem ve kodlarını değiştiren test geçti. Ağırlıklar 2014–2016 kapanmış tahminlerinden yeniden hesaplanabilir, 2017 sonrası etiketler ağırlık seçimine girmedi. Tasarım geçmiş değerlendirme sonuçlarından etkilendi. 2018–2020 geliştirme olarak kalıyor.

GBP'de hedef gerçekleşmeleri yalnız puanlamada kullanıldı. Eğitim örneklerinde geçmişte kapanmış hedef şirket tutarı etiket ölçeği ve ağırlıkta kullanılıyor, çıkarım girdisi olmuyor. Gelecek müşteri/ürün kimliklerini ve tutarları değiştiren otomatik testte kohortlar, tahminler ve aylık kantiller değişmedi. Kayıtlı gerçekler canonical CSV üzerinden yeniden oluşturuldu. Veri yayım anı bilinmediğinden geçmiş işlemlerin kapanışta erişilebilir olduğu varsayımı sürüyor.

## [GBP-BULK-09 ve DC-OPEN-10](ASTRA_BULK_RESULTS.md) · 14 Aralık 2026

Gelecek GBP tutarı ve kimliği, iç dönem tutarı, DataCo gelecek sevk tarihi, yeni sipariş tutarı ve nihai durum değişim testleri geçti. Gerçek aylık paylar yalnız tanıda. DataCo plan revizyon geçmişi ve ürün kapsamı doğrulanamıyor.

[IA-FAMILY-11](ASTRA_FAMILY_RESULTS.md) · Iowa 2018–2020 geliştirme. iowa/catalog/family/29bc475854e15887. Karma kayıpta ek ürün WAPE %47,03, risk_mix %45,51. RMSE koruması sağlanmadı. Ret. 2013 iç başlangıçlarında sonradan belirlenen grup yerine o gün bilinen tüm kodlar alındı. 2021 kapalı.

## [Iowa 12–16 · 14 Aralık 2026](ASTRA_RECURRENCE_RESULTS.md)

İç ve dış geçmişleri kesip gelecekteki ürünleri kaldırarak düzenli ürün modeli yeniden üretildi. Günlük tarih sınırı, gelecek değişimi ve kapalı kalibrasyon testleri geçti. Yedek risk_mix kayıtlı tahmin. 2019 hata örneği tasarımı etkiledi. Bağımsız doğrulama yok.

## [IA-LOCK-17 · 14 Aralık 2026](ASTRA_2021_RESULTS.md)

Tahmin ve puanlama kilidi indirmeden önce oluşturuldu. 2021 tüketildi. 526.119 birebir tekrar çıkarıldı. 118.860 hücre ikinci hesapla doğrulandı.

## [Iowa 18–20 · 14 Aralık 2026](ASTRA_ANNUAL_RESULTS.md)

2012–2020 geliştirme verisi. 12 aylık yıllık etiketler kesimde kapalı. Sonraki değerler değiştirilerek tahmin sabitliği test edildi. Gerçekleşme kullanan sınır hesabı yalnız sonradan ayrı betikte.

## [Iowa 21–22 · 14 Aralık 2026](ASTRA_ADOPTION_RESULTS.md)

2012 başlangıcından kaynaklanan gözlem sınırı için ilk iç kesim 2014 yapıldı. İlk koşu geçersiz. Gelecek mağaza sayısı ayrı sonradan tanı hesabında. 2021+ kullanılmadı.

## [Iowa 23–25 · 14 Aralık 2026](ASTRA_PULSE_RESULTS.md)

Grup düzeltmesi yalnız önceki üç kapanmış Ocak yolundan. Gerçekleşmeli alt sınırlar ayrı tanı betiğinde. 2021+ kullanılmadı. 124 test geçti.

## [Iowa 26–27 · 14 Aralık 2026](ASTRA_QUANTITY_RESULTS.md)

Fiyat kitaplarının kesim öncesi sürümü doğrulanmadı, modele alınmadı. Gerçekleşmiş fiyat yalnız tanıda. Üç eğitim takviminde gelecek değişim testi geçti.

## 14 Aralık 2026 · 28–30 ve UK MMO

MMO 2012–2024 görüldü. 2025 tutarları ham dosyada mevcut, okuyucular hariç tutuyor. GBP-BOUND-29 geleceği kullanan tanı hesabıdır. Uygulamaya girmez.

[Deneyler 28–30](ASTRA_VARIANCE_RESULTS.md) · [UK MMO veri ve sonuçları](ASTRA_MMO_RESULTS.md)

## [CER-PLAN-31 ve CER-CYCLE-32 · 14 Aralık 2026](ASTRA_PLAN_RESULTS.md)

Geçmiş senaryo %33,47, 52 haftalık takvim %32,32 WAPE. İki aday elendi. %27,93 yalnız gerçekleşmiş fiyat ve kampanya tanısıdır. Sonraki araştırma için tahmin öncesi tarihli plan verisi aranmalı. MMO 2025 ve Iowa 2022+ kapalı.

## [CER-RIVAL-33, CER-CHOICE-34 ve CER-TIMING-35 · 14 Aralık 2026](ASTRA_RIVAL_RESULTS.md)

Rakipli %32,129, rakipsiz %32,127 WAPE. İkisi de 0/29 geçiş. Aynı beş tahmini konveks birleştirmede en iyi olası ortalama %30,986. Gerçek sıçrama zamanı ile %23,955 yalnız tanı. Sıradaki araştırma için tahmin öncesi kayıtlı plan ve sipariş sinyallerine öncelik ver. GBP varsayılanı korundu.

## [CER-PHASE-36, CER-ALERT-37 ve CER-SIZE-38 · 14 Aralık 2026](ASTRA_PHASE36_RESULTS.md)

Ürün döngüleriyle %31,992 WAPE, −%11,20 birleşik bias, 0/29 geçiş. %1 yanlış alarm sınırındaki sıralama tanısında %8,35 duyarlılık. Tutar modeline ek fayda görülmedi. Dış doğrulama yok. Sıradaki hipotez geçmişte kapanmış tahminlerle parasal kayıp farkı öğrenimi. GBP varsayılanı korundu.

[CER-COST-39](ASTRA_PHASE36_RESULTS.md) kapanmış geçmişin bulunduğu 17 başlangıçta değişiklik yapmadı. Ek kazanç yok. 151 test geçti.

## [CER-STORE-40, CER-TRAFFIC-41 ve CER-FOOTPRINT-42 · 14 Aralık 2026](ASTRA_STORE40_RESULTS.md)

Kampanyalı mağaza ağırlığı %31,995, müşteri trafiği %32,050, mağaza kapsamı %31,996 WAPE. Referans own %31,992. Kapsam düzeltmesi yalnız Temmuz 1992 başlangıcında %30 altına indi. ccount geçmiş müşteri sayısı kullanımı kaydedildi. GBP varsayılanı değişmedi.

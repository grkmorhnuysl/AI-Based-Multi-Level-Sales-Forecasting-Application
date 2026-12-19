# Yedinci gün ciro tahmininde %30 WAPE eşiği

25 Kasım 2026 · Ürün bazında ay sonu pozitif satış cirosu · Ayın ilk yedi günü biliniyor.

**Ana bulgu:** Mevcut ürün dağılımını koruyup her ayın kalan cirosunu tek bir katsayıyla düzeltmenin ulaşabileceği en düşük tarihsel WAPE **%31,395**. Bu hesapta ay sonu gerçekleşmelerini görme avantajı bile verildi. Dolayısıyla %30’un altına inmek için en azından bazı ürünlerin birbirine göre tahminini değiştirmek gerekiyor. En büyük fırsat, yedinci günde yüksek kalan ciro beklenen ürünlerde. Hangi ürünün hangi yönde düzeltileceği ise henüz doğrulanmış değil.

## Hatanın bütçesi

Haziran–Kasım 2011’de aynı 2.403 ürün için 14.418 tahmin var. Altı ayın gerçekleşen cirosu 2.652.497,40 GBP, ürün-ay bazında mutlak hataların toplamı 861.955,96 GBP. WAPE bu iki tutarın oranı, **%32,4960**. %30’un altı için aynı satırlarda **66.206,74 GBP’den fazla** net mutlak hata azaltımı gerekiyor (yuvarlanmamış fark 66.206,7438 GBP). Toplam sapma −%4,9149 ve kabul aralığı ±%5. Önceki doğrulayıcının beş puanlık iyileşme eşiği %31,2397. Bu çalışmada daha sıkı olan **WAPE < %30** koşulu kullanılacak. [Mevcut doğrulayıcı](../scripts/verify_day_seven_target.py)

| Ay | Ürün bazlı WAPE | Tüm mutlak hatadaki pay | Aylık toplam sapma |
|---|---:|---:|---:|
| Haziran | %35,32 | %14,76 | +%0,34 |
| Temmuz | %33,53 | %14,08 | −%4,85 |
| Ağustos | %34,00 | %14,26 | +%1,78 |
| Eylül | %37,50 | %19,97 | −%14,87 |
| Ekim | %32,37 | %17,35 | +%3,31 |
| Kasım | %26,05 | %19,58 | −%10,42 |

Haziranda toplam ciro neredeyse tutarken ürün hatası %35,32. Fazla ve eksik tahminler toplamda birbirini götürüyor. Kasımda ürün hatası %30’un altına inse de toplam ciro %10,42 düşük kaldı. İki ölçüt bu nedenle ayrı izlenmeli. Eylül tek başına hatanın beşte birini taşıyor. Altı gözlemle bunun her eylül tekrarlanan bir mevsim etkisi olduğu söylenemez.

| Yedinci gün tahmininden tanımlanabilen grup | Ürün-ay | Mutlak hata | Hata payı | Net tahmin eksi gerçekleşme |
|---|---:|---:|---:|---:|
| Her ay kalan ciro tahmini en yüksek 481 ürün | 2.886 | 666.063 GBP | %77,27 | −29.448 GBP |
| Aynı aylarda diğer ürünler | 11.532 | 195.893 GBP | %22,73 | −100.919 GBP |
| İlk yedi günde cirosu sıfır ürünler | 7.948 | 89.376 GBP | %10,37 | −67.055 GBP |

Son satır ilk iki grupla kesişir. Üst grubun hatasını yaklaşık **%10** azaltmak, diğer ürünlerin hatası sabit kalırsa tarihsel eşiği geçmeye yeter. Buna karşılık net eksik tahminin çoğu diğer ürünlerde. Üst gruptaki her tahmini topluca artırmak veya azaltmak ters yönde hata yapan ürünleri kötüleştirebilir. İlk haftası sıfır ürünleri tek başına hedeflemek ise bu gruptaki hatanın yaklaşık dörtte üçünü gidermeyi gerektirir.

**Tanıyı yeniden üretme.** Girdi `artifacts/evaluations/day-seven-catboost-huber-increment.csv`. Her satır için mutlak hata `abs(forecast - actual)`, sıralama değişkeni `forecast - observed`. Üst grubu her ay azalan sırada ilk 481 satırdan oluştur. Aylık ölçek sınırı için kalan tahmine `r = forecast - observed`, kalan gerçekleşmeye `y = actual - observed` de. Her ay pozitif r satırlarında y/r oranlarının r ile ağırlıklı medyanını k olarak al. Bu değer mutlak hatayı en aza indirir. Sıfır r satırlarını da skora katarak `observed + k*r` tahminini değerlendir. Toplam mutlak hata 832.747,58 GBP. Sapma sınırı dahi uygulanmadan hedefin 36.998,36 GBP üzerinde kalır. Bu sınır yalnız bu düzeltme ailesi için geçerlidir.

## Denenmiş yolların öğrettiği

Son kayıtlı Huber düzeltmesi WAPE’yi %32,6131’den %32,4960’a indirdi. Aynı deneyde Tweedie katkısına seçim döneminde sıfır ağırlık verildi. Haftalık tahmin, müşteri tekrar siparişi, müşteri bütçesi, ürün benzerliği, sepet, fiyat ve stok hareketleri de araştırıldı. Yeni bir model ailesi denemeden önce **aynı ürünlerde hangi ek bilginin hatanın yönünü öngörebildiği** ölçülmeli. Mevcut deneyler işlemsel verinin erişebileceği mutlak alt sınırı göstermiyor. [Deney geçmişi ve tekrar üretim komutları](evidence/aylik-ciro-guncellemesi.md)

## Uygulama sırası ve kararlar

1. **Önce karşılaştırmayı sabitle.** Mevcut Huber tahminini referans olarak dondur. Eğitim aylarını ileri doğru kaydırarak her eğitim satırı için yalnız daha eski kapanmış aylardan üretilmiş referans tahmini hazırla. Ayın 7’sinden sonra kaydedilen girdileri kes. Her aday için aynı ürün-ay anahtarlarını, gerçekleşmeleri, ilk hafta cirosunu ve tahminin bilinen cirodan küçük olmadığını doğrula. WAPE’yi aylık yüzdelerin ortalaması yerine toplam mutlak hata üzerinden hesapla.
2. **Yüksek cirolu ürünlerde hatanın yönünü öğren.** İlk deneyde ay içinde tahmini kalan cirosu en yüksek beşte biri önceden seç. Bu grupta mevcut tahminin GBP cinsinden işaretli hatasını önceki aylardan öğren. İki açıklayıcı sinyali ayrı ayrı sına: ilk hafta cirosunun geçmişte olağan sipariş büyüklüğünü aşan faturalardaki payı ve düzenli müşterilerin o ayki ilk hafta alımlarının kendi geçmiş takviminden sapması. Büyük tek seferlik satış ile devam eden talebi ayırma hipotezini, düzeltmesiz Huber ve aynı gruba tek sabit düzeltme uygulayan iki kontrolle karşılaştır. Eski yoğunlaşma ve tekrar sipariş deneylerine göre fark, güncel Huber hatasını ve yüksek hacimli grubu doğrudan hedeflemek. Üst grupta kazanılan GBP’yi, tüm portföy WAPE’sini ve sapmayı birlikte kaydet.
3. **İlk haftası sessiz ürünlerde eksik tahmini ayrı ele al.** Önce geçmiş satış sıklığına göre düzenli ve seyrek ürünleri ayır. Kalan dönemde satış olasılığını ve satış olduğundaki tutarı geçmiş kapanışlardan tahmin et. Önceki iki parçalı modelle aynı girdiler üzerinde kıyasla. Ek deney olarak haftalık ve iki haftalık geçmişten üretilen tahminleri, yalnız seçim aylarında belirlenen ağırlıkla birleştir. Satışın geldiği ve gelmediği satırlardaki GBP kazanç/kayıplarını ayrı raporla. Literatürde farklı zaman ölçeklerini birleştirme seyrek talep üzerinde sınanmıştır. Bu projedeki katkısı deneyle ölçülecek. [Petropoulos ve Kourentzes, Forecast Combinations for Intermittent Demand](https://researchportal.bath.ac.uk/files/147059575/JORS_2015_post_print_.pdf)
4. **Gerçek açık sipariş arşivi varsa ürün bazlı ileri bilgi ekle.** Yedinci gün kapanışında sistemde görülebilen açık adet, tutar ve beklenen fatura ayını eşleştir. Mevcut araçla aynı kapsamda üç tahmin karşılaştır: Huber, sipariş girdisiz eş model ve sipariş girdili model. Özellikle yüksek hacimli ve ilk haftası sessiz ürünlerdeki katkıyı ölç. Sipariş arşivinin kapsamadığı ayları sıfır siparişle doldurma. Aynı işletmenin tarih damgalı arşivi yoksa bu adımı beklet. [Hazır deney aracı ve veri sözleşmesi](../scripts/open_order_revenue.py)
5. **Katkıları birleştir ve kararı kaydet.** Her düzeltmeyi önce tek başına, sonra birlikte karşılaştır. Seçim aylarında toplam mutlak hata düşmüyorsa veya ±%5 toplam sapma korunamıyorsa adayı ele. Ay başına WAPE ve sapmayı da yayımla. Bir iyileşme tek aya dayanıyorsa o ay dışarıda kaldığında elde edilen farkı ayrıca ver. Her koşu için veri kesimi, parametreler, ürün kapsamı, referansa göre GBP farkı ve karar saklansın.

**Başarı iki aşamada değerlendirilecek.** Haziran–Kasım 2011 daha önce birçok kez incelendi. Burada WAPE < %30 ve |toplam sapma| ≤ %5, yalnızca tarihsel hedefin geçildiğini gösterir. Genelleme iddiası için yöntemi ve eşikleri kilitledikten sonra hiç kullanılmamış, aynı kapsamda tam kapanmış aylarda ileriye dönük ölçüm gerekir. Böyle dönem temin edilemezse raporda tarihsel sonuç ile bağımsız doğrulamanın durumu ayrı belirtilmeli.

## İlk deney turu · 25 Kasım 2026

Huber tahmin dosyası Haziran–Kasım dönemini kapsıyor. Daha erken aylar için aynı nihai tahmin bulunmadığından yüksek hacim düzeltmesi haziranda sıfırla başladı. Temmuzdan itibaren her ay yalnızca önceki kapanışların Huber hataları kullanıldı. Bu geriye dönük çalışma canlı test sayılmaz. Ürün başına önceki 180 günün yüzde 90’lık fatura tutarını aşan ilk hafta faturalarının ciro payı ve düzenli müşterilerin erken alışveriş durumuna bağlı kalan talep değişimi ayrı ayrı sınandı. Üst 481 üründe her sinyalin grupları için geçmiş işaretli hatanın medyanı, ortak medyana doğru daraltıldı.

| Aday | WAPE | Toplam sapma |
|---|---:|---:|
| Huber referansı | %32,4960 | −%4,9149 |
| Üst gruba ortak medyan düzeltmesi | %32,3281 | −%7,7750 |
| Büyük fatura payı | %32,3514 | −%8,2250 |
| Alıcı takvimi | %32,3279 | −%7,6943 |
| İki sinyalin eşit ortalaması | %32,3267 | −%7,9596 |
| Aynı düzeltme, üst grubun toplamı korunarak | %32,8054 | −%4,9149 |
| İlk haftası sessiz ürünlerde haftalık ve iki haftalık tahmin | %32,5753 | −%4,2393 |
| Üst gruptaki değişimi diğer ürünlere aktararak aylık toplamı koruma | %32,9854 | −%4,9149 |

İki sinyalin birleşimi ortak medyandan yalnızca 36,91 GBP fazla hata azalttı. En büyük etki, üst grupta tahminleri genel olarak aşağı çekmekten geldi ve sapma sınırı aşıldı. Sessiz ürün deneyinde, önceki yedi gün satışı sıfır olan tarihsel pencereler kullanıldı. Satış olasılığı ile pozitif tutarın çarpımı, 7 ve 14 günlük ölçeklerde hesaplanıp ortalandı ve Huber tahminine %25 ağırlıkla eklendi. Sapma iyileşti ancak mutlak hata 2.103,06 GBP arttı. Bu ilk koşuda geçmiş satış sıklığına göre alt gruplama ve önceki iki parçalı modelle eş karşılaştırma yapılmadı.

**Karar.** Referans korunuyor. Sonraki iç veri deneyinde ilk haftası sessiz ürünleri geçmiş satış sıklığına göre ayırıp ek katkıyı eski iki parçalı modelle aynı girdilerde ölç. Açık sipariş deneyi için eşleşen tarih damgalı sipariş ve kapsam arşivi gerekiyor. Bu turda böyle bir arşiv kullanılmadı.

Tekrar üretmek için aşağıdaki komutu depo kökünden çalıştır. Çıktı yolu yeni olmalı. Birleşik ve aktarım tahminleri mevcut doğrulayıcıda 14.418 satırda ayrıca kontrol edildi.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_high_value_residual.py artifacts/evaluations data/canonical/online_retail_II.csv artifacts/evaluations/day-seven-high-value-joint-rerun.csv
~~~

## Sessiz ürünlerde geçmiş satış sıklığı · 25 Kasım 2026

Ay başlamadan önceki 12 haftanın en az altısında satış yapan ürünü düzenli olarak sınıflandırdık. İlk yedi gün cirosu sıfır olan 7.948 ürün-ayın 1.264’ü düzenli, 6.684’ü seyrek grupta. Her ay ve grup için üç seçenek karşılaştırıldı. Bunlar Huber, önceki deneyin haftalık/iki haftalık karışımı ve aynı girdilerle eğitilmiş eski iki parçalı model ile doğrudan model arasındaki tahmin farkının %25’ini Huber’e ekleyen düzeltmedir. Her seçenekte grubun toplam tahmini korundu. Haziranda Huber kullanıldı. Sonraki aylarda her grup için yalnız daha önce kapanmış aylardaki birikimli mutlak hatası en küçük seçenek kullanıldı.

| Huber’e göre ek mutlak hata (GBP) | Düzenli | Seyrek |
|---|---:|---:|
| Haftalık ve iki haftalık karışım | +398,88 | +1.341,60 |
| İki parçalı modelin ek katkısı | +68,71 | +9,49 |
| Önceki aylardaki hataya göre seçim | 0,00 | +6,17 |

Doğrulayıcı 14.418 satırda %32,496248 WAPE ve −%4,914875 sapma verdi. Huber’in WAPE’si %32,496015. Bu kurulum iki grupta da ürünler arası dağılımı iyileştirmedi. Grup toplamları sabit tutulduğundan, sıklığın grup toplamını tahmin etmedeki değeri bu deneyle ölçülmedi. Karar Huber’i korumak. Sonuç tarihsel kontrol dönemine aittir.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_quiet_frequency.py artifacts/evaluations data/canonical/online_retail_II.csv artifacts/evaluations/day-seven-quiet-frequency.csv
backend/.venv/Scripts/python.exe scripts/verify_day_seven_target.py artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-quiet-frequency.csv selected
~~~

İlk komut önceki deneyin day-seven-high-value-joint.csv çıktısını kullanır. Çıktı adı mevcutsa yeni bir dosya adı seçilmelidir.

## Grup toplamlarını düzeltme · 25 Kasım 2026

İlk hafta satış yapan ürünler ile sessiz düzenli ve sessiz seyrek ürünlerin kalan ciro paylarını yeniden dağıttık. Aylık toplam, bilinen ilk hafta cirosu ve grup içindeki kalan ciro oranları korundu. Haziranda Huber kullanıldı. Her sonraki ayda sessiz gruplar için 0,75 / 0,9 / 1 / 1,1 / 1,25 / 1,5 çarpanları arasından yalnız önceki ayların toplam ürün bazlı mutlak hatasını en aza indiren seçenek uygulandı. Çarpanlar aylık toplamı korumak için yeniden ölçeklendi.

| Yöntem | Altı aylık WAPE | Toplam sapma |
|---|---:|---:|
| Huber | %32,496015 | −%4,914875 |
| Sessiz düzenli ve seyrek ürünlere ayrı çarpan | %32,368613 | −%4,914875 |
| Tüm sessiz ürünlere ortak çarpan | %32,367343 | −%4,914875 |

Ortak çarpan tarihsel karşılaştırmada 0,128672 puan kazandırdı. Ayrı çarpanların tercih edildiği tek ay ağustostu. İki sürüm de 14.418 satırda doğrulandı. Aralarındaki çok küçük fark ve kontrol döneminin tekrar kullanılması bağımsız üstünlük iddiasını desteklemiyor.

Sınır hesabında her ayın gerçekleşmesi bilindikten sonra üç grubun her birine ayrı, sürekli bir çarpan verildi. Aylık toplamı koruma koşulu da kaldırıldı. Bu iyimser alt sınır %31,294341 WAPE. %30 hedefi için grup içinde kalan ciro paylarını değiştiren bir ürün sinyali gerekiyor. Sonraki deney için karşılaştırma noktası %32,367343 olan ortak çarpanlı adaydır.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_frequency_totals.py artifacts/evaluations/day-seven-quiet-frequency.csv artifacts/evaluations/day-seven-frequency-totals-ablation.csv
backend/.venv/Scripts/python.exe scripts/verify_day_seven_target.py artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-frequency-totals-ablation.csv pooled
~~~

## Beş puanlık yeni hedef · 25 Kasım 2026

Referans, ortak sessiz ürün çarpanlı %32,367343. Beş yüzde puan düşüş için aynı 14.418 satırda WAPE en fazla %27,367343 ve toplam sapma ±%5 olmalı. Gerekli ek mutlak hata azalması 132.624,87 GBP. İlk 100 ürün her ay kalan ciro tahminine göre seçildiğinde bu alt grubun hatası 366.883,64 GBP. Kazancın tamamı burada sağlanacaksa grubun hatası %36,15 düşmeli.

M5 perakende yarışmasındaki başarılı çözümler birden fazla ürünün verisinden öğrenen ortak LightGBM modellerini ve bunların bileşimlerini kullandı. Amazon araştırması da ortak modellerle olasılıksal perakende talebi tahmini uyguluyor. Bu çalışmada M5’in yöntem fikri uyarlandı. Yarışmanın veri seti ve puanlama ölçütü farklı. [M5 Accuracy](https://doi.org/10.1016/j.ijforecast.2021.11.013) · [Amazon araştırması](https://cdn.amazon.science/68/94/93cae3094bb2be29556247c01e1d/probabilistic-demand-forecasting-at-scale.pdf)

- Ortak XGBoost modeli haftalık geçmiş kesimlerden 21 ve 24 günlük hedefler öğrendi. Eğitim hedefi ilgili ay başlamadan kapanmış olmalıydı. Mutlak hata ve log ölçekte kare hata denendi. Huber tabanına eklenen pay önceki kontrol aylarından seçildi. Tam kapsam sonucu %32,397557 WAPE ve −%4,914875 sapma.
- Aynı gerçekleşmeleri ve yedinci gün tutarlarını taşıyan 60 farklı mevcut tahmin karşılaştırıldı. İlk hafta satışı olmayan, ilk 481’deki aktif ve diğer aktif ürünler için ayrı ağırlıklarla, geleceği bilen tanısal karışım dahi ±%5 sapma içinde %32,265778 WAPE’ye indi. Bu hesap tahmin skoru olarak kullanılmadı. Yalnız önceki kapanışlarla, referansa en az %75 ağırlık vererek seçilen karışım %32,393804 WAPE ve −%4,914875 sapma verdi.
- Adet bilgisinin potansiyeli için tanısal hesap yapıldı. En yüksek kalan ciro tahmini olan 100 ürünün, ay sonuna kadar fiilen gerçekleşen adetleri son 84 günün adet ağırlıklı ortalama fiyatıyla çarpıldı. Bu değer ile mevcut kalan ciro tahmininin eşit karışımı %27,107801 WAPE ve −%4,359383 sapma verir. Bu hesap gelecekteki adetleri kullanır ve canlı tahmin performansı değildir. Eşleşen açık sipariş arşivinin yeterli kapsamı veya beklenen katkısı bu sonuçtan türetilemez.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_weekly_pool.py data/canonical/online_retail_II.csv artifacts/evaluations/day-seven-frequency-totals-ablation.csv pooled artifacts/evaluations/day-seven-weekly-pool.csv
backend/.venv/Scripts/python.exe scripts/day_seven_blend_frontier.py artifacts/evaluations/day-seven-frequency-totals-ablation.csv artifacts/evaluations artifacts/evaluations/day-seven-blend-frontier.csv
~~~

Aynı haftalık deney XGBoost ve LightGBM ile ürün kodu kategorik girdi ve 90 günlük eğitim yarı ömrü kullanılarak tekrarlandı. Her iki yöntemde önceki ayların hatasına dayalı seçim, her ay sıfır katkı tercih etti. LightGBM’in %20, %35, %50, %65 ve %80 kantillerini öğrenip aylık toplamı bu kantiller arasından dağıtan sürümü de her ay sıfır katkı seçti. En az katkılı sabit kantil karışımı (%25) %32,470989 WAPE verdi. Yalnız en yüksek ciro beklenen 50, 100, 200 veya 481 ürüne düzeltme taşıyan seçim %32,404733 WAPE verdi. Tüm adaylar aynı 14.418 satırda ve aynı yedinci gün cirosuyla doğrulandı. En iyi geçerli skor hâlâ %32,367343 ve sapma −%4,914875.

UCI’nin yayımladığı arşiv fatura işlemlerini içeriyor. Aynı ürün-aylara eşleşen yedinci gün açık sipariş durumları ve kapsama dosyası yerel klasörlerde veya yayımlanan veri setinde bulunamadı. Sipariş katkısı, sipariş olaylarının o gün görülebilen durumları ve beklenen fatura ayı sağlandığında ölçülebilir. [UCI veri sözlüğü](https://doi.org/10.24432/C5CG6D) · [Sipariş verisi sözleşmesi](evidence/aylik-ciro-acik-siparis.md)

~~~powershell
$dir = 'artifacts/evaluations'
$source = "$dir/day-seven-frequency-totals-ablation.csv"
$sales = 'data/canonical/online_retail_II.csv'
$env:PYTHONPATH = (Resolve-Path "$dir/lightgbm-python").Path
backend/.venv/Scripts/python.exe scripts/day_seven_weekly_pool.py $sales $source pooled "$dir/day-seven-weekly-pool-lightgbm.csv" --product-effect --lightgbm
backend/.venv/Scripts/python.exe scripts/day_seven_weekly_pool.py $sales $source pooled "$dir/day-seven-weekly-pool-quantile.csv" --lightgbm --quantile
backend/.venv/Scripts/python.exe scripts/day_seven_quantity_headroom.py $source $sales
~~~

## Benzer ürünlerden yıllık mevsim düzeltmesi · 25 Kasım 2026

Önceki katalog deneyi komşu ürünlerin güncel satış hareketlerini özellik olarak kullanıyordu. Bu koşu, benzer ürünlerin son 56 günlük cirosundaki yıllık değişimi kullanarak geçen yılın aynı ayında yedinci günden sonra gerçekleşen ciroyu güncelledi. Benzerlik yalnız kesime kadar görülmüş katalog açıklamalarından hesaplandı. Ürünün kendi yıllık değişimi, komşuların değişimi ve ikisinin geçmiş ciro gücüne bağlı karışımı ayrı denendi. Düzeltme kapsamı ayda ilk 100, ilk 481 veya tüm ürünlerdi. %25 ve %50 karışım ağırlıkları ile sıfır seçeneği vardı. Aylık toplam korundu ve seçim yalnız önceki kapanışlarla yapıldı.

| Düzeltme kaynağı | Tarihsel karşılaştırmadaki en iyi sabit WAPE |
|---|---:|
| Ürünün kendi büyümesi | %33,769766 |
| Katalog komşularının büyümesi | %32,893090 |
| İki büyüme oranının karışımı | %33,544259 |

Önceki ayların hatasına dayalı seçim altı ayda da referansı tercih etti. Doğrulayıcı aynı 14.418 satırda %32,367343 WAPE ve −%4,914875 toplam sapma verdi. Benzer ürünler bu tasarımda ürünün kendi büyümesini kullanmaktan daha iyi sonuç verdi. %27,367343 hedefi için ek kazanım sağlanmadı.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_peer_seasonal_growth.py artifacts/evaluations/day-seven-frequency-totals-ablation.csv data/canonical/online_retail_II.csv artifacts/evaluations/day-seven-peer-seasonal-growth.csv
backend/.venv/Scripts/python.exe scripts/verify_day_seven_target.py artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-peer-seasonal-growth.csv forecast
~~~

## Satış temposu ve aylık toplam düzeltmesi · 25 Kasım 2026

Kapanmış hareketli pencerelerden eğitilen mevcut portföy modeli, yedinci gün kalan ciro seviyesini tahmin etti. Bu tahmin ile güncel referans arasındaki fark kalan cironun ±%15’iyle sınırlandı. Farkın %25, %50 veya %100’ü ve isteğe bağlı +%2,5 veya +%5 düzeltme denendi. Seçimden önce her aday için yalnız geçmişte kapanmış ayların mutlak hatası ve ±%5 toplam sapma koşulu kontrol edildi. Ürünlerin kalan ciro içindeki ağırlıkları sabit tutuldu.

Seçim yalnız ekimde portföy modeline %25 ağırlık verdi. Çıktı aynı 14.418 ürün-ayda **%32,508696 WAPE ve −%4,524135 toplam sapma** verdi. Referans **%32,367343 WAPE ve −%4,914875 sapma**. Sadece toplam sapmayı her ay iyileştirmeyi hedefleyen düzeltmeler de WAPE’yi artırdı.

Ayrı bir tanısal hesapta her ay ürünler kalan ciro tahminine göre onda birlik dilimlere ayrıldı, ardından her dilimde ilk hafta satış durumu ayrıştırıldı. Boş olmayan 100 ay-dilim-durum grubuna gerçekleşmeler kullanılarak negatif olmayan bağımsız bir çarpan seçildi. Doğrusal program ürün bazında mutlak hatayı en aza indirip toplam sapmayı ±%5 ile sınırladı. En iyi tanısal sonuç %31,538221 WAPE ve −%5,000000 toplam sapma. Bu hesap, gruplara farklı yoğunlukta düzeltme uygulamanın bile grup içi dağılım sabit kaldığında tek başına hedefe ulaştırmadığını gösteriyor.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_total_recalibration.py artifacts/evaluations/day-seven-frequency-totals-ablation.csv data/canonical/online_retail_II.csv artifacts/evaluations/day-seven-total-recalibration.csv
backend/.venv/Scripts/python.exe scripts/verify_day_seven_target.py artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-total-recalibration.csv forecast
~~~

## Tekrar siparişlerde sepet benzerliği · 25 Kasım 2026

İlk hafta alışveriş yapan bir müşterinin mevcut ürün kümesi, önceki 12 ayda alışveriş yaptığı ilk haftaların ürün kümeleriyle karşılaştırıldı. Geçmiş ayın yedinci gününden sonraki ürün cirosu, dört aylık yarı ömürle ağırlıklandırıldı. Sepet benzerliği (Jaccard) bu ağırlıkları değiştirdi. Benzerlikli ve benzerliksiz tahminlerin farkı mevcut referansa eklendi. En az iki geçmiş ilk hafta alışverişi gerekliydi. En yüksek kalan ciro beklenen 100, 481 ve 2.403 ürünle %25, %50 ve %100 katkılar denendi. Aylık toplam korundu.

Ay kapanışlarına göre seçim yalnız temmuzda ilk 481 ürüne müdahale etti ve toplam mutlak hatayı 2.319,59 GBP artırdı. Aynı 14.418 satırda sonuç **%32,454793 WAPE ve −%4,914875 sapma**. Sabit seçeneklerin en iyisi, ilk 481 üründe %25 katkıyla %32,372681 WAPE verdi. Referans %32,367343 WAPE ile önde kaldı. Temmuz kesiminden sonraki satış cirosunu 100 katına çıkaran kontrol, üç ürünün sepet sinyalini değiştirmedi.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_basket_transition.py artifacts/evaluations/day-seven-frequency-totals-ablation.csv data/canonical/online_retail_II.csv artifacts/evaluations/day-seven-basket-transition.csv
backend/.venv/Scripts/python.exe scripts/verify_day_seven_target.py artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-basket-transition.csv forecast
~~~

## Tekrar siparişlerde adet ve alıcı temposu · 25 Kasım 2026

Son 365 günde en az üç ayrı günde satış görülen alıcı-ürün çiftlerinde, alışveriş aralığı ve son alışverişten bu yana geçen günler tekrar sipariş sinyalini belirledi. Eş karşılaştırmada geçmiş medyan fatura cirosu ile medyan adedin son 84 günün adet ağırlıklı fiyatıyla çarpımı kıyaslandı. Alıcı temposu için son 28 günlük harcama son 84 günlük harcama hızına oranlandı. Adet ve alıcı temposunun katkısı ayrı ayrı ve birlikte test edildi. Yalnız yedinci gün kesiminden önceki satışlar kullanıldı ve aylık ciro toplamı korundu.

İlk koşuda her ay önceki kontrol aylarıyla yapılan seçim %32,494268 WAPE verdi. İkinci koşuda seçim Aralık 2010–Mayıs 2011’de arşivlenmiş d4_q0_alloc tahmini üzerinde yapıldı. Güncel referansın bu erken aylara ait tahminleri olmadığı için seçimdeki bu fark kayda değer. Seçim, yalnız en yüksek kalan ciro beklenen ilk 100 üründe adet etkisinin %50’sini taşımayı belirledi. Bu ayar altı kontrol ayı için sabitlendi.

14.418 kontrol satırında **%32,328317 WAPE ve −%4,914875 toplam sapma** doğrulandı. Referansa göre kazanç **0,039026 puan veya 1.035,16 GBP**. Hata haziran ve temmuzda geriledi, diğer dört ayda arttı. İlk 481 ürüne %50 ağırlık veren %32,327250 sonucu sonradan görülen sabit seçenek karşılaştırmasına ait. Kilitli adayın yerine kullanılmadı. Bağımsız dönem sonucu yok. Sabit %27,367343 hedefiyle fark 4,960974 puan.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_buyer_quantity.py artifacts/evaluations/day-seven-frequency-totals-ablation.csv data/canonical/online_retail_II.csv artifacts/evaluations/day-seven-buyer-quantity-locked.csv --selection-source artifacts/evaluations/product-month-start.csv
backend/.venv/Scripts/python.exe scripts/verify_day_seven_target.py artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-buyer-quantity-locked.csv forecast
~~~

## Tekrar siparişlerde alıcıya özgü fiyat · 25 Kasım 2026

Adet sinyali, yakın dönemde ilgili alıcının aynı ürün için ödediği fiyatla yeniden hesaplandı. Son 84 günde n ayrı alışveriş günü olan çiftin fiyatı n/(n+3) ağırlıkla kullanıldı. Kalan ağırlık ürünün ortalama fiyatına verildi. Aralık–Mayıs arşiv tahmini üzerinde yapılan seçim ilk 100 üründe alıcı fiyatlı düzeltmenin tamamını tercih etti.

Haziran–Kasım döneminde aynı 14.418 satırda **%32,323589 WAPE ve −%4,914875 sapma** doğrulandı. Toplam mutlak hata, hedefin sabit referansına (%32,367343) göre 1.160,57 GBP, önceki adet adayına (%32,328317) göre 125,41 GBP azaldı. Aylar arası tutarlılık zayıf. Haziran, temmuz ve ekimde hata azaldı. Eylülde hata 812,86 GBP arttı. Eylül yedinci gün kesiminden sonraki tüm ciro ve adetler 100 katına çıkarıldığında, 2.403 ürünün alıcı sinyali aynı kaldı. Güncel adayın %27,367343 hedefine farkı 4,956246 puan. Kontrol ayları önceki deneylerde kullanılmıştır.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_buyer_quantity.py artifacts/evaluations/day-seven-frequency-totals-ablation.csv data/canonical/online_retail_II.csv artifacts/evaluations/day-seven-buyer-price-locked.csv --selection-source artifacts/evaluations/product-month-start.csv --buyer-price
backend/.venv/Scripts/python.exe scripts/verify_day_seven_target.py artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-buyer-price-locked.csv forecast
~~~

## Düzenli ve diğer alıcılarda satış temposu · 25 Kasım 2026

Yedinci günden önceki 168 günde aynı ürünü en az üç ayrı günde satın alan alıcılar, o ürün için düzenli kabul edildi. Alıcı kimliği eksik işlemler diğer gruba dahil edildi. Her ürün ve alıcı grubu için son 28 gün, ondan önceki 56 günün günlük hızıyla karşılaştırıldı. Aralık–Mayıs arşiv tahmininde, mevcut tahmine uygulanacak ürün kapsamı ve düzeltme ağırlığı seçildi. Aylık toplam korundu.

Aralık–Mayıs seçimi iki grubun düzeltmesini birleştirip tüm ürünlere %25 ağırlıkla uyguladı. Aynı 14.418 satırda **%33,149416 WAPE ve −%4,914875 sapma** doğrulandı. Önceki alıcı fiyatlı aday **%32,323589** ile önde kaldı. Yalnız düzenli alıcı grubuna uygulanan sabit seçeneklerin en düşük tarihsel skoru %32,529282 oldu.

En yüksek kalan ciro beklenen 100 üründe düzenli alıcıların gerçekleşen kalan cirodaki payı aydan aya %16,60 ile %21,96 arasında değişti. Bu pay tahmin girdisi olarak kullanılmadı. Bu tanımın dışında kalan alıcı ve ürün çiftleri, yüksek cirolu ürünlerdeki gerçekleşmelerin çoğunu oluşturdu. Pay, hata dağılımının veya bu gruptaki iyileşmenin üst sınırının ölçüsü değildir.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_buyer_segments.py artifacts/evaluations/day-seven-buyer-price-locked.csv artifacts/evaluations/product-month-start.csv data/canonical/online_retail_II.csv artifacts/evaluations/day-seven-buyer-segments.csv
backend/.venv/Scripts/python.exe scripts/verify_day_seven_target.py artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-buyer-segments.csv forecast
~~~

## Büyük faturaların geliş aralığı · 25 Kasım 2026

Ürün bazında büyük fatura eşiği, ay başlamadan önceki 180 günde fatura tutarlarının yüzde 90’lık diliminden ve en az 20 GBP koşulundan çıkarıldı. Yedinci güne kadar gerçekleşen en az üç büyük fatura günü olan ürünlerde, son büyük faturadan bu yana geçen süreye göre ay sonunda en az bir büyük fatura daha gelme olasılığı tahmin edildi. Bu olasılık, süreyi kullanmayan geçmiş sıklık tahminiyle karşılaştırıldı. Fark tipik eşik üstü tutarla çarpılıp ürüne yansıtıldı. Ay toplamı korundu.

Aralık–Mayıs seçiminde, arşiv tahmini üzerinde en düşük hatayı sıfır düzeltme verdi. Bu seçim Haziran–Kasım döneminin 14.418 satırında **%32,323589 WAPE ve −%4,914875 sapma** üretti. İlk 100 ürüne tam düzeltme, sonradan incelenen tarihsel sonuçta %32,317240 WAPE verdi. Önceden yapılan seçim bu ayarı desteklemediği için yeni en iyi aday olarak kaydedilmedi. %27,367343 hedefi için doğrulanmış yeni düşüş yok.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_invoice_gap.py artifacts/evaluations/day-seven-buyer-price-locked.csv artifacts/evaluations/product-month-start.csv data/canonical/online_retail_II.csv artifacts/evaluations/day-seven-invoice-gap.csv
backend/.venv/Scripts/python.exe scripts/verify_day_seven_target.py artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-invoice-gap.csv forecast
~~~

## Fiyatla birlikte değişen satış adedi · 25 Kasım 2026

Ürün ve sipariş büyüklüğü dilimi için olağan fiyat, ay başlamadan önceki 364 günün medyanıyla tanımlandı. Birbirini takip eden satış haftalarında fiyat endeksi ile satış adedinin log değişimleri arasındaki ilişki ürün bazında hesaplandı. Az fiyat hareketi görülen ürünlerde katsayı sıfıra doğru daraltıldı. Bu katsayı fiyat ve adedin geçmişteki birlikte hareketini ölçüyor. Nedensel fiyat esnekliği olarak yorumlanmamalı.

Yedinci günde yalnız aynı ürün, alıcı ve sipariş büyüklüğü diliminde eşleşen fiyat farkı uygulandı. Salt fiyat etkisi ile birim satış tepkisini de içeren tahmin, dönem öncesinde belirlenen kapsam ve ağırlıklarda karşılaştırıldı. Aralık–Mayıs seçimi ilk 100 üründe fiyat ve adedin birlikte etkisine tam ağırlık verdi. Aynı 14.418 satırda **%32,418288 WAPE ve −%4,914875 sapma** ölçüldü. En iyi geçerli aday **%32,323589 WAPE** ile önde kaldı. Kontrol döneminde sonradan görülen en iyi fiyat ve adet ayarı bile %32,331665 verdi.

Eylülde yedinci günden sonraki fiyat ve adetleri değiştirince 2.403 ürünün iki fiyat sinyali de aynı kaldı.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_price_response.py artifacts/evaluations/day-seven-buyer-price-locked.csv artifacts/evaluations/product-month-start.csv data/canonical/online_retail_II.csv artifacts/evaluations/day-seven-price-response.csv
backend/.venv/Scripts/python.exe scripts/verify_day_seven_target.py artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-price-response.csv forecast
~~~

## Satışın kesilmesinden sonra toparlanma · 25 Kasım 2026

Ürünler, ilk haftadan önceki 84 günde satış yaptıkları gün sayısına ve kesimde son satışlarından bu yana geçen gün sayısına göre gruplandı. Geçmiş haftalık kesimlerde sonraki 24 günlük cironun olağan günlük satış hızına oranı ölçüldü. Sadece tahmin ayı başlamadan önce tamamlanmış hedef pencereleri kullanıldı. Geçmişte en az 12 satış günü olan ve en az 7 gün satış yapmayan ürünlere, benzer kesintilerden sonra görülen medyan toparlanma oranı uygulandı. Ay toplamı korundu.

Aralık–Mayıs arşiv tahmini, uygun tüm ürünlere tam ağırlıkla düzeltme uygulamayı seçti. Her kontrol ayında 91–157 ürün düzeltme kapsamına girdi. Aynı 14.418 satırda **%32,444200 WAPE ve −%4,914875 toplam sapma** ölçüldü. Düzeltmenin sabit kapsam ve ağırlık seçeneklerinin tamamı mevcut **%32,323589 WAPE** sonucundan daha yüksek hata verdi. Sentetik kontrolde, kesim sonrasındaki satışları değiştirince toparlanma katsayıları değişmedi. Bu deney satış aralıklarını sınar ve fiilî stok durumunu ölçmez.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_sales_silence.py artifacts/evaluations/day-seven-buyer-price-locked.csv artifacts/evaluations/product-month-start.csv data/canonical/online_retail_II.csv artifacts/evaluations/day-seven-sales-silence.csv
backend/.venv/Scripts/python.exe scripts/verify_day_seven_target.py artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-sales-silence.csv forecast
~~~

## Ürün bazında haftanın günü ve ay sonu · 25 Kasım 2026

Bir ürünün beklenen günlük cirosu, haftanın gününe ve tarihin ayın son beş gününde olup olmamasına göre öğrenildi. Önceki 365 gün, 90 günlük yarı ömürle ağırlıklandırıldı. Her gün sınıfının ortalaması gerçekleşmiş gün sayısına göre düzeltildi. Ürün ve portföy aynı ağırlıklı günlük seviyeye bölündü. Böylece yalnız ürünün portföyden farklı takvim etkisi tahmine eklendi. Az işlemli ürünlerde düzeltme zayıflatıldı. Ayın kalan günlerinin tarihleri kesim anında biliniyordu. Aylık toplam tahmin korundu.

Aralık–Mayıs arşiv tahmini, haftanın günü ve ay sonunu birlikte kullanmayı ve en yüksek kalan ciro beklenen 100 ürüne %50 ağırlıkla uygulamayı seçti. Aynı 14.418 ürün-ay satırında **%32,279796 WAPE ve −%4,914875 toplam sapma** doğrulandı. Önceki alıcı fiyatlı adaya göre kazanç **0,043793 puan ve 1.161,61 GBP**. Altı ayın beşinde iyileşme görüldü. Ekimde mutlak hata 989,08 GBP arttı. Sentetik kontrolde tahmin gününden sonraki satışların değiştirilmesi takvim düzeltmesini etkilemedi. Hedef %27,367343 ve kalan fark 4,912453 puan. Kontrol ayları başka deneylerde de kullanıldı.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_product_calendar.py artifacts/evaluations/day-seven-buyer-price-locked.csv artifacts/evaluations/product-month-start.csv data/canonical/online_retail_II.csv artifacts/evaluations/day-seven-product-calendar-aligned.csv
backend/.venv/Scripts/python.exe scripts/verify_day_seven_target.py artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-product-calendar-aligned.csv forecast
~~~

## Kanal bazında ürün takvimi · 25 Kasım 2026

Ürün takvimi, kimliği bilinen Birleşik Krallık alıcıları, kimliği bilinen yurt dışı alıcılar ve alıcı kimliği eksik işlemler için ayrı hesaplandı. Kanal çarpanları, her ürünün tahmin anındaki son 84 günlük ciro dağılımıyla birleştirildi. Bir başka seçenek bu sonucu ortak takvim çarpanıyla eşit ağırlıkla karıştırdı. Kanalların günlük ciroları toplandığında, ürün bazında orijinal satış verisiyle eşleşti. Kesim sonrası satışların değiştirildiği sentetik kontrolde kanal çarpanları aynı kaldı.

Aralık–Mayıs seçimi ilk 100 üründe yalnız kanal takvimine tam ağırlık verdi. Aynı 14.418 satırda **%32,312926 WAPE ve −%4,914875 sapma** doğrulandı. Önceki %32,323589 alıcı fiyatlı tahmine göre iyileşme var. Ortak takvimli **%32,279796** daha düşük hata verdi. Sonradan görülen en iyi karma ayar da %32,287034 ile ortak takvimin gerisinde kaldı. Bu nedenle ortak takvimli aday korunuyor.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_product_calendar.py artifacts/evaluations/day-seven-buyer-price-locked.csv artifacts/evaluations/product-month-start.csv data/canonical/online_retail_II.csv artifacts/evaluations/day-seven-product-calendar-channel.csv --by-channel
backend/.venv/Scripts/python.exe scripts/verify_day_seven_target.py artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-product-calendar-channel.csv forecast
~~~

## İlk yedi günün satış deseniyle geçmiş pencere eşleştirmesi · 25 Kasım 2026

Her ürün için, ilk yedi günü haftanın aynı günlerine denk gelen geçmiş pencereler karşılaştırıldı. İlk hafta toplamına ve yakınlığa göre ağırlıklandırılmış tahmin, yedi ayrı günlük satışın şekline göre de ağırlıklandırılmış eş tahminle karşılaştırıldı. Düzeltme bu iki tahmin arasındaki farktı. Geçmiş hedef pencereleri tahmin ayı başlamadan tamamlanmıştı. Aylık toplam korundu.

Aralık–Mayıs seçimi tüm ürünlerde günlük desenin daha güçlü ağırlığını tercih etti. Haziran–Kasım kontrolünde aynı 14.418 satırda **%32,473850 WAPE ve −%4,914875 toplam sapma** ölçüldü. Sabit seçeneklerden en düşük hatalı pozitif düzeltme %32,293003 verdi. Her ikisi, takvim düzeltmeli **%32,279796** referansının gerisinde kaldı. Sentetik kontrolde yedinci gün sonrasındaki satışları değiştirmek, 2.403 ürünün düzeltmesini etkilemedi.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_trajectory_analogs.py artifacts/evaluations/day-seven-product-calendar-aligned.csv artifacts/evaluations/product-month-start.csv data/canonical/online_retail_II.csv artifacts/evaluations/day-seven-trajectory-analogs.csv
backend/.venv/Scripts/python.exe scripts/verify_day_seven_target.py artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-trajectory-analogs.csv forecast
~~~

## Ürünler arasındaki ortak talep değişimi · 25 Kasım 2026

En fazla 64 geçmiş haftalık kesimden, ilk yedi günlük satış değişiminin ayın geri kalanını nasıl etkilediği öğrenildi. Ürünün kendi haftalık değişimi açıklandıktan sonra kalan hata, tüm ürünlerdeki hareketi girdi alan düzenlileştirilmiş regresyona verildi. Eğitim hedefleri tahmin ayından önce kapanmış pencerelerle sınırlıydı. Son dönemde cirosu yüksek ürünlere daha fazla ağırlık verildi. Aylık toplam tahmin korundu.

Aralık–Mayıs seçimi daha düşük düzenlileştirme ve tüm ürünlere tam ağırlık verdi. Aynı 14.418 satırda **%32,551120 WAPE ve −%4,914875 toplam sapma** ölçüldü. Sonradan görülen en iyi pozitif düzeltme %32,288511 WAPE ile takvim düzeltmeli %32,279796 tahminini geçemedi. İki düzenlileştirme ayarı da sentetik kesim sonrası ciro değişikliklerine karşı aynı ürün tahmin sinyalini üretti.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_joint_movements.py artifacts/evaluations/day-seven-product-calendar-aligned.csv artifacts/evaluations/product-month-start.csv data/canonical/online_retail_II.csv artifacts/evaluations/day-seven-joint-movements.csv
backend/.venv/Scripts/python.exe scripts/verify_day_seven_target.py artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-joint-movements.csv forecast
~~~

## Modellerin ayrıştığı ürünlerde hata düzeltmesi · 25 Kasım 2026

Arşivdeki yürüyen tahminler ürün-ay anahtarları, ilk hafta cirosu ve gerçekleşmeler üzerinden eşleştirildi. Huber modelinin işaretli hatası, mutlak hatayı en aza indiren XGBoost ile tahmin edildi. Eş modeller arasındaki fark, arşivdeki 10 tahminin Huber’den ne kadar ayrıldığını görmeleriydi. Tek başına hata düzeltmesi ve yalnız ayrışma bilgisinin sağladığı ek düzeltme ayrı seçeneklerdi. Her güncel ayın hedefi, aylık eğitim geçmişine tahmin üretildikten sonra eklendi. Aylık toplam korundu.

Mart–Mayıs aylarında ham Huber arşivi üzerinden yapılan seçim, ayrışma girdili düzeltmeye bütün ürünlerde %50 ağırlık verdi. Kontrolde aynı 14.418 ürün-ay satırında **%32,659201 WAPE ve −%4,914875 sapma** doğrulandı. En düşük hatalı pozitif kontrol ayarı %32,328138 verdi. Takvim düzeltmeli referans %32,279796 ile önde kaldı. Seçim ve kontrol tahminlerinin çıkış noktaları farklıydı. Seçimde ham Huber arşivi, kontrolde bugünkü takvim düzeltmeli aday kullanıldı. Bu tasarım arşivde öğrenilen düzeltmenin güncel referansa aktarılmasını ölçer.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_disagreement_residual.py artifacts/evaluations artifacts/evaluations/day-seven-product-calendar-aligned.csv artifacts/evaluations/day-seven-disagreement-residual.csv
backend/.venv/Scripts/python.exe scripts/verify_day_seven_target.py artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-disagreement-residual.csv forecast
~~~

## Açık sipariş kapsamı için duyarlılık hesabı · 25 Kasım 2026

Bu tanısal koşuda, yedinci gün sonrasında gerçekleşen faturaların belirli bir oranı rastgele seçildi. Faturanın bütün ürün satırları birlikte tutuldu. Eksik kapsama, örnekleme oranına bölünerek düzeltildi. İkinci senaryoda, önceki 84 günün faturalarından örneklenen ve beklenen tutarı %15 artıran gerçekleşmeyen siparişler de simülasyona eklendi. Hesap bu senaryonun ortalama fazlalığını biliyordu. Sipariş tahmininin %50’si ve takvim düzeltmeli mevcut tahminin %50’si, yedinci günde en çok kalan ciro beklenen ürünler için birleştirildi. Her koşul 120 kez çalıştırıldı.

| Kapsam | Görünen fatura oranı | Ek gerçekleşmeyen tutar | Ortalama WAPE | WAPE ve sapma koşullarını birlikte sağlayan |
|---|---:|---:|---:|---:|
| İlk 100 | %25 | %0 | %30,0244 | 0/120 |
| İlk 100 | %50 | %0 | %27,0545 | 64/120 |
| İlk 100 | %50 | %15 | %27,7572 | 20/120 |
| İlk 481 | %25 | %0 | %28,1426 | 7/120 |
| İlk 481 | %50 | %15 | %23,8319 | 81/120 |
| İlk 481 | %75 | %15 | %22,4093 | 92/120 |

Gerçekleşmiş faturalar normal yedinci gün tahmininde kullanılamaz. Bu hesap, %27,367343 hedefinin farklı varsayımlardaki duyarlılığını ölçer. Gerçek açık sipariş verisi rastgele kapsama, bilinen kapsama oranı veya eşit iptal riski taşımayabilir. Tablodan veri sözleşmesi için kesin bir kapsama gerekliliği veya üretim WAPE’si türetilemez. İlk 100 ürüne odaklanmanın gürültülü sipariş bilgisinde sınırda kalabileceğini ve ilk 481 ürünün de ölçülmesi gerektiğini gösterir. Geçerli en iyi tahmin %32,279796 WAPE ve −%4,914875 toplam sapmadır.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_order_coverage_diagnostic.py artifacts/evaluations/day-seven-product-calendar-aligned.csv data/canonical/online_retail_II.csv
~~~

## Gerçek açık sipariş deneyi için güncel referans · 25 Kasım 2026

Açık sipariş deney aracına takvim düzeltmeli güncel tahmin ve beş puan hedefinin ilk referansı eklendi. Araç, kontrol aylarında 14.418 satırın tamamını ürün, ay, ilk hafta cirosu ve kapanış cirosuna göre eşleştirir. Erken aylarda arşiv tahmini üzerinden eğitim yapılır, kontrol aylarında güncel tahmin girdi olarak kullanılır. İki eş modelin tahmin farkından yalnız sipariş bilgisine atfedilen düzeltme hesaplanır. Düzeltmenin kapsam ve ağırlığı, kontrol başlamadan önceki puanlanabilir aylardan sabitlenir. Araç %27,367343 WAPE ve ±%5 sapma koşullarını birlikte bildirir.

Mevcut iki sipariş testi geçti. 14.418 gerçek hedef satırı ile sentetik sipariş kayıtları kullanılan entegrasyon kontrolünde, güncel referansın %32,279796 WAPE ve −%4,914875 sapması yeniden elde edildi. Bu kontrol, kayıt eşleştirmesi ve hedef hesabını doğrular. Siparişlerin gerçek tahmin değeri henüz ölçülmedi. Deney için aynı perakendeciye ait, Aralık 2010–Kasım 2011 arasında her yedinci günde görülebilen sipariş durumları ve ilgili kapsam dosyası gerekli. [Veri sözleşmesi](evidence/aylik-ciro-acik-siparis.md)

~~~powershell
$dir = 'artifacts/evaluations'
backend/.venv/Scripts/python.exe scripts/open_order_revenue.py "$dir/product-month-start.csv" open-orders.csv order-coverage.csv "$dir/day-seven-open-orders-current.csv" --control-reference "$dir/day-seven-product-calendar-aligned.csv" --goal-baseline "$dir/day-seven-frequency-totals-ablation.csv"
~~~

## Büyük alıcılarda satın alma döngüsü · 25 Kasım 2026

Ay başlamadan önceki yaklaşık altı aylık cirosu en üst %15’te olan, kimliği bilinen alıcılar seçildi. Geçmişte en az dört ayrı alışveriş günü olan alıcılarda, son siparişten bu yana geçen süreye bağlı yeni alışveriş olasılığı ile geçmiş ortalama alışveriş hızını kullanan tahmin karşılaştırıldı. Alıcı bütçesindeki fark, son 180 günde satın aldığı ürünlere yakın alışverişlere daha fazla ağırlık verilerek dağıtıldı. Girdi yedinci gün kapanışında kesildi. Aylık toplam korundu.

Aralık–Mayıs arşivinde yapılan seçim bu düzeltmeye ağırlık vermedi. Aynı 14.418 satırda **%32,279796 WAPE ve −%4,914875 toplam sapma** yeniden doğrulandı. Sonradan incelenen en iyi pozitif aday ilk 481 ürüne %25 ağırlıkla %32,315993 WAPE verdi. Mevcut takvim düzeltmeli aday önde kaldı. Bu alıcı sınıfı geçmiş harcama hacmine dayanır. İşletmenin resmî toptancı sınıflandırması mevcut değildi.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_wholesale_cycle.py artifacts/evaluations/day-seven-product-calendar-aligned.csv artifacts/evaluations/product-month-start.csv data/canonical/online_retail_II.csv artifacts/evaluations/day-seven-wholesale-cycle.csv
backend/.venv/Scripts/python.exe scripts/verify_day_seven_target.py artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-wholesale-cycle.csv forecast
~~~

## Ürün ailesi içindeki pay değişiminin kalıcılığı · 25 Kasım 2026

Ortak stok kodu kökü bulunan 576 ürün değerlendirildi. Her kapanmış haftalık pencerede, ilk hafta ciro payının önceki 56 günlük paydan farkı ile kalan dönemdeki pay farkı karşılaştırıldı. Aynı ayın başlangıcından önce kapanmış hedef pencereleri kullanıldı. Her aile için ayrı katsayı öğrenildi ve az kanıt olan ailelerde katsayı ortak bir değere yaklaştırıldı. Deney, ortak katsayıyı, aileye özgü katsayıyı ve mevcut tahmini karşılaştırdı. Toplam ciro her stok ailesinde korundu.

Aralık–Mayıs seçimi düzeltmeye sıfır ağırlık verdi. Aynı 14.418 satırda **%32,279796 WAPE ve −%4,914875 toplam sapma** yeniden doğrulandı. Pozitif katkılı en düşük tarihsel WAPE ortak katsayıyla %32,287090, öğrenilen katsayıyla %32,290422 oldu. Bu sonuç stok kodu köküne dayanan aileleri kapsar. Ürünlerin fiilen birbirinin yerine alındığını gösteren sipariş bilgisi mevcut değildi.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_family_share_response.py artifacts/evaluations/day-seven-product-calendar-aligned.csv artifacts/evaluations/product-month-start.csv data/canonical/online_retail_II.csv artifacts/evaluations/day-seven-family-share-response.csv
backend/.venv/Scripts/python.exe scripts/verify_day_seven_target.py artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-family-share-response.csv forecast
~~~

## Sıra dışı satış haftalarında ürün temposu · 25 Kasım 2026

Yedinci günde son 52 tamamlanmış haftaya kadar ürün cirosu kullanıldı. Yerel seviye modeli, yeni haftanın tahminden uzaklığını satış oynaklığıyla karşılaştırdı. Olağan koşuda bütün sapma kullanıldı. Sağlam koşuda güncelleme 1,5 standart sapmayla sınırlandı. Ay sonu tahminine sağlam seviyeyi eklemek, yalnız iki seviye arasındaki farkı eklemek ve yalnız son haftanın etkisini taşımak ayrı sınandı. Aylık toplam korundu.

Aralık–Mayıs arşivinde seçeneklerin tamamıyla yapılan seçim, ilk 481 üründe sağlam seviyeye %50 ağırlık verdi. Bu aday aynı 14.418 satırda %33,469678 WAPE ve −%4,914875 sapma verdi. Sadece sıra dışı haftaların etkisine dayanan seçenekler yeniden karşılaştırıldığında Aralık–Mayıs arşivi sıfır düzeltme seçti. Bu koşu **%32,279796 WAPE ve −%4,914875 sapma** ile güncel referansı doğruladı.

Kontrol ayları üzerinden sonradan incelendiğinde, ilk 100 üründeki sıra dışı hafta düzeltmesine %50 ağırlık veren seçenek %32,190777 WAPE verdi. Önceden yapılan seçim bu ayarı desteklemediği için yeni en iyi tahmin olarak kullanılmadı.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_robust_local_level.py artifacts/evaluations/day-seven-product-calendar-aligned.csv artifacts/evaluations/product-month-start.csv data/canonical/online_retail_II.csv artifacts/evaluations/day-seven-robust-local-outliers.csv --outliers-only
backend/.venv/Scripts/python.exe scripts/verify_day_seven_target.py artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-robust-local-outliers.csv forecast
~~~

### Huber arşiviyle seçim kontrolü

Sıra dışı hafta düzeltmesi, aynı Aralık 2010–Mayıs 2011 aylarında ham Huber arşivi (adapter_False_g0.5) kullanılarak yeniden seçildi. Arşivin Haziran–Kasım 2010 satırlarında Huber tahmini bulunmadığı doğrulandı. Bu aylar seçime katılmadı. Aralık–Mayıs döneminde her ay 2.403 tam tahmin kullanıldı. Huber arşivi de sıfır düzeltmeyi seçti. Yani ilk 100 üründe kontrolde sonradan görülen %32,190777 WAPE, iki farklı geçmiş referansla yapılan seçimde desteklenmedi. Aynı 14.418 satırda geçerli skor %32,279796 WAPE ve −%4,914875 sapma. %27,367343 hedefi açık.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_robust_local_level.py artifacts/evaluations/day-seven-product-calendar-aligned.csv artifacts/evaluations/day-seven-catboost-huber-adapter.csv data/canonical/online_retail_II.csv artifacts/evaluations/day-seven-robust-local-huber.csv --outliers-only --selection-column adapter_False_g0.5
backend/.venv/Scripts/python.exe scripts/verify_day_seven_target.py artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-robust-local-huber.csv forecast
~~~

## Aynı üründe tekrarlayan tahmin hatası · 25 Kasım 2026

Ürün başına geçmiş dört kapanışın göreli hata medyanı kullanıldı. İşaretin en az %75 oranında uyuşmasını isteyen ayrı bir aday vardı. Portföyün toplu sapması, ürün hatası öğrenilmeden önce düşüldü. Mart–Mayıs seçiminde ham Huber arşivi kullanıldı. Kontrol başlayınca yedinci gün düzeltmesi güncel takvimli tahmine uygulandı. Sonraki aylar ancak kapandığında hata geçmişine girdi ve her ayın toplamı korundu.

Seçim, tüm ürünlerde medyan düzeltmesine %25 ağırlık verdi. Aynı 14.418 kontrol satırında **%32,899218 WAPE ve −%4,914875 toplam sapma** görüldü. Tutarlı işaret şartı olan seçeneklerin en düşük tarihsel WAPE’si %32,578418. Takvim düzeltmeli **%32,279796** tahmini önde kaldı. Erken seçim ve kontrol çıkış tahminleri farklı olduğu için skor, arşivden öğrenilen ürün hatasının güncel modele aktarılmasını da sınadı.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_persistent_error.py artifacts/evaluations/day-seven-product-calendar-aligned.csv artifacts/evaluations/day-seven-catboost-huber-adapter.csv artifacts/evaluations/day-seven-persistent-error.csv
backend/.venv/Scripts/python.exe scripts/verify_day_seven_target.py artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-persistent-error.csv forecast
~~~

Ek tanıda, her ayın en yüksek kalan ciro tahmini olan 100 ürününde mevcut ve bir önceki ayın göreli hatası karşılaştırıldı. Beş ardışık ay çifti için Spearman katsayıları sırasıyla −0,080, −0,240, +0,023, −0,140 ve +0,094. Bu küçük tarihsel örnekte aynı yönde kalıcı hata varsayımı desteklenmedi.

## Ardışık aylarda ürün hatasının yönü · 25 Kasım 2026

Önceki ayın ürün hatası ile bir sonraki ayın hatası arasındaki katsayı, yalnız kapanmış aylardan öğrenildi. Bu katsayı eksi ya da artı olabildi. En yüksek kalan ciro beklenen ilk 100, 101–481 ve diğer ürünler için ayrı katsayı hesaplandı. Ürün grubu, tahmin günündeki kalan ciro sırasından belirlendi. Diğer tasarım koşulları, aynı üründe tekrarlayan hata deneyiyle eşleşti. Ay toplamı korundu.

Mart–Mayıs arşiv seçimi ilk 481 üründe %50 ağırlık verdi. Aynı 14.418 satırda **%32,312871 WAPE ve −%4,914875 sapma** doğrulandı. Sonradan incelenen en düşük hatalı pozitif düzeltme %32,289428 WAPE verdi. İki sonuç da **%32,279796** takvim düzeltmeli tahminin gerisinde. Bu deney, önceki ayın hatasının tekrarlanabileceği veya tersine dönebileceği iki yönü birlikte sınadı.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_persistent_error.py artifacts/evaluations/day-seven-product-calendar-aligned.csv artifacts/evaluations/day-seven-catboost-huber-adapter.csv artifacts/evaluations/day-seven-error-transitions.csv --transitions
backend/.venv/Scripts/python.exe scripts/verify_day_seven_target.py artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-error-transitions.csv forecast
~~~

## İlk hafta alıcı sayısı ve alıcı başına ciro · 25 Kasım 2026

Aynı günlerde başlayan haftalık pencerelerde, ilk haftanın cirosunun önceki dört haftaya göre değişimi iki şekilde modellendi. Eş yaklaşım yalnız ciro farkını kullandı. İkinci yaklaşım alıcı sayısının değişimi ile alıcı başına harcama değişimini ayrı aldı. Kimliği eksik alıcılar için fatura sayısı yaklaşık ölçüydü. İki model de yalnız yedinci gün kesimine kadar bitmiş üç haftalık hedefleri gördü. Modellerin tahmin farkı güncel referansa uygulandı ve ay toplamı korundu.

Aralık–Mayıs seçimi tüm ürünlerde tam düzeltmeyi tercih etti. Aynı 14.418 satırda **%32,282335 WAPE ve −%4,914875 sapma** doğrulandı. Referans %32,279796. İlk 100 üründe sonradan incelenen %50 katkı %32,273856 WAPE verdi. Bu ayar seçim öncesi sabitlenmediğinden yeni en iyi sonuç sayılmadı. Sentetik kontrolde kesimden sonraki haftaları değiştirmek 2.403 ürünün düzeltmesini etkilemedi.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_customer_mix.py artifacts/evaluations/day-seven-product-calendar-aligned.csv artifacts/evaluations/product-month-start.csv data/canonical/online_retail_II.csv artifacts/evaluations/day-seven-customer-mix.csv
backend/.venv/Scripts/python.exe scripts/verify_day_seven_target.py artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-customer-mix.csv forecast
~~~

## Fatura sıklığı ve tutarındaki değişimin kalıcılığı · 25 Kasım 2026

Her üründe kesime kadar olan en fazla 52 haftadan, fatura sayısındaki ve fatura başına tutardaki değişimin sonraki üç haftaya ne kadar taşındığı ayrı hesaplandı. Haftalık tutar, az faturalı haftalarda geçmiş tutara yaklaştırıldı. İlk hafta sapması ve geçmişte öğrenilen kalıcılık katsayısı, yalnız sıklığı, yalnız tutarı veya her ikisini değiştiren üç aday üretti. Aylık toplam korundu.

Aralık–Mayıs aylarında hem d4_q0_alloc hem de ham Huber arşivi sıfır düzeltmeyi seçti. İki seçim de 14.418 satırda **%32,279796 WAPE ve −%4,914875 sapma** verdi. Kontrol sonuçlarına sonradan bakıldığında, fatura tutarı düzeltmesinin %50 ağırlıklı ayarı %32,156782 WAPE verdi. Kontrol öncesi iki seçim bunu desteklemediğinden yeni geçerli tahmin olarak kaydedilmedi.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_invoice_persistence.py artifacts/evaluations/day-seven-product-calendar-aligned.csv artifacts/evaluations/day-seven-catboost-huber-adapter.csv data/canonical/online_retail_II.csv artifacts/evaluations/day-seven-invoice-persistence-huber.csv --selection-column adapter_False_g0.5
backend/.venv/Scripts/python.exe scripts/verify_day_seven_target.py artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-invoice-persistence-huber.csv forecast
~~~

## Geçen yılın aynı haftalarında ürün sezonu · 25 Kasım 2026

364 gün gerideki, haftanın aynı günlerine denk gelen pencere kullanıldı. Ürünün bu penceredeki satış hızı, pencereden önceki ve sonraki sekiz haftalık dönemlerle karşılaştırıldı. Böylece yıllık genel ürün büyümesinden ayrı olarak geçen yılın o haftalarına özgü satış artışı veya düşüşü hesaplandı. Aynı hesap ciro ve adet için ayrı yapıldı. Pencerelerin tamamı güncel tahmin anından önce kapanmıştı. Erken arşivde önceki yıldan penceresi bulunmayan kesimler düzeltmesiz kaldı.

Aralık–Mayıs seçimi sıfır düzeltmeyi tercih etti. Aynı 14.418 satırda **%32,279796 WAPE ve −%4,914875 toplam sapma** yeniden doğrulandı. İlk 100 üründe adet sezonuna %25 ağırlık veren en iyi pozitif seçenek, sonradan gözlenen tarihsel karşılaştırmada %33,091379 WAPE verdi. Ortak haftalık takvim düzeltmesi önde kaldı.

~~~powershell
backend/.venv/Scripts/python.exe scripts/day_seven_seasonal_shape.py artifacts/evaluations/day-seven-product-calendar-aligned.csv artifacts/evaluations/product-month-start.csv data/canonical/online_retail_II.csv artifacts/evaluations/day-seven-seasonal-shape.csv
backend/.venv/Scripts/python.exe scripts/verify_day_seven_target.py artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-seasonal-shape.csv forecast
~~~

## Açık sipariş arşivinin yerel veri kontrolü · 25 Kasım 2026

data ve artifacts altındaki 356 CSV ve sıkıştırılmış CSV dosyasının başlığı incelendi. Açık sipariş olayları veya aylık kapsam sözleşmesiyle eşleşen başlık bulunmadı. UCI çalışma kitabının iki sayfasının da başlıkları doğrudan doğrulandı. Her ikisi de fatura numarası, stok kodu, açıklama, adet, fatura zamanı, fiyat, müşteri kimliği ve ülke alanlarını içeriyor. Aynı işyerinin yedinci gün sipariş durumları bu çalışma kitabında yok. Fatura zamanından sipariş kabul zamanı çıkarılamıyor.

Sabit hedef ve en iyi aday, güncel CSV çıktılarından yeniden hesaplandı ve ürün, ay, bilinen ciro ve gerçekleşme alanları bire bir eşleşti. 14.418 satırda hedef %27,367343 ve en iyi geçerli sonuç %32,279796 WAPE, −%4,914875 sapma. Açık sipariş deneyi için Aralık 2010–Kasım 2011 tarih damgalı sipariş olayları ve kapsama bilgisi gerekli. [Veri sözleşmesi](evidence/aylik-ciro-acik-siparis.md)

## Eski alıcıların ilk haftada başka ürünlere yönelmesi · 8 Aralık 2026

Her ürün için önceki 84 günde o ürünü alan kimliği bilinen alıcıların geçmiş ciro payı hesaplandı. İki eş XGBoost modeli aynı satış, alıcı ve ürün geçmişiyle eğitildi. İkinci modele, ilk hafta başka ürün alıp ilgili ürünü almayan eski alıcıların ciro payı eklendi. Bu pay tüm eski alıcılar ve önceki 28 günde en az üç alışveriş günü olanlar için ayrı hesaplandı. Kimliği eksik işlemler genel satış geçmişinde kalır. Her ay iki model de yalnız önceki kapanmış aylardan öğrenir. İlk yedi günden sonraki işlemleri değiştiren sentetik kontrol, alıcı özelliklerinin aynı kaldığını doğruladı.

İki modelin tahminleri aynı ay toplamına ölçeklendi. Aralarındaki fark ürünün referans kalan cirosunun ±%25’iyle sınırlandı. Aralık 2010–Mayıs 2011 döneminde `d4_q0_alloc` arşivine sıfır, çeyrek, yarım veya tam düzeltme uygulandı. Seçim WAPE’si %44,712301’den %44,680488’e indi ve Haziran koşusu başlamadan önce çeyrek ağırlık sabitlendi. Kontrolde aynı kural takvim düzeltmeli güncel referansa uygulandı. Her ayın toplam tahmini ve ilk yedi günlük gerçekleşen cirosu korundu.

| Haziran–Kasım 2011 tarihsel kontrolü | WAPE | Toplam sapma |
|---|---:|---:|
| Takvim düzeltmeli referans | %32,279796 | −%4,914875 |
| Çeyrek ağırlıklı alıcı düzeltmesi | %32,272640 | −%4,914875 |
| Eş XGBoost, ek alıcı sinyali kapalı | %35,908067 | −%4,914875 |
| Eş XGBoost, ek alıcı sinyali açık | %35,837937 | −%4,914875 |

2.403 ürünün aynı 14.418 ürün-ay satırında mutlak hata 189,82 GBP azaldı. Haziran, eylül, ekim ve kasımda iyileşme görüldü. Temmuz ve ağustosta hata arttı. Kazanç 0,007156 yüzde puan. %27,367343 hedefiyle arada 4,905297 puan var. Aday araştırma kaydında tutuluyor. Üretime geçiş için daha önce incelenmemiş bir dönem gerekiyor.

~~~powershell
$dir = 'artifacts/evaluations'
backend/.venv/Scripts/python.exe scripts/day_seven_buyer_exposure.py data/canonical/online_retail_II.csv "$dir/product-month-start.csv" "$dir/day-seven-product-calendar-aligned.csv" "$dir/day-seven-buyer-exposure.csv"
~~~

## CUDA model taraması ve %30 eşiği · 8 Aralık 2026

RTX 5070 Ti üzerinde CUDA ile XGBoost 3.4.1 çalıştı. CPU'da LightGBM 4.7.0 ve CatBoost 1.2.10 kullanıldı. 18 tekil tahmin, dört karışım ağırlığı ve üç ortak model karışımı toplam 75 aday üretti. Yöntemler log hedefi, mutlak kayıp, Huber, Tweedie, Poisson adet × fiyat, üç kantil, portföy toplamına göre kantil interpolasyonu, üç üstel ortalama, seyrek talep, yıllık mevsim ve iki geçmiş örüntü kestirimi içeriyor. Her öğrenme örneğinin hedefi ilgili ay başlamadan önce kapanıyor. Bütün adaylar, ilk yedi günün cirosunu ve referansın aylık toplam tahminini koruyor.

Aralık–Mayıs seçiminde erken `d4_q0_alloc` arşivi, Haziran–Kasım tarihsel karşılaştırmasında alıcı düzeltmeli güncel tahmin kullanıldı. Model karışımlarının seçim skorları genişleyen geçmişle hesaplandı. İlk iki seçim ayında ağırlıklar için yeterli geçmiş olmadığı için referans kullanıldı. Haziran–Kasım karışım ağırlıkları altı seçim ayından öğrenildi.

| 7. gün tahmini veya tanısal hesap | Seçim WAPE | Tarihsel WAPE | Tarihsel toplam sapma |
|---|---:|---:|---:|
| Referans | %44,7123 | %32,2726 | −%4,9149 |
| Seçimde öne çıkan LightGBM L1 | %42,2929 | %33,9246 | −%4,9149 |
| Referans + %25 XGBoost Huber, tarihsel sıralamada en düşük | %43,9088 | %32,1118 | −%4,9149 |
| Üç ürün grubunda gerçekleşmeleri kullanarak elde edilen en iyi karışım | — | %31,9426 | −%5,0000 |

XGBoost Huber karışımının tarihsel kazancı 0,1609 yüzde puan. Bu ayar tarihsel skorlar görüldükten sonra öne çıktı. Seçim döneminin kazananı referansı geçemediği için varsayılan yöntem değişmedi. Son satır sadece bu model havuzunun karışım kapasitesini ölçer. Ağırlıklar değerlendirme aylarının gerçekleşmelerinden öğrenildiği için satırın skoru canlı tahmin performansı olarak kullanılamaz. Tüm karşılaştırmalar Haziran–Kasım 2011'in aynı 14.418 satırında yapıldı. Ürün-ay anahtarları, gerçekleşmeler, gözlenen ciro ve ay toplamlarının eşleşmesi doğrulandı.

### Daha geç tahmin kesimleri

Aynı ay başı tahminini kapanmış günlerin cirosuyla güncelleyen mevcut yöntem, 7–21. gün arasında tekrar çalıştırıldı. Aşağıdaki değerler aynı tarihsel karşılaştırma satırlarına ait. %30 WAPE eşiği ilk kez 13. günde, %30 WAPE ile ±%5 toplam sapma koşulları birlikte ilk kez 21. günde karşılandı. Bu sonuçlar farklı tahmin tarihlerine ait.

| Kullanılabilen satış günü | Tarihsel WAPE | Tarihsel toplam sapma |
|---|---:|---:|
| 12 | %30,88 | −%7,59 |
| 13 | %29,92 | −%7,48 |
| 14 | %28,14 | −%6,54 |
| 20 | %19,22 | −%5,21 |
| 21 | %17,59 | −%4,87 |

### Tekrar üretim

`--extras` için Python ortamında LightGBM ve CatBoost bulunmalı. Çıktı dosyaları yeni olmalı.

~~~powershell
$dir = 'artifacts/evaluations'
$py = 'backend/.venv/Scripts/python.exe'
& $py scripts/day_seven_model_suite.py forecast data/canonical/online_retail_II.csv "$dir/product-month-start.csv" "$dir/day-seven-buyer-exposure.csv" "$dir/day-seven-model-suite.csv" --device cuda --extras
& $py scripts/day_seven_model_suite.py score "$dir/day-seven-model-suite.csv" "$dir/day-seven-model-suite-final-scores.csv" --diagnose
& $py scripts/monthly_revenue_refresh.py data/canonical/online_retail_II.csv "$dir/selection-errors.csv" "$dir/control-errors.csv" "$dir/monthly-revenue-cutoff-sweep.csv" --days (7..21)
~~~

## Ürün bazında model ağırlıkları, ortak hareket ve ciro kalibrasyonu · 8 Aralık 2026

**Ürün bazında karışım.** Önceki taramadan on tahmin, aynı ürün için doğrusal olmayan, ürüne göre değişen ağırlıklarla birleştirildi. Ortak ağırlıklar, hacim ve ilk hafta satış gruplarına göre ağırlıklar ve kesintisiz değişen ağırlıklar sınandı. Dokuz adayın her biri referansın katkısına alt sınır koyuyor. Katsayılar yalnız önceki kapanışlardan öğrenildi. Aralık–Mayıs'ta Huber arşivi kıyas alındı. Seçilen %50 referans payı alt sınırına sahip grup karışımı, seçim WAPE'sini %43,5747'den %43,3857'ye düşürdü. Aynı kural Haziran–Kasım döneminde %32,5607 WAPE ve −%4,9149 sapma verdi. Referans %32,2726 WAPE idi. Tarihsel sıralamadaki en düşük adayın %32,2580 değeri önceden seçilen ayara ait değildi.

**Ortak satış hareketi.** İlk yedi günlük kesime kadar en çok 52 haftalık ürün cirosundan üç veya sekiz ortak bileşen çıkarıldı. Bileşenlerin etkisi azalarak sürdürüldü veya düzenlileştirilmiş üç gecikmeli otoregresyonla tahmin edildi. Bileşenlerin sabit kalması yerine öngörülen değişim mevcut ürün tahminine eklendi. Aralık–Mayıs seçimi üç bileşen, azalan etki ve %50 düzeltmeyi belirledi. Haziran–Kasım sonucu %32,3803 WAPE ve −%4,9149 sapma. %25 ağırlıklı adayda sonradan görülen %32,2608 değeri seçim kazananına ait değildi. İki 7. gün deneyi aynı 14.418 satırı ve aynı ay toplamlarını kullandı. Kesim sonrası işlemlerin değiştirilmesi ortak bileşen tahminini değiştirmedi.

**13. gün ciro kalibrasyonu.** Hafta içi günlerine göre son 84 gün hızı, geçen yılın aynı ayının kalan cirosu ile yakın dönem büyümesi, geçen yılın kalan cirosu ile ilk günlerdeki büyüme, son altı ayın kalan/gerçekleşen ciro oranı ve haftalık geçmiş pencerelerden ridge tahmini sınandı. Her kesimde 15 düzeltme ve orijinal tahmin ölçüldü. 13. gün adaylarının hiçbiri tarihsel kontrolde %30 WAPE ve ±%5 toplam sapmayı birlikte karşılamadı. 14. günde bazı adaylar iki tarihsel eşiği geçti. Örneğin geçen yılın kalan cirosunu ilk 14 günlük büyümeyle ölçekleyen adayın yarı ağırlıklı karışımı %28,2498 WAPE ve −%4,0662 sapma verdi. Aralık–Mayıs sapması +%10,0116 olduğu için seçilmedi. Seçim ölçütü her kesimde mevcut tahmini korudu. Sonuçları tahmin anında bilinmeyen satışların etkilemediği sentetik olarak doğrulandı.

Güncel 7. gün referansında %30'un altı için aynı dönemde 60.281,71 GBP'den fazla mutlak hata azaltımı gerekiyor. Her ay kalan ciro tahmini en yüksek 100 ürün, hatanın %42,62'sini taşıyor. Aynı işletmeye ait tarih damgalı açık sipariş verisi sağlanırsa bu gruptan başlayarak 7. günde gerçekten bilinen adetlerin katkısı ölçülebilir. [Açık sipariş deneyinin veri sözleşmesi](evidence/aylik-ciro-acik-siparis.md)

~~~powershell
$dir = 'artifacts/evaluations'
$py = 'backend/.venv/Scripts/python.exe'
& $py scripts/day_seven_conditional_blend.py "$dir/day-seven-model-suite.csv" "$dir/day-seven-catboost-huber-adapter.csv" "$dir/day-seven-conditional-blend.csv"
& $py scripts/day_seven_dynamic_factors.py data/canonical/online_retail_II.csv "$dir/day-seven-model-suite.csv" "$dir/day-seven-catboost-huber-adapter.csv" "$dir/day-seven-dynamic-factors.csv"
& $py scripts/monthly_revenue_budget_calibration.py data/canonical/online_retail_II.csv "$dir/monthly-revenue-cutoff-sweep.csv" "$dir/monthly-revenue-budget-calibration.csv" "$dir/monthly-revenue-budget-calibration-scores.csv"
~~~

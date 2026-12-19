# Ürün/GBP aylık tahmin deneyleri · 24 Kasım 2026

Kohort 2.403 ürün. Aşağıdaki adayların her biri Aralık 2010–Mayıs 2011 döneminin aynı 14.418 ürün-ayında değerlendirildi. Ham XGBoost tahminleri her ay başında, hedef penceresi tamamen kapanmış haftalık örneklerle yeniden eğitildi. Kalibre referans ve toplamını koruyan adayların seçim sapması, referansın altı aylık seçim toplamına ölçeklenmesi nedeniyle sıfıra yakındır.

| Seçim dönemi | WAPE | Toplam sapma |
|---|---:|---:|
| Mevcut kalibre referans | %51,91 | %0,00 |
| Haftalık eğitim başlangıçları, doğrudan ciro, medyan XGBoost | %62,18 | −%0,65 |
| Haftalık eğitim başlangıçları, doğrudan ciro, log hedefli XGBoost | %59,79 | +%0,87 |
| Haftalık eğitim başlangıçları, adet tahmini × geçmiş fiyat, medyan XGBoost | %62,43 | −%0,27 |
| Haftalık eğitim başlangıçları, adet tahmini × geçmiş fiyat, log hedefli XGBoost | %61,22 | +%4,78 |
| Müşteri-ürün çiftinin tekrar sipariş aralığına göre referans düzeltmesi | %52,46 | %0,00 |
| Aynı katalog sözcüklerini paylaşan diğer ürünlerin mevsimsel endeksiyle referans düzeltmesi | %51,83 | %0,00 |

XGBoost adaylarının ölçeklenmiş sürümlerini referansla eşit ağırlıkta birleştirmek de iyileşme sağlamadı (en düşük %53,05). Katalog adayında ürünün kendisi akran hesabından çıkarıldı. Ürün açıklamaları seçim başlangıcında sabitlendi. Geçen yılın eş ayı ile o ayı çevreleyen en fazla dört ayın satışları kullanıldı. Bu ayların tamamı tahmin anında kapanmıştı. Akran etkisinin karekökü alındı ve aylık toplam korundu. Tekrar sipariş adayında tahmin öncesinde en az üç kez gözlenen müşteri-ürün çiftleri kullanıldı.

## Eksik bilginin değeri

Her ürünün son üç aydaki gerçekleşen ortalama fiyatını sabit tutup hedef ayın **gerçekleşmiş adetlerini** sonradan verdiğimizde seçim WAPE’si %16,41, sapma +%2,55 oldu. Aynı hesap gerçekleşmiş fatura sayısı ve geçmiş fatura başına ciroyla %41,46 WAPE verdi. Bu ölçüm, aynı ürün ve aylar üzerinde miktar bilgisinin değerini gösterir. Tahmin anındaki bir model skoru olarak kullanılamaz. Önden bilinen siparişlerin miktarı ve kapsaması ayrı bir deney gerektirir.

## Tekrar üretim

Depo kökünde backend sanal ortamının Python yorumlayıcısıyla çalıştırılır. Çıktı yolları yeni olmalıdır.

~~~powershell
$py='backend/.venv/Scripts/python.exe'
$dir='artifacts/evaluations'
$sales='data/canonical/online_retail_II.csv'
& $py scripts/weekly_origin_revenue.py "$dir/selection-errors.csv" $sales "$dir/weekly-origin-selection.csv"
& $py scripts/weekly_origin_revenue.py "$dir/selection-errors.csv" $sales "$dir/weekly-quantity-selection.csv" --quantity
& $py scripts/reorder_revenue.py "$dir/selection-errors.csv" $sales "$dir/reorder-selection.csv"
& $py scripts/catalog_seasonal_index.py "$dir/selection-errors.csv" $sales "$dir/catalog-seasonal-selection.csv"
& $py scripts/volume_information_diagnostic.py "$dir/selection-errors.csv" $sales
$env:PYTHONPATH='backend'
& $py -m app.buyer_revenue $sales data/canonical/online_retail_II.profile.json backend/app/experiment-v1.json --rolling --control-errors "$dir/control-errors.csv"
& $py scripts/catalog_seasonal_index.py "$dir/control-errors.csv" $sales "$dir/catalog-seasonal-control.csv"
~~~

[Referans hata analizi ve açık sipariş dökümünde gereken alanlar](aylik-urun-secim-hatalari.md)

## Tarihsel kontrol ve karar

Seçimde en düşük WAPE’yi veren katalog adayı aynı ayarlarla Haziran–Kasım 2011 tarihsel kontrolünde %45,65 WAPE ve −%3,80 sapma verdi. Referans aynı satırlarda %44,76 WAPE ve −%3,80 sapma verdi. Aday altı ayın beşinde kötüleşti. Üretime alınmadı. Bu kontrol daha önce incelendiği için bağımsız doğrulama açık kalıyor.

## Kapanan aylardan öğrenilen ciro çarpanı · 10 Aralık 2026

Ay başı referansının çarpansız çıktısında son üç ay ve o ana kadar kapanmış tüm aylar denendi. Her pencere için tek portföy çarpanı ve sabit yüksek hacim grubuna kısmen uyarlanan çarpan karşılaştırıldı. Çarpan ilgili geçmiş pencerede gerçekleşen toplamın tahmin toplamına oranıdır ve 0,75–1,25 aralığında tutulur. Hacim grubu çarpanı, grup oranı ile portföy oranının ortalamasıdır. İlk iki ayda tahminler ham referanstan gelir.

Aralık–Mayıs seçiminde ±%5 toplam sapma koşulunu geçen adaylardan en düşük WAPE’yi veren tek portföy çarpanı seçildi. Bu çarpan o ana kadar kapanmış tüm ayları kullanır. Kural Haziran–Kasım tarihsel kontrol dosyası okunmadan önce belirlendi. Kontrolde her sonraki ayın çarpanı önceki kapanan aylarla güncellendi.

| Aynı 2.403 ürün | Seçim WAPE | Seçim sapması | Tarihsel kontrol WAPE | Kontrol sapması |
|---|---:|---:|---:|---:|
| Ham referans | %56,34 | +%13,19 | %48,18 | +%8,88 |
| Kapanan tüm aylardan portföy çarpanı | %54,53 | +%4,25 | %44,90 | −%3,12 |
| Önceki sabit kalibrasyon | %51,91 | %0,00 | %44,76 | −%3,80 |

Önceki sabit kalibrasyon, seçim aylarının tamamının gerçekleşen toplamını kullandığı için seçim skoru farklı bilgi koşullarında hesaplanmıştır. Tarihsel kontrolde iki yöntem aynı 14.418 ürün-ayda karşılaştırıldı. Kayan yöntem ham referansa göre altı ayın tamamında WAPE’yi düşürdü ve toplam mutlak hatayı 86.851,57 GBP azalttı. WAPE eski sabit kalibrasyondan 0,14 puan yüksek kaldı. Kontrolün dört ayında aylık sapmanın mutlak değeri %5’i aştı. %25 WAPE hedefi açık.

Kayan düzeltmeden sonra her ay ham tahmini en yüksek ilk 100 ürün, kalan mutlak hatanın %43,76’sını taşıdı. Sabit 481 yüksek hacimli üründe WAPE %44,33’ten %41,00’e düştü ve bu grup kalan mutlak hatanın %75,42’sini taşıdı. Ölçümler yüksek hacimli ürünlerin birbirine göre tahminini geliştirmek için başlangıç noktasıdır. Ağustos ve sonrasının gerçekleşmeleri 100 katına çıkarıldığında dört adayın Ağustos dahil daha erken tahminleri aynen kaldı. Üretilen CSV tekrar koşuda eşleşti.

~~~powershell
$dir = 'artifacts/evaluations'
backend/.venv/Scripts/python.exe scripts/month_start_calibration.py "$dir/open-order-month-start-selection.csv" "$dir/open-order-month-start-control.csv" "$dir/month-start-rolling-calibration.csv"
~~~

## Ay başında ürün payı ve model birleştirme · 10 Aralık 2026

Çalışma eşiği, daha önce incelenmiş Haziran–Kasım kontrolünde sabit kalibrasyonun %44,7644 WAPE değerini en az 3 puan düşürmek ve toplam sapmayı ±%5 içinde tutmaktı. Bu eşik 2.403 ürün ve 14.418 ürün-ay için %41,7644 WAPE. Ürün payı deneyleri her ayın kapanan aylardan kalibre edilen portföy toplamını korur. Aday karşılaştırmaları Aralık–Mayıs seçim WAPE'sine göre yapıldı.

| Yöntem | Seçim WAPE | Tarihsel kontrol WAPE | Kontrol sapması |
|---|---:|---:|---:|
| Kayan portföy kalibrasyonu | %54,5280 | %44,9008 | −%3,1207 |
| Son satış payı, sağlam ortalama ve yıllık değişimden 45 seçenek | %54,5280 | %44,9008 | −%3,1207 |
| Müşteri-ürün tekrar alışveriş takvimi, ilk 100 ürün | %54,5273 | %44,9411 | −%3,1207 |
| Haftalık başlangıçlı XGBoost, sınırlandırılmış kare kayıp tahminine %25 ağırlık | %54,4769 | %44,3000 | −%3,1207 |
| Büyük faturaları ve yakın dönemi ayrıca modelleyen adaylar | %54,4769 | %44,3000 | −%3,1207 |
| Hacim grubuna göre son üç aydan öğrenilen model ağırlıkları | %54,4166 | %43,9131 | −%3,1207 |
| Hacim grubu ağırlıkları ve son dört ayın ürün hatasına göre tahmin karışımı | **%54,2197** | **%43,8195** | **−%3,1207** |

Satış payı ve zenginleştirilmiş fatura deneylerinde seçim ölçütü mevcut referansı korudu. Kapanmış eğitim pencerelerinden öğrenen XGBoost adaylarında üç tahmin hedefi sınandı. Son model önce hacim gruplarındaki son üç kapanmış aydan ağırlık öğrenir. Ürün başına son dört ayın mutlak hata farklarından ikinci bir tahmin karışımı hesaplar ve bunun %25'ini ekler. Sonuç eski sabit referansa göre **0,9449 puan ve 25.064,68 GBP** kazanım sağladı. Altı ayın beşinde hata azaldı. Eylülde **1.866,21 GBP** arttı. Örneklem değişmedi ve son karışımda Ağustos ve sonraki gerçekleşmeleri 100 katına çıkarmak Ağustos dahil daha erken tahminleri değiştirmedi.

Son ürün dağılımını sabit tutup her ayın toplamını, o ayın gerçekleşmesi biliniyormuş gibi en uygun katsayıyla ayarlayan doğrusal programın sonucu **%42,9616 WAPE**. Program aylık katsayıları negatif olmayan değerlerle, altı aylık sapmayı ise ±%5 ile sınırladı. Bu tanısal sınır, sabit ürün dağılımı altında yalnızca toplamı değiştirerek çalışma eşiğine ulaşılamadığını gösterir. Yeni ürün sinyalinin katkısı ve son modelin genellemesi hâlâ açık. Gereken eşleşen açık sipariş arşivi [veri sözleşmesinde](aylik-ciro-acik-siparis.md) tarif edilmiştir.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
$source = "$dir/month-start-rolling-calibration.csv"
& $py scripts/month_start_product_mix.py $source $sales "$dir/month-start-product-mix.csv"
& $py scripts/month_start_buyer_mix.py $source $sales "$dir/month-start-buyer-mix.csv"
& $py scripts/month_start_pooled_mix.py $source $sales "$dir/month-start-pooled-mix.csv"
& $py scripts/month_start_pooled_mix.py "$dir/month-start-pooled-mix.csv" $sales "$dir/month-start-pooled-invoice-mix.csv" --enriched --anchor-column candidate_units
& $py scripts/month_start_mix_blend.py "$dir/month-start-pooled-mix.csv" "$dir/month-start-pooled-invoice-mix.csv" "$dir/month-start-mix-blend-final.csv"
~~~

## Sonraki ay başı deneyi için plan · 10 Aralık 2026

Aralık–Mayıs seçim döneminde, her ay başlangıç referansına göre en yüksek ciro beklenen 100 ürün kalan mutlak hatanın %42,32’sini (594.857 GBP) taşıyor. Bu 600 ürün-ayın toplam tahmini gerçekleşenin 68.060 GBP üzerinde. Son 84 gün cirosunun en az %35’i tek faturada bulunan ilk 100 ürün-aylar, tüm hatanın %2,65’ini taşıyor. Bu nedenle yeni deney bir kez daha büyük faturaları ayırmak yerine, yüksek cirolu ürünlerde satış hızındaki değişimin devam edip etmediğini ölçer.

1. **Geçmişteki benzer satış örüntüleri.** Her ürünün tahmin anındaki dört haftalık satış ve işlem sıklığı dağılımını, aynı ürünün geçmişteki haftalık başlangıçlarıyla eşleştir. Yalnız tahmin kesiminden önce kapanmış hedef pencerelerini kullan. Benzer örüntülerden öğrenilen tahmini, yakın dönemdeki ortalama hızın basit uzantısından ayıran farkı ölç.
2. **Birkaç haftaya yayılan değişim.** Son dört haftanın en az üçünde satış hızı ve işlem sıklığı birlikte yükseliyor veya düşüyorsa, önceki sekiz haftaya göre fark yönünü ürün payına aktar. Bu koşulu karşılamayan ürünlerde referansı koru. Aynı kuralı tüm ürünler ve her ay tahmini en yüksek 100 ürün üzerinde ayrı dene.
3. **Karşılaştırmayı sabitle.** Ay başı verileriyle üretilen %43,8195 WAPE’li son modeli referans al. Her hipotez için %25 ve %50 karışım ağırlığı dene ve ayın ciro toplamını koru. Aynı satırlarda Aralık–Mayıs WAPE’si en düşük olan yöntemi seç, ardından Haziran–Kasım tarihsel kontrolünü çalıştır. Sonuçta WAPE, toplam sapma, mutlak GBP hata farkı ve kazanç görülen ay sayısını ver. Sonraki satışlar değiştirildiğinde önceki tahminlerin değişmediğini doğrula.

Belirgin kazanım eşiği, eski %44,7644 referansına göre en az 3 yüzde puan düşüş (**%41,7644 WAPE veya altı**) ve ±%5 toplam sapma. Bu tarihsel eşik geçilse bile bağımsız doğrulama için yeni aylar gerekir.

### Planın uygulama sonucu

Sekiz adayın tamamı aynı 2.403 ürünü kullandı. Benzer örüntü deneyinde eşleme açık ve kapalı hesaplar aynı geçmiş pencerelerini ve aynı yakınlık ağırlığını kullandı. Tek fark, son dört haftadaki satış ve işlem sıklığı örüntüsüne benzerlikti.

| Aday | Seçim WAPE | Haziran–Kasım tarihsel kontrol WAPE | Kontrol sapması |
|---|---:|---:|---:|
| Mevcut ürün tahmini | %54,2197 | %43,8195 | −%3,1207 |
| Benzer geçmiş haftalar, ilk 100 ürün ve %25 ağırlık | %54,1812 | — | — |
| Süregelen satış ve işlem değişimi, tüm ürünler ve %25 ağırlık | **%53,8752** | %44,0160 | −%3,1207 |

Seçim kazananı tarihsel kontrolde **5.214,48 GBP** ek mutlak hata üretti ve yalnız Kasım'da iyileşti. Benzer hafta adayı seçimde 0,0385 puan kazandı ve kontrol için seçilmedi. Dört haftanın kapsandığı değişim hesabında aykırı tek haftanın yönü tersine çevirmesini önlemek için ortalama yerine medyan kullanıldı. İlk ortalamalı koşu da tarihsel kontrolde kötüleşti (%44,0388 WAPE). Her iki koşu aynı tarihsel dönemden geldi. Mevcut **%43,8195** aday araştırma referansı olarak kaldı.

28.836 ürün-ay anahtarı ve gerçekleşen cirolar eşleşti. Ay toplamları korundu. Aralık 2010 ve Ağustos 2011 başlangıçlarında, kesimden sonraki satışları 100 katına çıkarmak iki sinyali de değiştirmedi. Belirgin kazanım eşiği karşılanmadı. Tarih damgalı açık sipariş arşivi gelirse, ilk 100 üründe sipariş bilgisi açık ve kapalı eş modeller arasındaki fark doğrudan ölçülebilir. [Gerekli dosyalar](aylik-ciro-acik-siparis.md)

~~~powershell
$dir = 'artifacts/evaluations'
backend/.venv/Scripts/python.exe scripts/month_start_demand_signals.py "$dir/month-start-mix-blend-final.csv" data/canonical/online_retail_II.csv "$dir/month-start-demand-signals-median.csv"
~~~

## %30 hedefi için sonraki deney döngüsü

Önceki turda son dört haftadan bulunan yön Aralık–Mayıs'ta işe yaradı, Haziran–Kasım'a taşındığında ise hatayı artırdı. Yeni hipotez, aynı müşterilerin veya benzer ürün ailesinin talep hareketinden yararlanmanın tek ürünün son haftalarını ileri taşımaktan daha kararlı olacağıdır.

1. **Ürün gruplarını önceden sabitle.** Kasım 2010 ve öncesindeki satışlardan, müşterisi ortak ve adları benzer ürünler için ayrı gruplar kur. 24 ve 48 grup çözünürlüğünü dene. Sonraki faturalar grup üyeliğini değiştirmesin.
2. **Ay başında grup payını tahmin et.** Grup seviyesinde geçmiş haftalardan öğrenilen XGBoost tahmini ile geçen yılın aynı ayına ve son üç kapanışa dayanan basit tahmini karşılaştır. Her ayın portföy toplamını sabit tut. Grup paylarını %25 veya %50 oranında güncelleyip gruptaki ürünlere mevcut tahmin paylarını kullanarak dağıt.
3. **Seçim aylarında dayanıklılığı kontrol et.** Adayın toplu WAPE kazanımı pozitif olmalı ve altı seçim ayından herhangi biri çıkarıldığında mutlak hata kazanımı pozitif kalmalı. Bu kapıyı geçen en iyi adayı tarihsel kontrolde çalıştır. Aynı ürün-aylarda WAPE, sapma ve GBP farkını ölç. %30 hedefi ve önceki belirgin kazanım kapısı ayrı takip edilir.

### Ürün grubu deneyinin sonucu

32 aday arasında ay çıkarma koşulunu geçen olmadı. En iyi 24 katalog grubu ve %25 mevsimsel karışım seçimde 1.827,93 GBP kazandı. Kazanç tek bir ay çıkarıldığında korunmadı. Tarihsel referans %43,8195 WAPE ve −%3,1207 toplam sapma olarak kaldı.

### Sonraki plan · ürün talebi kantilleri

Grup payını değiştiren adayların ortak eksikliği, grup içindeki ürünlere aynı oranda müdahale etmesiydi. Bir sonraki deney, her ürün için farklı genişlikte talep aralığı öğrenir. Yalnız tahmin tarihinde kapanmış hedef pencerelerinden beş XGBoost kantili eğitilir. Her ay ortak kantil, ürün tahminlerinin toplamı mevcut portföy bütçesine eşit olacak biçimde ara değerleme ile belirlenir. Böylece bütçe ürünlerin tahmin belirsizliğine göre dağıtılır. Bu dağılımı, medyan tahminlerin aynı bütçeye oransal ölçeklenmesiyle ve mevcut ürün tahminiyle karşılaştır. Her iki yöntemde %25, %50 ve %100 karışım değerlendirilsin. Aday ve tarihsel kontrol için ay çıkarma kuralı, kohort ve toplam sapma ölçümü aynı kalsın.

### Sonraki plan · müşteri-ürün tekrar cirosu

Seçim aylarında en yüksek ciro tahmini olan ilk 100 ürünün gerçekleşen cirosunun her ay %48–53'ü, önceki altı ayda aynı ürünü almış kimliği bilinen müşterilerden geldi. Önceki alıcı takvimi deneyi en az dört alışverişi olan çiftleri düzeltiyordu. Yeni aday, bir veya iki geçmiş alımı olan çiftleri de içerir. Son alışverişten geçen ay, altı ayda alışveriş yapılan ay sayısı ve ortalama aylık alışveriş tutarına göre, önceki kapanışlardan beklenen tekrar cirosunu öğren. Geçmişte bilinen çiftlerin cirosunu ayrı modelle. Anonim ve yeni çiftlerden beklenen ciroyu son üç kapanışta gözlenen ürün payından aktar. Tüm ürünler ve aylık ilk 100 için %25 ve %50 karışımları kıyasla. Toplam ciroyu ve önceki ay çıkarma koşulunu koru. Bu deneyin seçimi de yalnız Aralık–Mayıs sonuçlarına dayanır.

### Kantil ve müşteri-ürün deneylerinin sonucu

En düşük seçim WAPE'si kantillerde %54,4506, tekrar cirosu bileşeninde %54,3330 oldu. İki deneyde de %54,2197 referansını geçen aday çıkmadı. Aralık–Mayıs'ta seçilen referans Haziran–Kasım'da %43,8195 WAPE ve −%3,1207 toplam sapma verdi.

### Sonraki plan · ay başında bilinen iadeler

İadeler ve iptaller pozitif satış tablosundan ayrıldığı için mevcut tahminde doğrudan gözlenmiyor. Ham çalışma kitabından çıkarılmış tarihli kayıtları kullan. Aynı kapanan haftalar ve aynı model ayarlarıyla iade bilgili ve iadesiz iki XGBoost modeli eğit. İade sayısı, adet ve GBP tutarı için kapanan 14, 28, 56 ve 84 günlük pencereleri kullan. İki modelin aynı portföy bütçesine ölçeklenmiş farkını mevcut modele %25 veya %50 ağırlıkla ekle. Tüm ürünleri ve son 28 günde iadesi kaydedilen ürünleri ayrı ölç. Yine Aralık–Mayıs'taki ay çıkarma kuralını uygula, ardından yalnız seçilen kuralın tarihsel kontrolünü raporla.

### İade deneyinin sonucu

Son 28 günde iadesi olan ürünlere %50 ağırlık uygulamak seçim WAPE’sini %54,2197’den %53,9953’e düşürdü ve ay çıkarma koşulunu geçti. Haziran–Kasım WAPE’si %43,8195’ten %43,7471’e indi. Toplam sapma −%3,1207 kaldı. 0,0724 puanlık fark nedeniyle bu sonuç yerel araştırma adayı olarak kaldı ve push eşiğini geçmedi.

### Sonraki plan · ön eğitimli haftalık tahmin

Ay başı eğitimi yalnız iki yıllık ürün geçmişini görüyor. Yerelde checksum'u doğrulanan Chronos-Bolt Tiny modelini ay başından önce kapanmış haftalarla çalıştır. Ciro ve adet için %50 ve %70 kantillerini ayrı al. Adedi tahmin anındaki 84 günlük adet ağırlıklı fiyatla GBP’ye çevir. Her tahmini iade adayının aylık toplamına eşitle ve %25 ile %50 karıştır. Aralık–Mayıs'ta ay çıkarma koşulunu geçen yöntem varsa tarihsel kontrolde ölç. ONNX ağırlığının tüm ön eğitim serileri bilinmediği için çalışma keşif niteliğindedir.

### Sonraki plan · sipariş sıklığı ve sepet adedi

Gerçekleşen adetle yapılan eski tanısal hesap büyük bir fark gösterdi. Öğrenilecek hedefi daha ayrıntılı kur. Aynı kapanmış haftalar ve aynı satış özellikleriyle doğrudan ürün adedini, fatura sayısını ve fatura başına ürün adedini ayrı tahmin et. İkinci yaklaşımın iki bileşenini çarp. İki adet yaklaşımını da kesimden önceki aynı fiyatla GBP’ye çevir ve aynı ay bütçesine eşitle. Doğrudan adet, iki bileşenli adet ve aralarındaki farkın mevcut tahmine aktarımını %25 ve %50 ağırlıkla dene. Aralık–Mayıs ay çıkarma koşulu ile seç, tarihsel kontrol ve sapma koşullarını koru.

### Adet bileşenlerinin sonucu

En iyi seçenek, iki bileşenli tahminle doğrudan tahminin farkını %25 ağırlıkla eklemekti. %54,4474 seçim WAPE’si, %53,9953 iade referansının gerisinde kaldı. Ay çıkarma koşulunu geçen seçenek yok.

### Sonraki plan · posta ve manuel işlem geliri

Seçim döneminde DOT, POST ve M, 2.403 ürün kodu arasında yalnız üç kalem olmasına rağmen mutlak hatanın %5,20’sini taşıdı. DOT ve POST eksik, M fazla tahmin edildi. Posta gelirinin ay başında bilinen önceki ülke ve müşteri kimliği kompozisyonuyla tahmin edilip edilemeyeceğini sına. Geçmiş kapanmış aylardan üç basit yöntem karşılaştırılsın. Yakın ayların medyan tutarı, yurt içi/yurt dışı ve kimliği eksik işlem cirosuna göre ayrı oran ve geçen yılın aynı ayına kısmi ağırlık. Yalnız posta kodlarını ve üç kodu birlikte ele alan koşuları ayır. %50 ve %100 ağırlık dene, değişikliği diğer ürünlere mevcut tahmin paylarıyla dağıtarak portföy bütçesini koru. Aralık–Mayıs ay çıkarma kapısı aynı kalsın.

### Posta ve manuel işlem deneyinin sonucu

Geçen yılın aynı ayına dayanan üç kalemlik %50 düzeltme seçim WAPE’sini %53,9953’ten %53,9615’e indirdi. Tek ay çıkarma koşulunu geçmedi ve tarihsel kontrol için referans korundu.

### Sonraki plan · sıfır fiyatlı miktar hareketleri

İade farkı ay çıkarma koşulunu geçtiği için satış tablosu dışındaki ikinci kayıt türünü sınamak mümkün. Ham çalışma kitabındaki sıfır fiyatlı, iptal kodu olmayan miktar hareketlerini tarih ve ürünle eşleştir. Pozitif/negatif miktar, hasar veya kayıp olarak işaretlenmiş miktar ve diğer hareket sayısını, kapanmış 14–84 günlük pencerelerden hesapla. Bunlar stok mevcudu yerine kullanılmayacak, yalnızca kaydedilmiş hareketler olarak değerlendirilecek. Eş modelin aynı bütçeye ölçeklenen farkını iade referansına %25 ve %50 ağırlıkla ekle. Tüm ürünleri ve son 28 günde hareketi olanları ayrı ölç. Önceki ay çıkarma ve toplam sapma koşulları değişmez.

### Sonraki plan · pay hatasının yönünü ortak öğrenme

Önceki karışım ürünün kendi eski hatalarından ağırlık öğreniyor. Yeni deney bu bilgiyi benzer tahmin koşullarına sahip ürünler arasında paylaşır. Geçmişte tahmin anında hazırlanmış ürün payları, aday modellerin uyuşmazlığı, ürünün önceki kapanışlardaki işaretli hatası, son satış ve fatura hızı girdi olsun. Hedef, ayın toplamından arındırılmış gerçekleşen pay ile referans pay arasındaki farktır. Kapanmış en az üç ayla iki sığ model eğit. Mutlak hata ve sınırlı kare hata yaklaşımlarını %25 ve %50 ağırlıkla, tüm ürünlerde ve ilk 100 üründe ayrı kıyasla. Portföy toplamı sabit ve kontrol için ay çıkarma kuralı geçerli kalsın.

### Son sonuçlar

- Sıfır fiyatlı miktar hareketi deneyi 3.130 diğer hareket ve hasar/kayıp işaretli 196 kayıt kullandı. En iyi seçim WAPE'si %54,0012. İade referansı korundu.
- Ürünler arası hata düzeltmesinde en iyi seçim WAPE'si %53,9569 ile iade referansından 0,0384 puan düşüktü. Fark tek bir seçim ayı çıkarıldığında kayboldu ve aday elendi.
- Chronos’un haftalık ciro medyanına %25 ağırlık vermek seçim WAPE’sini %53,9953’ten %53,6787’ye, tarihsel WAPE’yi %43,7471’den **%43,5891**’e indirdi. Toplam sapma **−%3,1207** kaldı. Modelin tüm ön eğitim serileri doğrulanmadığı için sonuç tarihsel keşif kaydı olarak tutuldu.

### Sonraki plan · hangi bilgi açığı büyük kazanımı açıklıyor?

Küçük ürün payı düzeltmeleri %30 hedefindeki farkı kapatmadı. Ay başında bilinen son 84 günlük fiyat ve fatura başına ürün cirosunu sabitle. Tanısal hesapta bunları sırayla sonradan gerçekleşen ürün adedi ve fatura sayısıyla çarp. Sadece tahmini ciroya göre önceden belirlenmiş ilk 100, ilk 481 ve tüm ürünler için bu girdileri verip kalan ürünlerde araştırma referansını koru. Bu hesap, ileride hangi bilginin temin edilmesinin daha değerli olduğunu ölçer. Gelecekte bilinen girdilerin sonuçları tahmin performansı veya push ölçütü olarak kullanılmaz.

### Bilgi açığı ölçümünün sonucu

Haziran–Kasım’da gerçekleşmiş fatura sayısı tüm ürünlere verildiğinde dahi WAPE %37,81. Gerçekleşmiş ürün adedi ve tahmin anında bilinen fiyat ilk 100 üründe kullanıldığında WAPE %35,39, ilk 481 üründe kullanıldığında **%23,00** ve sapma **+%0,91** oldu. Ürün adedinin ilk 481’e verildiği tanı seçim döneminde de %24,71 WAPE üretti. Veriler ay başında mevcut değildir. Sonuçlar sipariş sayısı tahminini iyileştirmekten önce ürün adedi ve büyük adet hareketlerini çözmeye öncelik verir.

İlk 481 ürünün tam gerçekleşen adetlerinden doğan düzeltmenin %25, %50 ve %75'i uygulandığında tarihsel tanı WAPE değerleri sırasıyla %35,76, %28,55 ve %23,28 oldu. %50 doğrusal ağırlık senaryosunda toplam sapma −%1,11. Bu ağırlık bir sipariş kapsam yüzdesi değildir ve ay başında üretilebilen aday tahmini temsil etmez. Bu hesap, hangi tür ve büyüklükte ek bilginin hedefe yaklaşmayı sağlayabileceğini sınırlar.

### Sonraki plan · olağan adet ve yüksek adet fazlası

Fatura sayısı ile ortalama sepeti çarpmak seçimde başarısız oldu. Yeni deney adet dağılımını ayırır. Her tahmin ve eğitim tarihinde son 168 gündeki pozitif günlük adetlerin %90 kantilini ürünün geçmişten bilinen sınırı olarak kullan. Hedef penceredeki olağan adedi ve sınırı aşan adedi aynı girdilerle ayrı tahmin et. Doğrudan adet modelini matched karşılaştırma olarak koru ve her iki tahmini kesim öncesi 84 günlük fiyatla GBP’ye çevir. Ay bütçesine eşitlenen farkı %25 ve %50 ağırlıklarla tüm ürünlerde ve tahmini en yüksek 481 üründe dene. Seçim ayı çıkarma ve tarihsel kontrol kuralları aynı kalsın.

### Olağan ve yüksek adet deneyinin sonucu

En iyi seçim WAPE'si **%54,3020** ile %53,9953 iade referansının gerisinde kaldı. Seçim ayı çıkarma koşulunu geçen aday olmadı. Ürün adedinin tanısal değerinin yüksek olması, kapalı satış geçmişinden bu ek bilgiyi tahmin edebildiğimizi göstermiyor.

### Hedef ve yayın kontrolü

Doğrulayıcı, orijinal altı kontrol ayının 14.418 ürün-ay anahtarını ve gerçekleşen tutarlarını eşleştirir. %30 hedefini ve %44,7644 referansına göre en az 3 puan WAPE kazanımı eşiğini ayrı hesaplar. İki koşulda mutlak toplam sapma en fazla %5’tir. Chronos keşfi 6 ayın tamamında hatayı azaltarak eski sabit referansa göre **1,1754 puan ve 31.176,14 GBP** kazandı. İki eşiği de geçmedi. Çalışma ağacındaki ilgisiz değişiklikler ve uzak dalın ilerlemiş olması nedeniyle kontrolleri geçecek bir yayın adayının Git değişiklikleri ayrı hazırlanmalıdır.

~~~powershell
$dir = 'artifacts/evaluations'
$py = 'backend/.venv/Scripts/python.exe'
$sales = 'data/canonical/online_retail_II.csv'
$anchor = "$dir/month-start-mix-blend-final.csv"
$returns = "$dir/month-start-returns-mix.csv"
& $py scripts/month_start_group_mix.py $anchor $sales "$dir/month-start-group-mix.csv"
& $py scripts/month_start_quantile_mix.py $anchor $sales "$dir/month-start-quantile-mix.csv"
& $py scripts/month_start_repeat_components.py $anchor $sales "$dir/month-start-repeat-components.csv"
& $py scripts/month_start_returns_mix.py $anchor $sales "$dir/online-retail-product-returns.csv" $returns
& $py scripts/month_start_order_components.py $returns $sales "$dir/month-start-order-components.csv"
& $py scripts/month_start_order_components.py $returns $sales "$dir/month-start-quantity-tail.csv" --tail
& $py scripts/month_start_service_mix.py $returns $sales "$dir/month-start-service-mix.csv"
& $py scripts/month_start_cross_product_residual.py $returns "$dir/month-start-pooled-mix.csv" $sales "$dir/month-start-cross-product-residual.csv"
$env:PYTHONPATH = 'backend'
& $py scripts/month_start_returns_mix.py $returns $sales 'data/raw/uci-502.zip' "$dir/month-start-stock-mix.csv" --stock-events
$env:PYTHONPATH = (Resolve-Path "$dir/onnx-python").Path
& $py scripts/month_start_chronos_mix.py $returns $sales "$dir/chronos" "$dir/month-start-chronos-mix.csv"
& $py scripts/month_start_information_diagnostic.py "$dir/month-start-chronos-mix.csv" $sales "$dir/month-start-information-diagnostic.csv"
& $py scripts/verify_month_start_target.py "$dir/control-errors.csv" "$dir/month-start-chronos-mix.csv" chronos_units
~~~

### Sonraki plan · ürün kimliğini kullanan sabit fiyatlı adet tahmini

Toplulaştırılmış katalog grupları ortak payı düzeltemedi. Model içinde ürün kimliği ve kod ailesi kullanmak, dağılımı grup toplamına bağlamadan farklı ürünlerin satış örüntülerini öğrenebilir. Geçmiş kapanmış haftalardan, ölçeklenmiş adedi Huber kaybıyla doğrudan tahmin eden iki eş CatBoost modeli eğit. Girdilere aynı satış geçmişi ve takvim konumu girsin. İkinci model ayrıca ürün kimliği ve harf soneki hariç ürün kodunu alsın. Yalnız ay başında bilinen 84 günlük fiyatı kullan. Aynı portföy bütçesine ölçeklenen ürün kimliği farkını iade referansına %25 ve %50 ağırlıkla, tüm ürünlerde veya ilk 481 üründe aktar. Aynı ay çıkarma kuralıyla seç ve Haziran–Kasım sonuçlarını ayrı raporla.

### Sonraki plan · Chronos katkısının satış düzenine göre sınanması

Haftalık Chronos ciro tahmini küçük ama olumlu katkı sağladı. Aynı tahmini yeniden eğitmeden varyantı sınayacağım. Son 12 haftanın en az dokuzunda satış yapan düzenli ürünler, diğer ürünler ve tahmini en yüksek 481 ürün için %25 ve %50 ağırlık dene. Mevcut eşit %25 karışımı karşılaştırma olarak koru. Yalnız Aralık–Mayıs ay çıkarma koşulunu geçen aday kontrol için seçilsin. Araştırma olarak kalacak Chronos sonucu ile yayın eşiği ayrı tutulur.

### Ürün kimliği ve Chronos kapsamı sonuçları

Ürün kimliği ve aile kodunu ekleyen eş CatBoost modeli en iyi seçim WAPE’sinde %54,3623 verdi. İade referansı %53,9953 olduğu için aday elendi. Chronos’u düzenli satışlı ürünlerle sınırlamak seçim WAPE’sini %53,6787’den %53,5841’e düşürdü ve ay çıkarma koşulunu geçti. Haziran–Kasım’da WAPE %43,5891’den %43,6419’a yükseldi. Tüm ürünlere %25 ağırlık uygulayan aday en düşük tarihsel skoru korudu.

Bir sonraki veri önceliği, tahmin anındaki açık adet ve beklenen fatura ayını öncelikle tahmini en yüksek 481 ürün için eşleştirmektir. Tarihsel tanı ilk 100 ürünün tek başına %30 hedefini karşılamadığını gösterdi. Sipariş sayısı ile çıkarılan 37,81 WAPE sonucu, yalnız fatura sayısı içeren arşivin ürün adedi deneyinin yerini tutmadığını gösterdi. Arşiv bulununca [açık siparişli ve siparişsiz eş modeller](aylik-ciro-acik-siparis.md) aynı ürün-aylarda yeniden ölçülecek.

~~~powershell
$dir = 'artifacts/evaluations'
$py = 'backend/.venv/Scripts/python.exe'
$sales = 'data/canonical/online_retail_II.csv'
$env:PYTHONPATH = (Resolve-Path "$dir/catboost-python").Path
& $py scripts/month_start_identity_quantity.py "$dir/month-start-returns-mix.csv" $sales "$dir/month-start-identity-quantity.csv"
& $py scripts/month_start_chronos_reliability.py "$dir/month-start-chronos-mix.csv" $sales "$dir/month-start-chronos-reliability.csv"
~~~

### Sonraki plan · sabit ürün kohortu, daha geniş adet eğitimi

Ürün kimliği yaklaşımı dar eğitim setinde katkı sağlamadı. Eğitim kapsamının etkisini ayrı ölçmek için, aynı kapanmış haftalarda ve aynı sabit fiyatlı adet hedefiyle iki eş XGBoost modeli eğit. Birincisine 2.403 değerlendirme ürününü, ikincisine o eğitim tarihinde satışı daha önce görülmüş bütün ürünleri ver. Değerlendirme ürünleri ve tarihleri iki modelde de sabit kalsın. Her tahmini iade adayının aylık toplamına eşitle. İki modelin farkını tüm ürünlerde ve tahmini en yüksek 481 üründe %25 ve %50 ağırlıkla dene. Seçimde tek ay çıkarma koşulunu uygula ve yalnız seçileni kontrolde ölç.

### Sonraki plan · kesim tarihinde karşılığı görünmeyen iptaller

Ham iade ve iptal toplamlarının küçük bir katkısı vardı. Müşterisi, ürünü ve fiyatı bilinen iptallerde ay başına kadar aynı nitelikte yeni fatura oluştuysa iptali bekleyen işlemden çıkar. Henüz karşılığı görünmeyen iptallerin sayısını ve tutarını, sonuç penceresi kapanmış eski iptallerden öğrenilen yeniden faturalama olasılığı ile birlikte ekle. Benzer nitelikte sonraki fatura, kesin bir sipariş bağlantısı sayılmaz. Eş satış modellerinin farkını bütçe sabitken tüm ürünlerde ve son 28 günde iptal görülen ürünlerde %25 ve %50 ağırlıkla dene. Aralık–Mayıs ay çıkarma koşulu geçerli.

### Geniş katalog eğitiminin sonucu

Son başlangıçta eğitim örneği sayısı 216.270'ten 380.517'ye çıktı. En düşük seçim WAPE’si %54,2307 ile %53,9953 iade referansının gerisinde kaldı. Geniş eğitim, eş modellenen adet tahminine ek katkı vermedi ve tarihsel aday değişmedi.

### Açık sipariş geldiğinde kullanılacak karşılaştırma

Mevcut açık sipariş komutunu, ay başında kullanılabilen iade adayının aynı sabit nokta birimindeki tahminlerini doğrudan okuyacak şekilde bağla. Eski çarpansız referans yolunu koru. Tüm ürünler, ilk 100 ve ilk 481 için eş adayların mutlak hata farkını ve açık sipariş görülen satırların kapsamını raporla. Kalibre referansın açık sipariş etkisiyle karışmamasını ve eski çağrıların korunmasını sentetik testte doğrula. Gerçek etki yalnız kaynak arşivi geldiğinde puanlanır.

### Yeniden faturalama ve kapsam sonuçları

En iyi yeniden faturalama seçeneği, son 28 günde iptali görülen ürünlerde %25 ağırlıkla **%54,0787 seçim WAPE’si** verdi. %53,9953 referansını geçmedi. Kesimden sonra eşleşen faturanın gecikmesi değiştirildiğinde önceki iptal özellikleri aynı kaldı. Geniş eğitim ve yeniden faturalama çıktıları aynı 28.836 ürün-ay anahtarını, gerçekleşmeleri ve ay bütçelerini korudu.

Açık sipariş komutu artık iade referansını doğrudan okuyabiliyor ve ay başında ürün düzeyinde doğrulanmış kapsamı kabul ediyor. İki eş modelin kapsam dışı ürünlerde aynı referansı taşıdığı ve bu satırların açık tutarının bilinmiyor olarak kaldığı sentetik testte doğrulandı. İlk 100 ve ilk 481 ürün kapsamı raporlanıyor. Uçtan uca testler tam kapsam, tek dosyalı ay başı referansı ve kısmi ürün kapsamını içeriyor. Gerçek sipariş arşivi bulunmadığından yeni bir WAPE kazanımı kaydedilmedi.

### Sonraki plan · ay başından haftalık adet tahmini

Tek aylık adet hedefi, ay başındaki alım ile son haftadaki alımı aynı etikette birleştiriyor. Aynı kapanmış örnek başlangıçlarından iki eş model eğitilecek. Birincisi ay toplamını, ikincisi ay başından itibaren yedi günlük blokları ve son kısa bloğu tahmin edecek. Her blok yalnız ay başında bilinen satış geçmişi, ufuk uzaklığı, blok uzunluğu ve takvim konumunu kullanacak. Haftalık tahminler toplanıp aynı 84 günlük fiyatla GBP’ye çevrilecek. Ay bütçesine eşitlenen haftalık ve aylık model farkı %25 ve %50 ağırlıklarla, tüm ürünlere ya da ay başı cirosunda ilk 481 ürüne uygulanacak. Aralık–Mayıs ay çıkarma kapısı ve Haziran–Kasım kontrolü aynı kalacak.

### Sonraki plan · kapanmış aylarda 7. gün tahminiyle eğitim

Yedinci gün tahmini düzenli satışla tek seferlik ay sonu sıçramalarını ayırmak için ay başından daha çok bilgiye sahip. Tamamen kapanmış geçmiş aylarda, gerçekleşen ürün paylarını çarpansız 7. gün tahminiyle eşit ağırlıkta karıştırarak daha az oynak bir eğitim etiketi dene. Eş model aynı ay başı girdileri ve mutlak hata kaybıyla yalnız ürün payı gerçekleşmelerini kullanır. Yedinci gün tahmini yalnız geçmiş eğitim etiketine girecek. Tahmin edilen ayın ilk haftası iki modelde de kapalı kalacak. Etiket değişikliğinden gelen model farkını %25 ve %50 ağırlıkla tüm ürünlerde ve ilk 481 üründe dene. Önceki period ve ay çıkarma kuralları değişmez.

### Haftalık adet ve 7. gün eğitim etiketi sonuçları

Haftalık adet farkını %25 ağırlıkla tüm ürünlere uygulamak seçimde %53,7697 WAPE verdi ve ay çıkarma koşulunu geçti. Tarihsel kontrolde %43,7471 olan iade referansı %43,8236’ya yükseldi. 7. gün etiketinden gelen farkın en iyi seçim WAPE’si %54,0732 kaldı. %53,9953 iade referansını geçemedi.

### Sonraki plan · geçmiş satışları olay tarihine göre hizalama

Geçen yılın satış seyrini kullanırken Paskalya’nın aynı takvim haftasına düşmemesi ve Noel çevresindeki günlerin farklı hafta günlerine rastlaması ürün payını oynatabilir. Tahmin ayının her günü için 364 gün önceki bilinen satışı referans al. Alternatifte Noel’den önceki 28 ve sonraki 7 günü, Paskalya çevresindeki 14 günü geçen yıl aynı olaya olan uzaklıkla hizala. Ürün düzeyindeki satış farkını son kapanmış satış hızına göre daralt. Portföy bütçesi sabitken %25 ve %50 ağırlıklarla bütün ürünleri ve ilk 481’i karşılaştır. Aralık–Mayıs ay çıkarma kapısı, tek bir tatil ayının yöntemi seçtirmesini önleyecek.

Tatil hizalamasında en düşük seçim WAPE’si %54,0691. İade referansı %53,9953 olduğu için ay çıkarma koşulunu geçen aday olmadı.

### Sonraki plan · ay içinde satış görülmesi ve satış adedi

Fatura sıklığı çarpımı ve yüksek adet ayrımı daha iyi tahmin getirmedi. Bu turda sıfır satış ihtimalini ayrı modelle. Aynı örnek başlangıçlarında doğrudan adet ve iki aşamalı adet tahminlerini karşılaştır. İki aşamada önce pozitif satışın olasılığını öğren, ardından yalnız pozitif hedeflerle beklenen adedi tahmin et. Olasılık ile adedi çarp. Ay başında bilinen aynı fiyatı ve portföy bütçesini kullanarak iki modelin farkını %25 ve %50 ağırlıkla tüm ürünlerde, ilk 481 üründe ve son 84 günde en fazla 12 satış günü olan ürünlerde dene. Aralık–Mayıs ay çıkarma kapısını ve tarihsel kontrolü koru.

### Sonraki plan · mevcut aday havuzunun erişebildiği hata

Yeni karışım ayarlarından önce, mevcut adayların ürün-ay bazında yeterli tahmin aralığı üretip üretmediğini ölç. Ham adayların her ayını aynı bütçeye eşitle. Sonra her ürün-ay için bu tahminlerin en küçüğü ile en büyüğü arasındaki bütün ağırlıklı karışımlara izin ver. Tanısal hesapta, gerçekleşmeyi gördükten sonra aralıktaki en yakın değeri seçip toplam sapmayı ±%5’e getirmenin asgari ek mutlak hatasını ekle. Seçim ve tarihsel dönemleri ayrı hesapla. Bu alt sınır yalnız belirtilen aday havuzu için geçerlidir. Gerçekleşmeler ancak tanısal hesapta kullanılır ve elde edilen skor yayın ölçütü sayılmaz.

### İki aşamalı adet ve aday havuzu sonuçları

Son 84 günde 12 veya daha az satış günü olan ürünlere %50 fark aktarımı seçim WAPE’sini %53,9953’ten %53,8584’e düşürdü ve ay çıkarma koşulunu geçti. Haziran–Kasım’da **%43,6952 WAPE** ve −%3,1207 toplam sapma verdi. Chronos kullanılmayan iade referansına göre 0,0519 puanlık kazanım yerel araştırma olarak kaldı.

10 tahminin karışım tanısında 14.418 tarihsel satırın 9.776’sında gerçekleşen, adayların en küçük ve en büyük değerlerinin dışındaydı. Gerçekleşmelere göre seçilen en elverişli karışım %30,7826 WAPE verdi. ±%5 sapma sınırı eklendiğinde alt sınır **%31,1827 WAPE**, seçim döneminde **%34,6112** oldu. Bu sonuç yeni girdilerle eğitilmiş başka modelleri sınırlandırmaz.

### Sonraki plan · seyrek ürün düzeltmesinin Chronos’a aktarımı

İki aşamalı adet seçimi yalnız seyrek satışlı ürünleri etkiliyor. İade referansına göre ürettiği ürün-ay farkını, haftalık Chronos adayına %25, %50 ve %100 ağırlıkla ekle. Portföy toplamını koru. Kuralı seçim aylarını sırayla çıkardıktan sonra hâlâ fayda sağlıyorsa tarihsel kontrolde ölç. Ön eğitim belirsizliği nedeniyle bu birleşim keşif olarak kalır.

Aralık–Mayıs, seyrek ürün düzeltmesinin tamamını seçti. Seçim WAPE’si %53,6787’den %53,5298’e, tarihsel skor **%43,5891’den %43,5411’e** indi. Toplam sapma **−%3,1207**. Eş ürün-aylar ve ay bütçeleri yeniden doğrulandı. Bu fark belirgin yayın eşiğinin altında kalıyor.

Eski sabit referansla aynı 14.418 satırda iyileşme **1,2233 puan ve 32.448,26 GBP**. Altı ayın her biri eski referanstan iyi. Seçim dönemindeki karışım alt sınırı hatasının %73,40’ı tahmini en yüksek 481 ürün-ay grubundadır. Bu gruptaki aralık dışı hata 342.869 GBP eksik, 315.850 GBP fazla tahminden oluştu. Her iki yönde yeni ayrım bilgisi gerekiyor.

~~~powershell
$dir = 'artifacts/evaluations'
$py = 'backend/.venv/Scripts/python.exe'
$sales = 'data/canonical/online_retail_II.csv'
$returns = "$dir/month-start-returns-mix.csv"
$chronos = "$dir/month-start-chronos-mix-f64.csv"
& $py scripts/month_start_weekly_quantity.py $returns $sales "$dir/month-start-weekly-quantity.csv"
& $py scripts/month_start_cross_product_residual.py $returns "$dir/month-start-pooled-mix.csv" $sales "$dir/month-start-teacher-residual.csv" --teacher "$dir/product-month-start.csv"
& $py scripts/month_start_event_alignment.py $returns $sales "$dir/month-start-event-alignment.csv"
& $py scripts/month_start_order_components.py $returns $sales "$dir/month-start-hurdle-quantity.csv" --hurdle
& $py scripts/month_start_chronos_reliability.py $chronos $sales "$dir/month-start-chronos-hurdle-verified.csv" --hurdle "$dir/month-start-hurdle-quantity.csv"
& $py scripts/verify_month_start_target.py "$dir/control-errors.csv" "$dir/month-start-chronos-hurdle-verified.csv" hurdle_units
~~~

Karışım alt sınırındaki 10 tahmin şunlardır. Chronos, iade adayı, ilk ve ikinci haftalık XGBoost koşularından mutlak hata, kare hata ve log hedeflerinin üçer çıktısı, haftalık adet adayı ve kayan portföy kalibrasyonu. Komut, aday dosyası ve sütunu için birer `--candidates DOSYA SÜTUN` alır. [Alt sınır hesaplayıcısı](../../scripts/diagnose_month_start_pool.py)

### Sonraki plan · ay başlamadan bilinen ortak talep hareketleri

DataCo’da açık sipariş sinyalinin faydası görüldü, ancak Online Retail II’deki eş arşiv hâlâ yok. Kapanmış haftalarda portföyün ortak hareketlerinden ürünün kendi yakın dönem hareketi çıkarıldıktan sonra ne kaldığını ölç. Modelin bir sürümünde bu öncü faktörler açık, diğerinde kapalı olsun. Her tahmin ve eğitim başlangıcında faktörleri yeniden, yalnız o güne kadar kapanmış haftalarla oluştur. İki modelin farkını aynı ay bütçesinde %25 ve %50 ağırlıkla tüm ürünlerde ve sinyali güçlü olan ürünlerde dene. Aralık–Mayıs ay çıkarma koşulunu koru. DataCo gözlemleri ay başı modeline girdi olmayacak.

En iyi seçim WAPE’si güçlü sinyalli ürünlere %25 ağırlıkla **%53,7651** oldu. **%53,5298** referansını geçmedi. Modeller 28.836 aynı ürün-ay anahtarında değerlendirildi ve sonradan eklenen satışlar kesim öncesi faktörleri değiştirmedi. Haziran–Kasım referansı %43,5411 WAPE ve −%3,1207 sapmada kaldı.

### Sonraki plan · müşteri ve ülke kanallarını ayrı öğrenme

Büyük adet hareketleri bütün müşteri kanallarında aynı anda ortaya çıkmayabilir. Aynı kapanmış haftalarda bir ürünün toplam cirosunu tek modelle tahmin et. Eş yaklaşım, kimliği bilinen Birleşik Krallık müşterileri, kimliği eksik Birleşik Krallık işlemleri ve Birleşik Krallık dışı işlemler için üç ayrı tahmin üretip toplayacak. Her modelin ürün, adet, fatura ve ciro geçmişi kendi kanalından gelecek. İki tahmini aynı portföy bütçesine getir. Kanal farkını tüm ürünlerde ve ilk 481 üründe %25 ve %50 ağırlıkla dene. Seçim ayı çıkarma ve tarihsel kontrol kuralları aynı.

Seçim cirosunun kanal payları sırasıyla %65,60, %21,40 ve %13,00. Tarihsel kontrolde oranlar %67,34, %17,89 ve %14,77. Üç kanalın gerçekleşen toplamları, aynı ürün-aylarda tek modelin gerçekleşmeleriyle eşleşti. En düşük seçim WAPE’si %25 ağırlıkla ilk 481 üründe **%53,3773** oldu. %53,5298 referansına göre 0,1525 puanlık fark bir seçim ayı çıkarıldığında korunmadı. Tarihsel referans **%43,5411 WAPE ve −%3,1207 sapma** olarak kaldı.

~~~powershell
$dir = 'artifacts/evaluations'
backend/.venv/Scripts/python.exe scripts/month_start_channel_mix.py "$dir/month-start-chronos-hurdle-verified.csv" data/canonical/online_retail_II.csv "$dir/month-start-channel-mix.csv"
~~~

### Sonraki plan · ay başından önce fatura saatleri

Ham fatura saati eşleştirme dosyasındaki son 28 ve 84 günün ciro dağılımını dört saat diliminde kullan. Ayın ilk haftasına ait dört sütunu okumadan, aynı kapanmış aylardan eğitilen iki eş ürün payı hata modelini karşılaştır. Fatura saati sinyalinin farkını aylık bütçeyi koruyarak bütün ürünlere ve ilk 481 ürüne %25 ve %50 ağırlıkla ekle. Önceden kullanılmayan bu saat sinyali için aynı ay çıkarma kuralı ve tarihsel kontrol geçerli.

En iyi seçim WAPE’si %25 ağırlıkla tüm ürünlerde **%53,5421**, referans **%53,5298** oldu. Kural seçilmedi. Ham özellik dosyasında tahmin ayının ilk haftasına ait dört sütun değiştirilip deney yeniden çalıştırıldığında 28.836 ürün-ay çıktısının tamamı aynı kaldı. Tarihsel referans **%43,5411 WAPE ve −%3,1207 sapma**.

### Sonraki plan · tekrar eden toplu sipariş miktarı

Önceki tekrar alım deneyleri müşteri-ürün ilişkisinin toplamını değerlendirdi. Yeni tanı, aynı müşteri ve ürünün en az 24 adetlik benzer büyüklükteki faturalarını ayrı ölçer. Ay başından önceki 365 günde aynı büyüklük aralığında en az iki fatura günü olan çiftler adaydır. Son 84 gündeki ciroya göre aday bileşenin payını hesapla. Ay başı tahmininin yalnız bu payını çıkarıp tanıda sonradan gerçekleşen uygun adetleri önceki 84 günün fiyatıyla değerlendir. Diğer satışları mevcut tahminde tut. Seçim ve kontrolü ayrı raporla. Bu hesap tahmin sonucu değildir. Çözülmesi gereken hatanın kayda değer bir kısmını açıklarsa, yalnız eski faturalardan aynı bileşen için bir tekrar modeli sınanabilir.

Tanıdaki bileşen, gerçekleşen cironun seçimde %9,21’ini ve tarihsel kontrolde %12,25’ini kapsadı. Gerçekleşmiş miktarlar verilince seçim WAPE’si %53,53’ten %48,37’ye, tarihsel WAPE %43,54’ten %37,93’e indi. Tarihsel toplam sapma −%8,94 olup ±%5 sınırını aştı.

Ay başında bilinen son fatura sıklığı, alımlar arası süre ve bileşen değiştirme kuralları üç ağırlıkta sınandı. İlk tahmin kesiminden sonraki faturalar girdi dosyasından çıkarıldığında özellikler aynı kaldı. En düşük seçim WAPE’si %25 tekrar ağırlığı ile %53,5291 oldu. Aynı kural tarihsel kontrolde %43,5265 verdi. Seçimden tek ay çıkarıldığında kazanım korunmadığı için model elendi. Kayıtlı kontrol %43,5411 WAPE ve −%3,1207 toplam sapmada kaldı.

Meridian’daki fatura tablosunun UCI dosyasından türetildiği ve tarih alanının fatura zamanı olduğu doğrulandı. Taramada aynı satıcıya ait ay başı açık sipariş geçmişi veya arşiv sonrasına uzanan faturalar bulunmadı. [Meridian dönüşümü](https://meridian.online/protocols/library/online_retail_ii) · [UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online%2Bretail%2Bii)

~~~powershell
$dir = 'artifacts/evaluations'
$py = 'backend/.venv/Scripts/python.exe'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/month_start_bulk_repeat_diagnostic.py "$dir/month-start-chronos-hurdle-verified.csv" $sales "$dir/month-start-bulk-repeat-diagnostic.csv"
& $py scripts/month_start_bulk_repeat_forecast.py "$dir/month-start-chronos-hurdle-verified.csv" $sales "$dir/month-start-bulk-repeat-forecast.csv"
& $py scripts/verify_month_start_target.py "$dir/control-errors.csv" "$dir/month-start-bulk-repeat-forecast.csv" candidate_units
~~~

### Sonraki plan · ay başı tahmininde stok koduna özgü hata

Kapanan her ayın gerçekleşen toplam cirosunu önce aynı ay için tahmin edilen toplam ciroya ölçekle. Ürün bazındaki kalan göreli hata, aylık portföy bütçesindeki farktan ayrılır. İlk iki ay kapandıktan sonra ürünün geçmiş hata medyanını, aynı yönde tekrarlanma filtresini ve önceki hatanın bir sonraki aya hangi yönde geçtiğini ciro sırasına göre öğrenen bir katsayıyı ayrı sına. Yalnız tahmin kesiminden önce kapanmış ayları kullan. Aylık toplamı koru ve seçim döneminde her puanlanabilir ay sırayla çıkarıldığında iyileşmeyen kuralı ele. Tarihsel kontrol ve bağımsız doğrulama ayrı kalır.

İki kapanıştan sonra puanlanan Şubat–Mayıs seçim döneminde, tüm ürünlere %25 ağırlıkla uygulanan hata medyanı WAPE’yi %46,6980’den %46,5770’ye çekti ve ay çıkarma sınamasını geçti. Altı aylık tarihsel kontrolde WAPE %43,5411’den %43,7832’ye yükseldi. Portföy bütçesi ve −%3,1207 toplam sapma aynı kaldı. Kontrol aylarında ilk 481 ürünün ardışık hata sırası korelasyonu −0,1766 ile +0,0329 arasında değişti. Basit medyan düzeltmesi elendi. Her kesimde o ayın gerçekleşmeleri ürünler arasında ters sıralandığında tahminlerin aynı kaldığı test edildi.

~~~powershell
$dir = 'artifacts/evaluations'
$py = 'backend/.venv/Scripts/python.exe'
& $py scripts/month_start_sku_error.py "$dir/month-start-chronos-hurdle-verified.csv" "$dir/month-start-sku-error.csv"
& $py scripts/verify_month_start_target.py "$dir/control-errors.csv" "$dir/month-start-sku-error.csv" candidate_units
~~~

### Sonraki plan · olağandışı faturasız dönem

Mağazanın fatura kestiği günleri esas al. Ürünün tarihsel satış günü sıklığından beklenmedik sessizlik uzunluğunu ölç. Benzer eski kesimlerde kapanmış 30 günlük ciroyu kullanarak iki düzeltme öğren. İlki satış sıklığına göre, ikincisi ayrıca son dönem ciro hızına göre benzer ürünleri karşılaştırır. Aynı aylık bütçede iki kapsam ve iki ağırlık dene. Seçim aylarından biri çıkarıldığında kazanımını kaybeden kuralı ele. Yalnız duyarlılık ölçümü için, işaretli ürünlerde hatanın tamamı silinseydi WAPE’nin kaç puan düşeceğini ayrıca hesapla.

Satış sıklığına dayalı düzeltme tüm ürünlerde %25 ağırlıkla seçildi. Aralık–Mayıs seçim WAPE’si %53,5298’den %53,4628’e indi ve tek ay çıkarma sınamasını geçti. Haziran–Kasım tarihsel kontrolde WAPE %43,5411’den %43,5162’ye indi. Altı ayın üçünde mevcut adaya karşı iyileşme görüldü. Ek mutlak hata azalması yaklaşık £660, toplam sapma −%3,1207. Bu küçük kazanım yayımlama eşiğini karşılamadı.

Tarihsel kontrolde işaretli 1.399 ürün-ay satırının tüm hatası silinseydi kazanım en fazla 5,0449 WAPE puanı olurdu. Bu duyarlılık hesabı işaretli satırların doğrudan hatasını ölçer. Her kesimde sonraki satış günleri girdi matrisinden çıkarıldığında işaretler ve düzeltme katsayıları aynı kaldı. Aylık tahmin toplamları da korundu.

~~~powershell
$dir = 'artifacts/evaluations'
$py = 'backend/.venv/Scripts/python.exe'
& $py scripts/month_start_sales_gap.py "$dir/month-start-chronos-hurdle-verified.csv" data/canonical/online_retail_II.csv "$dir/month-start-sales-gap.csv"
& $py scripts/verify_month_start_target.py "$dir/control-errors.csv" "$dir/month-start-sales-gap.csv" candidate_units
~~~

### Sonraki plan · yüksek mutlak hata riski

Her ayın bütçesine eşitlenen ciro ve adet tahminleri arasındaki farkı ölç. Miktar, ciro ve fatura bileşeni modellerinin ayrışmasını, ciro sırasına göre benzer ürünlerin kendi içinde sırala. Önceki kapanışlardan her grupta tahmin edilen mutlak GBP hatasını öğren. En riskli 100 ve 481 ürünün gerçekleşen hatadan aldığı payı, aynı sayıda en yüksek ciro tahminiyle karşılaştır. Risk sırası üzerinden adayların medyanına yaklaşma ile aynı risk grubunun geçmiş imzalı hatasını düzeltmeyi ayrı sına. Aylık bütçeyi ve seçim ayı çıkarma kapısını koru.

İlk iki kapanış eğitim için kullanıldı. Şubat–Mayıs seçiminde riskle işaretlenen 481 üründe tahminleri yedi aday ve referansın medyanına %25 yaklaştırma, WAPE’yi %46,6980’den %46,6585’e indirdi ve tek ay çıkarma sınamasını geçti. Haziran–Kasım tarihsel kontrolde WAPE %43,5411’den %43,5052’ye indi, toplam sapma −%3,1207 kaldı. Çıktılar aylık bütçeyi korudu. Her kesimde o ayın gerçekleşen cirosu ürünler arasında yeniden sıralandığında tahminler aynı kaldı.

Kontrolde riskle sıralanan ilk 100 ürün mutlak hatanın %44,19’unu, ciro tahminine göre sıralanan ilk 100 ürün %43,11’ini kapsadı. İlk 481 için oranlar %79,14 ve %79,03. Ayrışma sinyali küçük öncelik listesine bir miktar bilgi ekledi. Portföy WAPE kazanımı 0,0359 puanda kaldı ve yayımlama eşiğini geçmedi.

İki düzeltmenin birlikte çalışıp çalışmadığı keşif amacıyla ölçüldü. Risk ve faturasız dönem adaylarının referanstan farklarını toplayıp, tahmini sıfırın altında kırparak aylık bütçeye yeniden ölçekleyince WAPE ortak Şubat–Mayıs seçim döneminde %46,5856, tarihsel kontrolde %43,4774 oldu. Bu birleşim tarihsel sonuçlar görüldükten sonra denendi ve bağımsız doğrulama bekliyor.

~~~powershell
$dir = 'artifacts/evaluations'
$py = 'backend/.venv/Scripts/python.exe'
& $py scripts/month_start_error_risk.py $dir "$dir/month-start-error-risk.csv"
& $py scripts/verify_month_start_target.py "$dir/control-errors.csv" "$dir/month-start-error-risk.csv" candidate_units
~~~

### Sonraki plan · ciro yoğunluğunun kalibrasyonu

Ürün sırasını sabit tutarak ciro ağırlıklarına uygulanan üs ile dağılımın dikliğini değiştir. Önceki kapanışlarda toplam WAPE’yi en aza indiren üssü son üç ay ve tüm eski aylar için ayrı öğren. Ayrıca ilk 25, 26–100, 101–481 ve kalan ürünlerin bütçesini kapanan ayların göreli ciro payıyla hafifçe düzelt. Aylık toplamı koru ve seçimin her ayı sırayla çıkarıldığında kazanımını koruyan kuralı tarihsel kontrolde ölç. Tanıda güncel gerçekleşen ciro bant toplamları verilirse geriye kalan hatayı hesapla. Gerçekleşmeleri kullanan tanıyı aday tahmin puanından ayrı tut.

Sekiz kuralın hiçbiri seçimde %53,5298 WAPE’li referansı geçmedi. En iyi düzeltme %53,5407 ile son üç aydan öğrenilen üs oldu. Her kesimde o ayın gerçekleşen cirosunu ikiye katlamak aday tahminleri değiştirmedi. Tarihsel kontrolde aday çıktısı %43,5411 WAPE ve −%3,1207 toplam sapmalı referansta kaldı.

Kontrolde tahmin sırasındaki ilk 100 ürünün aylık ortalama ciro payı %56,59 öngörüldü ve %53,57 gerçekleşti. Dört banda gerçekleşen ciro payları verilince WAPE %43,3817 oldu. Her ay gerçekleşmeleri doğrudan kullanıp, aylık bütçe sabitken dört bant çarpanının ulaşabileceği en düşük mutlak hatayı doğrusal programla bulunca WAPE %42,9442 oldu. Bu sonuç tam geçmiş bilgisiyle bile mevcut dört bandın kendi içindeki ürün payları sabitken kazanımın yaklaşık 0,60 puanla sınırlı olduğunu gösteriyor. Tanı, tahmin anında uygulanabilir bir yöntem olarak puanlanmadı.

~~~powershell
$dir = 'artifacts/evaluations'
$py = 'backend/.venv/Scripts/python.exe'
& $py scripts/month_start_rank_concentration.py "$dir/month-start-chronos-hurdle-verified.csv" "$dir/month-start-rank-concentration-verified.csv"
& $py scripts/verify_month_start_target.py "$dir/control-errors.csv" "$dir/month-start-rank-concentration-verified.csv" candidate_units
~~~

### Sonraki plan · aynı faturadaki ürünlerin talep farkı

Her tahmin kesiminden önceki 168 günün ilk 140 gününde aynı faturada düzenli görülen ürün çiftlerini öğren. Son 28 gündeki ürün ve eş ürün fatura sıklığını önceki 56 günle karşılaştır. Eş ürünlerin genel hareketini ve ilgili ürünün bu sepetlere katılma oranındaki değişimi iki ayrı düzeltme olarak sına. Büyük faturaların ağ üzerindeki etkisini sınırla. Kapsam, aylık bütçe, ciro ve veri kesimi aynı kalırken seçim dönemindeki ay çıkarma sınamasını uygula.

Eş ürünlerdeki genel hareketi kullanmak sekiz adayın ilgili dört kuralında seçim WAPE’sini kötüleştirdi. Sepete katılma oranını %25 ağırlıkla uygulamak Aralık–Mayıs WAPE’sini %53,5298’den %53,2923’e indirdi ve ay çıkarma sınamasını geçti. Haziran–Kasım tarihsel kontrolde %43,5411’den %43,5398’e indi, yaklaşık £35 ek mutlak hata azalması sağladı ve −%3,1207 toplam sapmayı korudu. Altı ayın ikisinde mevcut adayı geçti. Birlikte satış ağı tarihsel kontrolde ay başına 1.103–1.129 ürün için yeterli kapsama ulaştı. Sonraki faturaları girdi dosyasından çıkarmak bağlantıları kullanan sinyalleri ve kapsama işaretlerini değiştirmedi. Kazanım yayımlama eşiğini geçmedi.

~~~powershell
$dir = 'artifacts/evaluations'
$py = 'backend/.venv/Scripts/python.exe'
& $py scripts/month_start_invoice_neighbors.py "$dir/month-start-chronos-hurdle-verified.csv" data/canonical/online_retail_II.csv "$dir/month-start-invoice-neighbors.csv"
& $py scripts/verify_month_start_target.py "$dir/control-errors.csv" "$dir/month-start-invoice-neighbors.csv" candidate_units
~~~

### Sonraki plan · aylık ciro sıçramasının zamanlaması

Sıçrama, izleyen ay cirosunun son 84 günlük aylık hızın 1,5 katını ve en az 250 sterlini aşması olarak tanımlansın. Kapanmış eski 28 günlük pencerelerden iki eş olasılık modeli öğren. Birinde genel satış özellikleri, diğerinde ek olarak en son olağandışı satış haftasının yaşı, geçmiş sıçramaların sıklığı ve büyüklüğü olsun. Olasılık farkını aynı aylık bütçede yalnız tahmin zamanında bilinen geçmiş ölçekle ciroya çevir. Sıçrama görülmüş satırların mutlak hata payını ayrıca ölç. Seçim ve tarihsel kontrolü ayrı raporla.

Seçimde 619 sıçrama satırı referansın mutlak hatasının %28,35’ini oluşturdu. Tarihsel kontrolde 782 satır, yani satırların %5,42’si, hatanın %38,01’ini oluşturdu. Ek sıçrama özellikleri tarihsel olasılık hatasını (Brier skoru) 0,03979’dan 0,03963’e düşürdü. Seçimde Brier skoru 0,03679’dan 0,03684’e çıktı. En iyi ciro düzeltmesinin seçim WAPE’si %53,5493 ile %53,5298 referansının gerisinde kaldı. Bu nedenle tarihsel kontrolde referans korundu. Her kesimde o tarihten sonra kapanan günler özellik girdilerinden çıkarıldığında özellikler aynı kaldı.

Olasılık ile tahmini ciroyu çarpıp ilk 100 ürünü seçen ikincil tanıda tarihsel kontrolün sıçrama kaynaklı hatasından toplam hatanın %17,67’si işaretlendi. Yalnız ciro sırasıyla bu pay %16,80, genel özellikli olasılık modeliyle %17,64 oldu. Seçim döneminde sıçrama özellikli modelin karşılığı %12,59, ciro sırasınınki %13,60. Sıçramalar büyük bir hata kaynağı olarak kaldı ve geçmiş zamanlama özellikleri iki dönemde tutarlı öncelik sağlamadı.

~~~powershell
$dir = 'artifacts/evaluations'
$py = 'backend/.venv/Scripts/python.exe'
& $py scripts/month_start_revenue_spikes.py "$dir/month-start-chronos-hurdle-verified.csv" data/canonical/online_retail_II.csv "$dir/month-start-revenue-spikes.csv"
& $py scripts/verify_month_start_target.py "$dir/control-errors.csv" "$dir/month-start-revenue-spikes.csv" candidate_units
~~~

### Sonraki plan · stok hareketinden sonra satışın toparlanması

Önceki ay başı deneyi sıfır fiyatlı stok hareketlerini yalnız pencere toplamlarıyla kullandı. Son pozitif, negatif veya kayıp işaretli hareketin yaşı ve büyüklüğüne, hareketten kesime kadar satışların eski hızına göre toparlanmasını ekle. Aynı temel satış özellikleri ve hareket toplamlarıyla eğitilen iki eş modelin farkını ölç. Yalnız ay başından önceki kapanmış pencereleri kullan. Son 28 günde hareket görülen ürünlerde ve tüm kapsamda aynı aylık bütçeyi koruyarak düzeltmeyi dene. Hareket görülen satırların büyük ciro sıçramalarını ne kadar kapsadığını ayrıca ölç.

Ham çalışma kitabından 3.130 diğer hareket ve 196 hasar/kayıp işaretli hareket okundu. Yalnız yakın tarihli hareket görülen ürün-aylarda %25 ağırlık, seçim WAPE’sini %53,5298’den %53,4966’ya indirdi ve tek ay çıkarma sınamasını geçti. Haziran–Kasım tarihsel kontrolde WAPE %43,5411’den %43,4994’e indi ve −%3,1207 toplam sapma korundu. Ek mutlak hata azalması yaklaşık £1.107. Tüm ürünlere uygulanan iki düzeltme seçimde geride kaldı. Her kesimde sonraki miktar ve hareketler çıkarılınca toparlanma özellikleri aynı kaldı.

Önceki sıçrama deneyindeki etiketler satır bazında yeniden doğrulandı. Seçimde hareketli 672 satır 619 sıçramanın 14’ünü, kontrolde hareketli 533 satır 782 sıçramanın 29’unu kapsadı. Kontrolün bu 29 satırındaki hata, tüm mutlak hatanın %3,17’siydi. Bu kayıtlarla sıçrama kapsaması ve WAPE kazanımı düşük kaldı.

~~~powershell
$dir = 'artifacts/evaluations'
$py = 'backend/.venv/Scripts/python.exe'
$env:PYTHONPATH = 'backend'
& $py scripts/month_start_stock_recovery.py "$dir/month-start-chronos-hurdle-verified.csv" data/canonical/online_retail_II.csv data/raw/uci-502.zip "$dir/month-start-stock-recovery.csv"
& $py scripts/verify_month_start_target.py "$dir/control-errors.csv" "$dir/month-start-stock-recovery.csv" candidate_units
~~~

### Sonraki plan · müşteri ziyaretleri ve ürün sepeti

Önceki tekrar alım modeli müşteri-ürün çiftlerini ayrı ele aldı. Bu kez kesimden önceki alışveriş günlerinden müşteri düzeyinde işlem sıklığı ve tekrar alışveriş olasılığı tahmin et. Müşteri başına beklenen ziyaret farkını, son 84 günde ziyaret başına gözlenen ürün cirosuyla ürün düzeyine taşı. İki farkı ayrı sına. İlki 84 günlük gerçekleşen ziyaret hızıyla, ikincisi müşteri kaybı varsayımı kapalı olasılık modeliyle karşılaştırılır. Kimliği eksik satışlar ve yeni müşteri katkısı mevcut ürün tahmininde kalır. Aynı ürün-ay kapsamı, aylık toplam ve seçim kapısı korunur.

Tekrar eden müşterilerin alışveriş günü sayısını tahmin eden beta-geometrik model, tarihsel kontrolde müşteri-gün WAPE’sini %104,79’dan %92,80’e düşürdü. Ürün cirosuna aktarılan sekiz düzeltme arasından hiçbiri seçimde %53,5298 WAPE’li referansı geçmedi. Tarihsel ürün sonucu %43,5411 WAPE ve −%3,1207 sapmada kaldı. Her kesimde sonraki faturalar çıkarıldığında müşteri tahminleri ve ürün sepetleri aynı kaldı.

Sonradan gerçekleşen müşteri alışveriş günü sayıları eski sepetlerle eşlendiğinde ürün WAPE’si tarihsel kontrolde %45,4910’a yükseldi. Bu sonuç, sınanan aktarımda daha doğru alışveriş günü sayısının tek başına ürün karışımını iyileştirmediğini gösteriyor. Tanı için ürün kodlarıyla satır numaraları arasındaki ilk indeks eşleme hatası düzeltildi. Ortak WAPE hesabı artık eksik, sonsuz veya hizalanmamış değerleri reddediyor. Önceki bütçe kalibrasyonunun geçerli çıktısı yeni hesapla bayt düzeyinde aynı üretildi.

~~~powershell
$dir = 'artifacts/evaluations'
$py = 'backend/.venv/Scripts/python.exe'
& $py scripts/month_start_customer_visits.py "$dir/month-start-chronos-hurdle-verified.csv" data/canonical/online_retail_II.csv "$dir/month-start-customer-visits-finite.csv"
& $py scripts/verify_month_start_target.py "$dir/control-errors.csv" "$dir/month-start-customer-visits-finite.csv" candidate_units
~~~

### Sonraki plan · müşteri alışverişinde ürünün seçilme olasılığı

Eski müşterilerin daha önce aldığı ürünler için bir alışveriş gününde aynı ürünü seçme oranını öğren. Müşterinin diğer ürünleri almaya devam edip etmediğini, ilgili ürünün sepetler içindeki sıklığını ve son alım yaşını kullan. Eğitim hedefinin paydası kapanmış ayın gerçekleşen müşteri alışveriş günü sayısıdır ve tahminde yalnız önceki 84 günün alışveriş hızı kullanılacak. Eski sıklığa göre bulunan ürün seçme oranını öğrenilmiş oranla değiştirmenin ciro etkisini aynı portföy bütçesinde dene. Gerçekleşen müşteri-ürün alışveriş günü sayısının ideal etkisini geçmiş sepet tutarıyla çarparak ayrı tanı olarak raporla.

Bir alışveriş gününde ürünün seçilmesine ait Brier skoru seçimde 0,09057’den 0,06480’e, tarihsel kontrolde 0,10216’dan 0,07365’e indi. Ürün cirosuna aktarılan en iyi düzeltmenin seçim WAPE’si %53,7375 ile %53,5298 referansını geçemedi. Tarihsel kontrolde referans %43,5411 WAPE ve −%3,1207 sapmada kaldı. Her kesimde sonraki faturalar karşılaştırma girdisinden çıkarıldığında müşteri-ürün özellikleri aynı kaldı.

Geçmişte alınmış ürünler için gerçekleşen alışveriş günü sayılarını eski alım tutarıyla değerlendirmek, tarihsel kontrolde %43,0596 WAPE verdi. Aynı eşleşmelerde gerçekleşen ciroyu kullanınca %39,5320 elde edildi. Seçim dönemindeki karşılıkları %60,3221 ve %55,4462 olup ikisi de %53,5298 referansından yüksekti. Bu tanıda ürün seçiminin yanında gerçekleşen alışveriş tutarının da etkili olduğu görüldü. Gerçekleşen bilgiyi içeren bu hesaplar ay başı tahmini olarak puanlanmadı.

~~~powershell
$dir = 'artifacts/evaluations'
$py = 'backend/.venv/Scripts/python.exe'
& $py scripts/month_start_product_choice.py "$dir/month-start-chronos-hurdle-verified.csv" data/canonical/online_retail_II.csv "$dir/month-start-product-choice-verified.csv"
& $py scripts/verify_month_start_target.py "$dir/control-errors.csv" "$dir/month-start-product-choice-verified.csv" candidate_units
~~~

### Sonraki plan · müşteri ürünü aldığında oluşacak tutar

Aynı müşteri-ürün çiftinde önceki 168 günün ortalaması, medyanı, üst çeyreği ve son 28 günün tutarından sonraki satın alma gününün cirosunu öğren. Ay başında bilinen alım yaşını ve alışveriş sıklığını da kullan. Ürün seçimi olasılığı iki koşuda aynı kalsın. Birinde geçmiş alışveriş günü başına ortalama tutar, diğerinde öğrenilmiş tutar kullanılsın. Tutar farkı ile ürün seçimi ve tutar farkını birlikte uygulayan adayları, aylık bütçeyi koruyarak ayrı sına. Gerçekleşen seçim günlerine koşullu tutar hatasını, canlı ürün cirosu hatasından ayrı ölç.

İlk koşuda ciro WAPE’si düşerken koşullu tutar sapması büyüdü. Bunun üzerine aynı müşteri-ürün tahminindeki toplam tutar etkisini ve ürünler arasındaki pay değişimini ayrı sına. İki kuralda da portföy toplamı korunur. Bu ek karşılaştırma ilk tarihsel skor görüldükten sonra tasarlandı.

~~~powershell
$dir = 'artifacts/evaluations'
backend/.venv/Scripts/python.exe scripts/month_start_cross_product_residual.py "$dir/month-start-chronos-hurdle-verified.csv" "$dir/month-start-pooled-mix.csv" data/canonical/online_retail_II.csv "$dir/month-start-daypart-residual.csv" --dayparts "$dir/day-seven-invoice-daypart.csv"
~~~

~~~powershell
$dir = 'artifacts/evaluations'
backend/.venv/Scripts/python.exe scripts/month_start_leading_factors.py "$dir/month-start-chronos-hurdle-verified.csv" data/canonical/online_retail_II.csv "$dir/month-start-leading-factors.csv"
~~~

### Sonraki plan · geçen yılın sepetinde alıcı değişimi

Sadece ürün düzeyinde geçen yılı hizalamak kazandırmadı. Bu turda geçen yılın aynı ayında ürünü alan müşterilerin, ay başındaki son 84 günde önceki karşılaştırma penceresine göre alışverişi sürdürüp sürdürmediğini kullan. Aynı eski sepeti ağırlıksız ve müşterinin güncel işlem hızına göre ağırlıklı hesapla. Ek bir varyantta müşteri-ürün ilişkisindeki işlem hızını da hesaba kat. Kimliği eksik satırlar aynı ağırlıkta kalsın. İki tahminin farkını eş aylık bütçeyle tüm ürünlere ya da ilk 481 ürüne %25 veya %50 ağırlıkla uygula. Seçim ayı çıkarma ve tarihsel kontrol kuralları değişmez.

En iyi örnek, müşteri-ürün farkını %25 ağırlıkla tüm ürünlere aktarınca seçimde %53,9754 WAPE verdi. Tek ay çıkarma kapısını geçmedi ve %43,7471 tarihsel iade referansı korundu.

### Sonraki plan · güncel adayın bütçe kalibrasyonu

Son Chronos ve iki aşamalı adet birleşiminde ürün paylarını değiştirmeden aylık portföy düzeyini yeniden değerlendir. En az iki kapanmış ay varsa, bunlardan toplam gerçekleşen/tahmin oranını ve ürün bazında mutlak hatayı en aza indiren ağırlıklı medyan oranı ayrı hesapla. Son üç kapanış ve o tarihe kadar tüm kapanışlar için bu iki oranı karıştır. Oranı ±%8 içinde tut ve %25 ile %50 ağırlıkları dene. Seçimde ay çıkarma kapısı ve ±%5 toplam sapma koşulu birlikte geçerli olsun. Haziran–Kasım’da WAPE, toplam sapma ve GBP farkını ayrı doğrula.

En iyi bütçe düzeltmesi seçimde %53,5298’den %53,4215’e indi ve sapmayı +%4,2508’den +%2,1755’e çekti. Ay çıkarma kapısını geçmedi. Tarihsel referans %43,5411 WAPE ve −%3,1207 sapma olarak kaldı. Açık sipariş veri talebi ay başı kesimine ve ürün bazında kısmi kapsama göre güncellendi.

### Sonraki plan · aynı açıklamalı stok kodları arasında pay değişimi

Tahmin kesiminde her stok kodunun bilinen son açıklamasını eşleştir. Aynı açıklamayı taşıyan kodlarda son 28 gündeki ciro, adet ve faturalanan gün paylarını önceki 56 günle karşılaştır. Ciro ve adet payı aynı yönde en az 15 puan değişmişse ve yeni ağırlık kazanan kodda en az üç satış günü varsa, grup toplamını koruyarak yeni payları %25 ve %50 ağırlıkla dene. Açıklama eşleşmesi tek başına ürün kimliği veya kesin stok kodu geçişi sayılmaz. Son 28 günlük ciro payı ve adet payı ayrı kurallardır. Seçim ayı çıkarma kapısı ve mevcut Chronos birleşimi referans olarak kullanılır.

En düşük seçim WAPE’si %53,5296 ile %53,5298 referansının çok az altındaydı ve ay çıkarma kapısını geçmedi. Haziran–Kasım’da işlem koşulu **60 ürün-ay** satırını etkiledi. Bu satırların hatası gerçekleşmeler kullanılarak tamamen silinse bile kazanım en fazla **0,0807 WAPE puanı**. Aynı açıklamalı kodlar arasındaki kaymayı araştırmak, bu veri ve kapsamda %30 hedefindeki farkın çok küçük bir kısmını açıklıyor. Kesim sonrası açıklama ve satış değişikliklerinin eşleme ile bütçeyi etkilemediği doğrulandı. Tarihsel referans %43,5411 WAPE ve −%3,1207 sapmada kaldı.

~~~powershell
$dir = 'artifacts/evaluations'
backend/.venv/Scripts/python.exe scripts/month_start_stock_aliases.py "$dir/month-start-chronos-hurdle-verified.csv" data/canonical/online_retail_II.csv "$dir/month-start-stock-aliases-verified.csv"
~~~

### Sonraki plan · ay başında bilinen karşılaştırılabilir fiyat hareketi

Adet tahminlerinde tek bir ağırlıklı fiyat, toptan sipariş payı değiştiğinde ürünün aynı alıcı ve sipariş büyüklüğündeki fiyatının değişimini gizleyebilir. Son 28 gündeki faturaları önceki 56 günde aynı stok kodu ve sipariş büyüklüğü aralığındaki faturalarla eşleştir. Aynı müşteriye yapılan satışlar için ayrı sinyal çıkar. Eş modellerde bu sinyalleri açık veya kapalı tut. Aynı aylık bütçede farkı bütün ürünlere veya son 28 günde eşleşme gözlenen ürünlere %25 ve %50 ağırlıkla ekle. Seçim ayı çıkarma kapısı ve tarihsel kontrol aynı kalsın.

### Veri kapsamı planı · sabit bir stok kodu listesi

Veri sahibinin her ay değişen bir ürün listesi çıkarması gerekmeyebilir. İlk tahmin kesiminden önceki 84 günün cirosuyla ürünleri bir kez sırala. Bu sabit listede ilk 100, 250 ve 481 kodun gerçekleşmiş adetlerini ideal senaryoda ayrı ayrı verip kalan ürünlerde güncel tahmini koru. Sonuçları seçim ve tarihsel kontrol için ayrı raporla. Bu hesap veri önceliğini ölçer ve ay başında kullanılabilen tahmin olarak değerlendirilmez.

### Sonuç · eşlenmiş fiyat ve sabit ürün listesi

Fiyat sinyalinin en iyi seçim WAPE’si %54,1259 ile %53,9953 iade referansının gerisinde kaldı. Seçilen yeni model olmadı. Sabit listedeki gerçekleşmiş adetleri kullanma tanısının sonucu aşağıdadır. Diğer tüm ürünlerde %43,5411 tarihsel WAPE’li aday korundu.

| İlk tahmin öncesinde sabitlenen ürün sayısı | Seçim WAPE | Tarihsel WAPE | Tarihsel toplam sapma |
|---:|---:|---:|---:|
| 100 | %40,38 | %36,17 | +%1,13 |
| 250 | %31,88 | %28,92 | +%1,48 |
| 481 | %25,65 | %24,17 | +%2,28 |

Sabit 250 kod yalnız tarihsel kontrolde ideal %30 sınırını geçti. Bu nedenle arşiv talebi daraltılacaksa ilk 481 kod önceliklendirilebilir. Gerçekleşmiş adetler tahmin tarihinde mevcut değildir ve açık sipariş tarihçesinin katkısı bu tanıdan çıkarılamaz. Listenin ilk sırası 1 Aralık 2010’dan önceki 84 günün cirosundan gelir. Gerçek siparişli ve siparişsiz modellerin puanlanması için kaynak arşivi bekleniyor.

~~~powershell
$dir = 'artifacts/evaluations'
$py = 'backend/.venv/Scripts/python.exe'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/month_start_matched_price.py "$dir/month-start-returns-mix.csv" $sales "$dir/month-start-matched-price.csv"
& $py scripts/month_start_information_diagnostic.py "$dir/month-start-chronos-hurdle-verified.csv" $sales "$dir/month-start-fixed-quantity-diagnostic.csv" --source-column hurdle_units --priority-list "$dir/month-start-order-priority-products.csv"
~~~

~~~powershell
$dir = 'artifacts/evaluations'
$py = 'backend/.venv/Scripts/python.exe'
& $py scripts/month_start_basket_turnover.py "$dir/month-start-returns-mix.csv" data/canonical/online_retail_II.csv "$dir/month-start-basket-turnover.csv"
& $py scripts/month_start_robust_budget.py "$dir/month-start-chronos-hurdle-verified.csv" "$dir/month-start-robust-budget.csv"
~~~

~~~powershell
$dir = 'artifacts/evaluations'
$py = 'backend/.venv/Scripts/python.exe'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/month_start_expanded_quantity.py "$dir/month-start-returns-mix.csv" $sales "$dir/month-start-expanded-quantity.csv"
$env:PYTHONPATH = 'backend'
& $py scripts/month_start_returns_mix.py "$dir/month-start-returns-mix.csv" $sales 'data/raw/uci-502.zip' "$dir/month-start-reissue-mix.csv" --reissue-events
~~~

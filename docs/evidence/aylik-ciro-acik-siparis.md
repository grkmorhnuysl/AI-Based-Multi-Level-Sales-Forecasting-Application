# Ay başı ve yedinci gün tahmini için açık sipariş verisi

24 Kasım 2026. Açık siparişlerin yedinci gün tahminine katkısını ölçen araç hazır. Aynı ürün-ay satırları üzerinde mevcut tahmini, açık sipariş bilgisi olmadan eğitilen modeli ve açık sipariş bilgisiyle eğitilen eş modelini karşılaştırır. İki model de yalnız daha önce kapanmış ayların gerçekleşmelerinden öğrenir. Açık sipariş miktarı, GBP tutarı ve satır sayısı kalan ciro tahminine girdi olarak eklenir. Böylece sonradan ertelenen veya iptal edilen tutarın tamamı otomatik olarak ciroya yazılmaz.

## Kaynak sahibinden gereken iki dosya

- **Sipariş satırı geçmişi.** CSV başlığı alttadır. Kimlikler anonim olabilir. Ürün kodları satış verisindeki kodlarla eşleşmelidir. Her satır bir sipariş satırının o anda bilinen tam durumunu temsil eder. Bir siparişin kısmen faturalanması, iptali veya beklenen fatura ayı değiştiğinde yeni durum eklenir. Tam kapanışta açık adet ve tutar sıfırlanır. İlk tahmin gününden önce açılmış ve o gün hâlâ açık olan siparişlerin son bilinen durumları da gerekir. Kayıt zamanı, bilginin sisteme fiilen ulaştığı zamandır ve UTC ofseti içerir.
- **Kapsam.** İkinci CSV’nin başlığı 'month,complete'. 'YYYY-MM,true' satırı, o ayın yedinci günü kapanışındaki açık sipariş durumunun tam olduğunu belirtir. Yalnız eksiksizliği veri sahibi tarafından doğrulanmış aylar işaretlenir. Gerçek skor için Aralık 2010–Kasım 2011 tahmin dönemine ait eşleşen arşiv gerekir.

~~~csv
order_line_id,product_id,recorded_at,expected_invoice_month,open_quantity,open_revenue_gbp
~~~

Her ay için Londra saatiyle 8. gün 00.00’dan önce kaydedilmiş son durum kullanılır. Daha sonra kaydedilen bir kapanış veya düzeltme geçmiş tahmine girmez. Aracın çıktısı, sonraki günlerin satışlarıyla hesaplanan gerçek WAPE’yi, sapmayı ve ürün-ay karşılaştırmasını içerir. İlk üç ay eğitim başlangıcıdır. İzlenen dönemler tarihsel seçim ve daha önce incelenmiş kontroldür. Bağımsız doğrulama için daha önce kullanılmamış tam satış ayları gerekir.

Ay başında Londra saatiyle ayın 1’i 00.00’dan önce kaydedilmiş son durum kullanılır. İki kesimi birlikte incelemek için kapsam CSV’sine `issue_day` sütununu ekleyin. `0` ay başını, `7` yedinci gün kapanışını belirtir. Kaynak sahibi her ay ve kesim için tamlığı ayrı doğrular. Önceki `month,complete` biçimi 7. gün koşusunda geçerlidir. Her iki koşu, ürün-ay bazında eş tahminleri kaydeder ve tüm kapsam ile kalan ciro tahmini en yüksek ilk 100 ürün için açık sipariş görülen satır sayısını ve ek bilginin kazandırdığı mutlak GBP hatasını gösterir.

Arşiv ay başında yalnız belirli ürünleri kapsıyorsa, kapsam dosyasını `month,issue_day,product_id,complete` biçiminde verin. `complete=true` sadece o ürün ve kesim için tüm sipariş durumları eldeyse kullanılır. Her tarih için en az bir değerlendirme ürünü doğrulanmalıdır. Siparişli ve siparişsiz modeller yalnız doğrulanmış ürün-ayları öğrenir. Her iki model doğrulanmamış satırlarda aynı ay başı referansını kullanır, böylece portföy WAPE paydası sabit kalır. Çıktıda `order_covered=false` ve boş `open_order_gbp` kapsam eksikliğini gösterir. `order_covered=true` ile sıfır açık tutar, doğrulanmış kapsamda o ay için açık tutar olmadığını gösterir.

## Çalıştırma

~~~powershell
backend/.venv/Scripts/python.exe scripts/open_order_revenue.py artifacts/evaluations/product-month-start.csv data/raw/open-order-history.csv data/raw/open-order-coverage.csv artifacts/evaluations/day-seven-open-orders.csv
~~~

Gerçek veriler için çıktı yolu önceden mevcut olmamalıdır. Testte yaz saati kesimi, son durum seçimi, kısmi faturalama, sonraki aya erteleme ve iptal doğrulandı. Sentetik uçtan uca koşu iki modeli aynı ürün-aylarda ölçtü.

Ay başı deneyi için ay ay üretilen tahminlerin çarpansız çıktısı kullanılır. Önceki kalibre seçim dosyası, seçim aylarının gerçekleşmelerinden elde edilen tek bir çarpan içerir. Bu deneyde ay başındaki girdi olarak çarpansız referans kullanılır ve WAPE kendi referansına göre raporlanır.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$env:PYTHONPATH = 'backend'
& $py -m app.buyer_revenue data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json backend/app/experiment-v1.json --rolling --uncalibrated-errors --selection-errors "$dir/open-order-month-start-selection.csv" --control-errors "$dir/open-order-month-start-control.csv"
& $py scripts/open_order_revenue.py "$dir/open-order-month-start-selection.csv" data/raw/open-order-history.csv data/raw/open-order-coverage.csv "$dir/month-start-open-orders.csv" --issue-day 0 --month-start-control "$dir/open-order-month-start-control.csv"
& $py scripts/open_order_revenue.py "$dir/product-month-start.csv" data/raw/open-order-history.csv data/raw/open-order-coverage.csv "$dir/day-seven-open-orders-current.csv" --source-column d4_q0 --control-reference "$dir/day-seven-buyer-exposure.csv"
~~~

Son komutta erken seçim ayları için geçmiş aylardan eğitilen çarpansız arşiv tahmini, tarihsel kontrol için alıcı düzeltmeli güncel referans kullanılır. Sipariş bilgisinin katkısı her bölümde aynı satırlarda eğitilen siparişli ve siparişsiz eş modellerin farkıdır. Bu iki tarihsel koşu, ay başı veya yedinci gün adayının bağımsız kabul testi olarak kullanılmaz.

Güncel Chronos dışı ay başı araştırma referansı iade sinyalini içerir. Bu referans tek dosyadaysa aynı deney şu komutla çalışır. Sabit nokta ciro değerleri GBP'ye çevrilir ve ay içindeki gözlenen ciro sıfırdan başlar. Çıktıda tüm ürünlerin yanı sıra ay başı tahminine göre ilk 100 ve ilk 481 ürün için eş modeller arasındaki mutlak GBP hata farkı yer alır.

~~~powershell
backend/.venv/Scripts/python.exe scripts/open_order_revenue.py artifacts/evaluations/month-start-returns-mix.csv data/raw/open-order-history.csv data/raw/open-order-coverage.csv artifacts/evaluations/month-start-returns-open-orders.csv --issue-day 0 --month-start-units --source-column returns_units --order-increment
~~~

**10 Aralık 2026 başlangıç ölçümü.** İki kesimde 2.403 ürün, 12 ay ve 28.836 ürün-ay anahtarı ile gerçekleşen tutarlar eşleşti. Çarpansız ay başı referansı Aralık–Mayıs seçiminde %56,34 WAPE ve +%13,19 toplam sapma, Haziran–Kasım tarihsel kontrolde %48,18 WAPE ve +%8,88 toplam sapma verdi. 7. gün tarihsel kontrol referansı %32,27 WAPE. Yerel 392 CSV ve sıkıştırılmış CSV başlığının taramasında gereken sipariş geçmişiyle eşleşen dosya bulunamadı. Bu ölçümler satış referanslarına aittir. Açık sipariş katkısı, aynı işletmeden tarih damgalı sipariş geçmişi ve her kesim için kapsam teyidi sağlandığında hesaplanabilir.

UCI kaynağında fatura zamanı ve faturalanan adet bulunuyor. Aynı ürünler için daha önce kaydedilmiş sipariş durumları ve beklenen fatura ayı açık kaynak aramasında bulunamadı. Gerçek iyileşme ölçümü iki dosyanın sağlanmasını bekliyor. [UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii)

Yenilenen aramada UCI Online Retail'in Aralık 2010–Aralık 2011 dönemini kapsadığı ve aynı fatura alanlarını yayımladığı görüldü. Bağışçının izniyle hazırlanan `onlineretail2` R paketinin dokümantasyonu da özgün iki yıllık aralık ve sekiz fatura alanı listeliyor. İncelenen kaynaklar sipariş durumu geçmişi veya sonraki tam satış ayları sağlamıyor. [UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail) · [R paketinin veri açıklaması](https://github.com/allanvc/onlineretail2#onlineretail2)

## Veri sağlayıcısına iletilebilecek talep

UCI, Online Retail II veri setinin yayımlayıcısı olarak Daqing Chen’i listeliyor. Üniversite arşivindeki ilgili makale iletişim adresini chend@lsbu.ac.uk olarak veriyor. Sipariş geçmişinin mevcut olup olmadığı kendisinden veya yönlendireceği veri sahibinden teyit edilebilir. Aşağıdaki metin taslaktır. [UCI veri kaydı](https://archive.ics.uci.edu/dataset/502/online+retail+ii) · [Üniversite araştırma profili](https://researchportal.lsbu.ac.uk/en/persons/daqing-chen/)

**Subject** · Historical order records for the UCI Online Retail II dataset

Dear Dr Chen,

I am working on an academic forecasting project using the UCI Online Retail II dataset. We are evaluating whether product revenue forecasts issued at the start of each month improve when they include orders already placed but still awaiting invoicing.

Is an anonymised order history available for this retailer, or could you direct us to the data custodian? We are looking for December 2010 through November 2011, including older orders still open at any of those month starts. For each order-line change, we need the matching StockCode, a pseudonymous order-line identifier, the timestamp and time zone when the change became available, the expected invoice month, and the remaining quantity and GBP value. Cancellation, partial invoicing and rescheduling records would let us reconstruct the state immediately before 00:00 UK local time on the first day of each month. Customer identities and contact details are unnecessary.

If an approved research extract exists, could you tell us which month-start snapshots are complete and what access conditions apply? An extract covering only specific products would also help if complete coverage can be identified by StockCode and month. We would also like to know whether later full sales months for the same retailer are available for an independent evaluation.

Thank you for your time.

Kısmi çıkartım olanağı varsa, ilk kesim öncesindeki bilinen ciroya göre oluşturulan sabit 481 ürün kodu önceliklendirilebilir. Bu liste `artifacts/evaluations/month-start-order-priority-products.csv` yolunda üretilir. 2.403 ürünün tamamı değerlendirme kapsamında kalır. [Sabit kapsam tanısı ve üretim komutu](aylik-urun-yeni-adaylar.md)

## Ayrı işletmelerde bulunan açık veriler · 10 Aralık 2026

**DataCo Smart Supply Chain V5** ayrı bir siparişten sevke tahmin deneyi için yerelde hazır. Siparişler 1 Ocak 2015–31 Ocak 2018 arasını kapsar. 180.519 benzersiz sipariş satırı, 65.752 sipariş ve 118 ürün kodu doğrulandı. Sıkıştırılmış yerel kopya sipariş, satır ve ürün anahtarlarını, sipariş ve gerçekleşen sevk zamanını, planlanan sevk süresini, adedi, satır tutarını ve son durumu içerir. Müşteri kimlik ve iletişim sütunları kaydedilmedi. Nihai durum veya kesimden sonraki sevk anı model girdisi olamaz. Beklenen fatura ayı yok. Şubat 2015–Ocak 2018 arasında 175.574 tarihli sevk satırının 20.709’u (%11,80) sevk ayı başlamadan açılmış siparişlerden geliyor. Bu tanı, sipariş bilgisinin hangi oranda mevcut olabileceğini gösterir. [Yayımcı ve CC BY 4.0 lisansı](https://data.mendeley.com/datasets/8gx2fvg2k6/5) · [Doğrulanan Zenodo kopyası](https://zenodo.org/records/11112645)

Yerel dosya `data/raw/dataco/order-lines.csv.gz`. Kaynak CSV’nin SHA-256 değeri `fa6d022ed437155e1a2f0378710602848703c8a7f203f7ff5d77805bf8480aa6`, alanları daraltılmış yerel kopyanın SHA-256 değeri `e704ab32b89b721f56f17cd344fc7042771108c4bfeab7417e9d7018464470da`.

**Olist**, projede hazır bulunan ikinci kaynak. Sipariş oluşturma, beklenen teslimat, gerçekleşen teslimat ve ürün fiyatı bulunur. Önceki deney teslim edilen ürünlerin BRL değerini ölçtü. [Yerel Olist dosyaları ve deney kaydı](olist-acik-siparis-aktarimi.md)

**Roy–Bansal E-Commerce Dataset**, Güney Asya’daki başka bir perakendecinin 100.000 sipariş kaydını yayımlar. Sipariş ve sevk zamanı, ürün kodu ve adetle miktar deneyi yapılabilir. Yayımcıda fiyat ve tutar sütunu bulunmuyor. Dosya bağlantısı doğrulandı ancak bu çalışma alanından indirme isteği HTTP 403 ile reddedildi. [Mendeley veri kaydı](https://data.mendeley.com/datasets/ggbkd8ck3x/1)

Bu aramada aynı Online Retail II işletmesinin ay başı açık sipariş tarihçesi veya daha sonraki tam satış ayları bulunamadı. Diğer işletmelerdeki sonuçlar Online Retail II’nin GBP WAPE hedefine veya aynı işletmedeki bağımsız doğrulamaya sayılmaz.

### DataCo deney planı

Hedef, sevk tarihinde kaydedilen pozitif sipariş satır tutarının ürün ve aya göre toplamı. İki eş model kapanmış sevk geçmişindeki ürün cirosu ve adet hareketlerini kullanır. İkinci model, kesimden önce açılan ve o tarihte henüz sevk edilmemiş siparişlerin tüm tutarını, adedini ve planlanan sevk ayına göre tutarını da görür. Nihai sipariş durumu ve kesim sonrasındaki gerçek sevk tarihi birer model özelliği olarak kullanılmaz. Veri, planlanan sürenin revizyon tarihçesini içermediğinden planlanan sevk ayı bir varsayımdır. DataCo’da 2016 ayları seçim, Ocak 2017–Ocak 2018 daha sonra gelen test dönemidir.

Kapanmış geçmişi kullanan model yapısı Online Retail II’de tamamen yeniden eğitilir. DataCo’dan öğrenilen model ağırlıkları, ürün kimlikleri, tutarlar veya sipariş durumları hedef modele aktarılmaz. Aynı 2.403 ürün-ayda mevcut ay başı referansıyla, ay bütçesi değişmeden %25 ve %50 karışımlar kıyaslanır. Aralık–Mayıs ay çıkarma koşulu ve Haziran–Kasım tarihsel kontrolü korunsun.

### İlk deneyin sonucu ve yeni ürün incelemesi

DataCo’da 2016 seçim döneminde sipariş geçmişi kapalı ve açık WAPE sırasıyla %6,65 ve %6,64’tü. Ocak 2017–Ocak 2018 testinde eş tahminler %36,85 ve %35,15 WAPE verdi. Açık siparişli tahminin −%5,52 sapması ±%5 sınırını aştı. Ekim 2017’de gerçekleşen sevk tutarının %81,0’ı, kasımda %67,7’si daha önce o üründe sevk kaydı olmayan kodlara aitti.

Online Retail II’de kapanmış geçmiş modelinin yeniden eğitimi seçimde en iyi %53,6378 WAPE verdi. %53,5298 referansını geçmedi. Haziran–Kasım tarihsel skor %43,5411 WAPE ve −%3,1207 sapma olarak kaldı.

Sonraki tanı, ay başında hiç sevk kaydı olmayan ürünler için yalnız o tarihte bilinen ve planlanan sevki hedef aydan önce veya hedef ayda olan bekleyen sipariş tutarını doğrudan tahmin olarak kullanır. Diğer ürünlerde açık siparişli model korunur. Yöntemin ilk test görülmeden belirlenmediği raporda açıkça tutulacaktır. Sonucu yalnız DataCo’da yeni ürünlerin açık sipariş kapsamını incelemek için kullan.

Görülmüş DataCo testinde yeni ürün kuralı %35,1531’den **%34,8848 WAPE** ve −%5,5167’den **−%5,2496 sapma** sağladı. Sapma sınırı hâlâ geçilmedi. Sentetik kesim kontrolünde, gerçek sevk tarihi kesimden sonra değiştiğinde açık sipariş özellikleri aynı kaldı. Bu testteki kazanım Online Retail II ölçümüne veya yayın eşiğine eklenmedi.

DataCo’da siparişli modelin sapması kötüleştiği için, Online Retail II arşivi geldiğinde ayrıca yalnız sipariş bilgisinin ürettiği tahmin farkını mevcut ay başı referansına aktaran bir seçenek sınanacak. Aynı ürün-ayda siparişli eksi siparişsiz tahmin alınacak. İlk 100, ilk 481 ve tüm kapsamda %25, %50 ve %100 ağırlıklar yalnız seçim aylarında karşılaştırılacak. Seçim sapması ±%5 içinde ve mutlak hata kazanımı tek ay çıkarıldığında pozitif olmalı. Hiçbiri geçmezse mevcut ay başı referansı korunur. Doğrulanmamış ürünlerde iki eş aday ve fark aktarımı aynı referansı kullanır.

`--order-increment` seçeneği eklendi. Sentetik testte bir seçim ayına dayanan kazanımın elendiği, tarihsel kontrol gerçekleşmelerini değiştirmekle seçimin değişmediği ve kapsam dışındaki ürünlerin aynı ay başı referansını koruduğu doğrulandı. Gerçek iyileşme için Online Retail II arşivi gerekir.

~~~powershell
$dir = 'artifacts/evaluations'
$python = 'backend/.venv/Scripts/python.exe'
$dataco = 'data/raw/dataco/order-lines.csv.gz'
& $python scripts/month_start_shipment_transfer.py $dataco "$dir/dataco-month-start-backlog.csv"
& $python scripts/month_start_shipment_transfer.py $dataco "$dir/dataco-month-start-first-ship.csv" --dataco-forecast "$dir/dataco-month-start-backlog.csv"
& $python scripts/month_start_shipment_transfer.py "$dir/month-start-chronos-hurdle-verified.csv" "$dir/month-start-shipment-method.csv" --retail-sales data/canonical/online_retail_II.csv
~~~

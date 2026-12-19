# Aylık ürün cirosu · tahmin başlangıcı ve ay içi güncelleme

24 Kasım 2026. Her dönemde aynı 2.403 ürünün 14.418 ürün-ay kaydı kullanıldı. Tutar birimi GBP. Kontrol dönemi Haziran–Kasım 2011. Bu aylar önceki deneylerde incelendi.

## Ay başındaki tahmin

| Yöntem | Seçim WAPE | Kontrol WAPE | Kontrol sapması |
|---|---:|---:|---:|
| Mevcut referans | %51,91 | %44,76 | −%3,80 |
| Referansın %25'ini 12 aylık medyanla değiştirmek | %51,99 | %44,70 | −%7,56 |
| Yerli, uluslararası ve anonim satışları ayrı modelleyip referansa %25 ağırlıkla eklemek | %52,05 | %44,44 | −%3,80 |

Medyan adayı, seçime göre sıralanan 112 karışım içinde en düşük WAPE’yi verdi. Ayrı satış gruplarının toplamı, her ay referansın genel toplamına ölçeklendi. Seçimde her iki aday da geride kaldı. Kontrolde en az 5 puan düşüş hedefi ay başında sağlanamadı.

## Ay içindeki tahmini güncelleme

Güncelleme, belirtilen takvim gününün kapanışından sonra üretilir. O tarihe kadar kesilmiş faturalar doğrudan toplama eklenir. Kalan ciro, ay başı tahmininin henüz gerçekleşmesi beklenmeyen payıdır. Bu pay önceki 12 kapanmış ayın satış dağılımından hesaplanır. Ürün payı, geçmiş cirosu düşük ürünleri dengelemek için kohort ortalamasına yaklaştırılır.

| Kapanmış gün | Seçim WAPE | Seçim sapması | Kontrol WAPE | Kontrol sapması | Kontrolde düşüş |
|---:|---:|---:|---:|---:|---:|
| 0 | %51,91 | %0,00 | %44,76 | −%3,80 | 0,00 puan |
| 3 | %48,67 | +%2,85 | %42,00 | −%5,69 | 2,76 puan |
| 7 | %43,23 | +%6,04 | %36,24 | −%5,77 | 8,52 puan |
| 10 | %41,23 | +%7,52 | %33,25 | −%7,23 | 11,51 puan |
| 14 | %34,38 | +%8,23 | %28,14 | −%6,54 | 16,63 puan |
| 21 | %23,13 | +%8,10 | %17,59 | −%4,87 | 27,18 puan |

Yedi gün sonunda kontrolde 5 puanı aşan düşüş görüldü. Kontrol sapması ±%5 sınırını 0,77 puan aştı. Yirmi bir günlük güncelleme kontrolde iki sayısal sınırı da karşıladı ve seçimde sapma sınırını aştı. Günlere ilişkin karşılaştırma keşif amaçlıdır. Ay başı tahmini ile ay içi güncelleme farklı tarihlerde kullanılabilir. Ay başı modeli için 5 puan düşüş ve bağımsız doğrulama açık işlerdir.

## Tekrar üretim

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$data = 'data/canonical/online_retail_II.csv'
$dir = 'artifacts/evaluations'
& $py scripts/seasonal_product_revenue.py $data "$dir/selection-errors.csv" "$dir/control-errors.csv"
& $py scripts/segmented_product_revenue.py $data "$dir/selection-errors.csv" "$dir/control-errors.csv"
& $py scripts/monthly_revenue_refresh.py $data "$dir/selection-errors.csv" "$dir/control-errors.csv" "$dir/monthly-revenue-refresh-v2.csv"
~~~

Güncelleme CSV’si, her ürün ve ay için altı gün kesimindeki tahminleri ve hataları içerir. Komut yeni bir çıktı yolu gerektirir.

## Aynı tahmin gününde ikinci iyileştirme deneyi

7. gün kapanışındaki referans %36,24 WAPE. İkinci iyileştirme eşiği, yuvarlanmamış referansa göre %31,2397 WAPE. Tüm adaylar aynı ürün-ay satırlarında ve aynı gün kapanışında ölçüldü.

| 7. gün adayı | Seçim WAPE | Tarihsel kontrol WAPE | Kontrol sapması |
|---|---:|---:|---:|
| Referans | %43,23 | %36,24 | −%5,77 |
| Haftalık örneklerle eğitilen log hedefli XGBoost ve referansın eşit karışımı | %45,62 | %34,54 | −%10,39 |
| Seçimde mutlak hataya göre öğrenilen ürün hızı grubu ağırlıkları | %38,77 | %36,55 | −%24,45 |
| Son üç kapanmış ayın ürün hatası ve sınırlı satış hızı düzeltmesi, aylık toplam sabit | %41,48 | %34,65 | −%5,77 |
| Aynı düzeltme, aylık toplam serbest | %43,41 | %34,43 | −%9,19 |

XGBoost'un eğitiminde hedef penceresi tahmin anına kadar kapanmış haftalık örnekler kullanıldı. Kalan ciro tahminine ilk yedi günün gerçekleşen cirosu eklendi. Düzeltme yönteminde her ürünün son üç kapanmış aydaki kalan ciro hatası ile yeni ayın gözlenen satış hızı kullanıldı.

%34,43, kontrol sonuçları içinde görülen en düşük değerdir. Fark 1,81 yüzde puan. Kontrol dönemi daha önce incelendi ve bu en düşük değer aday seçimi veya bağımsız kabul için kullanılamaz. Aynı tarihte 5 puanlık ek düşüş sağlanmadı. 14. gün modelleri de kendi %28,14 referansına karşı 5 puan kazanmadı. İncelenen XGBoost karışımları içindeki en iyi 14. gün kontrol sonucu %25,90 WAPE ve −%8,37 sapma oldu.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/remaining_month_revenue.py $sales "$dir/monthly-revenue-refresh-v2.csv" "$dir/remaining-month-day7.csv"
& $py scripts/remaining_revenue_blend.py "$dir/remaining-month-day7.csv"
& $py scripts/remainder_product_correction.py "$dir/remaining-month-day7.csv"
& $py scripts/remaining_month_revenue.py $sales "$dir/monthly-revenue-refresh-v2.csv" "$dir/remaining-month-day14.csv" --days 14
~~~

## Yedinci gün için ek model denemeleri

Aynı 14.418 tarihsel kontrol satırı ve yedinci gün kapanışı kullanıldı. Doğrudan XGBoost modelleri yalnız önceki kapanmış takvim aylarının yedinci gün örnekleriyle eğitildi. Bilinen ciroya kalan dönemin tahmini eklendi. Artık hata modeli, eldeki tahminlerin geçmişteki ürün bazlı farklarını öğrendi. Ürün hacmi ve satış hızına dayalı karışımların ağırlıkları Mart–Mayıs verilerinden öğrenildi.

| Yöntem | Seçim WAPE | Tarihsel kontrol WAPE | Tarihsel kontrol sapması |
|---|---:|---:|---:|
| Kalan ciro, log hedefli XGBoost ve aylık referans toplamı | %44,71 | %33,87 | −%5,77 |
| Kalan adet × geçmiş fiyat, log hedefli XGBoost ve aylık referans toplamı | %44,68 | %33,89 | −%5,77 |
| Ürün bazlı artık hata, aylık toplam referansa eşitlendi | %38,71 | %33,67 | −%5,77 |
| Negatif olmayan karışım, seçim sapması sınırlandı | %38,90 | %34,53 | −%0,73 |
| Negatif olmayan karışım, seçim sapması serbest | %38,26 | %33,53 | −%8,90 |
| Hacim ve ilk hafta satış hızına göre ağırlık, seçim sapması sınırlandı | %38,17 | %35,06 | −%0,76 |

Artık hata ve karışım satırlarında seçim skoru Mart–Mayıs'a aittir. Bu üç aylık alt penceredeki referans %40,55 WAPE. Diğer satırlar Aralık–Mayıs dönemini kullanır. Benzer geçmiş ay başlarını ağırlıklandırmak %34,29, ortak ürün hareketleri %35,98 ve tekrar alışverişe dayalı sepet sinyali %36,26 ile en iyi tarihsel kontrol değerlerini verdi.

Tahmin karışımlarının kapsamını görmek için bir tanısal optimizasyonu doğrudan tarihsel kontrol üzerinde kurdum. Dört ürün grubunda altı modelin negatif olmayan en iyi ağırlıkları bu aylar bilindikten sonra bile %33,01 WAPE ve −%10,19 sapma verdi. Sapma kısıtlı tanısal sonuç %33,85 WAPE. Bu ölçüm yalnız denenen modellerin karışımlarını kapsar. Yeni test olarak kullanılamaz.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
$refresh = "$dir/monthly-revenue-refresh-v2.csv"
& $py scripts/product_month_start_revenue.py $sales $refresh "$dir/product-month-start.csv"
& $py scripts/product_month_start_revenue.py $sales $refresh "$dir/product-month-start-quantity.csv" --quantity
& $py scripts/shared_product_demand.py $sales $refresh
& $py scripts/remaining_revenue_residual.py $sales "$dir/product-month-start.csv" "$dir/remaining-revenue-residual.csv"
& $py scripts/repeat_buyer_month_remaining.py $sales "$dir/product-month-start.csv"
& $py scripts/comparable_month_revenue.py $sales "$dir/product-month-start.csv"
& $py scripts/day_seven_model_combination.py "$dir/product-month-start.csv" "$dir/remaining-revenue-residual.csv"
& $py scripts/day_seven_model_combination.py "$dir/product-month-start.csv" "$dir/remaining-revenue-residual.csv" --segmented
~~~

Haftalık parçalara bölünen kalan ciro modelinin tarihsel kontrolde en düşük WAPE’si %33,99, sapması −%5,77 oldu. Geçen yılın aynı ayını ilk hafta satış temposuyla düzelten aday %35,32 WAPE verdi. Ham çalışma kitabından 20.423 ürün-gün için iptal ve iade sinyali çıkarıldı. Bu özellikler yalnız tahmin anında geçmiş olan günlerden hesaplandı. Pozitif satış hedefi korundu. İadeli adayın en iyi kontrol değeri %33,94 WAPE ve −%5,77 sapma oldu. Aynı model ailesinin iadesiz koşusu %33,87 verdi.

~~~powershell
$env:PYTHONPATH = 'backend'
& $py scripts/extract_product_returns.py data/raw/uci-502/online_retail_II.xlsx "$dir/online-retail-product-returns.csv"
& $py scripts/product_month_start_revenue.py $sales $refresh "$dir/product-month-start-returns.csv" --returns "$dir/online-retail-product-returns.csv"
& $py scripts/weekly_blocks_remaining.py $sales "$dir/product-month-start.csv" "$dir/weekly-blocks-remaining.csv"
& $py scripts/year_ago_month_remaining.py $sales "$dir/product-month-start.csv"
~~~

Son koşuların en düşük tarihsel kontrol WAPE’si %33,53. Referansa göre 2,71 puan kazanç ve 5 puanlık eşiğe 2,29 puan fark var. ±%5 sapma aralığındaki en düşük sonuç %34,24 WAPE ve −%4,31 sapma veren ham artık hata adayıydı. Bu değerler geçmiş kontrolü tekrar kullanan araştırma sonuçlarıdır. Push koşulu açık.

## Fatura grubu, fiyat ve yüksek tutarlı siparişler

- Aynı faturada birlikte görülen 15 ürün üzerinden ilk hafta satış hareketini ekleyen XGBoost karışımı tarihsel kontrolde %33,95 WAPE ve −%5,77 sapma verdi.
- Fiyat, adet, satış sıklığı ve ilk hafta hızından önceki kapanmış ayların hatasını öğrenen düzenlileştirilmiş model aylık referans toplamı korununca %33,80 WAPE ve −%5,77 sapma verdi. Bu koşuda seçime göre en iyi ayar %33,98 kontrol WAPE’si verdi.
- Ürün-fatura tutarının son 180 gündeki yüzde 90 sınırını aşan kısmını ayrı öğrenen iki bileşenli model %33,70 WAPE ve −%5,77 sapma verdi. Bu satırlar aynı yedinci gün kapanışını kullanır.

Artık hata modelindeki kontrol hatasının 24,86 puanı tarihsel ciroya göre en yüksek hacimli 481 üründen, 8,80 puanı kalan 1.922 üründen geliyor. Kontrolde mutlak hatası en büyük on ürünün toplam katkısı 5,00 puan. İlk on ürün bu ölçümde hata üzerinden sonradan sıralandı.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/invoice_graph_revenue.py $sales "$dir/product-month-start.csv" "$dir/invoice-graph-day-seven.csv"
& $py scripts/price_activity_revenue.py $sales "$dir/product-month-start.csv"
& $py scripts/large_invoice_day_seven.py $sales "$dir/product-month-start.csv" "$dir/large-invoice-day-seven.csv"
& $py scripts/rolling_day_seven_blend.py $dir "$dir/rolling-day-seven-blend.csv"
~~~

Yeni modelleri bir araya getiren karışımda Mart–Mayıs ağırlıkları sabit kalınca %33,31 kontrol WAPE’si ve −%9,63 sapma görüldü. Sapma kısıtlı sabit karışım %34,32 WAPE ve −%0,73 sapma verdi. Her ay yalnız kapanmış aylarla yeniden ağırlıklandırılan aday %33,41 WAPE ve −%11,14 sapma verdi. Sapma kısıtlı kayan karışım %34,30 WAPE ve −%2,87 sapma verdi. En düşük yeni WAPE, %36,24 başlangıç referansına göre 2,93 puan düşük ve %31,24 eşiğinin 2,07 puan üzerinde.

## Fatura sıklığı, fatura tutarı ve satış kanalları

Kalan fatura adedi ile fatura başına ciroyu ayrı tahmin edip birleştiren modelin en düşük tarihsel kontrol WAPE’si %33,55, sapması −%5,77 oldu. Yerli, uluslararası ve anonim siparişleri ayrı eğiten model %33,98 WAPE ve −%5,77 sapma verdi. Aynı 2.403 ürün ve aynı yedinci gün kesimi kullanıldı.

| Genişletilmiş model karışımı | Kontrol WAPE | Kontrol sapması |
|---|---:|---:|
| Mart–Mayıs ağırlıkları sabit | %33,17 | −%9,33 |
| Mart–Mayıs ağırlıkları sabit, eğitim sapması kısıtlı | %34,34 | −%0,73 |
| Yalnız kapanmış aylarda ağırlıklar güncelleniyor | %33,37 | −%11,03 |
| Yalnız kapanmış aylarda ağırlıklar güncelleniyor, eğitim sapması kısıtlı | %34,30 | −%2,56 |

%33,17, başlangıca göre 3,07 puan düşüş. %31,24 eşiğine 1,93 puan kaldı. Denenen karışım araştırma çıktısı olarak kaydedildi. Aynı ürünlerin açık sipariş arşivi için kaynak yayımlayıcısına yönelik İngilizce veri talebi taslağı hazırlandı. [Talep taslağı](aylik-ciro-acik-siparis.md)

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/invoice_frequency_value_revenue.py $sales "$dir/product-month-start.csv" "$dir/invoice-frequency-value.csv"
& $py scripts/channel_day_seven.py $sales "$dir/product-month-start.csv" "$dir/channel-day-seven.csv"
& $py scripts/rolling_day_seven_blend.py $dir "$dir/rolling-day-seven-blend-expanded.csv" --expanded
~~~

## Yakın dönem ağırlığı ve sapma cezalı eğitim

Yakın kapanmış aylara daha yüksek ağırlık verdim ve iki, dört veya sekiz aylık yarı ömürleri karşılaştırdım. Aynı yedinci gün kesiminde en düşük tarihsel kontrol WAPE’si %33,70, sapma −%5,77. Bu aday sekiz aylık yarı ömürle eğitilip doğrudan kalan ciro modeliyle eşit ağırlıkta birleştirildi. Seçim döneminin en iyi ayarı kontrolde %34,30 WAPE verdi.

İkinci deneyde ürün bazlı artık hatayı, yumuşatılmış mutlak hata ve ay toplamındaki işaretli hata cezasıyla birlikte eğittim. En düşük kontrol sonucu %33,92 WAPE ve −%6,73 sapma oldu. Sapma sınırındaki aday %34,89 WAPE ve −%4,74 sapma verdi. %33,17 olan mevcut tarihsel en düşük değer geçilmedi.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/day_seven_recent_adaptation.py $sales "$dir/product-month-start.csv" "$dir/day-seven-recent-adaptation.csv"
& $py scripts/day_seven_bias_objective.py $sales "$dir/product-month-start.csv" "$dir/day-seven-bias-objective.csv"
~~~

## Satış sıçramaları, yakın kesimlerle eğitim ve hizmet kalemleri

| Deneme | Tarihsel kontrol WAPE | Sapma |
|---|---:|---:|
| Geçmiş günlük ciro yüzdelikleriyle sınırlanan ilk hafta satış hızı | %33,60 | −%5,77 |
| Geçmiş ayların 4, 7 ve 10. günüyle eğitim, 7. günde değerlendirme | %33,71 | −%5,77 |
| Aynı takvim özellikleri, eğitimde yalnız 7. gün | %33,55 | −%5,77 |
| Manual ve posta kalemleri için dönemsel mal satışına dayalı ayrı tahmin | %34,26 | −%5,70 |

Tablo her aile içindeki en düşük tarihsel kontrol WAPE’sini gösterir. Eğitimde ilave kesim günleri yalnız daha önce kapanmış aylardan alınır. Hizmet kalemleri açıklama alanıyla seçim öncesinde belirlendi ve 2.403 ürünlük sonuç kümesinde tutuldu. Hizmet kalemlerinde ayrı oran modeli, kullandığı XGBoost tahmininin mutlak hatasını iyileştirmedi.

Mevcut %33,17 adayının tarihsel kontrolde mutlak hatası 879.830 GBP, gerçekleşen toplam tutar 2.652.497 GBP. %31,2397 hedefine yaklaşık 51.198 GBP mutlak hata azalması gerekiyor. En yüksek hatalı iki kalem geçmiş kontrol üzerinde sonradan sıralandığında Manual ve DOTCOM POSTAGE oldu. Birlikte 51.029 GBP hataya karşılık geldiler. Bu iki kalemi kusursuz tahmin etmek bile mevcut farkı tek başına kapatmıyor. Push koşulu açık.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/day_seven_robust_velocity.py $sales "$dir/product-month-start.csv" "$dir/day-seven-robust-velocity.csv"
& $py scripts/day_seven_augmented_origin.py $sales "$dir/product-month-start.csv" "$dir/day-seven-augmented-origin.csv"
& $py research/day_seven/day_seven_service_revenue.py $sales "$dir/product-month-start.csv"
~~~

## Katalog benzerliği ve ilk hafta yeni alıcılar

Aynı yedinci gün kapanışından önce bilinen ürün açıklamalarıyla her ürünün en benzer 12 akranı belirlendi. Akranların satış hızı eklendiğinde kontrol WAPE’si %33,64 oldu. Ayrı bir adayda, ilk haftada bir ürünü alan fakat geçmiş 84 günde o ürünü almamış müşterilerin sayısı ve cirosu kullanıldı. Bu aday %33,83 WAPE verdi. İkisinin de sapması −%5,77. Kesim anında veya sonrasında eklenen açıklamaların ve faturaların bu iki özellik tablosunu değiştirmediği doğrulandı.

Önceki ve yeni adaylar, ilk hafta satışının varlığına göre iki grupta karıştırıldı. Mart–Mayıs ağırlıklarıyla %33,01 kontrol WAPE ve −%9,68 sapma gözlendi. Eğitim sapmasına sınır koyan kayan karışım %34,33 WAPE ve −%2,28 sapma verdi. Önceki en düşük %33,17’ye göre 0,16 puan kazanıldı. %31,2397 hedefine 1,77 puan kaldı.

Önceki %33,17 karışımında 5.739 ürün-ayda yedinci günden sonra satış yoktu. Bu satırların tüm hatası 1,15 WAPE puanı. Hem ilk haftada hem kalan dönemde satış yapan 6.112 ürün-ay ise 29,20 puan hata üretti. Gruplar geçmiş kontrolün gerçekleşmeleriyle tanısal olarak kuruldu. İkinci grubun hatası düşük satışlı satırlarda daha çok ayar yaparak kapatılamaz.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/catalog_peer_day_seven.py $sales "$dir/product-month-start.csv" "$dir/catalog-peer-day-seven.csv"
& $py scripts/new_buyer_day_seven.py $sales "$dir/product-month-start.csv" "$dir/new-buyer-day-seven.csv"
& $py scripts/rolling_day_seven_blend.py $dir "$dir/rolling-day-seven-blend-peer.csv" --expanded --peer-segment
~~~

Eğitim havuzu ayrıca pozitif satış dosyasındaki 4.916 ürün koduna genişletildi. Ek bir ürün, ancak ilgili tarihsel kesime kadar en az bir satış kaydedildiyse o ayın eğitimine girdi. Skor 2.403 ürünle sınırlı kaldı ve mevcut ürün-ay gerçekleşmeleri bire bir doğrulandı. Genişletilmiş koşunun en iyi kontrol WAPE’si %34,14 ve sapması −%5,77 oldu. Aynı model ailesinin özgün koşusu %33,87 verdi.

~~~powershell
& $py scripts/product_month_start_revenue.py $sales "$dir/monthly-revenue-refresh-v2.csv" "$dir/product-month-start-expanded-training.csv" --expanded-training
~~~

## Sığ sinir ağı ve 18 adayın karışım sınırı

Aynı 2.403 ürün ve yedinci gün kapanışında, sekiz gizli birimli sığ sinir ağı önceki kapanmış aylardan kalan ciroyu öğrendi. Eğitim kaybı, mutlak hatanın yumuşatılmış biçimiyle aylık toplam sapma cezasını birleştirdi. Mart–Mayıs seçiminde en düşük WAPE’li ağ karışımı %38,38 verdi. Haziran–Kasım tarihsel kontrolünde %33,32 WAPE, −%5,77 sapma elde etti.

18 adayın kalan ciro tahminlerine, ilk hafta satışının bulunmasına ve seçim döneminden sabitlenen tahmin hacmi eşiğine göre üç grupta negatif olmayan ağırlıklar verildi. Ağırlıklar %5 toplam sapma sınırıyla veya serbest olarak optimize edildi.

| Ağırlıkların öğrenildiği dönem | Eğitimde sapma sınırı | Tarihsel kontrol WAPE | Tarihsel kontrol sapması |
|---|---|---:|---:|
| Mart–Mayıs seçim | Yok | %33,05 | −%9,28 |
| Mart–Mayıs seçim | ±%5 | %34,00 | −%2,81 |
| Haziran–Kasım tanısal uyum | Yok | %32,72 | −%11,03 |
| Haziran–Kasım tanısal uyum | ±%5 | %33,25 | −%5,00 |

Son iki satır, seçilen 18 aday ve üç grup için karışım optimizasyonunun tanısal sınırıdır. Ağırlıkları doğrudan kontrol gerçekleşmeleriyle öğrenir ve geçerli bir model skoru olarak kullanılmaz. Sapma koşulundaki tanısal sınır bile %31,2397 hedefinin 2,01 puan üzerinde. Bu bulgu aynı adayların ağırlıklarıyla yapılacak yeni taramaların önceliğini düşürüyor. Yeni fiyat, stok, açık sipariş veya ürün talep sinyalleri ayrı aday ailesi gerektirir.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/day_seven_shallow_network.py $sales "$dir/product-month-start.csv" "$dir/day-seven-shallow-network.csv"
& $py scripts/day_seven_blend_headroom.py $dir
~~~

## Müşteri ve sipariş büyüklüğü eşleştirilmiş fiyat sinyali

Ayın ilk haftasında ve kesime kadarki son 35 günde gözlenen birim fiyatları önce aynı ürün ve benzer sipariş adedi, sonra aynı ürün, sipariş adedi ve müşteri üzerinden geçmiş fiyatlarla karşılaştırdım. Sipariş adedi grupları ikinin kuvvetleriyle ayrıldı. Yakın dönem ve referans fiyat pencereleri örtüşmedi. Sonuçta model hem fiyat farkını hem eşleşmenin kaç satış satırına dayandığını aldı. Yedinci gün kapanışından sonra eklenen fiyat satırının bu özellikleri değiştirmediği doğrulandı.

| Hedef | Fiyat özelliği | Tarihsel kontrol WAPE | Kontrol sapması |
|---|---|---:|---:|
| Kalan GBP cirosu | Kapalı | %33,85 | −%5,77 |
| Kalan GBP cirosu | Açık | %33,90 | −%5,77 |
| Kalan adet × kesime kadar bilinen 84 günlük ortalama fiyat | Kapalı | %33,78 | −%5,77 |
| Kalan adet × kesime kadar bilinen 84 günlük ortalama fiyat | Açık | %33,74 | −%5,77 |

Her satır aynı dört derinlikli XGBoost ve aynı tahmin karışımını kullanır. Model etiketleri ve fiyatlar yalnız kapanmış aylardan eğitime girer. Haziran–Kasım kontrolünde eşleşme 6.060 ürün-ayda sipariş büyüklüğü, 1.799 ürün-ayda da aynı müşteri ve sipariş büyüklüğü için kurulabildi. İkinci grubun gerçekleşen ciro payı %63,17. İlk hafta eşleşmiş medyan log fiyat farkının −0,05’in altında olduğu 16 ürün-ayın gerçekleşen ciro payı %0,17. Planlanmış promosyon verisi olmadığı için ölçülen işlem fiyatları yalnız gözlenen değişimi temsil eder. En düşük tarihsel WAPE %33,01. Push koşulu açık.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/day_seven_matched_price.py $sales "$dir/product-month-start.csv" "$dir/day-seven-matched-price.csv"
& $py scripts/day_seven_matched_price.py $sales "$dir/product-month-start.csv" "$dir/day-seven-matched-price-quantity.csv" --quantity
~~~

## Günlük fatura hızı ve kalan adet bilgisinin değeri

Ürün başına günlük fatura sayısı, haftanın günü etkisi ve yakın işlemlere daha fazla ağırlık veren bir Gamma–Poisson oran tahminiyle modellendi. Fatura başına tutar son 28 günün cirosunu geçmiş 168 günlük ortalamayla dengeledi. Tek başına modelin en iyi tarihsel kontrol WAPE’si %44,31. Mevcut kalan ciro modeliyle birleştirilince %36,77. Fatura hızı tahmininden alınan özellikler eş XGBoost karışımındaki WAPE’yi %34,11’den %33,98’e indirdi. Her iki XGBoost karışımının toplam sapması −%5,77. Sekizinci ve sonraki günlerdeki fatura değerlerinin değiştirilmesi yedinci gün fatura hızı girdisini değiştirmedi.

Ayrı bir tanısal hesapta ilk yedi günün gerçekleşen cirosuna, kesime kadarki son 84 günün ortalama tutarı ile daha sonra gerçekleşen kalan adet çarpımı eklendi. 84 günde işlem yoksa kesime kadarki tüm geçmiş kullanıldı. Ölçüm, 2.403 ürünün aynı 14.418 kontrol satırında gerçekleşen kalan fatura sayısı kullanıldığında %29,04 WAPE ve +%2,11 sapma, gerçekleşen kalan ürün adedi kullanıldığında %12,76 WAPE ve +%2,96 sapma verdi. Bu iki sayının girdisi kesim tarihinde henüz bilinmiyordu. İkisi de tahmin skoru veya yayın kanıtı değildir. Deney, tutar kalibrasyonundan önce yedinci günde bilinebilen sipariş ve adet bilgisinin temin edilmesini destekler.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/day_seven_invoice_rate.py $sales "$dir/product-month-start.csv" "$dir/day-seven-invoice-rate.csv"
& $py scripts/day_seven_invoice_rate_features.py $sales "$dir/day-seven-invoice-rate.csv" "$dir/day-seven-invoice-rate-features.csv"
~~~

## Günlük sıra ve ilk hafta satış payına güven

Fatura sayısı ve ciro için ilk haftanın yedi günü, önceki 84 günde aynı hafta günündeki ürün ortalamasına göre ölçeklendi. Son üç gün ile ilk dört günün farkı, son hareketten bu yana geçen gün sayısı ve önceki dört haftanın ayrı değerleri modele verildi. Sentetik kontrolde aynı haftalık toplamı ters sırayla oluşturan iki ürün farklı sinyal üretti. Sekizinci gün ve sonrasındaki değerlerin değiştirilmesi çıktıyı etkilemedi.

| Eş deney | Seçim WAPE | Tarihsel kontrol WAPE | Kontrol sapması |
|---|---:|---:|---:|
| Derinlik 3 karışım, günlük sıra kapalı | %44,23 | %34,20 | −%5,77 |
| Derinlik 3 karışım, günlük sıra açık | %43,58 | %34,05 | −%5,77 |
| Derinlik 5 karışım, günlük sıra kapalı | %44,39 | %33,66 | −%5,77 |
| Derinlik 5 karışım, günlük sıra açık | %43,39 | %33,82 | −%5,77 |

Ayrıca önceki kapanmış ayların ilk haftasındaki ürün satış payı ile kalan dönemin payı arasındaki ilişkiyi öğrendim. Erken sinyale verilen ağırlık ilk haftanın fatura sayısıyla arttı. Ürün başına eğim, tüm ürünlerin ortak eğimine doğru daraltıldı. En iyi ayarda ürün eğimi ortak eğime göre %34,26’dan %34,09’a indi. Güncellenmemiş kalan ciro tahmini %33,87 verdi. Bu ayar da %33,01 olan en düşük tarihsel sonuca ulaşmadı.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/day_seven_trajectory.py $sales "$dir/product-month-start.csv" "$dir/day-seven-trajectory.csv"
& $py scripts/day_seven_share_reliability.py $sales "$dir/product-month-start.csv" "$dir/day-seven-share-reliability.csv"
~~~

## Ürün kimliği ve geçmiş hata etkisi

Ürün bazlı geçmiş hata düzeltmesi, yalnız önceki kapanmış aylardaki XGBoost tahminlerinden hesaplandı. Her ürünün göreli hatası satış büyüklüğü ve iki veya altı aylık yarı ömürle ağırlıklandırıldı. Düzeltme küçük örneklemli ürünlerde ortak hataya yaklaştırıldı. Düzeltmedeki ortak ölçek çıkarıldı ve her temel karışımın toplam cirosu korundu.

En düşük WAPE’li temel karışım bu düzeltmeyle %33,01’den %33,58’e çıktı. Sapma ön koşulunu karşılayan kayan temel karışım %34,33’ten %34,79’a çıktı, sapması −%2,28 kaldı. Buradaki farklı yarı ömür ve daraltma ayarları tarihsel kontrol üzerinde keşif karşılaştırmasıdır.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
& $py research/day_seven/day_seven_product_effect.py "$dir/rolling-day-seven-blend-peer.csv" "$dir/day-seven-product-effect.csv"
~~~

CatBoost 1.2.10 ayrıca çalışma alanındaki deney dizinine kuruldu. Depo bağımlılıkları değiştirilmedi. Her ay için yalnız önceki kapanmış ayların eğitim örnekleri kullanıldı. Ürün kimliğinin açık olduğu koşuda StockCode kategorikti ve eğitim satırları zaman sırasındaydı. İki koşu da aynı sayısal özellikleri, kaybı ve ağaç ayarlarını kullandı. [CatBoost zaman sırası parametresi](https://catboost.ai/docs/en/references/training-parameters/common#has_time)

| CatBoost karışımı | Seçim WAPE | Tarihsel kontrol WAPE | Kontrol sapması |
|---|---:|---:|---:|
| Ürün kodu kapalı | %43,68 | %33,97 | −%5,77 |
| Ürün kodu açık | %43,64 | %33,87 | −%5,77 |

Kategorik ürün kodu, eş modele 0,11 puan kazandırdı. %33,01 olan en düşük tarihsel WAPE'yi aşamadı. Her iki karışım da mevcut referansın aylık toplamını korudu.

~~~powershell
uv pip install --target artifacts/evaluations/catboost-python --python backend/.venv/Scripts/python.exe --cache-dir .uv-cache catboost==1.2.10
$env:PYTHONPATH = (Resolve-Path artifacts/evaluations/catboost-python).Path
backend/.venv/Scripts/python.exe scripts/day_seven_catboost.py data/canonical/online_retail_II.csv artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-catboost.csv
~~~

## Tekrar siparişin zamanlaması

Aynı ürün ve müşteri için bir günde görülen alışverişler tek işlem günü olarak gruplandı. Kesimden önceki 365 günde en az üç alışveriş günü olan çiftlerde, geçmiş aralıkların logaritmik ortalaması ve yayılımı kullanıldı. Yedinci gün kapanışındaki son alışveriş yaşına koşullu olarak bir sonraki alışverişin ay bitmeden gerçekleşme olasılığı hesaplandı. Ürün seviyesinde olasılık, beklenen tutar ve beklenen tekrar tutarı özetlendi. Müşteri kodu çıktıya yazılmadı.

Bilinen tekrarlı çiftler kontrol döneminde ürünlerin kalan cirosunun %26,99’unu sonradan açıklıyordu. Bu pay, özelliklerden bağımsız olarak kapanmış faturalardan ölçülen kapsama oranıdır. Sekizinci gün ve sonrasına eklenen işlemler özellikleri değiştirmedi.

| Aynı XGBoost ayarıyla kalan ciro | Seçim WAPE | Tarihsel kontrol WAPE | Kontrol sapması |
|---|---:|---:|---:|
| Tek hedef, tekrar sipariş sinyali kapalı | %44,29 | %33,85 | −%5,77 |
| Tek hedef, tekrar sipariş sinyali açık | %44,37 | %33,89 | −%5,77 |
| Bilinen tekrarların ve diğer satışların tutarı ayrı, sinyal kapalı | %44,65 | %33,86 | −%5,77 |
| Bilinen tekrarların ve diğer satışların tutarı ayrı, sinyal açık | %44,18 | %33,74 | −%5,77 |

İki tutarın ayrı öğrenildiği eş deneyde 0,12 puan kazanıldı. En iyi tarihsel %33,01 sonucuna ve %31,2397 hedefine ulaşılmadı.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/day_seven_reorder_timing.py $sales "$dir/product-month-start.csv" "$dir/day-seven-reorder-timing.csv"
& $py scripts/day_seven_reorder_timing.py $sales "$dir/product-month-start.csv" "$dir/day-seven-reorder-timing-split.csv" --split-repeat
~~~

## Ürün belirsizliğine göre toplam sapma kalibrasyonu

Tahmin tarihinde kapanmış aylarda kalan ciro gerçekleşmesinin temel tahmine oranı hesaplandı. İlk altı ayın medyanı ve son altı ayın medyanı ayrı denendi. Aylık düzeltme ürünlere tahmini ciro, geçmiş mutlak hata büyüklüğü veya onun kareköküyle dağıtıldı. Daha temkinli koşuda, geçmiş oranla hesaplanan toplam ciro tahminine önceden sabitlenen %2,5 indirim uygulandı. İlk yedi günün gerçekleşen cirosu korundu. Düzeltme ayın kalanına uygulandı.

| Aynı aylık hedefin dağıtımı | Tarihsel kontrol WAPE | Kontrol sapması |
|---|---:|---:|
| %2,5 indirim, tahmini kalan ciroyla orantılı | %33,58 | −%4,91 |
| %2,5 indirim, geçmiş hata büyüklüğüyle orantılı | %33,58 | −%4,91 |
| %2,5 indirim, geçmiş hata büyüklüğünün kareköküyle orantılı | %33,55 | −%4,91 |

Tablo Mart–Mayıs ağırlıklı karışımı temel alır. En iyi satır, çıktılardaki tarihsel kontrol karşılaştırmasından gelir. Sapma koşulunu sağlayan önceki %34,00 sonuca göre 0,45 puan düşüş sağladı. %36,239728 başlangıç WAPE’sine göre doğrulanmış fark 2,693501 puan. Hedef fark 5 puan ve bunun için WAPE’nin %31,239728 veya altı olması gerekiyor. Doğrulayıcı tüm 14.418 satırda ürün, ay, ilk hafta gerçekleşmesi ve kapanış cirosunu eşleştirdi. Sapma koşulu geçti, WAPE koşulu kaldı. Yeni dönemle bağımsız doğrulama gerekir.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
& $py research/day_seven/day_seven_uncertainty_calibration.py "$dir/product-month-start.csv" "$dir/rolling-day-seven-blend-peer.csv" "$dir/day-seven-uncertainty-conservative.csv" --conservative
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-uncertainty-conservative.csv" capped_fixed_False_uncertainty_root
~~~

## Geçmiş ayların satış dağılımından öğrenilen ürün payı

Her kapanmış ay için ilk haftanın ve ondan önceki 7 ile 28 günün ürün ciroları, önceki 84 günün ürün hızına göre ölçeklendi. Bu profillerle ayın kalan satış dağılımı arasındaki ilişki düzenlileştirilmiş regresyonla öğrenildi. Her tahminde yalnız önceki aylar eğitimde kullanıldı. Aralık–Mayıs seçiminde en düşük WAPE'li ayar (ridge 0,75, değişim katsayısı 1,3) Haziran–Kasım kontrolünün sonuçlarına göre değiştirilmedi. Yedinci günden sonraki veriler oynatıldığında kullanılan özelliklerin ve tahminin aynı kaldığı doğrulandı.

Seçilen ürün payı değişimi, önceki %33,55 adayının aylık toplamı korunarak kalan satış tahminlerine uygulandı. Kontrol WAPE’si %33,336883, sapma −%4,914875 oldu. Aynı 2.403 ürünün 14.418 kontrol kaydında %36,239728 olan ilk referansa karşı düşüş 2,902845 puan. Beş puan şartına 2,097155 puan kaldı. Tarihsel kontrol, daha önce değerlendirilmiş dönemdir.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/day_seven_conditional_shares.py $sales "$dir/product-month-start.csv" "$dir/day-seven-conditional-shares.csv"
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-conditional-shares.csv" "$dir/day-seven-uncertainty-conservative.csv" "$dir/day-seven-conditional-calibrated.csv"
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-conditional-calibrated.csv" forecast
~~~

## Aylık toplamın etkisi ve satış hacmine göre ürün payı

%33,34 WAPE veren adayın ürün paylarını sabit tutarak, her ayın kalan ciro tahminine ayrı bir pozitif çarpan uygulanabilecek alanı ölçtüm. İlk yedi günün gerçekleşen cirosu sabit kaldı.

| Aylık ölçek senaryosu | Tarihsel kontrol WAPE | Sapma |
|---|---:|---:|
| Mevcut %33,34 adayının aylık toplamı | %33,34 | −%4,91 |
| Gerçekleşen aylık toplamlar uygulandığında | %34,12 | %0,00 |
| Kontrollere sonradan uydurulan en iyi çarpanlar | %32,15 | −%12,02 |
| Kontrollere sonradan uydurulan en iyi çarpanlar, toplam sapma ±%5 | %32,79 | −%5,00 |

Son üç satır gerçekleşmeleri kullanan tanısal hesaplar. Farklı bir ürün dağılımı öğrenilmeden, bu adayın aynı paylarıyla aylık toplamı ayarlamak en fazla 0,54 WAPE puanı kazandırıyor. %31,24 koşuluna ulaşmak için ürün paylarının da iyileşmesi gerekiyor.

Ürün payı modeli bu nedenle ilk haftada satılmayan ürünler, ilk haftada satılan düşük hacimli ürünler ve ilk haftada satılan yüksek hacimli ürünler için ayrı eğitildi. Hacim eşiği, o tarihten önceki 84 günlük ciro dağılımının yüzde 80 noktasından hesaplandı. Aralık–Mayıs seçim döneminin en iyi ayarı (ridge 0,75 ve değişim katsayısı 1,3) kontrol için sabitlendi. Aylık toplamlar hâlâ önceki yedinci gün kalibrasyonundan geliyor.

Aynı 14.418 kontrol satırında WAPE %33,294860, toplam sapma −%4,914875. Üç gruba ayırmak %33,34 adayına göre 0,04 puan ve ilk referansa göre toplam 2,944868 puan kazandırdı. %31,239728 hedefe 2,055132 puan kaldı.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/day_seven_month_scale_bound.py "$dir/day-seven-conditional-calibrated.csv" forecast
& $py scripts/day_seven_conditional_shares.py $sales "$dir/product-month-start.csv" "$dir/day-seven-conditional-segmented.csv" --segmented
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-conditional-segmented.csv" "$dir/day-seven-uncertainty-conservative.csv" "$dir/day-seven-conditional-segmented-calibrated.csv"
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-conditional-segmented-calibrated.csv" forecast
~~~

## Mevsimsel ve yakın dönem eğitim ağırlıkları

Üç ürün grubunda aynı koşullu pay modelini iki ayrı ağırlıkla tekrar eğittim. Birinci ağırlık, yıl içindeki ay uzaklığı 2,5 ayı aştıkça düşer ve geçen yılın aynı ayına daha fazla ağırlık verir. İkinci ağırlık, önceki her dört ay için yarıya iner. Her tahminde yalnız önceki kapanmış aylar kullanıldı. Her iki koşuda ayın kalanına ait aynı kalibre toplam korundu ve ayarlar Aralık–Mayıs skoruyla seçildi.

| Kapanmış aylara verilen ağırlık | Tarihsel kontrol WAPE | Sapma |
|---|---:|---:|
| Eşit ağırlık | %33,29 | −%4,91 |
| Yıl içinde benzer aylara öncelik | %33,33 | −%4,91 |
| Yakın aylara öncelik | %33,38 | −%4,91 |

Üç koşuda ürün, ay, ilk hafta cirosu ve kapanış cirosu aynı 14.418 satırda eşleşti. Her iki ağırlık da eşit ağırlıklı modeli geçemedi. Veride bir aylık mevsim döngüsünün yıllar arasında tekrarlanmasına ilişkin gözlem sayısı sınırlı. Bu yöntem ailesinde mevcut en iyi koşu eşit ağırlıklı.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/day_seven_conditional_shares.py $sales "$dir/product-month-start.csv" "$dir/day-seven-conditional-seasonal.csv" --segmented --seasonal
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-conditional-seasonal.csv" "$dir/day-seven-uncertainty-conservative.csv" "$dir/day-seven-conditional-seasonal-calibrated.csv"
& $py scripts/day_seven_conditional_shares.py $sales "$dir/product-month-start.csv" "$dir/day-seven-conditional-recent.csv" --segmented --recent
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-conditional-recent.csv" "$dir/day-seven-uncertainty-conservative.csv" "$dir/day-seven-conditional-recent-calibrated.csv"
~~~

## Aylık toplamı koruyan öğrenme kaybı ve adet profili

XGBoost için özel kayıp, ürün tahminlerini her eğitim ayında toplamı bire eşit paylara çevirdi ve paylardan hesaplanan GBP tahminlerinin yumuşatılmış mutlak hatasını öğrendi. Eğitimde aylık hedef yalnız kapanmış aylardan geldi. Tahmin aşamasında mevcut kalibre toplam kullanıldı. Kaybın gradyanı sonlu farkla ve payların toplamı bağımsız olarak doğrulandı. Mart–Mayıs seçiminde belirlenen ayar, %33,29 adayına uygulandığında tarihsel WAPE %33,42 oldu. Toplam sapma −%4,91 kaldı.

İkinci deney, mevcut koşullu pay modelinin ilk hafta ve bir önceki hafta profiline ürün adedi ve fatura sayısını ekledi. Her ikisi kesimden önceki 84 günle ölçeklendi. Aralık–Mayıs seçimiyle sabitlenen ayar %33,34 WAPE ve −%4,91 sapma verdi. İki aday da %33,29 sonucunu geçemedi. Kayıtların ürün, ay, ilk hafta cirosu ve gerçekleşen aylık tutarı doğrulayıcıyla eşleştirildi. Önceki pay uygulama komutu aynı çıktıyı üretmeye devam etti.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/day_seven_share_loss.py $sales "$dir/product-month-start.csv" "$dir/day-seven-share-loss.csv"
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-share-loss.csv" "$dir/day-seven-conditional-segmented-calibrated.csv" "$dir/day-seven-share-loss-calibrated.csv" --column-prefix share_ --anchor-column forecast
& $py scripts/day_seven_conditional_shares.py $sales "$dir/product-month-start.csv" "$dir/day-seven-conditional-activity.csv" --segmented --activity
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-conditional-activity.csv" "$dir/day-seven-uncertainty-conservative.csv" "$dir/day-seven-conditional-activity-calibrated.csv"
~~~

## Veriden öğrenilen tekrar sipariş olasılığı

Önceki formül yerine, son 365 günde en az üç işlem günü bulunan müşteri-ürün çiftleri için bir sınıflandırıcı eğittim. Hedef, yedinci gün kapanışından sonra ve ay sonundan önce aynı çiftte yeni fatura gözlenmesiydi. Özellikler geçmiş alışveriş aralıkları, son alışverişten geçen süre, son 28 ve 84 günün alışveriş sayıları ve medyan faturaydı. Kesimden sonraki değerleri değiştirerek bunların yalnız etiketleri etkilediğini doğruladım. Her ayın olasılıkları daha önce kapanmış aylarda eğitilen modelden geldi. Ürün modeli için olasılıklar ve olasılık × medyan tutarlar ürün bazında toplandı. Müşteri kimlikleri çıktıya yazılmadı.

| Eş XGBoost koşusu | Kontrol WAPE | Kontrol sapması |
|---|---:|---:|
| Ürün dağıtımı, öğrenilen tekrar sinyali kapalı | %34,15 | −%5,77 |
| Ürün dağıtımı, öğrenilen tekrar sinyali açık | %34,06 | −%5,77 |
| Eşit ağırlıklı karışım, öğrenilen tekrar sinyali kapalı | %33,94 | −%5,77 |
| Eşit ağırlıklı karışım, öğrenilen tekrar sinyali açık | %33,89 | −%5,77 |

Aralık–Mayıs seçimi sinyal açık ürün dağıtımını seçti. Bu düzeltme %33,29 adayına taşındığında aynı 14.418 satırda %33,57 WAPE ve −%4,91 sapma verdi. Uygulamanın kendi eş modeline küçük bir katkısı oldu, fakat önceki ürün dağıtımını iyileştirmedi.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/day_seven_learned_reorders.py $sales "$dir/product-month-start.csv" "$dir/day-seven-learned-reorders.csv"
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-learned-reorders.csv" "$dir/day-seven-conditional-segmented-calibrated.csv" "$dir/day-seven-learned-reorders-calibrated.csv" --column-prefix hazard_ --anchor-column forecast
~~~

## Müşteri bütçesinden ürün payı

Kesimden önceki 180 günde en az iki işlem günü olan müşteriler için kalan ay bütçesi eğitildi. Son işlem yaşı, işlem sayısı, tipik tutar ve kapanmış pencerelerdeki harcama girdiydi. Her ayın müşteri modeli yalnız daha önce biten aylardan öğrendi. Tahmini bütçe, her müşterinin geçmiş 180 günlük ürün sepetine, 45 gün yarı ömürle ağırlıklandırılarak dağıtıldı. Ürün modeline yalnız toplam beklenen ürün talebi ve geçmiş sepet tutarı eklendi. Çıktıda müşteri kimliği yok. Sentetik kontrolde ürünlere ayrılan tutarın müşteri tahminleri toplamına eşit olduğu ve kesimden sonraki işlemlerin girdileri değiştirmediği doğrulandı.

| Müşteri bütçesi | Aylık toplamı koruyan doğrudan model kontrol WAPE | En iyi kalibre adaya aktarılmış kontrol WAPE |
|---|---:|---:|
| Kapalı | %34,15 | %33,64 |
| Açık | %34,13 | %33,82 |

Doğrudan modellerin sapması −%5,77. Kalibre adaya aktarılmış modellerin ikisi de −%4,91. Açık ve kapalı koşular için aktarılacak ayarlar ayrı ayrı Aralık–Mayıs seçimiyle belirlendi. Sinyal eş modele yaklaşık 0,03 puan kazandırdı. En iyi %33,29 adaya aktarım WAPE’yi yükseltti.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/day_seven_customer_budget.py $sales "$dir/product-month-start.csv" "$dir/day-seven-customer-budget.csv"
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-customer-budget.csv" "$dir/day-seven-conditional-segmented-calibrated.csv" "$dir/day-seven-customer-budget-control.csv" --column-prefix budget_False_ --anchor-column forecast
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-customer-budget.csv" "$dir/day-seven-conditional-segmented-calibrated.csv" "$dir/day-seven-customer-budget-calibrated.csv" --column-prefix budget_True_ --anchor-column forecast
~~~

## Benzer ürün-aylardan yerel hata düzeltmesi

Her yedinci gün için tahmin büyüklüğü, ilk hafta hızı, yakın hafta ve ay eğilimleri, fatura sayısı ve fatura başı tutar hesaplandı. Kuantillerle ölçeklenen özellik uzayında önceki kapanmış aylardan en benzer 30, 80 veya 180 örnek seçildi. Komşuların tahmin hatasının ölçeklenmiş ağırlıklı medyanı ürün tahminine eklendi. Aylık toplam değişmedi.

Mart–Mayıs seçimi 180 komşu ve 0,75 düzeltme gücünü belirledi. Bu ayar doğrudan kontrol koşusunda %33,95 WAPE verdi. Ürün payı düzeltmesi en iyi kalibre adaya taşındığında %33,46 WAPE ve −%4,91 toplam sapma elde edildi. Kontrol satırları, ilk hafta cirosu ve kapanış değerleri eşleştirildi. Yerel komşu düzeltmesi önceki %33,29 sonucunu geçemedi.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
& $py scripts/day_seven_local_residual.py data/canonical/online_retail_II.csv "$dir/product-month-start.csv" "$dir/day-seven-local-residual.csv"
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-local-residual.csv" "$dir/day-seven-conditional-segmented-calibrated.csv" "$dir/day-seven-local-residual-calibrated.csv" --column-prefix neighbors --anchor-column forecast
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-local-residual-calibrated.csv" forecast
~~~

## Günlük fatura hızında kalıcı değişim olasılığı

Yedinci gün kapanışına kadar son 84 günde, ürünün fatura hızının sabit kaldığı durum ile son 7, 14 veya 28 günde değiştiği durumlar karşılaştırıldı. İş günlerinin etkisi kesimden önceki faturalardan öğrenildi. Birkaç yoğun günün etkisini sınırlamak için sayımlar modele yarı ağırlıkla verildi. Olasılık, hız değişimi ve geçmiş fatura başı tutarla hesaplanan kalan ciro, eş XGBoost modeline özellik olarak eklendi. Sentetik doğrulamada değişim olasılıklarının toplamı, hız değişiminin yönü ve kesim sonrasında eklenen faturalara duyarsızlık kontrol edildi.

Eşit ağırlıklı doğrudan karışımda WAPE %33,85’ten %33,67’ye indi. Bu iki koşuda toplam sapma −%5,77 kaldı. Aralık–Mayıs döneminde seçilen sinyalli karışımın ürün payı düzeltmesi %33,294860 adayına taşındığında, aynı 14.418 tarihsel kontrol satırında **%33,285035 WAPE ve −%4,914875 sapma** verdi. Kazanç 0,009826 puan. Başlangıca göre düşüş 2,954693 puan ve %31,239728 hedefine 2,045307 puan kaldı.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/day_seven_regime_change.py $sales "$dir/product-month-start.csv" "$dir/day-seven-regime-change.csv"
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-regime-change.csv" "$dir/day-seven-conditional-segmented-calibrated.csv" "$dir/day-seven-regime-calibrated.csv" --column-prefix regime_True_ --anchor-column forecast
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-regime-calibrated.csv" forecast
~~~

## Satış profiline göre benzer ay ağırlığı

Üç ürün grubunda, her kapanmış aya tahmin anında bilinen ürün satış profiline benzediği ölçüde ağırlık verildi. Mesafe, ilk yedi gün ve önceki haftaların satış vektörlerinin geçmiş ürün hacmiyle ağırlıklandırılmış farkından hesaplandı. Aralık–Mayıs seçimi sonrasında düzeltme ilk kalibre karışıma uygulandı. Aynı 14.418 satırda %33,277041 WAPE ve −%4,914875 sapma verdi. Önceki en iyi %33,285035'e göre 0,007994 puan iyileşme var. Her iki koşulu birlikte sağlamak için 2,037313 puan daha gerekiyor.

Benzer ay ağırlığına sahip payları önceki pay düzeltmesinin üzerine eklemek %33,76 WAPE verdi. İlk hafta etkinliği ve tahmin hacmiyle belirlenen üç gruba ayrı düzeltme seçeneği veren Aralık–Mayıs taraması %33,44 kontrol WAPE verdi. En iyi sonuç, benzer ay ağırlığının önceki pay düzeltmesinin yerini aldığı koşuda elde edildi. Bütün koşularda yedinci gün kesimi ve kalibre toplam korundu.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/day_seven_conditional_shares.py $sales "$dir/product-month-start.csv" "$dir/day-seven-conditional-analogs.csv" --segmented --analogs
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-conditional-analogs.csv" "$dir/day-seven-uncertainty-conservative.csv" "$dir/day-seven-conditional-analogs-calibrated.csv"
& $py research/day_seven/day_seven_group_share_selection.py "$dir/day-seven-conditional-segmented.csv" "$dir/day-seven-conditional-analogs.csv" "$dir/day-seven-uncertainty-conservative.csv" "$dir/day-seven-group-share-selection.csv"
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-conditional-analogs-calibrated.csv" forecast
~~~

## Kapanmış aylarda yanlış dağıtılan ürün payları

Önceki kapanmış aylarda gerçekleşen kalan ciro ile aynı aylık toplama ölçeklenen tahmin karşılaştırıldı. Böylece eğitim hedefi aylık toplam hatası yerine ürünlerin satış payındaki fark oldu. İlk hafta satışından ve geçmiş hacimden türetilen üç grup için, düzeltme geçmişte benzer görünen aylardan öğrenildi. İlk üç ay eğitim başlangıcı olarak kullanıldı. Model ve düzeltme gücü Mart–Mayıs döneminden seçildi.

Seçilen düzeltme en iyi benzer ay adayına uygulandığında aynı 14.418 kontrol satırında %33,331256 WAPE ve −%4,914875 sapma verdi. Temel aday %33,277041 WAPE. Ürün payı hatasını doğrudan öğrenmek bu karşılaştırmada iyileşme sağlamadı. Arşivden yedinci gün itibarıyla bilinen sipariş verisi hâlâ mevcut değildir.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
& $py scripts/day_seven_residual_shares.py data/canonical/online_retail_II.csv "$dir/product-month-start.csv" "$dir/day-seven-residual-shares.csv"
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-residual-shares.csv" "$dir/day-seven-conditional-analogs-calibrated.csv" "$dir/day-seven-residual-shares-calibrated.csv" --column-prefix residual_ --anchor-column forecast
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-residual-shares-calibrated.csv" forecast
~~~

Açık sipariş verisinin potansiyel değerini daraltmak için bir tanısal hesap yaptım. Her ayda yedinci gün tahmininin en yüksek olduğu %20’lik ürün grubuna, kesimden sonra gerçekleşen ürün adetleri son 84 gündeki birim fiyatla çarpılarak ikinci bir tahmin hesaplandı. %90 mevcut tahmin ve %10 bu gerçekleşmiş adet bileşeniyle WAPE %30,7655, sapma −%4,6748 oldu. Buradaki %10 bir karışım ağırlığıdır. Sipariş arşivinin gerekli kapsama oranını göstermez. Gerçekleşmiş adetler tahmin gününde bilinmediği için hesap hedefin sağlandığına kanıt teşkil etmez. Bulgular, veri temini mümkünse önce yüksek hacimli ürünlerdeki açık sipariş adetlerinin incelenmesini destekler.

## Kayan kapanmış haftalardan eğitim

Aylık ürün örneklerini artırmak için geçmişte altı günde bir tahmin başlangıcı alındı. Her başlangıçtan sonra 0, 7 ve 14 gün ilerideki tam haftalar ve 21 gün ilerideki kısa dönemler için ayrı hedef satırları üretildi. Her yedinci gün tahmini yalnız hedef aralığı kesime kadar tamamen kapanmış eğitim satırlarını kullandı. Tarihe bağlı özellikler takvimden, diğer girdiler başlangıçtan önceki faturalardan geldi. Kasım 2011 tahmini 1.218.321 örtüşen eğitim satırı kullandı. Bunlar bağımsız haftaların sayısı değildir. Kesim sonrasındaki faturalar değiştirilince ne eğitim matrisi ne tahmin girdisi değişti.

Aralık–Mayıs seçimi haftalık tahminleri aylık toplamı koruyarak toplama yöntemini seçti. Bu adayın kendi tarihsel kontrolü %35,30 WAPE ve −%5,77 sapma. Aynı şekil %33,277 adayına aktarıldığında %34,97 WAPE ve −%4,91 sapma verdi. Toplamları ve aynı ürünleri koruyan doğrulayıcı sapma şartını geçirdi, WAPE şartını geçirmedi. Gözlem tarihlerinin çoğaltılması, dönemler arasında kalan ciro tahminini iyileştirmedi.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
& $py scripts/day_seven_rolling_weeks.py data/canonical/online_retail_II.csv "$dir/product-month-start.csv" "$dir/day-seven-rolling-weeks.csv"
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-rolling-weeks.csv" "$dir/day-seven-conditional-analogs-calibrated.csv" "$dir/day-seven-rolling-weeks-calibrated.csv" --column-prefix weeks_ --anchor-column forecast
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-rolling-weeks-calibrated.csv" forecast
~~~

## Satış olasılığı ve pozitif tutar

Bir XGBoost modeli, yedinci gün kapanışından sonra ürünün en az bir satış yapma olasılığını tahmin etti. İkinci model yalnız pozitif kalan satış örneklerinden tutarı öğrendi. İkisi de her ay yalnız daha önce kapanmış aylarla eğitildi. Satış olasılığının Brier skoru 0,0873. Aralık–Mayıs döneminin sabit satış oranı aynı kontrol satırlarında 0,2420 verdi. Olasılığı %50’nin altında kalan 5.758 ürün-ayın kalan cirosu 24.112 GBP, tüm kontrol aylarının kalan cirosu 2.042.076 GBP. Bu nedenle sınıflandırma kazanımının ciro hatasına katkısı sınırlı.

Aralık–Mayıs seçiminde belirlenen olasılık × pozitif tutar dağılımı en iyi kalibre adaya taşındığında %33,69 WAPE verdi. Ayrı bir koşuda sınıflandırıcı yalnız düşük olasılıkta kalan ciro tahminlerini sınırlandırdı. %50 altındaki ürünlerde kalan tahmin, olasılık / %50 oranıyla çarpıldı. Aylık kalan toplam tekrar aynı kalibre tutara getirildi. Sınır ve düzeltme kuvveti Aralık–Mayıs verisinden seçildi.

Aynı 14.418 kontrol satırında bu ikinci yöntem **%33,181248 WAPE ve −%4,914875 sapma** verdi. Önceki %33,277041 adayına göre 0,095792 puan kazandı. İlk referansa göre iyileşme 3,058480 puan ve beş puanlık hedefe 1,941520 puan kaldı. Doğrulayıcı sapma koşulunu geçirdi ve WAPE koşulunu geçirmedi.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
& $py scripts/day_seven_hurdle.py data/canonical/online_retail_II.csv "$dir/product-month-start.csv" "$dir/day-seven-hurdle.csv"
& $py research/day_seven/day_seven_low_probability.py "$dir/day-seven-hurdle.csv" "$dir/day-seven-conditional-analogs-calibrated.csv" "$dir/day-seven-low-probability.csv"
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-low-probability.csv" forecast
~~~

## Ürün cirosu dağılımından aylık toplamı paylaştırma

Yedinci gün sonrasındaki ürün cirosu için %15 ile %97 arasında sekiz koşullu kantil eğitildi. Eğitimde yalnız daha önce kapanmış aylar kullanıldı. Kantil sırası ürün bazında monotonlaştırıldı. Üç aday, medyana yakın tahmini ölçekleme, orta kantilleri ortalama ve bütün ürünlere aylık toplamı sağlayan ortak kantili uygulama olarak karşılaştırıldı. Ortak kantil için aylık toplam, komşu iki kantil arasında doğrusal ara değerle eşlendi. Sentetik kontrol, hedef toplamın öğrenilen kantil aralığı içinde ve dışında korunabildiğini gösterdi.

Aralık–Mayıs seçimi medyana yakın tahminin XGBoost ile eşit karışımını belirledi. Doğrudan kontrol skoru %34,67 WAPE ve −%5,77 sapma. Bu adayın ürün payı değişimi **%33,181** olan kalibre adaya taşınınca, aynı 14.418 satırda **%33,826 WAPE ve −%4,915 sapma** elde edildi. Aylık ortak kantile dayalı eşit karışımın kontrol WAPE’si %34,64. Kantillerle toplamı eşleştirmek bu koşulda önceki ürün payı modelini iyileştirmedi.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
& $py scripts/day_seven_distribution.py data/canonical/online_retail_II.csv "$dir/product-month-start.csv" "$dir/day-seven-distribution.csv"
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-distribution.csv" "$dir/day-seven-low-probability.csv" "$dir/day-seven-distribution-calibrated.csv" --column-prefix distribution_ --anchor-column forecast
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-distribution-calibrated.csv" forecast
~~~

## Geçmiş hatadan ürün-ay bazında model seçimi

On tahmin sütunu aynı ürün-ay anahtarlarıyla birleştirildi. Her ürün-ay için model kimliği, tahmin büyüklüğü, ilk hafta cirosu ve tahminlerin kendi arasındaki farktan beklenen hata öğrenildi. İlk üç kapanmış ay öğretim için ayrıldı. Sonraki tahminler, kendi kesiminden önce kapanmış ayların hatalarından ağırlık hesapladı. Mutlak hata ve temel modelin hatasına göre fark iki ayrı hedef olarak ölçüldü. Temel modeldeki ilk hafta cirosu ve kalibre toplam korundu. Mart–Mayıs dönemi, model ağırlığı biçimini belirledi.

| Seçim hedefi | Kalibre tarihsel kontrol WAPE | Kontrol sapması |
|---|---:|---:|
| Önceki en iyi aday | %33,181 | −%4,915 |
| Beklenen mutlak hata | %33,330 | −%4,915 |
| Temel modelin hatasına göre beklenen fark | %33,643 | −%4,915 |

Her kontrol satırında gerçekleşen ciroyu gördükten sonra on modelden en yakınını seçmek %25,10 WAPE veriyor. Bu sınır, seçicinin kullanabileceği sonuç çeşitliliğini ölçüyor. Seçim için gerçekleşmeleri kullandığı ve toplam sapma koşulunu sınamadığı için geçerli tahmin sonucu veya yayın kanıtı değildir. Geçmiş hatadan öğrenilen iki model de bu avantajı ileriye taşıyamadı. Doğrulayıcı, her iki yeni adayın aynı 14.418 satırda sapma koşulunu karşıladığını ve WAPE koşulunu karşılamadığını doğruladı.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
& $py scripts/day_seven_expert_selector.py $dir "$dir/day-seven-expert-selector.csv"
& $py scripts/day_seven_expert_selector.py $dir "$dir/day-seven-expert-relative.csv" --relative
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-expert-selector.csv" "$dir/day-seven-low-probability.csv" "$dir/day-seven-expert-selector-calibrated.csv" --column-prefix expert_ --anchor-column forecast
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-expert-relative.csv" "$dir/day-seven-low-probability.csv" "$dir/day-seven-expert-relative-calibrated.csv" --column-prefix expert_ --anchor-column forecast
~~~

## Tahmin aralığındaki konumu öğrenme

On adayın her ürün-ay için ürettiği en düşük ve en yüksek kalan ciro arasındaki konum hedef olarak kullanıldı. Eğitimde kapanmış ayların gerçekleşmeleri aralığa kırpıldı, sonra 0 ile 1 arasına ölçeklendi. Aralık genişliği eğitim ağırlığı oldu. Ürün geçmişi ve ilk hafta ciro bilgisi modele eklendi. Medyan ve ortalama konumu öğrenen iki model, her ay yalnız önceki kapanmış aylarla eğitildi. Mart–Mayıs seçimi ortalama konumu doğrudan kullanan adayı belirledi.

Seçilen modelin kendi kontrolünde WAPE %33,45 ve sapma −%5,77. Mevcut en iyi kalibre adaya taşındığında aynı 14.418 kontrol satırında %33,976 WAPE ve −%4,915 sapma verdi. Yedinci günde mevcut özelliklerle, geçmiş sonuçlara göre seçilmiş tahmin aralığının konumu %33,181 adayını geçemedi.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
& $py scripts/day_seven_forecast_position.py data/canonical/online_retail_II.csv $dir "$dir/day-seven-forecast-position.csv"
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-forecast-position.csv" "$dir/day-seven-low-probability.csv" "$dir/day-seven-position-calibrated.csv" --column-prefix position_ --anchor-column forecast
~~~

## Dış veri olarak döviz kuru

FRED’den günlük DEXUSUK ve DEXUSEU serileri indirildi. Dolar/GBP ve iki seriden türetilen euro/GBP hareketleri hesaplandı. H.10 haftalık yayımlandığından, kesimden en az 10 takvim günü eski gözlemler kullanıldı. Kaynak, Eylül 2009–Kasım 2011 arasında birlikte mevcut 563 günlük kur gözlemi sağlıyor. Modern yayımdaki tarihsel düzeltmeler için ayrıca dönemsel veri sürümü edinilmedi. Kesime yakın ve sonrasındaki kur değerleri değiştirilince hesap değişmedi. [FRED serileri](https://fred.stlouisfed.org/graph/?id=DEXUSEU%2CDEXUSUK) · [H.10 yayın takvimi](https://www.federalreserve.gov/feeds/h10.html)

Önceki 84 günde ürünün euro bölgesi ve ABD satış payları hesaplandı. Eş XGBoost modellerinin ikisi bu payları kullandı. Kur bilgili koşu ayrıca yüzde değişimleri ve değişim × satış payı etkileşimini aldı. Ağaç ve eğitim ayarları aynıydı. Doğrudan eş karışımda WAPE kur bilgisi kapalıyken %33,79, açıkken %33,85 oldu. Önceki 84 günde euro satış payı en az %30 olan 1.041 kontrol satırında da WAPE %34,51’den %34,64’e yükseldi.

Seçimde belirlenen kur bilgili şekil, en iyi kalibre adaya aktarıldığında aynı 14.418 kontrol satırında %33,357 WAPE ve −%4,915 sapma verdi. %33,181 adayını geçemedi. Ham dış veri dosyası yereldir. SHA-256 değeri e5f8be9a8ba0603aab56a924f94d90520530b92eddefb6ccc3fb3411375ccac1.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
& $py scripts/day_seven_fx_exposure.py data/canonical/online_retail_II.csv "$dir/product-month-start.csv" data/raw/online-retail-fred-fx.csv "$dir/day-seven-fx-exposure.csv"
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-fx-exposure.csv" "$dir/day-seven-low-probability.csv" "$dir/day-seven-fx-calibrated.csv" --column-prefix fx_True_ --anchor-column forecast
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-fx-calibrated.csv" forecast
~~~

## Takvim olayına bağlı ürün düzeltmesi

Yedinci gün kesiminden önce görülen ürün açıklamaları Noel, Cadılar Bayramı, Sevgililer Günü ve Paskalya terimleriyle eşleştirildi. Olayın uzaklığı ve önceki yılın aynı olay uzaklığındaki gerçekleşmiş ciro penceresi özellik oldu. Önceki yıl penceresi ancak tahmin kesimine kadar bütünüyle kapanmışsa kullanıldı. Kesim sonrasındaki ciro ve açıklama değişikliklerinin yeni özellikleri etkilemediği doğrulandı.

Eş XGBoost karışımında takvim ürün özellikleri kapalıyken %33,85 ve açıkken %33,77 WAPE ölçüldü. İki koşu da −%5,77 sapma verdi. Sonraki eşlemede bu modelin ürün payı değişimi yalnız kesimden sonra 90 gün içinde bir takvim olayıyla eşleşen ürünlere uygulandı. Süre ve düzeltme kuvveti Aralık–Mayıs seçiminden geldi. Kontrolde 124 ürün-ay doğrudan düzeltildi ve aylık toplam tekrar kalibre tutara ölçeklendi.

14.418 özgün kontrol satırında **%33,168326 WAPE ve −%4,914875 sapma** elde edildi. Önceki %33,181248 adayına göre 0,012922 puan iyileşme var. İlk referansa göre düşüş 3,071402 puan, hedefle fark 1,928598 puan. Doğrulayıcı yalnız sapma koşulunu geçirdi.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/day_seven_event_products.py $sales "$dir/product-month-start.csv" "$dir/day-seven-event-products.csv"
& $py scripts/day_seven_targeted_event_adjustment.py $sales "$dir/day-seven-event-products.csv" "$dir/day-seven-low-probability.csv" "$dir/day-seven-targeted-events.csv"
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-targeted-events.csv" forecast
~~~

## Müşteride yoğunlaşan ilk hafta satışları

Ürünün tanımlı müşterilere yaptığı satışlar için en büyük müşterinin payı, müşteri paylarının kareleri, müşteri sayısı ve en büyük tutar hesaplandı. İlk hafta, ondan önceki 84 gün ve birleşik dönem ayrı özellikler verdi. Önceki dönemin en büyük müşterisinin ilk hafta payı da eklendi. Müşteri kimliği çıktıya yazılmadı. Sentetik kontrolde ciro toplamı aynı kaldığında tek alıcı ve iki alıcı farklı yoğunluk üretti. Kesimden sonraki faturalar özellikleri değiştirmedi.

| Aday | Kontrol WAPE | Kontrol sapması |
|---|---:|---:|
| Eş XGBoost karışımı, yoğunluk bilgisi kapalı | %33,85 | −%5,77 |
| Eş XGBoost karışımı, yoğunluk bilgisi açık | %33,73 | −%5,77 |
| En iyi kalibre adaya genel yoğunluk düzeltmesi | %33,60 | −%4,91 |
| En iyi kalibre adaya yalnız yoğun ürünlerde düzeltme | %33,38 | −%4,91 |
| Mevcut en iyi kalibre aday | %33,168 | −%4,91 |

Aralık–Mayıs seçiminde hedefli aday, ilk hafta gözlenen müşteri cirosunun en az %75'i tek bir müşteriden gelen ürünlerde kalan tahminin dağılımını değiştirdi. Yedinci gün cirosu ve her ayın toplam kalibre tahmini korundu. Yoğunluk, kendi eş modelinde fayda sağladı ama önceki %33,168 adayı üzerinde yeni kazanç vermedi.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/day_seven_buyer_concentration.py $sales "$dir/product-month-start.csv" "$dir/day-seven-buyer-concentration.csv"
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-buyer-concentration.csv" "$dir/day-seven-targeted-events.csv" "$dir/day-seven-buyer-concentration-calibrated.csv" --column-prefix concentration_True_ --anchor-column forecast
& $py scripts/day_seven_targeted_concentration.py $sales "$dir/day-seven-buyer-concentration.csv" "$dir/day-seven-targeted-events.csv" "$dir/day-seven-targeted-concentration.csv"
~~~

## Chronos-Bolt dışarıdan ön eğitimli zaman serisi modeli

Amazon Chronos-Bolt Tiny ağının üçüncü taraf FP32 ONNX dışa aktarımı yerelde kullanıldı. Manifestteki kaynak ağırlık revizyonu a0e552de83495b5c28c14c71c374f3e33280b340. İndirilen yaklaşık 35 MB ağırlığın SHA-256 değeri 55541cf123d69f3e5778b93a0c5b4aa746687cff2d4435d1400d8d1038d78bc2 ve dışa aktarım manifestiyle eşleşti. ONNX Runtime 1.32.0 deney dizinine kuruldu. Proje bağımlılıkları değişmedi. [Amazon model kartı](https://huggingface.co/amazon/chronos-bolt-tiny) · [ONNX model kartı](https://huggingface.co/bakshinghampalace/chronos-bolt-tiny-onnx)

Chronos makalesinin yayımlanan veri tablosunda Online Retail II adı bulunmadı. Bolt ağırlığının bütün ön eğitim serilerinin kimliği doğrulanmadığından bu deney keşif olarak kalır. Her ürün için ilk hafta sonuna kadar olan günlük satışlar veya o tarihte kapanan haftaların toplamları yerelde modele verilir. Aylık toplamla karşılaştırma için 0,50, 0,60 ve 0,70 günlük veya haftalık kantil tahminleri toplanır. Son hafta kısmi ise, önceki 84 günün aynı günlerden gelen ciro payı kullanılır. Kantil toplamları ortak olay riskini modellemediği için bunlar aylık güven aralığı olarak yorumlanmaz. [Chronos eğitim tablosu, Ek B](https://cdn.amazon.science/1c/b5/1ec660274e52ac843a988c6065dc/chronos-learning-the-language-of-time-series.pdf)

~~~powershell
$env:PYTHONPATH = (Resolve-Path artifacts/evaluations/onnx-python).Path
backend/.venv/Scripts/python.exe scripts/day_seven_chronos_bolt.py artifacts/evaluations/chronos data/canonical/online_retail_II.csv artifacts/evaluations/product-month-start.csv artifacts/evaluations/day-seven-chronos-bolt.csv
~~~

Aralık–Mayıs seçiminde haftalık medyan tahmininin mevcut kalan ciro modeliyle eşit karışımı seçildi. Haziran–Kasım tarihsel kontrolde doğrudan WAPE %34,33 ve sapma −%5,77 oldu. Bu modelin ürün payı değişimi en iyi kalibre adaya aktarıldığında aynı 14.418 satırda **%33,858 WAPE ve −%4,915 sapma** verdi. Günlük modelin en düşük doğrudan karışım skoru %35,57, haftalık modelin en düşüğü %34,23 oldu. Hesaplar aynı aylar ve aynı ürünlerden elde edildi. Bu deneme %33,168 adayını geçmedi.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-chronos-bolt.csv" "$dir/day-seven-targeted-events.csv" "$dir/day-seven-chronos-calibrated.csv" --column-prefix chronos_ --anchor-column forecast
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-chronos-calibrated.csv" forecast
~~~

## Haftalık adet tahmini ve Chronos katkısının aktarımı

Chronos-Bolt haftalık satış adetlerine uygulandı. Kalan ayın tahmini adedi 28 veya 84 günlük adet ağırlıklı ortalama fiyatla GBP'ye çevrildi. Yakın pencerede satış yoksa kesim öncesi ürün geçmişinin ortalaması kullanıldı. Sentetik kontrolde sonradan gelen ciro ve adetler fiyat hesabını değiştirmedi. Doğrudan adet tahmininde Aralık–Mayıs seçimi 28 günlük fiyat, haftalık medyan ve eş karışımı belirledi. Bu karışım aynı kontrol aylarında %34,282 WAPE verdi.

Eş XGBoost koşularından biri yalnız mevcut özellikleri, diğeri haftalık Chronos tahminlerini de aldı. Her koşu yalnız önceki kapanmış aylarla eğitildi. Yüzde 50 eş karışımda kontrol WAPE'si Chronos olmadan %34,150, ciro tahminleriyle %33,977 ve adet tahminleriyle %33,987 oldu. Sonraki aktarımda iki eş modelin tahmin farkı kullanıldı. Mart–Mayıs sonuçları ciro ve adet tahmin farklarının eşit ortalamasını seçti. Düzeltme, her ayın önceden kalibre toplamını ve ilk hafta cirosunu korudu.

| Aynı 14.418 ürün-ayda kalibre aday | WAPE | Toplam sapma |
|---|---:|---:|
| Takvim olayı düzeltmesi | %33,168326 | −%4,914875 |
| Doğrudan haftalık adet tahmininin pay dağılımı | %33,715108 | −%4,914875 |
| Chronos ciro özellikli XGBoost'un pay dağılımı | %33,485482 | −%4,914875 |
| Chronos adet özellikli XGBoost'un pay dağılımı | %34,182398 | −%4,914875 |
| Eş modellerin tahmin farkıyla düzeltme | %33,165582 | −%4,914875 |

Son aday tarihsel kontrolde 0,002745 puan ek düşüş verdi. Başlangıç %36,239728 WAPE'ye göre düşüş 3,074147 puan ve %31,239728 hedefine kalan fark 1,925853 puan. Satır ve sapma doğrulamaları geçti. WAPE koşulu karşılanmadı. Chronos ön eğitim kapsamı tam doğrulanmadığı ve aynı tarihsel kontrol ayları tekrar kullanıldığı için bu düşüş keşif sonucu olarak kaydedildi.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
$env:PYTHONPATH = (Resolve-Path "$dir/onnx-python").Path
& $py scripts/day_seven_chronos_bolt.py "$dir/chronos" $sales "$dir/product-month-start.csv" "$dir/day-seven-chronos-quantity.csv" --quantity
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-chronos-bolt.csv" "$dir/day-seven-chronos-adapter.csv"
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-chronos-quantity.csv" "$dir/day-seven-chronos-quantity-adapter.csv"
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-chronos-quantity.csv" "$dir/day-seven-targeted-events.csv" "$dir/day-seven-chronos-quantity-calibrated.csv" --column-prefix chronos_ --anchor-column forecast
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-chronos-adapter.csv" "$dir/day-seven-targeted-events.csv" "$dir/day-seven-chronos-adapter-calibrated.csv" --column-prefix adapter_True_ --anchor-column forecast
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-chronos-quantity-adapter.csv" "$dir/day-seven-targeted-events.csv" "$dir/day-seven-chronos-quantity-adapter-calibrated.csv" --column-prefix adapter_True_ --anchor-column forecast
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-chronos-adapter.csv" "$dir/day-seven-chronos-quantity-adapter.csv" "$dir/day-seven-targeted-events.csv" "$dir/day-seven-chronos-increment.csv"
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-chronos-increment.csv" forecast
~~~

## Online Retail II tahminlerinden ürün düzeltmesi

Aynı eş model yöntemi iki yerel kaynakla tekrarlandı. Bir koşu, kalan haftalar için üç kayıpla eğitilmiş ciro tahminlerini aldı. İkinci koşu, günlük satış sırası özelliklerinden gelen iki tahmini aldı. Her koşu yalnız tahmin kesimi öncesinde kapanmış Online Retail II aylarıyla eğitildi. Ek tahminler yokken eş karışım %34,149910 kontrol WAPE verdi. Haftalık tahminlerle %33,960519 ve günlük sıra tahminleriyle %34,028092 ölçüldü.

Mart–Mayıs seçimi iki özellik kümesinin eş modellerinde oluşturduğu ciro farklarını eşit ağırlıkla uyguladı. Ürün başına kalan ciro sıfırın altına düşürülmedi ve aylık kalan toplam korundu. Aynı 14.418 kontrol satırında **%33,150497 WAPE ve −%4,914875 sapma** ölçüldü. Önceki yerel %33,168326 adayına göre 0,017830 puan, ilk %36,239728 referansa göre 3,089232 puan düşüş var. %31,239728 hedefine 1,910768 puan kaldı. Kontrol ayları önceki deneylerde de kullanıldı.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/weekly-blocks-remaining.csv" "$dir/day-seven-local-weekly-adapter.csv" --feature squarederror_ref --feature quantileerror_ref --feature tweedie_ref
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-trajectory.csv" "$dir/day-seven-local-trajectory-adapter.csv" --feature d3_trajectoryTrue_allocated --feature d5_trajectoryTrue_allocated
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-local-weekly-adapter.csv" "$dir/day-seven-local-trajectory-adapter.csv" "$dir/day-seven-targeted-events.csv" "$dir/day-seven-local-forecast-increment.csv"
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-local-forecast-increment.csv" forecast
~~~

Bir sonraki eş modelde geçmiş tekrar sipariş olasılıkları, diğerinde geçmiş müşteri bütçeleri kullanıldı. Yüzde 50 eş karışımda WAPE sırasıyla %34,080734 ve %34,022255 oldu. Mart–Mayıs seçimi tekrar sipariş tahmininin eklediği farkı seçti. Bu fark %33,150497 adayına uygulandığında aynı 14.418 satırda WAPE %33,318510'a yükseldi. Toplam sapma −%4,914875 olarak kaldı.

~~~powershell
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-learned-reorders.csv" "$dir/day-seven-local-reorder-adapter.csv" --feature hazard_True_allocation --feature hazard_False_allocation
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-customer-budget.csv" "$dir/day-seven-local-budget-adapter.csv" --feature budget_True_allocated --feature budget_False_allocated
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-local-reorder-adapter.csv" "$dir/day-seven-local-budget-adapter.csv" "$dir/day-seven-local-forecast-increment.csv" "$dir/day-seven-local-buyer-increment.csv"
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-local-buyer-increment.csv" forecast
~~~

## Satış profiline göre tahmin düzeltmelerini ağırlıklandırma

Haftalık, günlük sıra, tekrar sipariş ve müşteri bütçesi tahminlerinin eklediği ürün farklarına negatif olmayan ağırlıklar öğrenildi. Altı profil, önceki 84 günde satış görülen gün sayısı ile ilk hafta cirosunun önceki haftalık ortalamayı geçip geçmemesinden oluştu. Mart–Nisan'da öğrenilen ortak ağırlıklar Mayıs'ta %34,894573 WAPE, profile göre ayrı ağırlıklar %35,663557 verdi. Bu yüzden ortak ağırlıklar Mart–Mayıs kullanılarak yeniden öğrenildi ve kontrol boyunca sabitlendi.

Ortak ağırlıkların takvim düzeltmesine uygulanması aynı 14.418 kontrol satırında %33,151473 WAPE ve −%4,914875 toplam sapma verdi. Bu sonuç, haftalık ve günlük sıra farklarının eşit kullanıldığı %33,150497 adayının 0,000976 puan üzerinde kaldı.

~~~powershell
& $py scripts/day_seven_profile_increments.py $dir $sales "$dir/day-seven-targeted-events.csv" "$dir/day-seven-profile-increments.csv"
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-profile-increments.csv" forecast
~~~

## Benzer ürün-ay hatalarından öğrenilen kantiller

Her ürün-ay için önceki kapanmış aylarda benzer satış profili ve fatura sıklığı gösteren ürün-aylar bulundu. Geçmiş tahmin hatalarının kantilleri, mevcut ürün tahminine düzeltme aralığı verdi. Her ay kalibre kalan toplamı sağlayan ortak kantil seçildi. Mart–Mayıs seçiminde 180 komşu ve %35 düzeltme ağırlığı en düşük hatayı verdi. Tarihsel kontrolde WAPE %33,170462 ve sapma −%4,914875 oldu. Aday, aynı 14.418 satırda %33,150497 yerel tahmini geçemedi.

~~~powershell
& $py scripts/day_seven_neighbor_quantiles.py $sales "$dir/product-month-start.csv" "$dir/day-seven-local-forecast-increment.csv" "$dir/day-seven-neighbor-quantiles.csv"
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-neighbor-quantiles.csv" forecast
~~~

## Ham kaynaktaki fatura saati

UCI arşivindeki zaman damgaları sayfa, satır, fatura numarası, ürün kodu ve tarihle 639.425 kanonik satış satırına bağlandı. Her ürün için yedinci güne kadar gözlenen ilk hafta cirosu ile ay başından önceki 28 ve 84 günlük cirolar dört saat dilimine ayrıldı. Sınırlar 11.00, 13.00 ve 15.00. Saatler arşivde yazıldığı biçimde kullanıldı. Bu saatler fatura kaydını gösteriyor. Her ürün-ayın yedinci gün ve ay toplamları özgün değerlendirmeyle eşleşti. Sentetik kontrolde kesim sonrası değerlerin değiştirilmesi özellikleri etkilemedi.

Eş XGBoost karışımında saat dilimleri eklendiğinde WAPE %34,149910'dan %34,111941'e düştü. Saat bilgili modelin bütün ürün paylarını mevcut tahmine taşımak %33,430047 WAPE verdi. Mart–Mayıs seçimi, haftalık ve saat bilgili modellerin ayrı ayrı ekledikleri tahmin farklarının eşit ortalamasını belirledi. Bu ortalama, takvim düzeltmeli tahmine uygulandığında aynı 14.418 satırda **%33,112237 WAPE ve −%4,914875 toplam sapma** verdi. Bir önceki en iyi adaya göre 0,038259 puan, ilk referansa göre 3,127491 puan düşüş var. %31,239728 hedefine 1,872509 puan kaldı. Kontrol ayları daha önce de kullanıldı.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/day_seven_invoice_daypart.py data/raw/uci-502.zip $sales "$dir/product-month-start.csv" "$dir/day-seven-invoice-daypart.csv"
$daypartArgs = 0..11 | ForEach-Object { '--numeric-feature'; "daypart_$_" }
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-invoice-daypart.csv" "$dir/day-seven-invoice-daypart-adapter.csv" @daypartArgs
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-invoice-daypart-adapter.csv" "$dir/day-seven-local-forecast-increment.csv" "$dir/day-seven-invoice-daypart-calibrated.csv" --column-prefix adapter_True_ --anchor-column forecast
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-invoice-daypart-adapter.csv" "$dir/day-seven-local-weekly-adapter.csv" "$dir/day-seven-targeted-events.csv" "$dir/day-seven-daypart-weekly-increment.csv"
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-daypart-weekly-increment.csv" forecast
~~~

## Aynı dakikada kesilen faturalar ve sepet yapısı

Ham zaman damgaları, değerlendirme sonuna kadar işlenen 1.016.558 kanonik satış satırıyla eşleşti. Aynı müşterinin aynı dakikadaki faturaları tek sepet kabul edildi. Müşterisi bilinmeyen faturalar kendi fatura numaralarıyla ayrı tutuldu. Sepet büyüklüğü ve ürün sayısı hesaplanırken değerlendirme kohortu dışındaki ürünler de kullanıldı. Model girdileri, her ürünün ilk hafta ve önceki 28 ile 84 gündeki sepet sayısı, çok faturalı sepet ciro payı, en az 300 GBP'lik sepet payı, en az 15 farklı ürünlü sepet payı ve ciro ağırlıklı log sepet büyüklüğü oldu. Sentetik kontrolde anonim faturaların ayrıldığı, başka ürünlerin sepet hesabına girdiği ve kesim sonrası işlemlerin girdileri değiştirmediği doğrulandı.

Eş karışımda özellikler olmadan %34,149910 WAPE ölçüldü. Dakika bazlı sepet özellikleriyle %33,991149, sepet özellikleri ve saat dilimleri birlikteyken %33,976264 elde edildi. Her iki aktarım için Mart–Mayıs seçimi, haftalık tahminle aynı yönde olan değişikliklerin ortalamasını seçti. Kalibre toplam ve ilk hafta cirosu korundu.

| Aynı 14.418 kontrolde aday | WAPE | Toplam sapma |
|---|---:|---:|
| Önceki en iyi saat dilimi ve haftalık aday | %33,112237 | −%4,914875 |
| Dakika bazlı sepet ve haftalık aday | %33,038473 | −%4,914875 |
| Dakika bazlı sepet, saat dilimi ve haftalık aday | %33,056310 | −%4,914875 |

En iyi aday ilk referansa göre 3,201255 puan düşüş verdi. %31,239728 hedefine 1,798745 puan kaldı. Önceki saat dilimi adayının ürün dağılımı sabit tutulup her ayın toplamı gerçekleşmeler görüldükten sonra en iyi değere ayarlandığında bile ±%5 toplam sapmayla WAPE %32,545270 oldu. Bu son değer tanısal sınırdır. Yeni ürün bilgisi ve ürün dağılımındaki iyileştirme olmadan o adayın toplam kalibrasyonu beş puanı karşılayamıyor.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/day_seven_invoice_sessions.py data/raw/uci-502.zip $sales "$dir/product-month-start.csv" "$dir/day-seven-invoice-sessions.csv"
$sessionArgs = 0..14 | ForEach-Object { '--numeric-feature'; "session_$_" }
$daypartArgs = 0..11 | ForEach-Object { '--numeric-feature'; "daypart_$_" }
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-invoice-sessions.csv" "$dir/day-seven-invoice-sessions-adapter.csv" @sessionArgs
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-invoice-sessions.csv" "$dir/day-seven-invoice-timing-adapter.csv" --side-input "$dir/day-seven-invoice-daypart.csv" @sessionArgs @daypartArgs
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-invoice-sessions-adapter.csv" "$dir/day-seven-local-weekly-adapter.csv" "$dir/day-seven-targeted-events.csv" "$dir/day-seven-session-weekly-increment.csv"
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-invoice-timing-adapter.csv" "$dir/day-seven-local-weekly-adapter.csv" "$dir/day-seven-targeted-events.csv" "$dir/day-seven-timing-weekly-increment.csv"
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-session-weekly-increment.csv" forecast
& $py scripts/day_seven_month_scale_bound.py "$dir/day-seven-daypart-weekly-increment.csv" forecast
~~~

### Sepet cirosuna ayrı hedef ve yüksek hacme odaklanan aktarım

Kalan ciro bir koşuda tek hedef olarak, diğerinde 300 GBP ve üzeri sepetler ile diğer sepetler için iki hedef olarak eğitildi. İki koşu aynı geçmiş özellikleri aldı. Kapanış etiketleri yalnız kendi ayı kapanınca eğitim geçmişine eklendi. Eş karışımda bölünmemiş hedef %33,991149, iki hedef %33,973202 WAPE verdi. Ancak Mart–Mayıs seçiminde iki hedefin ek tahmin farkı devreye girmedi ve haftalık tahmin farkı tek başına seçildi. Bu adayın kalibre kontrol WAPE'si %33,136406 oldu.

Kalan ciro tahmini en yüksek %20'lik dilim, %33,038473 adayındaki mutlak hatanın %77,69'unu taşıyor. Bu, her ayın tahmin sırasına göre hesaplanan tanısal dağılımdır. Sonraki deneyde düzeltme kapsamı Mart–Mayıs'ta %10, %20 ve %50 üst dilimler arasında seçildi. Aynı yön koşulu ve %50 üst dilim kazandı. Kontrol WAPE'si %33,044647 ve toplam sapması −%4,914875. Kapsamı daraltmak önceki adaya göre 0,006173 puan daha yüksek hata verdi. İlk referansa göre 5 puan kazanmak için mevcut en iyi adayın bu tarihsel kontrolde mutlak hatayı 47.711,67 GBP daha düşürmesi gerekiyor.

~~~powershell
& $py scripts/day_seven_invoice_sessions.py data/raw/uci-502.zip $sales "$dir/product-month-start.csv" "$dir/day-seven-invoice-session-labels.csv" --closed-labels
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-invoice-session-labels.csv" "$dir/day-seven-invoice-component-adapter.csv" @sessionArgs --split-label closed_large_session_revenue
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-invoice-component-adapter.csv" "$dir/day-seven-local-weekly-adapter.csv" "$dir/day-seven-targeted-events.csv" "$dir/day-seven-component-weekly-increment.csv"
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-invoice-sessions-adapter.csv" "$dir/day-seven-local-weekly-adapter.csv" "$dir/day-seven-targeted-events.csv" "$dir/day-seven-ranked-session-weekly-increment.csv" --ranked
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-ranked-session-weekly-increment.csv" forecast
~~~

## Aynı ürünün kapanmış aylardaki pay hatası

Her kapanmış ayda ürünün gerçekleşen kalan ciro payı, modelin o ay tahmin ettiği toplam üzerinden yeniden ölçeklendi. Bu işlem, geçmiş ürün payı hatasını ayın toplam tahmin hatasından ayırdı. Yakın aylara ağırlık veren ve düşük ciroda küçültülen ürün düzeltmeleri denendi. Mart–Mayıs seçimi iki aylık yarı ömür ve %35 düzeltme ağırlığını belirledi. Seçimde WAPE %39,746936'dan %39,436924'e düştü. Aynı 14.418 tarihsel kontrol satırında %33,487767 WAPE ve −%4,914875 toplam sapma elde edildi. Kapanmış aylarda görülen pay hatasını doğrudan taşımak mevcut %33,038473 sonucu geçemedi.

~~~powershell
& $py scripts/day_seven_portfolio_residuals.py $dir "$dir/day-seven-portfolio-residuals.csv"
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-portfolio-residuals.csv" forecast
~~~

## Ortak stok kodu kökündeki ürünler

Beş rakamlı aynı kökten başlayan ve harf ekiyle ayrılan kodlar 199 gruptaki 576 ürünü kapsadı. Bu grupların mevcut kontrol hatasına katkısı %13,30. Her ürünün ilk hafta ve önceki 28 ile 84 gündeki grup ciro ve adet payları eş XGBoost koşusuna eklendi. Ayrı bir koşu, ilk hafta hareketiyle grup içi tahmin paylarını değiştirdi ve özgün grup toplamını korudu. Sentetik kontrolde tek ürünlü gruplar ile grup toplamları doğrulandı ve kesim sonrası satış değişiklikleri özellikleri etkilemedi.

Eş karışımda kontrol WAPE'si %34,149910'dan %34,110414'e düştü. Bu dağılım mevcut kalibre tahmine aktarıldığında WAPE %33,369835 oldu. Aralık–Mayıs seçiminin belirlediği %15 kuvvetindeki grup içi düzeltmenin aktarımı %33,059336 WAPE verdi. Her iki aktarımda sapma −%4,914875 oldu. Önceki %33,038473 adayının yerini almadılar.

~~~powershell
& $py scripts/day_seven_stock_families.py $sales "$dir/product-month-start.csv" "$dir/day-seven-stock-families.csv"
$familyArgs = 0..11 | ForEach-Object { '--numeric-feature'; "family_feature_$_" }
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-stock-families.csv" "$dir/day-seven-stock-family-adapter.csv" @familyArgs
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-stock-families.csv" "$dir/day-seven-session-weekly-increment.csv" "$dir/day-seven-stock-variant-calibrated.csv" --column-prefix family_variant_ --anchor-column forecast
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-stock-family-adapter.csv" "$dir/day-seven-session-weekly-increment.csv" "$dir/day-seven-stock-adapter-calibrated.csv" --column-prefix adapter_True_ --anchor-column forecast
~~~

## Müşterinin ay içindeki alışveriş takvimi

Önceki 12 kapanmış ayda her müşterinin ilk haftada alım yaptığı ve yapmadığı ayların kalan harcamaları ayrı hesaplandı. Koşullu ortalamalar, üç aylık ön ağırlıkla müşterinin genel ortalamasına yaklaştırıldı. Beklenen harcama müşterinin geçmiş ürün sepetlerine dağıtıldı. Bir dağıtımda yalnız önceki aylardaki sepetler, diğerinde ilk haftanın sepetleri de kullanıldı. Kohort dışındaki ürünler müşteri harcamasının dağıtımında hesaba katıldı. Sentetik kontrolde ilk hafta alışverişi koşullu bütçeyi değiştirdi. Kesim sonrası faturalar özellikleri değiştirmedi.

Eş karışımda müşteri takvimi, tarihsel WAPE'yi %34,149910'dan %34,142243'e indirdi. Bu sinyal sepet düzeltmesiyle birlikte aday gösterildiğinde Mart–Mayıs seçimi yalnız sepet düzeltmesini seçti. Stok kodu koşusu da aynı seçimi yaptı ve iki çıktı bayt düzeyinde eşleşti. Tek sepet düzeltmesi aynı 14.418 tarihsel kontrol satırında **%33,017785 WAPE ve −%4,914875 toplam sapma** verdi. Önceki haftalık ve sepet karışımına göre 0,020689 puan, ilk referansa göre 3,221944 puan düşüş sağlandı. %31,239728 hedefine 1,778056 puan kaldı.

Düzeltme gücü için Mart–Mayıs aralığında 0, 0,5, 1, 1,5, 2 ve 2,5 denendi. Takvim ve sepet deneyinde 1 katsayısı korundu. Haftalık ve sepet deneyinde aynı yönlü ortalama için 1,5 seçildi ve kontrolde %33,051096 WAPE elde edildi. Her adayda aylık kalibre toplam ve ilk hafta cirosu korundu. Kontrol ayları daha önce de kullanıldı.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/day_seven_buyer_schedule.py $sales "$dir/product-month-start.csv" "$dir/day-seven-buyer-schedule.csv"
$scheduleArgs = 0..5 | ForEach-Object { '--numeric-feature'; "buyer_schedule_$_" }
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-buyer-schedule.csv" "$dir/day-seven-buyer-schedule-adapter.csv" @scheduleArgs
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-buyer-schedule-adapter.csv" "$dir/day-seven-invoice-sessions-adapter.csv" "$dir/day-seven-targeted-events.csv" "$dir/day-seven-schedule-session-increment.csv"
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-stock-family-adapter.csv" "$dir/day-seven-invoice-sessions-adapter.csv" "$dir/day-seven-targeted-events.csv" "$dir/day-seven-stock-session-increment.csv"
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-invoice-sessions-adapter.csv" "$dir/day-seven-local-weekly-adapter.csv" "$dir/day-seven-targeted-events.csv" "$dir/day-seven-session-weekly-strength.csv" --gain 0 --gain 0.5 --gain 1 --gain 1.5 --gain 2 --gain 2.5
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-schedule-session-increment.csv" forecast
~~~

## Sepet modelinde eğitim geçmişinin uzunluğu

Mart–Kasım 2010'daki dokuz kapanmış ay, aynı ürünlerde 21.627 eğitim örneği sağladı. Özgün değerlendirme aylarının gerçekleşmeleri, ilk hafta ciroları ve sepet özellikleri genişletilmiş tabloda kısa geçmişli tabloyla aynı değerleri taşıdı. Ek aylarda eski model tahmini bulunmadığı için denetimli kısa ve uzun koşular bu tahmini girdi olarak kullanmadı. Karşılaştırma her adımda yalnız önceki kapanmış aylarla yapıldı.

| Eğitim süresi | Sepet özellikleri kapalı, eş karışım WAPE | Sepet özellikleri açık, eş karışım WAPE |
|---|---:|---:|
| Aralık 2010'dan itibaren | %34,384345 | %34,180397 |
| Mart 2010'dan itibaren | %34,210292 | %34,003385 |

Geniş geçmiş, XGBoost karışımının kendi WAPE'sini iyileştirdi. Sepet katkısı ayrı taşındığında Mart–Mayıs seçimi kısa geçmişli koşuyu tercih etti. Takvim düzeltmeli tahmine uygulanan bu aday aynı 14.418 satırda **%32,999009 WAPE ve −%4,914875 toplam sapma** verdi. Bir önceki en iyi sonuca göre 0,018775 puan, ilk referansa göre 3,240719 puan düşüş var. %31,239728 hedefine 1,759281 puan kaldı. Uzun geçmişli sepet katkısının aktarıldığı aday %33,083956 WAPE verdi. Kontrol ayları önceki deneylerde de kullanıldı.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
$sessionArgs = 0..14 | ForEach-Object { '--numeric-feature'; "session_$_" }
& $py scripts/day_seven_invoice_sessions.py data/raw/uci-502.zip $sales "$dir/product-month-start.csv" "$dir/day-seven-invoice-sessions-expanded.csv" --training-start 2010-03
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-invoice-sessions-expanded.csv" "$dir/day-seven-invoice-sessions-expanded-adapter.csv" --omit-anchor-feature @sessionArgs
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-invoice-sessions.csv" "$dir/day-seven-invoice-sessions-short-adapter.csv" --omit-anchor-feature @sessionArgs
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-invoice-sessions-expanded-adapter.csv" "$dir/day-seven-invoice-sessions-short-adapter.csv" "$dir/day-seven-targeted-events.csv" "$dir/day-seven-history-length-increment.csv"
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-history-length-increment.csv" forecast
~~~

Geniş geçmişin yakın aylara daha fazla ağırlık verilen koşusunda önceki ay tam ağırlık aldı ve her üç ayda bir ağırlık yarıya indi. Bu yaklaşımın eş karışımında sepet bilgisi kapalıyken %33,883760, açıkken %33,850056 WAPE ölçüldü. Mart–Mayıs seçimi, bu koşudan gelen sepet farkı yerine kısa geçmişli farkı korudu. Kalibre kontrol çıktısı yine %32,999009 WAPE ve −%4,914875 toplam sapma verdi. Uzun koşunun sepetli tahminindeki ürün paylarının tamamı aktarıldığında WAPE %33,974992'ye yükseldi.

~~~powershell
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-invoice-sessions-expanded.csv" "$dir/day-seven-invoice-sessions-decayed-adapter.csv" --omit-anchor-feature --half-life 3 @sessionArgs
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-invoice-sessions-decayed-adapter.csv" "$dir/day-seven-invoice-sessions-short-adapter.csv" "$dir/day-seven-targeted-events.csv" "$dir/day-seven-session-decayed-increment.csv"
& $py research/day_seven/day_seven_apply_conditional_shares.py "$dir/day-seven-invoice-sessions-decayed-adapter.csv" "$dir/day-seven-history-length-increment.csv" "$dir/day-seven-decayed-shares.csv" --column-prefix adapter_True_ --anchor-column forecast
~~~

## Değerlendirme dışındaki benzer stok kodları

Mevcut ürünlerin stok koduyla aynı beş rakamı taşıyan, değerlendirme dışındaki ürünlerin ilk hafta ve önceki 28 ile 84 gündeki ciro, adet ve aktif ürün sayıları hesaplandı. Kesimden önce satılmamış ürünler bu sayılara girmedi. Sentetik kontrolde değerlendirme ürünleri, ilgisiz kodlar ve kesim sonrasındaki işlemler sinyali değiştirmedi.

Son 84 günde böyle bir satış gözlenen 863 kontrol satırı, gerçekleşen cironun %0,93'ünü kapsadı. Eş XGBoost koşuları kontrolün her satırında aynı tahmini verdi. İki koşunun eş karışım WAPE'si %34,149910. Bu özelliklerle kontrol hatasında değişim ölçülmedi.

~~~powershell
& $py scripts/day_seven_stock_families.py $sales "$dir/product-month-start.csv" "$dir/day-seven-stock-market.csv" --include-market
$marketArgs = 12..23 | ForEach-Object { '--numeric-feature'; "family_feature_$_" }
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-stock-market.csv" "$dir/day-seven-stock-market-adapter.csv" @marketArgs
~~~

## Ürünler arasında önden gelen haftalık satış hareketleri

Haftalık satışlar ürünün geçmiş ortalamasına göre ölçeklendi ve her haftanın ortak seviyesi çıkarıldı. İlk yaklaşım, her ürünün sonraki bir veya üç haftasındaki hareketi için önden gelen 16 ürün seçti. Aynı ürünün kendi haftalık hareketi önce hesaba katıldı. Gecikmeli ilişki ancak geçmiş haftaların iki yarısında da aynı yönü gösterdiğinde kullanıldı. İkinci yaklaşım, tek tek ilişkiler yerine kapanmış haftaların dört veya on iki ortak bileşenini öğrendi. Her iki yaklaşım kendi tahmin tarihinin sonrasındaki satışlardan bağımsızdı. Sentetik kontrolde bir ürünün önceden yerleştirilen gecikmeli sinyali bulundu.

| Eş XGBoost karışımı | Tarihsel kontrol WAPE |
|---|---:|
| Ek haftalık özellik yok | %34,149910 |
| Önden gelen 16 ürün | %34,146451 |
| Ortak bileşenler | %33,971345 |
| Sepet özellikleri, eski tahmin girdisi kapalı | %34,180397 |
| Sepet ve ortak bileşenler, eski tahmin girdisi kapalı | %34,085292 |

Mart–Mayıs seçimi, ürün ve ortak bileşen denemelerinin ikisinde de kısa geçmişli sepet farkını korudu. Sepet bilgisi iki eş koşuda da açıkken ortak bileşenlerin eklediği tahmin farkı, sepetli seçim referansına uygulandığında sıfır ağırlık seçildi. Aynı 14.418 kontrol satırındaki kalibre sonuç **%32,999009 WAPE ve −%4,914875 sapma** olarak kaldı.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
$env:OPENBLAS_NUM_THREADS = '4'
& $py scripts/day_seven_leading_products.py $sales "$dir/product-month-start.csv" "$dir/day-seven-leading-products.csv"
& $py scripts/day_seven_leading_products.py $sales "$dir/product-month-start.csv" "$dir/day-seven-leading-factors.csv" --factors
$leadingArgs = 0..5 | ForEach-Object { '--numeric-feature'; "leading_$_" }
$factorArgs = 0..7 | ForEach-Object { '--numeric-feature'; "leading_$_" }
$sessionArgs = 0..14 | ForEach-Object { '--control-feature'; "session_$_" }
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-leading-products.csv" "$dir/day-seven-leading-products-adapter.csv" @leadingArgs
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-leading-factors.csv" "$dir/day-seven-leading-factors-adapter.csv" @factorArgs
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-invoice-sessions.csv" "$dir/day-seven-leading-factor-ablation.csv" --side-input "$dir/day-seven-leading-factors.csv" --omit-anchor-feature @sessionArgs @factorArgs
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-leading-factor-ablation.csv" "$dir/day-seven-history-length-increment.csv" "$dir/day-seven-leading-factor-marginal.csv" --selection-column adapter_False_g0.5 --gain 0 --gain 0.25 --gain 0.5 --gain 1
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-leading-factor-marginal.csv" forecast
~~~

## Sepet modelini mutlak hatayla eğitme

Eş sepet koşusu, ölçeklenmiş log cirodaki kare hata yerine doğrudan GBP cinsinden mutlak hataya ağırlık veren hedefle eğitildi. Aynı kısa eğitim geçmişi ve aynı girdiler kullanıldı. Kontrolde eş karışımın WAPE'si sepet kapalıyken %34,638326, açıkken %34,554870 oldu. Log ciro koşusu sepet açıkken %34,180397 vermişti. Sepet farkları arasındaki Mart–Mayıs seçimi log ciro koşusunu korudu ve doğrulanan kalibre çıktı %32,999009 WAPE ile −%4,914875 sapmada kaldı.

~~~powershell
$sessionArgs = 0..14 | ForEach-Object { '--numeric-feature'; "session_$_" }
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-invoice-sessions.csv" "$dir/day-seven-session-absolute-adapter.csv" --omit-anchor-feature --absolute @sessionArgs
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-session-absolute-adapter.csv" "$dir/day-seven-invoice-sessions-short-adapter.csv" "$dir/day-seven-targeted-events.csv" "$dir/day-seven-session-absolute-increment.csv"
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-session-absolute-increment.csv" forecast
~~~

## Ürünün kendi geçmişine göre sıra dışı satışlar

Her ürünün son 7, 14 ve 28 günlük ciro ve adedi, her pencerenin öncesindeki 56 günlük satış hızına göre ölçeklendi. Bu hareketin önceki haftalık kesimlere göre yüzdelik sırası, medyandan farkı ve en benzer altı geçmiş hareketi izleyen 21 günlük satışın medyanı hesaplandı. Geçmiş 21 günlük sonuçlar, güncel özellik penceresinden önce tamamen kapanmıştı. Sentetik kontrolde bilinen satış sıçraması üst sırada yer aldı ve kesim sonrasındaki değişiklikler girdileri etkilemedi.

Sepet bilgisi iki eş XGBoost koşusunda da açıkken, yeni özellikler kontrol WAPE'sini %34,180397'den %34,122652'ye düşürdü. Mart–Mayıs seçimi yeni özelliklerin oluşturduğu tahmin farkına %25 ağırlık verdi. Bu fark mevcut kalibre tahmine eklendiğinde aynı 14.418 satırda **%32,978863 WAPE ve −%4,914875 toplam sapma** elde edildi. Önceki en iyi adaya göre 0,020146 puan, ilk referansa göre 3,260865 puan düşüş var. %31,239728 eşiğine 1,739135 puan kaldı. Kontrol ayları önceki deneylerde de kullanıldı.

Kanonik verideki 236.121 müşteri kimliği eksik satır ayrıca incelendi. Aynı tarih ve fatura numarası içinde tek bir bilinen müşteriyle eşleştirilebilen eksik satır bulunmadı. Müşteri eşlemesinden yeni model girdisi çıkmadı.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/day_seven_historical_surprise.py $sales "$dir/product-month-start.csv" "$dir/day-seven-surprise.csv"
$surpriseArgs = 0..17 | ForEach-Object { '--numeric-feature'; "surprise_$_" }
$sessionArgs = 0..14 | ForEach-Object { '--control-feature'; "session_$_" }
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-invoice-sessions.csv" "$dir/day-seven-surprise-adapter.csv" --side-input "$dir/day-seven-surprise.csv" --omit-anchor-feature @sessionArgs @surpriseArgs
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-surprise-adapter.csv" "$dir/day-seven-history-length-increment.csv" "$dir/day-seven-surprise-increment.csv" --selection-column adapter_False_g0.5 --gain 0 --gain 0.25 --gain 0.5 --gain 1
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-surprise-increment.csv" forecast
~~~

## Düzenli büyük alıcıların satış içindeki payı

Müşteri grupları her ayın başında, önceki 180 günün verisiyle belirlendi. En az üç ayrı işlem günü olan müşteriler düzenli alıcı sayıldı. Bunların medyan günlük harcamasında 85. yüzdeliğe ulaşanlar büyük düzenli alıcı grubuna girdi. Diğer düzenli alıcılar ve sınıflandırılamayan satışlar ayrı gruplandı. Her ürünün bu gruplardaki ciro payı ve fatura sayısı ilk yedi gün ile ay başından önceki 28 ve 84 gün için hesaplandı. Alıcı grupları oluşturulurken değerlendirme dışındaki ürünlere ait harcama da hesaba katıldı. Sentetik kontrol, ilk hafta cirosunu ve kesimden sonraki faturalara duyarsızlığı doğruladı.

Sepet ve sıra dışı satış özellikleri iki eş koşuda da açıkken, alıcı gruplarının eklenmesi kontrol WAPE'sini %34,122652'den %34,015463'e düşürdü. Mart–Mayıs seçimi yeni özelliklerin eklediği tahmin farkına %50 ağırlık verdi. Fark önceki kalibre tahmine eklendiğinde aynı 14.418 kontrol satırında **%32,925429 WAPE ve −%4,914875 toplam sapma** elde edildi. Bir önceki adaya göre 0,053434 puan, ilk referansa göre 3,314299 puan düşüş var. %31,239728 hedefine 1,685701 puan kaldı. Bu ölçüm önceki deneylerde de kullanılan tarihsel kontrol aylarına dayanıyor.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
$tierArgs = 0..17 | ForEach-Object { '--numeric-feature'; "buyer_tier_$_" }
$sessionArgs = 0..14 | ForEach-Object { '--control-feature'; "session_$_" }
$surpriseArgs = 0..17 | ForEach-Object { '--control-feature'; "surprise_$_" }
& $py scripts/day_seven_buyer_tiers.py $sales "$dir/product-month-start.csv" "$dir/day-seven-buyer-tiers.csv"
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-invoice-sessions.csv" "$dir/day-seven-buyer-tiers-adapter.csv" --side-input "$dir/day-seven-buyer-tiers.csv" --side-input "$dir/day-seven-surprise.csv" --omit-anchor-feature @sessionArgs @surpriseArgs @tierArgs
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-buyer-tiers-adapter.csv" "$dir/day-seven-surprise-increment.csv" "$dir/day-seven-buyer-tier-increment.csv" --selection-column adapter_False_g0.5 --gain 0 --gain 0.25 --gain 0.5 --gain 1
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-buyer-tier-increment.csv" forecast
~~~

Alıcı grupları iki eş koşuya da verildiğinde, büyük düzenli alıcıların kalan cirosu ile diğer kalan ciroyu ayrı hedefler olarak öğrenmek doğrudan karışımın WAPE'sini %34,015463'ten %34,002333'e düşürdü. Kapanış etiketleri ancak daha sonraki aylarda eğitime girdi. Bu farkın kalibre tahmine %50 ağırlıkla aktarılması WAPE'yi %32,967604'e yükseltti. Diğer denemede büyük alıcı eşiği 95. yüzdeliğe çıkarıldı. Bu eşik seçim döneminde tercih edildi ve kontrolde %32,973088 WAPE verdi. İki adayın toplam sapması −%4,914875. Tarihsel kontrolde en düşük WAPE 85. yüzdelikteki %32,925429 değeri olarak kaldı.

~~~powershell
& $py scripts/day_seven_buyer_tiers.py $sales "$dir/product-month-start.csv" "$dir/day-seven-buyer-tier-labels.csv" --closed-labels
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-buyer-tier-labels.csv" "$dir/day-seven-buyer-tier-components-adapter.csv" --side-input "$dir/day-seven-invoice-sessions.csv" --side-input "$dir/day-seven-surprise.csv" --omit-anchor-feature --split-label closed_large_buyer_revenue @sessionArgs @surpriseArgs @tierArgs
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-buyer-tier-components-adapter.csv" "$dir/day-seven-buyer-tier-increment.csv" "$dir/day-seven-buyer-tier-components-increment.csv" --selection-column adapter_False_g0.5 --gain 0 --gain 0.25 --gain 0.5 --gain 1
& $py scripts/day_seven_buyer_tiers.py $sales "$dir/product-month-start.csv" "$dir/day-seven-buyer-top-five.csv" --large-quantile 0.95
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-invoice-sessions.csv" "$dir/day-seven-buyer-top-five-adapter.csv" --side-input "$dir/day-seven-buyer-top-five.csv" --side-input "$dir/day-seven-surprise.csv" --omit-anchor-feature @sessionArgs @surpriseArgs @tierArgs
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-buyer-tiers-adapter.csv" "$dir/day-seven-buyer-top-five-adapter.csv" "$dir/day-seven-surprise-increment.csv" "$dir/day-seven-buyer-tier-choice.csv" --selection-column adapter_False_g0.5 --gain 0 --gain 0.25 --gain 0.5 --gain 1
~~~

## Aynı ürünü daha önce almış müşterinin ilk hafta durumu

Önceki 12 kapanmış ayın en az ikisinde satış görülen müşteri–ürün çiftleri için üç durum ayrıldı. Müşteri ilk hafta hiç alışveriş yapmadı, başka ürün aldı veya aynı ürünü aldı. Aylık kalan ciro, yeniliğe göre ağırlıklandırıldı ve her durumun ortalaması üç aylık ön ağırlıkla çiftin genel ortalamasına yaklaştırıldı. Ürün bazında, bütün tekrar eden çiftler ve yalnız büyük düzenli alıcılar için ayrı sinyaller üretildi. Sentetik kontrol, başka ürün alımı ile aynı ürün alımını ayırdı. Kesim sonrası faturanın değiştirilmesi sonucu etkilemedi.

Sepet, geçmiş hareket ve alıcı grubu bilgisi iki koşuda da açıkken, yeni durum özelliklerinin eklenmesi doğrudan eş karışımın kontrol WAPE'sini %34,015463'ten %33,964723'e indirdi. Mart–Mayıs seçimi bu düzeltmeye sıfır ağırlık verdi. Kalibre sonuç aynı 14.418 satırda %32,925429 WAPE ve −%4,914875 sapma olarak kaldı.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
$sessionArgs = 0..14 | ForEach-Object { '--control-feature'; "session_$_" }
$surpriseArgs = 0..17 | ForEach-Object { '--control-feature'; "surprise_$_" }
$tierArgs = 0..17 | ForEach-Object { '--control-feature'; "buyer_tier_$_" }
$stateArgs = 0..7 | ForEach-Object { '--numeric-feature'; "buyer_state_$_" }
& $py scripts/day_seven_buyer_product_state.py $sales "$dir/product-month-start.csv" "$dir/day-seven-buyer-product-state.csv"
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-invoice-sessions.csv" "$dir/day-seven-buyer-product-state-adapter.csv" --side-input "$dir/day-seven-surprise.csv" --side-input "$dir/day-seven-buyer-tiers.csv" --side-input "$dir/day-seven-buyer-product-state.csv" --omit-anchor-feature @sessionArgs @surpriseArgs @tierArgs @stateArgs
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-buyer-product-state-adapter.csv" "$dir/day-seven-buyer-tier-increment.csv" "$dir/day-seven-buyer-product-state-increment.csv" --selection-column adapter_False_g0.5 --gain 0 --gain 0.25 --gain 0.5 --gain 1
~~~

## Ham dosyadaki sıfır fiyatlı miktar hareketleri

Özgün çalışma kitabında, 2.403 değerlendirme ürünü için iptal faturasıyla işaretlenmemiş 3.294 sıfır fiyatlı ve miktarı sıfır olmayan kayıt çıkarıldı. Bunların 191'inde miktar düşüşüne hasar, kayıp veya benzeri bir açıklama eşlik ediyordu. Pozitif ve negatif adetler, kayıp açıklamalı adetler ve diğer satır sayıları 7, 28, 84 ve 168 günlük pencerelerde hesaplandı. Bunlar stok hareketine işaret edebilen kayıtlar. Dönem başı stok seviyesi ve stok müsaitliği bu kayıtlardan doğrulanamıyor. Ciro gerçekleşmeleri ve ilk hafta gözlemleri aynı kaldı. Sentetik kontrolde işaretler ve kesim sonrası değişikliklere duyarsızlık doğrulandı.

Eş XGBoost karışımında yeni özellikler %34,020914 WAPE verdi. Özellikler kapalıyken %34,015463 ölçüldü. Tahmin farkının tüm ürünlere aktarımı, kalibre kontrol WAPE'sini %32,925429'dan %32,922652'ye indirdi. Tarihsel kontrolde, son 84 günde hareketi olan 1.540 satırda mutlak hata 2.194,99 GBP azaldı. Diğer satırlarda mutlak hata 2.121,34 GBP arttı. Hareket gözlenen satırlar toplam cironun %15,68'ini taşıdı.

Bu grup farkı hedefli aktarım deneyini yönlendirdi. 28, 84 ve 168 günlük kapsam ve düzeltme ağırlığı Mart–Mayıs ile seçildi. Yalnız son 84 günde hareketi görülen ürünlerde tahmin farkının tam ağırlığı kullanıldı ve aylık toplam yeniden eşitlendi. Aynı 14.418 tarihsel kontrol satırında **%32,878888 WAPE ve −%4,914875 toplam sapma** doğrulandı. İlk referansa göre düşüş 3,360840 puan. %31,239728 eşiğine 1,639160 puan kaldı. Kapsam hipotezi daha önce kullanılmış kontrol aylarından esinlendi. Sonuç tarihsel karşılaştırmadır.

~~~powershell
$env:PYTHONPATH = 'backend'
$stockArgs = 0..15 | ForEach-Object { '--numeric-feature'; "stock_move_$_" }
& $py scripts/day_seven_stock_movements.py data/raw/uci-502.zip "$dir/product-month-start.csv" "$dir/day-seven-stock-movements.csv"
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-invoice-sessions.csv" "$dir/day-seven-stock-movements-adapter.csv" --side-input "$dir/day-seven-surprise.csv" --side-input "$dir/day-seven-buyer-tiers.csv" --side-input "$dir/day-seven-stock-movements.csv" --omit-anchor-feature @sessionArgs @surpriseArgs @tierArgs @stockArgs
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-stock-movements-adapter.csv" "$dir/day-seven-buyer-tier-increment.csv" "$dir/day-seven-stock-movements-increment.csv" --selection-column adapter_False_g0.5 --gain 0 --gain 0.25 --gain 0.5 --gain 1
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-stock-movements-adapter.csv" "$dir/day-seven-buyer-tier-increment.csv" "$dir/day-seven-stock-targeted-increment.csv" --selection-column adapter_False_g0.5 --gain 0 --gain 0.25 --gain 0.5 --gain 1 --eligible-by stock_move_4,stock_move_5 --eligible-by stock_move_8,stock_move_9 --eligible-by stock_move_12,stock_move_13
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-stock-targeted-increment.csv" forecast
~~~

## Miktar hareketi sonrası satış hızı ve iade tutarları

Son 168 günün pozitif miktar, negatif miktar ve kayıp açıklamalı miktar hareketleri ayrı izlendi. Son olayın yaşı, önceki 28 günlük adet hızına göre büyüklüğü ve olaydan sonra kesime kadar gözlenen adet hızı kullanıldı. Aynı gün içi sıralama bilinmediği için olay günü sonraki satış hızına dahil edilmedi. Ayrı bir koşuda ham dosyadan daha önce çıkarılan iptal ve iade tutarları, satış cirosuna oranı ve son kayıt yaşıyla modele verildi. Sıfır fiyatlı kayıtlar ve iadeler pozitif ciro hedefini değiştirmedi. Sentetik kontroller, göreli tutarı ve kesim sonrası değişikliklere duyarsızlığı doğruladı.

| Aynı 14.418 kontrol satırında aday | Kalibre WAPE | Toplam sapma |
|---|---:|---:|
| Önceki hedefli sıfır fiyatlı kayıt düzeltmesi | %32,878888 | −%4,914875 |
| Hareket sonrası satış hızı | %32,895190 | −%4,914875 |
| İptal ve iade oranları | %32,880977 | −%4,914875 |

Hareket sonrası satış hızının eklendiği eş koşuda doğrudan karışım %34,020914'ten %33,974411'e düştü. Mart–Mayıs seçimi düzeltmeyi yalnız son 168 günde hareket görülen ürünlere ve %50 ağırlığa bağladı. İptal ve iade özelliklerinin eş koşusu %33,966871 verdi. Mart–Mayıs seçimi tam ağırlığı tercih etti. Düzeltme yalnız yakın geçmişte parasal tutarı olan iptal veya iadesi görülen ürünlere sınırlandığında seçim 35 günü verdi ve kontrol WAPE'si %32,888923 oldu. Aktarımlar kalibre mevcut adayı geçemedi.

~~~powershell
$controlArgs = @(@('session',14),@('surprise',17),@('buyer_tier',17),@('stock_move',15)) | ForEach-Object {
    $name,$max = $_
    0..$max | ForEach-Object { '--control-feature'; "${name}_$_" }
}
$recoveryArgs = 0..11 | ForEach-Object { '--numeric-feature'; "stock_recovery_$_" }
$returnArgs = 0..12 | ForEach-Object { '--numeric-feature'; "return_pattern_$_" }
& $py scripts/day_seven_stock_movements.py data/raw/uci-502.zip "$dir/product-month-start.csv" "$dir/day-seven-stock-recovery.csv" --sales-path $sales
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-invoice-sessions.csv" "$dir/day-seven-stock-recovery-adapter.csv" --side-input "$dir/day-seven-surprise.csv" --side-input "$dir/day-seven-buyer-tiers.csv" --side-input "$dir/day-seven-stock-recovery.csv" --omit-anchor-feature @controlArgs @recoveryArgs
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-stock-recovery-adapter.csv" "$dir/day-seven-stock-targeted-increment.csv" "$dir/day-seven-stock-recovery-increment.csv" --selection-column adapter_False_g0.5 --gain 0 --gain 0.25 --gain 0.5 --gain 1 --eligible-by stock_move_8,stock_move_9 --eligible-by stock_move_12,stock_move_13
& $py scripts/day_seven_return_patterns.py $sales "$dir/online-retail-product-returns.csv" "$dir/product-month-start.csv" "$dir/day-seven-return-patterns.csv"
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-invoice-sessions.csv" "$dir/day-seven-return-patterns-adapter.csv" --side-input "$dir/day-seven-surprise.csv" --side-input "$dir/day-seven-buyer-tiers.csv" --side-input "$dir/day-seven-stock-movements.csv" --side-input "$dir/day-seven-return-patterns.csv" --omit-anchor-feature @controlArgs @returnArgs
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-return-patterns-adapter.csv" "$dir/day-seven-stock-targeted-increment.csv" "$dir/day-seven-return-patterns-increment.csv" --selection-column adapter_False_g0.5 --gain 0 --gain 0.25 --gain 0.5 --gain 1
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-return-patterns-adapter.csv" "$dir/day-seven-stock-targeted-increment.csv" "$dir/day-seven-return-patterns-targeted.csv" --selection-column adapter_False_g0.5 --gain 0 --gain 0.25 --gain 0.5 --gain 1 --eligible-by return_pattern_1 --eligible-by return_pattern_1,return_pattern_4 --eligible-by return_pattern_1,return_pattern_7
~~~

## İptalden sonra aynı özellikte yeni fatura

Ham çalışma kitabındaki 11.528 iptal satırı, aynı müşteri, ürün, adet ve birim fiyattaki pozitif fatura satırlarıyla karşılaştırıldı. Eşleşme için pozitif satırın iptalden sonraki bir günde ve 28 gün içinde kaydedilmesi gerekti. Pozitif satır en fazla bir kez, en eski uygun iptal için kullanıldı. Eşleşme gerçek bir yeniden kesim bağlantısı olduğunu kanıtlamıyor. Kesimde henüz eşleşmemiş satırların sayısı, tutarı ve geçmişte tamamlanmış 28 günlük takiplerden hesaplanan olası eşleşme tutarı kullanıldı. Sentetik kontrolde gelecekteki bir eşleşmenin yerini değiştirmek kesim girdilerini etkilemedi.

Önceki 28 günde henüz eşleşmemiş iptal bulunan 1.165 kontrol satırı, pozitif gerçekleşen cironun %41,28'ini kapsadı. Bu satırlardaki iptallerin kayıtlı tutarı 128.236,64 GBP. Geçmiş eşleşme oranı ve kalan ay süresiyle tahmin edilen yeni fatura tutarı 1.532,19 GBP. Bu ölçü, aynı özellikteki yeni faturaları kapsayan deneysel tahmindir. Bekleyen sipariş kaydı veya ciro gerçekleşmesi olarak kullanılmadı.

Eş XGBoost karışımının WAPE'si %34,020914'ten %33,990720'ye indi. Mart–Mayıs seçimi düzeltmeyi son yedi günde eşleşmemiş iptali olan ürünlerle sınırladı. Aynı 14.418 tarihsel kontrol satırındaki sonuç %32,900241 WAPE ve −%4,914875 sapma. Önceki %32,878888 adayı en düşük tarihsel skoru korudu.

~~~powershell
& $py scripts/day_seven_cancel_reissues.py data/raw/uci-502.zip $sales "$dir/product-month-start.csv" "$dir/day-seven-cancel-reissues.csv"
$reissueArgs = 0..5 | ForEach-Object { '--numeric-feature'; "cancel_reissue_$_" }
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-invoice-sessions.csv" "$dir/day-seven-cancel-reissues-adapter.csv" --side-input "$dir/day-seven-surprise.csv" --side-input "$dir/day-seven-buyer-tiers.csv" --side-input "$dir/day-seven-stock-movements.csv" --side-input "$dir/day-seven-cancel-reissues.csv" --omit-anchor-feature @controlArgs @reissueArgs
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-cancel-reissues-adapter.csv" "$dir/day-seven-stock-targeted-increment.csv" "$dir/day-seven-cancel-reissues-increment.csv" --selection-column adapter_False_g0.5 --gain 0 --gain 0.25 --gain 0.5 --gain 1 --eligible-by cancel_reissue_0 --eligible-by cancel_reissue_3
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-cancel-reissues-increment.csv" forecast
~~~

## Dört ürün düzeltmesinin ortak eğitimi

Sepet, sıra dışı satış, alıcı grubu ve sıfır fiyatlı miktar hareketi farkları aynı tahminde bir araya getirildi. Önceki sabit ağırlıklar kullanıldığında tahminler kontrolün her satırında mevcut adayla eşleşti. Mart–Nisan hata verisiyle ortak ağırlıklar ve ciro tahmininde en yüksek %20'lik ürünler için ayrı ağırlıklar öğrenildi. Mayıs, düzenlileştirme düzeyini ve ortak ağırlıkları seçti. Seçim modeli Mayıs WAPE'sini %34,455810'dan %33,976684'e indirdi.

Mart–Mayıs ile yeniden öğrenilen ortak ağırlıklar sırasıyla 1,956340, 1,228342, 0,974555 ve 2,0 oldu. Aynı 14.418 tarihsel kontrol satırında WAPE %32,892788 ve toplam sapma −%4,914875. Sabit ağırlıkların %32,878888 skoru daha düşüktü. İlk hafta cirosu ve aylık toplam her adımda korundu.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/day_seven_joint_increments.py $dir "$dir/day-seven-targeted-events.csv" "$dir/day-seven-stock-targeted-increment.csv" "$dir/day-seven-joint-increments.csv"
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-joint-increments.csv" forecast
~~~

## Kapanmış haftalarla toplam ciro tahmini

Aynı ürünlerin portföy toplamı, geçmişte kapanmış 21 ve 24 günlük pencerelerden öğrenildi. Özellikler son 7, 14 ve 28 günün ciro hızı, yıllık mevsim ve mevcutsa bir yıl önceki benzer kesimdi. Modelin geçmişteki iki toplam tahmini arasındaki olağan oranı çıkardığı sürüm de denendi. Sentetik kontrolde kesim sonrasındaki cironun değiştirilmesi tahmini etkilemedi. Aylık düzeltme kalan toplamın %8'iyle sınırlandı ve her ürüne aynı oranda uygulandı.

Mart–Mayıs için kalibre tahminin ürün düzeyindeki karşılığı bulunmadığından, kapanmış aylardan yeniden hesaplanan toplam ve özgün ürün payları seçim referansı oldu. Bu referansın sapması −%6,397343. Toplam değişikliği her iki sürümde de seçimin WAPE'sini düşürdü ve eksik tahmini artırdı. En düşük WAPE'ye sahip pozitif ağırlıklar sapmayı mutlak olarak %9'un üzerine çıkardı. Seçim sıfır düzeltme yaptı. Tarihsel kontrol sonucu %32,878888 WAPE ve −%4,914875 sapmada kaldı.

~~~powershell
& $py scripts/day_seven_remaining_total.py $sales "$dir/product-month-start.csv" "$dir/day-seven-stock-targeted-increment.csv" "$dir/day-seven-remaining-total.csv"
& $py scripts/day_seven_remaining_total.py $sales "$dir/product-month-start.csv" "$dir/day-seven-stock-targeted-increment.csv" "$dir/day-seven-remaining-total-relative.csv" --relative
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-remaining-total-relative.csv" forecast
~~~

Mevcut en iyi adayın ürün dağılımı sabitken, kontrol aylarının gerçekleşmeleri görüldükten sonra her aya en elverişli toplam ölçeği verildi. ±%5 toplam sapmayla alt sınır **%32,316783 WAPE** oldu. Sapma kısıtı kaldırılınca %31,710271 WAPE ve −%11,972173 sapma elde edildi. Bu hesap iki durumda da %31,239728 eşiğine ulaşmadı. Sonradan öğrenilen gerçekleşmeler kullanıldığı için sayılar tahmin performansı yerine toplam düzeltmesinin kapsamını gösteriyor.

~~~powershell
& $py scripts/day_seven_month_scale_bound.py "$dir/day-seven-stock-targeted-increment.csv" forecast
~~~

## Aynı girdilerle CatBoost karşılaştırması

Sepet, sıra dışı satış ve alıcı grubu özelliklerini kullanan aynı geçmiş panellerinde XGBoost ve CatBoost karşılaştırıldı. Her ailenin eş koşusunda sıfır fiyatlı miktar hareketleri açılıp kapatıldı. Doğrudan eş karışımın tarihsel WAPE'si XGBoost'ta sırasıyla %34,015463 ve %34,020914, CatBoost'ta %33,720361 ve %33,772650 oldu.

CatBoost'un miktar hareketi farkı, Mart–Mayıs seçiminin belirlediği 168 günlük kapsamla eklenince kalibre kontrol WAPE'si %32,897816 oldu. İki aile arasında miktar hareketi düzeltmesi seçildiğinde önceki 84 günlük XGBoost düzeltmesi korundu. İki ailenin aynı temel girdilerden ürettiği tahmin farkının doğrudan aktarımı %33,022552 verdi. Üç adayın da toplam sapması −%4,914875 ve en düşük tarihsel WAPE %32,878888 olarak kaldı.

~~~powershell
$env:PYTHONPATH = (Resolve-Path "$dir/catboost-python").Path
$stockArgs = 0..15 | ForEach-Object { '--numeric-feature'; "stock_move_$_" }
$controlArgs = @(@('session',14),@('surprise',17),@('buyer_tier',17)) | ForEach-Object {
    $name,$max = $_
    0..$max | ForEach-Object { '--control-feature'; "${name}_$_" }
}
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-invoice-sessions.csv" "$dir/day-seven-catboost-stock-adapter.csv" --side-input "$dir/day-seven-surprise.csv" --side-input "$dir/day-seven-buyer-tiers.csv" --side-input "$dir/day-seven-stock-movements.csv" --omit-anchor-feature --catboost @controlArgs @stockArgs
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-catboost-stock-adapter.csv" "$dir/day-seven-stock-targeted-increment.csv" "$dir/day-seven-catboost-stock-increment.csv" --selection-column adapter_False_g0.5 --gain 0 --gain 0.25 --gain 0.5 --gain 1 --eligible-by stock_move_8,stock_move_9 --eligible-by stock_move_12,stock_move_13
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-catboost-stock-adapter.csv" "$dir/day-seven-stock-targeted-increment.csv" "$dir/day-seven-catboost-family-increment.csv" --matched-control "$dir/day-seven-stock-movements-adapter.csv" --selection-column adapter_False_g0.5 --gain 0 --gain 0.25 --gain 0.5 --gain 1
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-stock-movements-adapter.csv" "$dir/day-seven-catboost-stock-adapter.csv" "$dir/day-seven-buyer-tier-increment.csv" "$dir/day-seven-stock-family-choice.csv" --selection-column adapter_False_g0.5 --gain 0 --gain 0.25 --gain 0.5 --gain 1 --eligible-by stock_move_8,stock_move_9 --eligible-by stock_move_12,stock_move_13
~~~

## Güncel girdilerle kalan ciro dağılımı

Sepet, sıra dışı satış, alıcı grubu ve sıfır fiyatlı miktar hareketi özellikleriyle sekiz koşullu kantil öğrenildi. Eğitim hedefi olarak doğrudan kalan ciro ve önceki ürün tahmininin hatası ayrı denendi. Aylık toplamı sağlayan ortak kantil ve aylık toplama ölçeklenen medyan karşılaştırıldı. İkinci deney, kantil gerçekleşme oranını önceki kapanmış aylarla yeniden kalibre etti. Bu oran, kalan ciro tahmininde en yüksek %20'lik ürünlerle diğer ürünler için ayrı öğrenildi. Üçüncü deney, tahmin değişikliğini yalnız yüksek hacimli ürünlerden oluşan grupta yaptı ve grubun kendi toplamını korudu. Sentetik kontrolde tahminlerin sıralaması, pozitifliği ve toplamları doğrulandı.

Mart–Mayıs seçimi üç deneyde de doğrudan ciro medyanını ve %25 ağırlığı tercih etti. Tarihsel kontrol WAPE'si sırasıyla %33,194868, %33,284367 ve %33,219334 oldu. Her tahmin aynı 14.418 satırda −%4,914875 toplam sapma verdi. Mevcut %32,878888 adayının yerini almadılar.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/day_seven_enriched_quantiles.py $dir $sales "$dir/day-seven-stock-targeted-increment.csv" "$dir/day-seven-enriched-quantiles.csv"
& $py scripts/day_seven_enriched_quantiles.py $dir $sales "$dir/day-seven-stock-targeted-increment.csv" "$dir/day-seven-enriched-quantiles-calibrated.csv" --calibrate-levels
& $py scripts/day_seven_enriched_quantiles.py $dir $sales "$dir/day-seven-stock-targeted-increment.csv" "$dir/day-seven-enriched-quantiles-top.csv" --calibrate-levels --high-volume-only
~~~

## Aynı girdilerle ciro ve fiyatı sabitlenmiş adet eğitimi

Güncel sepet, geçmiş hareket, alıcı ve miktar özellikleriyle iki eş koşu kuruldu. Birinde kalan gerçekleşmiş GBP cirosu kullanıldı. Diğerinde kapanmış ayın kalan adedi, aynı ürünün o ayın yedinci gününe kadar bilinen 84 günlük ortalama fiyatıyla değerlendi. Kalan günlerdeki fiyatlar bu etikete girmedi. Model girdileri, eğitim sırası ve ağaç ayarları eşti. Ayrıca iki hedef altında, müşteri ve sipariş büyüklüğüyle eşleştirilmiş fiyat özellikleri ayrı sınandı. Desteksiz fiyat eşleşmeleri için ayrı eksiklik göstergeleri eklendi.

| Doğrudan eş karışım | Kontrol WAPE |
|---|---:|
| Ciro hedefi, fiyat özellikleri kapalı | %34,020914 |
| Ciro hedefi, fiyat özellikleri açık | %34,055771 |
| Sabit fiyatlı adet hedefi, fiyat özellikleri kapalı | %33,758488 |
| Sabit fiyatlı adet hedefi, fiyat özellikleri açık | %33,927320 |

Eşleştirilmiş fiyat özelliklerinin farkı, kalibre tahmine aktarıldığında ciro koşusunda %32,884029 ve adet koşusunda %33,024098 WAPE ölçüldü. Eğitim hedefini değiştirmenin etkisi, fiyat özellikleri iki koşuda da kapalıyken ayrıca ölçüldü. Mart–Mayıs seçimi bu farkın %25'ini mevcut tahmine ekledi. Aynı 14.418 tarihsel kontrol satırında **%32,842238 WAPE ve −%4,914875 toplam sapma** doğrulandı. Bir önceki en iyi adaya göre 0,036650 puan, ilk referansa göre 3,397490 puan düşüş var. %31,239728 eşiğine 1,602510 puan kaldı. Kontrol ayları önceki deneylerde de kullanıldı.

~~~powershell
$priceArgs = 0..17 | ForEach-Object { '--numeric-feature'; "matched_price_$_" }
$controlArgs = @(@('session',14),@('surprise',17),@('buyer_tier',17),@('stock_move',15)) | ForEach-Object {
    $name,$max = $_
    0..$max | ForEach-Object { '--control-feature'; "${name}_$_" }
}
& $py scripts/day_seven_matched_price.py $sales "$dir/product-month-start.csv" "$dir/day-seven-matched-price-features.csv" --features-only
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-invoice-sessions.csv" "$dir/day-seven-market-price-adapter.csv" --side-input "$dir/day-seven-surprise.csv" --side-input "$dir/day-seven-buyer-tiers.csv" --side-input "$dir/day-seven-stock-movements.csv" --side-input "$dir/day-seven-matched-price-features.csv" --omit-anchor-feature @controlArgs @priceArgs
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-invoice-sessions.csv" "$dir/day-seven-market-price-quantity-adapter.csv" --side-input "$dir/day-seven-surprise.csv" --side-input "$dir/day-seven-buyer-tiers.csv" --side-input "$dir/day-seven-stock-movements.csv" --side-input "$dir/day-seven-matched-price-features.csv" --omit-anchor-feature --fixed-price-target @controlArgs @priceArgs
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-market-price-quantity-adapter.csv" "$dir/day-seven-stock-targeted-increment.csv" "$dir/day-seven-fixed-price-target-transfer.csv" --matched-control "$dir/day-seven-market-price-adapter.csv" --selection-column adapter_False_g0.5 --gain 0 --gain 0.25 --gain 0.5 --gain 1
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-fixed-price-target-transfer.csv" forecast
~~~

## Ayrı adet ve birim fiyat tahminleri

Kalan adet, son 84 günün adet yoğunluğuna göre ölçeklenerek ayrı öğrenildi. Birim fiyat için kapanmış aylardaki gerçekleşmiş ortalama fiyat ile o ayın yedinci gününde bilinen tipik fiyat arasındaki değişim öğrenildi. Model, alışveriş bileşimi ve geçmiş fiyat eşleşmelerini kullandı. Fiyat tahminleri, birim fiyatı sabit tutan ve tahmin edilen değişimin yarısını veya tamamını uygulayan sürümler olarak karşılaştırıldı. Veri olmadığında fiyat için önceki daha uzun geçmiş kullanıldı. Sentetik kontrolde daha sonra eklenen ciro ve adetler yedinci gün fiyat girdilerini değiştirmedi.

Doğrudan karışımın kontrol WAPE'si sabit fiyatla %33,807425, yarım fiyat değişimiyle %33,799777 ve tam değişimle %33,802914 oldu. Mart–Mayıs seçimi, sabit fiyatlı ayrı adet modelinin farkına %50 ağırlık verdi. Aktarım aynı 14.418 tarihsel kontrol satırında %32,868942 WAPE ve −%4,914875 sapma sağladı. Satış olasılığı ve pozitif adedi ayrı modelleyen koşuda fiyatı sabit tutan doğrudan karışım %33,600637 WAPE verdi. Mart–Mayıs seçimi bu düzeltmeyi kabul etmedi. Mevcut kalibre tahminin WAPE'si %32,842238 olarak kaldı.

Tanısal hesapta, mevcut ürün tahminleri 84 günlük fiyatla tahmin edilen adet olarak yorumlandı. Gerçekleşmiş birim fiyat oranı bu tahminlere %25, %50 ve tam ağırlıkla uygulandı ve aylık toplam korundu. WAPE sırasıyla %33,094620, %33,709959 ve %35,978776 oldu. Oran ancak kesim sonrasındaki satışlardan hesaplanabildiği için bu sonuçlar yayın veya yedinci gün performansı sayılmaz. Bu ölçüm yalnız denenen fiyat aktarımı biçimini kapsar.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
& $py scripts/day_seven_quantity_and_price.py $dir $sales "$dir/day-seven-fixed-price-target-transfer.csv" "$dir/day-seven-quantity-and-price.csv"
& $py scripts/day_seven_quantity_and_price.py $dir $sales "$dir/day-seven-fixed-price-target-transfer.csv" "$dir/day-seven-quantity-hurdle-price.csv" --hurdle
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-quantity-and-price.csv" forecast
~~~

## Sabit fiyatlı adet hedefinde CatBoost

CatBoost ve XGBoost aynı girdiler, aynı kapanmış aylar ve aynı sabit fiyatlı adet etiketiyle karşılaştırıldı. Eşleştirilmiş fiyat bilgisi kapalıyken doğrudan eş karışım WAPE'si XGBoost'ta %33,758488, CatBoost'ta %33,405369 oldu. CatBoost'a eşleştirilmiş fiyat özellikleri eklendiğinde WAPE %33,591404'e çıktı.

Mart–Mayıs seçimi, fiyat özellikleri kapalı iki model arasındaki farkı tam ağırlıkla önceki kalibre tahmine ekledi. Aynı 14.418 tarihsel kontrol satırında **%32,779714 WAPE ve −%4,914875 toplam sapma** elde edildi. Önceki en iyi adaya göre 0,062524 puan, ilk referansa göre 3,460014 puan düşüş var. %31,239728 hedefiyle fark 1,539986 puan. Kontrol ayları önceki deneylerde de kullanıldı.

~~~powershell
$env:PYTHONPATH = (Resolve-Path "$dir/catboost-python").Path
$priceArgs = 0..17 | ForEach-Object { '--numeric-feature'; "matched_price_$_" }
$controlArgs = @(@('session',14),@('surprise',17),@('buyer_tier',17),@('stock_move',15)) | ForEach-Object {
    $name,$max = $_
    0..$max | ForEach-Object { '--control-feature'; "${name}_$_" }
}
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-invoice-sessions.csv" "$dir/day-seven-catboost-fixed-price-adapter.csv" --side-input "$dir/day-seven-surprise.csv" --side-input "$dir/day-seven-buyer-tiers.csv" --side-input "$dir/day-seven-stock-movements.csv" --side-input "$dir/day-seven-matched-price-features.csv" --omit-anchor-feature --catboost --fixed-price-target @controlArgs @priceArgs
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-catboost-fixed-price-adapter.csv" "$dir/day-seven-fixed-price-target-transfer.csv" "$dir/day-seven-catboost-fixed-price-increment.csv" --matched-control "$dir/day-seven-market-price-quantity-adapter.csv" --selection-column adapter_False_g0.5 --gain 0 --gain 0.25 --gain 0.5 --gain 1
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-catboost-fixed-price-increment.csv" forecast
~~~

Üç aylık yarı ömürle yakın örneklere ağırlık vermek, fiyat özellikleri kapalı doğrudan CatBoost karışımının kontrol WAPE'sini %33,331339'a indirdi. Mart–Mayıs seçimi eşit ağırlıklı eğitimden gelen tahmine göre oluşan farkın %25'ini aktardı. Kalibre kontrol WAPE'si %32,796873 ve toplam sapması −%4,914875 oldu. Bu aktarım, eşit eğitim ağırlıklı %32,779714 adayının kontrol skorunu geçmedi.

~~~powershell
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-invoice-sessions.csv" "$dir/day-seven-catboost-fixed-price-recent-adapter.csv" --side-input "$dir/day-seven-surprise.csv" --side-input "$dir/day-seven-buyer-tiers.csv" --side-input "$dir/day-seven-stock-movements.csv" --side-input "$dir/day-seven-matched-price-features.csv" --omit-anchor-feature --catboost --fixed-price-target --half-life 3 @controlArgs @priceArgs
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-catboost-fixed-price-recent-adapter.csv" "$dir/day-seven-catboost-fixed-price-increment.csv" "$dir/day-seven-catboost-fixed-price-recent-increment.csv" --matched-control "$dir/day-seven-catboost-fixed-price-adapter.csv" --selection-column adapter_False_g0.5 --gain 0 --gain 0.25 --gain 0.5 --gain 1
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-catboost-fixed-price-recent-increment.csv" forecast
~~~

## Sabit fiyatlı CatBoost için altı ek eğitim ayı

Haziran–Kasım 2010'dan aynı ürünlere ait 14.418 eğitim satırı eklendi. Her satırda ilk hafta cirosu, kapanmış ay etiketi ve o kesimdeki sepet, sıra dışı satış, alıcı grubu, miktar hareketi ve fiyat özellikleri yeniden üretildi. Ek aylar için tahmin ve referans tahmin sütunları boş bırakıldı. Bu aylar puanlamaya girmedi. Aralık 2010 ve sonrasında yeni ve eski özellik tablolarının değerleri karşılaştırıldı ve eşleşti. Bütün kaynak tablolar her ay aynı 2.403 ürünü taşıdı.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
@'
from pathlib import Path
import pandas as pd

directory = Path('artifacts/evaluations')
source = pd.read_csv(directory / 'day-seven-invoice-sessions-expanded.csv', dtype={'product': str})
rows = source.loc[source.month.ge('2010-06')].copy()
rows['observed_days'] = 7
rows.to_csv(directory / 'day-seven-sessions-training-june.csv', index=False, mode='x')
'@ | & $py -
$train = "$dir/day-seven-sessions-training-june.csv"
$env:PYTHONPATH = 'backend'
& $py scripts/day_seven_historical_surprise.py $sales $train "$dir/day-seven-surprise-training-june.csv"
& $py scripts/day_seven_buyer_tiers.py $sales $train "$dir/day-seven-buyers-training-june.csv"
& $py scripts/day_seven_matched_price.py $sales $train "$dir/day-seven-prices-training-june.csv" --features-only
& $py scripts/day_seven_stock_movements.py data/raw/uci-502.zip $train "$dir/day-seven-stock-training-june.csv"
~~~

Ayrı bir deneyde kısa eğitim geçmişi korundu ve ürün kodu CatBoost'a kategorik girdi olarak eklendi. Eşleştirilmiş fiyat özellikleri kapalı doğrudan karışımda kontrol WAPE'si %33,405369'dan %33,361179'a indi. Mart–Mayıs seçimi bu farkın dörtte birini kalibre tahmine ekledi. Aynı 14.418 satırda WAPE %32,795790 ve toplam sapma −%4,914875 oldu. Önceki %32,779714 skoruna göre ek kazanç ölçülmedi.

~~~powershell
$env:PYTHONPATH = (Resolve-Path "$dir/catboost-python").Path
& $py scripts/day_seven_forecast_adapter.py $sales "$dir/day-seven-invoice-sessions.csv" "$dir/day-seven-catboost-sku-quantity-adapter.csv" --side-input "$dir/day-seven-surprise.csv" --side-input "$dir/day-seven-buyer-tiers.csv" --side-input "$dir/day-seven-stock-movements.csv" --side-input "$dir/day-seven-matched-price-features.csv" --omit-anchor-feature --catboost --catboost-sku --fixed-price-target @controlArgs @priceArgs
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-catboost-sku-quantity-adapter.csv" "$dir/day-seven-catboost-fixed-price-increment.csv" "$dir/day-seven-catboost-sku-quantity-increment.csv" --matched-control "$dir/day-seven-catboost-fixed-price-adapter.csv" --selection-column adapter_False_g0.5 --gain 0 --gain 0.25 --gain 0.5 --gain 1
~~~

Uzun geçmiş, eğitim örneklerine eşit ağırlık verildiğinde fiyat özellikleri kapalı doğrudan karışımda %33,696155 WAPE verdi. Üç aylık yarı ömürle %33,615419 ölçüldü. Bu iki tahminin kısa geçmişli tahmine göre tam farkını aktarmak sırasıyla %33,121673 ve %33,208734 kalibre kontrol WAPE'si verdi. Mart–Mayıs seçimi tam farkı tercih etse de iki aktarım da %32,779714 tarihsel adayı geçemedi.

Fiyat özelliklerinin katkısı, uzun geçmişli her modelin fiyat özellikleri kapalı eşiyle ayrı karşılaştırıldı. Yakın aylara ağırlık verilen koşuda fiyat özellikleri açık doğrudan karışım %33,338905 kontrol WAPE'si verdi. Yalnız fiyat farkı mevcut kalibre tahmine eklendiğinde eşit ağırlıklı ve yakın ağırlıklı koşular sırasıyla %32,755137 ve %32,661426 oldu. Bir sonraki Mart–Mayıs seçimi, düzeltmeyi ilk haftada aynı ürün ve benzer sipariş adediyle en az bir fiyat eşleşmesi kurulabilen satırlarla sınırladı. Kontrolde bu koşul 6.060 satırı ve gerçekleşen cironun %95,39'unu kapsadı.

Hedefli sürüm aynı 14.418 tarihsel kontrol satırında **%32,647736 WAPE ve −%4,914875 toplam sapma** verdi. Önceki en iyi sonuca göre 0,131978 puan, ilk referansa göre 3,591992 puan düşüş var. %31,239728 eşiğine 1,408008 puan kaldı. Kontrol ayları önceki deneylerde de kullanıldı.

~~~powershell
$env:PYTHONPATH = (Resolve-Path "$dir/catboost-python").Path
$longArgs = @('--side-input', "$dir/day-seven-surprise-training-june.csv", '--side-input', "$dir/day-seven-buyers-training-june.csv", '--side-input', "$dir/day-seven-stock-training-june.csv", '--side-input', "$dir/day-seven-prices-training-june.csv", '--omit-anchor-feature', '--catboost', '--fixed-price-target')
& $py scripts/day_seven_forecast_adapter.py $sales $train "$dir/day-seven-catboost-quantity-long-adapter.csv" @longArgs @controlArgs @priceArgs
& $py scripts/day_seven_forecast_adapter.py $sales $train "$dir/day-seven-catboost-quantity-long-recent-adapter.csv" @longArgs --half-life 3 @controlArgs @priceArgs
foreach ($kind in ('long', 'long-recent')) {
    & $py scripts/day_seven_forecast_increment.py "$dir/day-seven-catboost-quantity-$kind-adapter.csv" "$dir/day-seven-catboost-fixed-price-increment.csv" "$dir/day-seven-catboost-quantity-$kind-increment.csv" --matched-control "$dir/day-seven-catboost-fixed-price-adapter.csv" --selection-column adapter_False_g0.5 --gain 0 --gain 0.25 --gain 0.5 --gain 1
    & $py scripts/day_seven_forecast_increment.py "$dir/day-seven-catboost-quantity-$kind-adapter.csv" "$dir/day-seven-catboost-fixed-price-increment.csv" "$dir/day-seven-catboost-price-signals-$kind.csv" --selection-start 2011-03 --selection-column adapter_False_g0.5 --gain 0 --gain 0.25 --gain 0.5 --gain 1
}
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-catboost-quantity-long-recent-adapter.csv" "$dir/day-seven-catboost-fixed-price-increment.csv" "$dir/day-seven-catboost-price-signals-supported.csv" --selection-start 2011-03 --selection-column adapter_False_g0.5 --gain 0 --gain 0.25 --gain 0.5 --gain 1 --eligible-by matched_price_1 --eligible-by matched_price_4 --eligible-by matched_price_4,matched_price_10
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-catboost-price-signals-supported.csv" forecast
~~~

## Alıcı grupları içinde fiyat karşılaştırması

İlk haftanın birim fiyatı, önceki 84 günde aynı ürün, benzer sipariş büyüklüğü ve aynı alıcı grubuyla oluşan medyan fiyatla karşılaştırıldı. Grup fiyatı için en az üç satış satırı istendi. Bu destek yoksa aynı ürün ve sipariş büyüklüğündeki genel fiyat kullanıldı. Her alıcı grubu için adet ağırlıklı fiyat farkı, düşük ve yüksek fiyatlı adet payı, grup fiyatıyla eşleşen adet payı ve fiyat değişikliği görülen farklı alıcı sayısı hesaplandı. Alıcısı bilinmeyen satırlarda sayım fatura numarasına dayandı. Sentetik kontrolde aynı alıcıya ait iki fatura bir alıcı olarak sayıldı ve kesim sonrası değişiklikler girdileri etkilemedi.

Yeni özelliklerin eklendiği doğrudan CatBoost karışımı %33,395063 kontrol WAPE'si verdi. Eş kontrol %33,338905 verdi. İlk haftada genel fiyat eşleşmesi olan ürünlere düzeltme uygulanması seçildiğinde Mart–Mayıs sıfır ağırlık tercih etti. Ayrı deneyde ürün kapsamı, fiyat hareketi gözlenen alıcı gruplarıyla sınırlandı. Mart–Mayıs seçimi, büyük düzenli alıcılarda mutlak log fiyat farkı 0,05'i aşan en az bir eşleşme bulunan ürünleri seçti. Bu kapsam, 234 kontrol satırını ve gerçekleşen cironun %14,33'ünü içerdi.

Hedefli sürüm aynı 14.418 tarihsel kontrol satırında **%32,613054 WAPE ve −%4,914875 toplam sapma** verdi. Bir önceki adaya göre 0,034682 puan, ilk referansa göre 3,626674 puan düşüş var. %31,239728 eşiğine 1,373326 puan kaldı. Kontrol ayları önceki deneylerde de kullanıldı.

Sabit fiyatlı adet hedefinde fiyat penceresi 84 günden 28 güne indirildi. Son 28 gün satış içermediğinde 84 günlük fiyat korundu. Bu değişiklik fiyat özellikleri açık doğrudan karışımın kontrol WAPE'sini %33,338905'ten %33,334630'a indirdi. Mart–Mayıs seçimi, eğitim penceresi değişikliğinin doğrudan aktarımına sıfır ağırlık verdi. Bu modelde fiyat özelliklerinin kendi eş farkı aktarıldığında %32,763483 kontrol WAPE'si ölçüldü. Alıcı grubuna göre hedefli düzeltme daha düşük hata verdi.

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
$train = "$dir/day-seven-sessions-training-june.csv"
$env:PYTHONPATH = (Resolve-Path "$dir/catboost-python").Path
$standard = @(@('session',14),@('surprise',17),@('buyer_tier',17),@('stock_move',15)) | ForEach-Object {
    $name,$max = $_
    0..$max | ForEach-Object { '--control-feature'; "${name}_$_" }
}
$priorPrice = 0..17 | ForEach-Object { '--control-feature'; "matched_price_$_" }
$optionalPrice = 0..17 | ForEach-Object { '--numeric-feature'; "matched_price_$_" }
$tierPrice = 0..14 | ForEach-Object { '--numeric-feature'; "tier_price_$_" }
$inputs = @('--side-input', "$dir/day-seven-surprise-training-june.csv", '--side-input', "$dir/day-seven-buyers-training-june.csv", '--side-input', "$dir/day-seven-stock-training-june.csv", '--side-input', "$dir/day-seven-prices-training-june.csv", '--omit-anchor-feature', '--catboost', '--fixed-price-target', '--half-life', '3')
$selection = @('--selection-start', '2011-03', '--selection-column', 'adapter_False_g0.5', '--gain', '0', '--gain', '0.25', '--gain', '0.5', '--gain', '1')
& $py scripts/day_seven_tier_prices.py $sales $train "$dir/day-seven-tier-prices.csv"
& $py scripts/day_seven_forecast_adapter.py $sales $train "$dir/day-seven-tier-price-adapter.csv" @inputs --side-input "$dir/day-seven-tier-prices.csv" @standard @priorPrice @tierPrice
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-tier-price-adapter.csv" "$dir/day-seven-catboost-price-signals-supported.csv" "$dir/day-seven-tier-price-increment.csv" @selection --eligible-by matched_price_1
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-tier-price-adapter.csv" "$dir/day-seven-catboost-price-signals-supported.csv" "$dir/day-seven-tier-price-changes-increment.csv" @selection --eligible-by tier_price_4,tier_price_9,tier_price_14 --eligible-by tier_price_4,tier_price_9 --eligible-by tier_price_4
& $py scripts/day_seven_forecast_adapter.py $sales $train "$dir/day-seven-catboost-price28-adapter.csv" @inputs --price-days 28 @standard @optionalPrice
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-catboost-price28-adapter.csv" "$dir/day-seven-catboost-price-signals-supported.csv" "$dir/day-seven-catboost-price28-increment.csv" --matched-control "$dir/day-seven-catboost-quantity-long-recent-adapter.csv" --compare-column adapter_True_g0.5 @selection --eligible-by matched_price_1
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-catboost-price28-adapter.csv" "$dir/day-seven-catboost-fixed-price-increment.csv" "$dir/day-seven-price28-optional-signals.csv" @selection --eligible-by matched_price_1 --eligible-by matched_price_4 --eligible-by matched_price_2
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-tier-price-changes-increment.csv" forecast
~~~

## CatBoost kayıp fonksiyonu ve duraklatma kaydı

25 Kasım 2026. Haziran 2010'dan başlayan eğitim, üç aylık yarı ömür, 84 günlük fiyat etiketi ve eşleştirilmiş fiyat özellikleri sabit tutuldu. Log ölçeğinde Huber kaybı (`delta=0.4`) ve doğrudan ölçeklenmiş pozitif etikette Tweedie (`variance_power=1.4`) çalıştı. Her kayıp önceki eş modelle aynı fiyat özellikleri açıkken kıyaslandı. Mart–Mayıs seçimi Huber farkına %50 ağırlık verdi ve kapsamı ilk haftada fiyat eşleşmesi görülen ürünlerle sınırladı. Tweedie için sıfır ağırlık seçildi.

En iyi tamamlanmış aday **%32,4960154063 WAPE ve −%4,9148752203 toplam sapma** verdi. Doğrulayıcı aynı 2.403 ürünü, 14.418 tarihsel ürün-ay satırını, ilk hafta cirosunu ve gerçekleşmeleri eşleştirdi. İlk referansa göre 3,7437128146 puan düşüş var. %31,2397282209 eşiğine 1,2562871854 puan kaldı. Haziran–Kasım 2011 kontrolü önceki deneylerde de kullanıldı.

| Kayıt | Yerel sonuç |
|---|---|
| En iyi tahmin | `artifacts/evaluations/day-seven-catboost-huber-increment.csv` |
| SHA-256 | `0DC85C51F3AD42FCB699EC9BFC6AA3111D47CBE4F078E3A52A0DA030A73B91F7` |
| Tweedie, seçim sonrası | %32,6130541487 WAPE |
| Karekökte RMSE | Kullanıcı duraklatınca Mayıs 2011 çıktısından sonra kesildi. Tamamlanmış tahmin dosyası ve kontrol skoru yok. |
| Git | Kaynak kodu, deney kaydı ve yerel tahmin dosyası çalışma dizininde. `main` dalına push yapılmadı. |

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
$train = "$dir/day-seven-sessions-training-june.csv"
$env:PYTHONPATH = (Resolve-Path "$dir/catboost-python").Path
$priceArgs = 0..17 | ForEach-Object { '--numeric-feature'; "matched_price_$_" }
$controlArgs = @(@('session',14),@('surprise',17),@('buyer_tier',17),@('stock_move',15)) | ForEach-Object {
    $name,$max = $_
    0..$max | ForEach-Object { '--control-feature'; "${name}_$_" }
}
& $py scripts/day_seven_forecast_adapter.py $sales $train "$dir/day-seven-catboost-huber-adapter.csv" --side-input "$dir/day-seven-surprise-training-june.csv" --side-input "$dir/day-seven-buyers-training-june.csv" --side-input "$dir/day-seven-stock-training-june.csv" --side-input "$dir/day-seven-prices-training-june.csv" --omit-anchor-feature --catboost --catboost-loss huber --fixed-price-target --half-life 3 @controlArgs @priceArgs
& $py scripts/day_seven_forecast_increment.py "$dir/day-seven-catboost-huber-adapter.csv" "$dir/day-seven-tier-price-changes-increment.csv" "$dir/day-seven-catboost-huber-increment.csv" --matched-control "$dir/day-seven-catboost-quantity-long-recent-adapter.csv" --compare-column adapter_True_g0.5 --selection-start 2011-03 --selection-column adapter_False_g0.5 --gain 0 --gain 0.25 --gain 0.5 --gain 1 --eligible-by matched_price_1
& $py scripts/verify_day_seven_target.py "$dir/product-month-start.csv" "$dir/day-seven-catboost-huber-increment.csv" forecast
~~~

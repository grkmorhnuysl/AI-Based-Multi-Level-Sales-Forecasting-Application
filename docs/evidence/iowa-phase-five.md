# Iowa toptan satış tahmini · Beşinci aşama

30 Kasım 2026 · Nominal USD · Şirket, ilçe, ürün ve müşteri

Yedi ortak geliştirme başlangıcında, güncel satış düzeyine yeniden ölçeklenen mevsimsel model 60 aylık geçmişle dört kapsamda da daha düşük WAPE verdi. Ham nominal ortalama 60 ayda dört kapsamda da daha kötüydü. Takvim düzeltmesi, bu pilotta düzenli katkı sağlayan haricî bilgiydi. TÜFE, işsizlik, petrol ve politika belirsizliği birleşiminin katkısı model, kapsam ve dönemle değişti. Bağımsız 2024’te seçilen yöntem dört kapsamın üçünde mevsimsel referansı geçti. [Deney sözleşmesi](../contracts/iowa-phase-five-v1.json) · [Geliştirme özeti](../../artifacts/evaluations/phase-five/development-summary.json) · [Kaynak dosyası](iowa-phase-five-sources.md)

## Karşılaştırma düzeni

Ocak ve temmuz başlangıçları 2020–2022, son başlangıç Ocak 2023. Her başlangıçtan sonraki 12 ay yeniden eğitim yapılmadan tahmin edildi. Önceki 12 ayın en az altısında pozitif satışı bulunan kimlikler o başlangıcın kohortunu oluşturdu. Bütün model ve geçmiş pencereleri o başlangıçta aynı kimlikleri ve hedefleri kullandı. Şirket kapsamı tüm pozitif işlemleri içeriyor. Kayan başlangıçların bazı hedef ayları ortak. Ocak alt kümesi ayrık yıllar için saklandı. Şirket tek bir seri, ulusal göstergeler tüm Iowa için aynı. Örtüşen aylar ve çok sayıdaki SKU bağımsız makroekonomik gözlem sayısı olarak yorumlanamaz. [Yuvarlanan doğrulama ve sabit başlangıç](https://otexts.com/fpp3/tscv.html) · [Tahmin anında bilinen dış değişkenler](https://otexts.com/fpp3/forecasting-regression.html)

Erken ve geç Iowa panelleri kesintisiz tarih için birleştirildi. 2018’in arşiv hash’i özgün makbuz ve kaynak kaydıyla eşleştirildi. 2018 işlemleri bu çalışmada yalnız geçmiş eğitim satırı. Başlangıçların hiçbirinde 2018 hedefi, WAPE’si veya model sıralaması kullanılmadı. Önceki aşamanın 2018 sonuç dosyası ve özgün 2024 tahminleri kendi mühürlerinde kaldı. Son 12 ay satışının tahmin başlangıcında şirket içinde mevcut olduğu varsayıldı. Açık Iowa ihracatında satış satırlarının ilk yayın ve revizyon zamanı bulunmadığından, kamu portalının o tarihte aynı anlık görüntüyü gösterdiği varsayılmadı. [2018 eğitim köprüsü](../../artifacts/evaluations/phase-five/training-2018-bridge.json) · [Önceki çalışma](iowa-long-history.md)

## Geçmiş uzunluğu ve haricî değişkenler

Dört değer sırasıyla 12 ay satış, 60 ay satış, 12 ay satış ve takvim, 60 ay satış ve takvim modellerinin birleşik 12 aylık WAPE’sidir.

- **Şirket** için %7,98 → %7,48 ve %7,61 → %6,88. 60 ay ham nominal ortalama %14,00 verdi.
- **İlçe** için %12,52 → %11,25 ve %12,11 → %10,85. Ham nominal ortalama %16,11.
- **Ürün** için %34,79 → %31,83 ve %34,66 → %31,67. Ham nominal ortalama %35,87.
- **Müşteri** için %32,06 → %29,76 ve %31,93 → %29,55. Ham nominal ortalama %32,23.

Takvimli modelde 12, 24, 36, 48 ve 60 ay ilerledikçe birleşik WAPE şirkette **7,61 / 7,08 / 7,02 / 6,90 / 6,88**, ilçede **12,11 / 11,25 / 11,10 / 10,95 / 10,85**, üründe **34,66 / 32,54 / 32,03 / 31,77 / 31,67**, müşteride **31,93 / 30,39 / 29,99 / 29,70 / 29,55**. Ocak 2023 ortak hassasiyetinde 60, 72, 96 ve 120 ay aralığı ilçe için %9,02’den %8,82’ye, müşteri için %27,62’den %27,45’e indi. Şirket %4,45’ten %4,65’e çıktı. Ürün %29,33 ile en düşük değeri 96 ayda verdi. 120 ay tek ortak geliştirme başlangıcında mümkün oldu. [Aynı kapsam ve başlangıçlarla bütün model sonuçları](../../artifacts/evaluations/phase-five/development-scores.json)

Takvimin 12–60 ay farkına ek katkısı şirkette yaklaşık 0,24 yüzde puanı. Diğer kapsamlarda etkileşim yaklaşık bir onda bir puan veya altında. Uzun geçmişi daha kullanışlı kılan en belirgin adım, eski yılların mevsimsel paylarını son 12 ayın düzeyine taşımaktı. Bu gözlem, dünya koşullarını eklemenin tek başına uzun geçmişi daha yararlı kıldığı hipotezini desteklemiyor. Takvim için küçük ve kapsama göre değişen bir katkı bulundu.

2019–2023 nominal şirket cirosu 349,22’den 446,64 milyon USD’ye yükseldi. Şişe adedi 26,84’ten 31,30 milyona, şişe başına gerçekleşen ortalama 13,01’den 14,27 USD’ye çıktı. Çarpımsal ayrıştırmada ciro yaklaşık %27,9, şişe adedi %16,6, şişe başı değer %9,7 büyüdü. 2021–2022’de toplam şişe azalırken birim değer arttı ve nominal ciro yatay kaldı. Birim değer ambalaj ve ürün karmasını içerdiğinden saf fiyat artışı ya da fiziksel hacim ölçümü olarak ele alınmadı. Son yılın şişe başı değerini kullanan 60 aylık miktar-fiyat modeli ilçede %10,72, üründe %31,66, müşteride %29,29 WAPE verdi. [Yıllık ayrıştırma ve yöntem sonuçları](../../artifacts/evaluations/phase-five/development-summary.json)

### Faktör grubu çıkarma deneyleri

- **Takvim.** 60 aylık satış modeline eklenince şirket, ilçe, ürün ve müşteri WAPE’si sırasıyla yaklaşık 0,61, 0,40, 0,16 ve 0,21 puan düştü. Sığ CatBoost modeline eklendiğinde ürün farkı 0,01 puan, ilçe 0,12 puan iyileşti. Müşteri 0,06 puan kötüleşti.
- **Enflasyon.** 60 ay takvim artı genel TÜFE WAPE’si dört kapsamda %7,03, %10,99, %32,74 ve %30,51. Karşılık gelen takvim modeli her kapsamda daha iyiydi. Alkollü içecek TÜFE’si tek başına şirkette %6,61 ve ilçede %10,72 ile olumlu sinyal verdi. Ürün ve müşteri WAPE’si satışa dayalı 60 aylık modelden yükseldi. Gelecekte yayımlanacak TÜFE değerleri yerine son bilinen yıllık artıştan bir patika üretildi.
- **Ekonomi ve siyaset.** Takvim ve genel TÜFE üzerine Iowa işsizliği ile WTI eklendiğinde 60 ay WAPE’si %6,86, %11,04, %32,65, %30,41. Bunların yerine yalnız haber tabanlı politika belirsizliği eklendiğinde %6,92, %10,90, %32,68, %30,43. İki grup birlikte %6,90, %11,05, %32,65, %30,41. Birleşik modelden takvimi çıkarınca dört kapsam kötüleşti. Genel TÜFE’yi çıkarmak ürün ve müşteride yaklaşık bir puan kazandırdı. Bulgular, ulusal ve eyalet vekillerine tekdüze duyarlılık atanmasını desteklemiyor.
- **Afet ve jeopolitik.** WTI yalnız maliyet kanalı için vekil. Doğrudan savaş, afet, sıcaklık ve yağış için sabit başlangıçlı tahmin katkısı ölçülemedi. FEMA ve GPR’de ortak dönemler için arşiv erişim sınırları ile senaryoya uygun kullanım kayıt altına alındı. [Kaynak ve yayın sınırları](iowa-phase-five-sources.md)

### Referans karşısında sonuç ve aylık profil

Yalnız geliştirmede, mevsimsel referansa göre en az %5 göreli MAE kazanımı ve RMSE’de artış olmaması şartıyla seçildi. Birleşik WAPE şirkette **%7,98 → %6,43**, ilçede **%12,52 → %10,26**, üründe **%34,79 → %29,25**, müşteride **%32,06 → %26,68**. Şirket için 24 aylık sönümlü reel düzey modeli, ilçe ve ürün için 60 aylık takvimli CatBoost, müşteri için 60 aylık satışa dayalı CatBoost seçildi. Sonuçlar geliştirme seçimini içeriyor ve bu yüzden modelin ileri yıllardaki kazancına dair bağımsız tahmin oluşturmaz. Yedi başlangıcın birleşik sonuçları araştırma hedeflerinden yüksek kaldı.

Ocak 2023 başlangıcında seçilen modelin ilk 6 ve 12 ay birleşik WAPE’si şirkette **%5,31 ve %3,97**, ilçede **%8,91 ve %8,61**, üründe **%24,82 ve %25,74**, müşteride **%23,00 ve %24,37**. Ayrı aylık WAPE’ler Ocak–Aralık sırasıyla aşağıda.

- **Şirket** — 9,25 · 5,36 · 7,50 · 1,03 · 4,01 · 4,90 · 4,57 · 2,81 · 0,97 · 4,28 · 1,17 · 2,51.
- **İlçe** — 11,00 · 6,97 · 11,48 · 8,90 · 5,72 · 9,59 · 8,44 · 7,58 · 9,61 · 7,64 · 5,95 · 10,88.
- **Ürün** — 22,42 · 24,49 · 27,42 · 25,76 · 23,16 · 25,46 · 26,17 · 27,50 · 28,83 · 23,95 · 29,22 · 24,50.
- **Müşteri** — 23,83 · 20,93 · 24,16 · 23,90 · 21,52 · 23,64 · 26,80 · 21,05 · 27,34 · 27,42 · 24,94 · 26,71.

MAE sırasıyla 1.477.992,33 / 32.378,40 / 3.163,38 / 4.611,95 USD. RMSE 1.697.237,64 / 79.903,05 / 17.906,38 / 13.357,98 USD. Bias −%1,93 / −%0,49 / −%2,41 / +%0,55. MAPE şirket %4,03 ve ilçe %13,43. Ürün ve müşteride sıfır gerçekleşen aylar nedeniyle tanımsız. Her başlangıç ve yöntem için ilk 1–12 ay birleşik ve birikimli ciro WAPE’si, en iyi ve en kötü ay, aylık standart sapma ve eski adım eşiğini karşılayan ay sayısı makine raporunda bulunuyor. [Tam hata dökümü](../../artifacts/evaluations/phase-five/development-scores.json) · [Grafik kaynağı](../../artifacts/evaluations/phase-five/iowa-phase-five.canvas.tsx)

2023’te ilk 6/12 ayın seri toplamlarına göre WAPE şirket %5,00/%1,93, ilçe %5,12/%2,64, ürün %16,64/%15,98 ve müşteri %13,84/%12,60. Yedi başlangıçta, her başlangıcın en yüksek aylık WAPE’sinin ortalaması mevsimsel referanstan seçilen modele şirkette %20,03’ten %18,76’ya, ilçede %21,18’den %16,73’e, üründe %44,13’ten %36,78’e ve müşteride %43,74’ten %34,56’ya geriledi. Aylık WAPE’nin başlangıç içi standart sapması da ortalamada dört kapsam için düştü. Bu fark model ailesi ve girdilerdeki ortak değişimi içeriyor.

## Kapsama, krizler ve belirsizlik

- **Kapsama.** Ocak 2023 başlangıcında sabit bir önceki yıl kuralıyla ürün ve müşteri ciro kapsaması %92,16 ve %94,83. En az bir pozitif ay kuralıyla dondurulan geniş kohortta %95,64 ve %97,45. 2018 sonucu farklı bir başlangıç ve kohorta ait. 2023’te 2013’ten beri ilk kez görülen 1.211 SKU ve 169 mağaza, 18,22 ve 11,22 milyon USD ciro getirdi. Bir önceki yılın yeni kimlik toplamını taşıyan ayrı portföy deneyi %19,38 ve %22,08 WAPE verdi. Bu toplam tahmini yeni kimliklerin hangileri olacağına dair bilgi gerektirmiyor. [Portföy girişi deneyi](../../artifacts/evaluations/phase-five/portfolio-entry-development.json)
- **Pandemi.** Ocak 2020 sabit tahmininde şirket WAPE’si Ocak ve Şubat’ta %2,0 ve %2,5 iken Mart’ta %14,1 ve Eylül’de %20,0. Nisanda ürün %47,4, müşteri %49,2. Mart ilanı Ocak öngörüsüne girmedi. Temmuz 2020 tahmini yeni başlangıçtan, Haziran’a kadar satışla üretildi ve ayrı değerlendirme satırları var. Hareketler işyeri kuralları, tüketim kanalı, stoklama ve arz etkilerinin bağımsız ölçümünü sağlamıyor. [Kriz ilanı](https://governor.iowa.gov/press-release/2020-03-17/gov-reynolds-issues-state-public-health-disaster-emergency) · [2020 tahmin hataları](../../artifacts/evaluations/phase-five/development-scores.json)
- **Derecho.** Güncel FEMA kaydındaki 23 bildirimli ilçe ile diğer 76 kohort ilçesi geriye dönük gruplandı. Ağustos 2020 cirosu bir yıl öncesine göre sırasıyla %17,86 ve %19,84 arttı. Ocak başlangıcının Ağustos ilçe WAPE’si iki grupta %13,50 ve %13,53. Bu karşılaştırma seçilmiş bölgelerde aynı ayın hareketini betimliyor. Olayın satışa nedensel etkisi ve coğrafi bildirimlerin ilk yayımlandığı gün için veri eksik. [FEMA tanısı](../../artifacts/evaluations/phase-five/fema-derecho-development-diagnostic.json)
- **Tahmin aralıkları.** Ocak başlangıçları ayrık hedef yılları oluşturdu. Önceki yılların mutlak, tahmin ölçeğine bölünmüş artıklarından 1–6 ve 7–12 ay için deneysel %80 ve %95 aralıklar kuruldu. 2023 gözlem kapsaması şirket %100 ve %100, ilçe %86,2 ve %98,1, ürün %81,4 ve %96,8, müşteri %83,2 ve %96,5. Şirket için örnek küçük ve aralıklar geniş. Ürün ve mağaza gözlemleri de ortak aylık şoklara bağlı. Oranlar marjinal gelişim ölçüleridir ve 12 ayın tümünü birlikte kapsama garantisi vermez. Geliştirmede seçilmiş modeller aynı çalışmada değerlendirildi. 2024 aralıkları sonuç açılmadan kayda alındı. [Aralık yöntemi ve ölçümleri](../../artifacts/evaluations/phase-five/intervals-development.json)
- **Koşullu senaryolar.** 2024 mühürlü normal şirket tahmini yaklaşık 459,03 milyon USD. Varsayımsal miktar ve birim değer çarpanları altında yıllık fark olumlu ekonomide +9,04 milyon, ekonomik krizde −32,50 milyon, jeopolitik aksaklıkta −0,54 milyon ve üç ilçeye uygulanan afet senaryosunda −2,51 milyon USD. Dört kapsamın 12 aylık dizi ve kimlik düzeyli çıktısı kaydedildi. Etkilenen ilçelerdeki satış payları 2023 siparişlerinden hesaplandı. Çarpanlar değiştirilebilir, olasılık ve nedensel etki atanmadı. Kapsam kohortlarının toplamları ayrı ölçülür. [Senaryo girdileri](../contracts/iowa-phase-five-scenarios.json) · [Dört kapsamlı çıktı](../../artifacts/evaluations/phase-five/scenarios-2024.json)

## Ayrılmış yıllar ve tekrar üretim

2024 için önceki aşamanın 2019–2023 tahminleri ve beşinci aşamanın geliştirmede seçilmiş tahminleri ayrı kilitler taşıyor. Yeni kilit, özgün 2020-sonu kohortunu ek karşılaştırma olarak içeriyor. Bağımsız açılımda yayıncı sayısıyla tam uyuşma, bütün aylar, gerekli sütunlar, ZIP üyelerinin CRC kontrolü ve SHA-256 kaydı zorunlu. 2025 kataloğu kapalı yıllık dosya yayımlıyor. Kurtarılan proje kayıtlarında 2025 gerçekleşmeleriyle örtüşen bir dönem yok. 2025 tahmini, 2024 açılımından sonra 2024’ü yalnız eğitim geçmişine ekleyecek şekilde tanımlandı. 2025 satışları ayrı mühürden sonra açılabilir. [Özgün 2024 kilidi](../../artifacts/evaluations/iowa-long-history/seal.json) · [Beşinci aşama 2024 kilidi](../../artifacts/evaluations/phase-five/seal-2024.json) · [2025 ön erişim denetimi](../../artifacts/evaluations/phase-five/prior-access-2025.json)

İlk 2024 CSV aktarımlarında ZIP kapanış dizini eksikti. Devam isteğinde sunucu bayt aralığı vermedi ve son JSON isteği boş döndü. Kullanıcının paylaştığı resmî arşiv 551.568.920 bayt, beş CSV üyesi ve katalogla eşleşen 2.590.975 satır içerdi. CRC, alanlar, ay kapsamı ve SHA-256 doğrulandı. İki yöntem aynı arşiv hash’iyle, kendi mühürleri üzerinden birer kez puanlandı. Negatif 2.983 satır, önceden tanımlı pozitif brüt satış hedefinin dışında kaldı. [İlk aktarım kaydı](../../artifacts/evaluations/phase-five/transport-2024.json) · [2024 arşiv denetimi](../../artifacts/evaluations/phase-five/archive-2024.json) · [Iowa 2024 kataloğu](https://catalog.data.gov/dataset/iowa-liquor-sales-2024)

Alternatif kaynak taramasında model seçimi ve 2024 mühürlemesinden sonra kurumun toplu mali yıl özetleri görüldü. Dört kapsamın takvim yılı sipariş hedefi bu mali dönem toplamlarından türetilmedi. Özetler model seçimi, tahmin girdisi ve puanlama için kullanılmadı.

### 2024 bağımsız sonuçları

Özgün 2024 mühürlü modelin 12 aylık WAPE’si şirket, ilçe, ürün ve müşteri sırasıyla **%3,97 / %9,37 / %23,85 / %23,42**. Özgün kohort ürün cirosunun %82,74’ünü, müşteri cirosunun %82,32’sini kapsadı. Önceden seçilmiş beşinci aşama modelleri kendi sabit kohortlarında aşağıdaki sonuçları verdi. Model ve kohort birlikte değiştiği için iki mühür arasındaki toplam fark tek başına yöntem kazanımı olarak ölçülemez. [Özgün skor dosyası](../../artifacts/evaluations/iowa-long-history/test-scores.json) · [Beşinci aşama skor dosyası](../../artifacts/evaluations/phase-five/scores-2024.json)

- **Şirket.** 6/12 aylık WAPE %3,03/%4,76. Mevsimsel referans %5,16. Kümülatif seri cirosu 6/12 ay %0,29/%2,54. MAE 1.773.975,59 USD, RMSE 2.015.216,22 USD, MAPE %4,72, bias +%2,54.
- **İlçe.** 6/12 aylık WAPE %9,91/%10,86. Mevsimsel referans %10,20. Kümülatif seri cirosu 6/12 ay %2,83/%3,72. MAE 40.907,68 USD, RMSE 110.307,30 USD, MAPE %15,42, bias +%2,72.
- **Ürün.** 6/12 aylık WAPE %22,99/%24,40. Mevsimsel referans %27,82. Kümülatif seri cirosu 6/12 ay %13,36/%13,31. MAE 2.810,63 USD, RMSE 14.842,26 USD, bias +%2,01. MAPE, sıfır gerçekleşmeli aylar nedeniyle tanımsız.
- **Müşteri.** 6/12 aylık WAPE %21,98/%23,21. Mevsimsel referans %27,97. Kümülatif seri cirosu 6/12 ay %11,02/%11,42. MAE 4.304,85 USD, RMSE 11.914,24 USD, bias +%2,08. MAPE, sıfır gerçekleşmeli aylar nedeniyle tanımsız.

Beşinci aşamanın 2024 aylık WAPE dizileri Ocak–Aralık sırasıyla aşağıda. Dört kapsam da önceden belirlenen eski adım eşiklerini 12 ayın tamamında geçti. Yeni araştırma hedeflerinden yalnız şirketin <%5 eşiği karşılandı.

- **Şirket** — 1,92 · 2,65 · 5,88 · 3,74 · 2,26 · 1,84 · 5,85 · 9,49 · 5,19 · 3,80 · 5,05 · 8,90.
- **İlçe** — 12,15 · 13,34 · 6,09 · 10,36 · 8,70 · 8,99 · 17,31 · 11,61 · 12,60 · 7,21 · 9,41 · 13,00.
- **Ürün** — 19,75 · 20,79 · 24,50 · 24,46 · 22,72 · 25,44 · 23,30 · 24,57 · 27,14 · 25,36 · 28,58 · 25,78.
- **Müşteri** — 21,84 · 21,62 · 22,02 · 21,11 · 21,49 · 23,83 · 22,88 · 22,86 · 25,89 · 25,26 · 25,34 · 23,84.

Ürün ve müşteri kapsaması bir önceki yılın altı pozitif ay kuralında **%91,17 ve %96,01**, en az bir pozitif ay kuralında %94,83 ve %97,94 oldu. Özgün kohortta 60 aylık takvimli modelin WAPE’si **%3,96 / %8,85 / %22,34 / %22,89**. Bu dört değer, aynı kimliklerdeki özgün modelle karşılaştırılabilir. 2024 skorlarından sonra model seçimi yeniden yapılmadı.

12 ay satış, 60 ay satış, 12 ay takvim ve 60 ay takvim WAPE’leri şirkette **5,16 / 5,83 / 2,92 / 3,96**, ilçede **10,20 / 9,61 / 8,89 / 8,85**, üründe **27,82 / 27,72 / 27,17 / 27,10**, müşteride **27,97 / 27,08 / 27,44 / 26,66**. Takvim dört kapsamda kazanç sağladı. 12 aya karşı 60 ayın takvimden sağladığı ilave kazanç dört kapsamda da gözlenmedi. Takvim ve genel TÜFE’nin birleşimi 60 aylık yalnız takvimli modelin WAPE’sini dört kapsamda da yükseltti.

Önceden kaydedilen %80/%95 tahmin aralıkları 2024’te şirket için **%100/%100**, ilçe **%80,64/%97,73**, ürün **%81,64/%96,39**, müşteri **%84,02/%96,80** marjinal gözlem kapsaması verdi. Şirket sonucu 12 gözlem ve yaklaşık 7,72/12,01 milyon USD ortalama aralık genişliğiyle elde edildi. [Bağımsız aralık değerlendirmesi](../../artifacts/evaluations/phase-five/intervals-scores-2024.json)

### 2025 arşiv denetimi

2025 tahminlerini, 2024’ün doğrulanmış aylık panelini eğitim geçmişine ekleyerek ve 2024 puanlarıyla yöntem seçimini değiştirmeden mühürledim. 2025 veri aktarımı bundan sonra başladı. Katalog **2.490.620** kayıt ve benzersiz satır kimliği olarak `invoice_id` bildiriyor. Önbellekteki ve taze CSV arşivleri **3.007.599** kayıt verdi. İki ZIP’in üye boyutları ve CRC değerleri eşleşti. JSON aktarımının ZIP kapanış dizini yoktu. [2025 mührü](../../artifacts/evaluations/phase-five/seal-2025.json) · [Iowa 2025 kataloğu](https://data.iowa.gov/catalog/dataset/1262) · [2025 aktarım denetimi](../../artifacts/evaluations/phase-five/transport-2025.json)

**Fazladan arşiv üyesi.** İlk dört CSV üyesinin toplamı katalogla tam olarak eşleşiyor. Beşinci üyedeki **516.979 satırın tamamı**, 23 sütun üzerinden hesaplanan kayıt özetleriyle ilk dört üyede de bulundu. İlk dört üyenin kendi içinde yedi birebir tekrar var. Beşinci üye ayrıldığında satır sayısı açıklanabiliyor. [Tam kayıt denetimi](../../artifacts/evaluations/phase-five/full-record-audit-2025.json)

**Satır kimliği uyuşmazlığı.** Yayıncının sütun açıklaması `invoice_id` alanını fatura ve satır numaralarının birleşimi olarak tanımlıyor. **35.988** kimlik birden çok farklı kayıtta kullanılmış ve bunların tamamı Eylül–Aralık 2025’e ait. Örneğin 35.977 kimlikte ürün kodu, 35.774 kimlikte ciro farklı. Tarih, mağaza ve ilçe aynı kimlik için tutarlı. Fatura kimliği, ürün, mağaza ve tarihin birlikte kullanılması da 1.849 farklı hedef kaydını ayırt edemiyor. Beşinci üyeyi ayırmak bu sorunu çözmüyor. 2025 arşivleri karantinada ve resmî açılış kaydı ile WAPE oluşmadı. Yeniden doğrulama için yayıncının düzeltilmiş arşivi veya Eylül–Aralık satırlarının doğrulanmış anahtarı gerekiyor. [Iowa katalog ve sütun tanımı](https://data.iowa.gov/catalog/dataset/1262) · [Fatura kimliği denetimi](../../artifacts/evaluations/phase-five/identity-audit-2025-fresh.json) · [Kimlik yapısı](../../artifacts/evaluations/phase-five/identity-structure-2025.json)

Geliştirme 53,69 saniyede tamamlandı. Model CPU’da, CatBoost koşuları ikişer iş parçacığında çalıştı. Eğitim sırasında milyonlarca fatura tekrar tekrar ayrıştırılmadı. Mevcut aylık paneller yeniden kullanıldı ve yalnız 2018 eğitim köprüsü arşivden türetildi. Model seçiminden sonra sıkıştırılmış tahmin dizileri ve ham aylık metrikler ayrı saklandı. 2018 sonuç JSON SHA-256 değeri `52f9d589…`, onun ham ZIP SHA-256 değeri `63e65960…`. İkisi farklı kanıtları tanımlar. [Yerel giriş ve ortam](../../artifacts/evaluations/local-migration/local-env.ps1) · [Geliştirme ve mühürleme kodu](../../scripts/iowa_phase_five.py) · [Ayrılmış dönem bütünlük denetimi](../../scripts/iowa_phase_five_holdout.py)

Ocak 2023 ve sonrasındaki satış ve şişe sayılarını topluca değiştiren, ayrıca yeni bir SKU ekleyen denetimde 496 dondurulmuş tahmin matrisi aynen kaldı. Iowa işsizlik serisinin iki tarihli sürümünde 30 geçmiş gözlemin değiştiği görüldü. Juneteenth’in yasalaşmadan önce kullanılmadığı, tam yapay arşivin kabul edildiği, kesik arşivin reddedildiği ve önceki araştırma hash’leri doğrulandı. [Yerel yöntem denetimi](../../artifacts/evaluations/phase-five/method-verification.json)

Açılış provasında, yapay satış satırlarıyla özgün 2024 puanlaması, beşinci aşama 2024 açılışı ve ondan gelen aylık panelle 2025 mühürleme ve açılışı ayrı bir geçici dizinde çalıştırıldı. Üç koşuda 12 ay ve dört kapsam üretildi. Aynı testin ikinci açılışı reddedildi. Arşiv denetimi eksikse veya arşiv hash’i değiştiyse 2024 açılışı, yıl mührü eksikse 2025 açılışı reddedildi. [Açılış provası](../../artifacts/evaluations/phase-five/opening-rehearsal.json) · [Prova betiği](../../scripts/rehearse_iowa_phase_five_opening.py)

Temiz deney için aynı proje altındaki yeni bir çalışma klasörüne kaynak CSV’leri ve katalog anlık görüntülerini kopyalayarak önce `develop`, sonra `seal` çalıştırılır. Mevcut kanıt dosyalarına üzerine yazma kapalıdır.

```powershell
. ./artifacts/evaluations/local-migration/local-env.ps1
$env:OPENBLAS_NUM_THREADS = '1'
& $SalesPython scripts/iowa_phase_five.py develop $yeniDeneyDizini
& $SalesPython scripts/iowa_phase_five.py seal $yeniDeneyDizini
& $SalesPython scripts/iowa_phase_five_holdout.py verify-lock $yeniDeneyDizini 2024
```

## Uygulamaya aktarım ve açık araştırma konuları

Araştırma katmanında kaynak adaptörü işlem anahtarı, sipariş tarihi, ondalık para tutarı, ölçü birimi, para birimi ve coğrafya düzeyini doğrulamalı. Staging alımı `COPY` ile, tekilleştirme kaynak ve işlem anahtarıyla yapılabilir. Aylık şirket, ilçe, ürün ve müşteri panelleri ayrı bölümlerde tutulabilir. Merkezî özellik deposunda gözlem ayı, `published_at`, sürüm tarihi, erişim kesimi ve kaynak SHA-256 ayrı tutulmalı. Özellik sorgusu tahmin başlangıcıyla kısıtlanır. Uygun dış sürüm yoksa tahmin işi satışa dayalı mevsimsel referansı kullanabilir. Model kaydı, hedef tanımı, dönem, kohort, eğitim boyu, kullanılan özellikler ve paket hash’lerini saklamalı.

Çevrimdışı eğitim, sabit başlangıçlı tahmin ve olaydan sonra yenilenen tahmin ayrı çalışma türleridir. Arayüz, sonuçları para birimi ve coğrafya düzeyiyle birlikte gösterebilir. Aylık WAPE, tahmin aralığı kapsamı, görünmeyen portföy cirosu ve yayın gecikmesi izlenebilir. Zaman serisi sorguları için `(source_id, scope, month, entity_id)` gibi birleşik bir anahtar değerlendirilebilir. Veritabanı, veri sürümü ve model paketi birlikte yedeklenmeli. Bu pilot PostgreSQL toplu alımını, API gecikmesini veya yeni Compose doğrulamasını ölçmedi. Üretim şeması, ana para birimi, teslim PDF’si ve RAD/SDD kapsamı için önceki izlenebilirlik ve onay süreci geçerlidir. [D01 değerlendirme ilkesi](../decisions/D01-evaluation-policy.md) · [RAD ve SDD izlenebilirliği](rad-sdd-izlenebilirlik.md)

Bölgesel hava ve işsizlikte ilk tarihsel sürümler, tarihli depo operasyonu ve lisans durumu, ürün ve müşteri türlerine göre dış etki, çoklu tahmin yılı ve gerçek bağımsız aralık kalibrasyonu açık konular. Iowa bulguları tek Class E toptan kanalına aittir. Farklı sektör veya makroekonomik koşullara genellenebilirlik için ikinci bağımsız kaynak gerekir.

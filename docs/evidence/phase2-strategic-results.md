# İkinci aşama araştırma ve yayın sonuçları

30 Kasım 2026 · Online Retail II ve ayrı kaynak tanıları

İkinci aşamada Aralık 2010 kaynak örtüşmesi ham fatura saatleriyle doğrulandı, satış miktarındaki belirsizlik adet, sipariş sayısı ve fiyat düzeyinde ayrıştırıldı, Dominick’s ile eş eğitim uzunluğunda karşılaştırma ve geçmişten aktarım sınandı, BPS alım arşivi indirildi ve yerel demo yayın kanıtı güncellendi. Ana Online Retail II veri seti ve çalışan modeller korundu. [İlk aşama](four-scope-research-report.md)

## Araştırma stratejisi

İlk aşamada aynı 24 ay üzerinde çok sayıda model ailesi değerlendirildi. Bu aralık model ayrıntıları üzerine bilgi verdi. Ayrı yıllık doğrulama ve test verisi yaratmadı. Son aşamada bir adayın daha düşük ağırlıklı hatası ile bağımsız yayın uygunluğu ayrı kararlardır. Dominick’s sonucundan sonra öncelik, daha uzun görünen kaynaklarda tek başına model eğitimine geçmek yerine sürekli müşteri ve ürün kimliğini, alımların tahmin kesimindeki erişimini ve kurumsal kapsamı daha maliyetli işlemlerden önce kontrol etmekti.

| Hipotez | Düşük maliyetli sınama | Devam kararı |
| --- | --- | --- |
| UCI örtüşmesi aynı satış grubunun iki çalışma sayfasında bulunmasından geliyor | Kaynağın tüm çakışan ham satırları ve canonical satır numarası eşlendi | İçerik ve çokluk eşit. Ayrı v2 taslağında düzeltme gerekçeli. |
| Dominick’s farkının büyük kısmı daha uzun eğitimden geliyor | İki kaynakta aynı 12 ay eğitim, ilk 6 ay skor ve aynı kurallar | Aynı tarih uzunluğunda büyük fark sürüyor. Talep oynaklığı ve kapsam daha güçlü gözlenen ayrımlar. |
| Ürün ve müşteri cirosunu iyileştirmek için miktar–fiyat bağımlılığını korumak yeterli | Aynı geçmiş ağırlıklarıyla eşleşen ve ayrı örneklenen miktar–fiyat dağılımlarını karşılaştır | Geçerli önceki en iyi sonuçlar geçilemedi. Büyük taramaya ilerlenmedi. |
| Satış sayısı veya sepet büyüklüğü bilinirse hedefe yaklaşılabilir | Sabit ve tam kohortta gerçekleşen bileşenleri teker teker değiştir | Sipariş adedi güçlü tanı. Müşteri sepet miktarının ek katkısı büyük. Gelecek kayıtları canlı tahmine girmedi. |
| Dış veriden öğrenilen boyutsuz tahmin ağırlığı taşınabilir | Dominick’s eğitim döneminden tek katsayı, UCI tarihsel 12 ayda eş modeller | Basit yerel karışımı geçti. Önceki ürün adayını geçmedi. |
| Kapanmış günlerden öğrenilen hafta içi satış temposu toplamlara yardımcı olur | Aynı şirket ve 21 ülke, iki tarihsel başlangıç | 12 ayda küçük kazanım, Mayıs 2011 başlangıcında bozulma. Üretim seçimi değişmedi. |
| BPS uzun geçmiş ve aynı tedarikçi çizgisiyle ihtiyaçları karşılar | İki yıllık istek, gerçekleşen kayda giriş zamanı ve 2023 tanısı | Uygun müşteri sayısı az, tanı hatası yüksek, 2024 testi açılmadı. |

## Kaynak örtüşmesi ve veri kalitesi

Her iki çalışma sayfasında 1–9 Aralık 2010 arasında 22.523 ham satır ve 1.089 fatura–zaman–müşteri–ülke grubu var. Fatura numarası, tam işlem zamanı, müşteri, ülke, ürün, miktar, fiyat, açıklama ve satır çokluğu eşleşti. Satır sırası farklı, içerik çoklukları aynı. Her kaynakta 22.016 pozitif satır ve bir kopyada **£438.852,65** doğrulandı. 295 benzersiz içerikte aynı sayfada birden fazla satır var. Tek bir sayfanın tüm satırları korunursa bu 320 tekrar satırı da kalır. İçeriğe göre bir kez tutmak gerçek satır çokluğunu kaybettirir.

V2 aday kuralı, eşleşen iki tam kaynak grubu doğrulanırsa ikinci çalışma sayfasındaki örtüşen kopyayı dışarıda bırakır. Sayfa içi tekrarları, v1 satış ve iade kurallarını, ayları ve karşılaştırma kohortunu korur. Beklenen aday satır sayısı 1.019.654. Ham doğrulama v1 duyarlılık denklemindeki aynı miktarı ve satır çiftlerini kanıtladığı için dört kapsam hesabı yeniden çalıştırılmadı. Önceki 12 ay seasonal naive duyarlılığı şirket **%11,46 → %7,62**, ülke **%18,91 → %15,58**, ürün **%93,55 → %96,79**, müşteri **%93,25 → %95,60**. Metriğin hangi yönde değiştiği kuralı belirlemedi. Ana veriye geçiş için veri sahibi ve akademik onay, yeni girdi hash’i ve v1 sonuçlarıyla yan yana izleme gerekir. [Ham eşleme](../../scripts/audit_retail_overlap.py) · [V2 aday sözleşmesi](../contracts/online-retail-overlap-v2-candidate.json)

## Dominick’s farkı ve kontrollü aktarım

İki kaynakta da son 12 eğitim ayı ve ilk 6 doğrulama ayı kullanıldı. Ürün kimlikleri aynı kaynakta daha önce sabitlenen tam kohortlar. Dominick’s test yılı bu karşılaştırmada sonuç olarak okunmadı. Son 12 ayın mevsim değeriyle tahminde Online Retail II **%95,15**, Dominick’s **%34,44** WAPE verdi. Aynı kısa dönem medyan karışımı sırasıyla **%77,93** ve **%33,87** verdi. Dominick’s’te medyanın RMSE’si seasonal naive’ın üzerinde. Bu karşılaştırma tekil sıfır dönemlerin dışında ölçülen farkın varlığını gösteriyor.

| Eğitim ve ilk altı ay tanısı | Online Retail II | Dominick’s Oatmeal |
| --- | ---: | ---: |
| Ürün | 2.403 | 54 |
| Eğitimde sıfır ürün-ay | %12,58 | %1,54 |
| Doğrulamada sıfır ürün-ay | %31,32 | %12,35 |
| Altı ayda hiç satış olmayan ürün | 347 | 5 |
| Ürün-ay medyan miktarı | 24 | 1.735 |
| Aylık miktar değişim katsayısı medyanı | 1,00 | 0,39 |
| Pozitif aylarda ağırlıklı birim fiyat değişim katsayısı medyanı | 0,118 | 0,063 |
| Eğitimde 12 ayın hepsinde satışlı ürün | 1.237 | 49 |
| Bu ürünlerde eş medyan karışımı WAPE | %72,02 | %33,51 |

Dominick’s satırları ürün–mağaza–hafta, UCI satırları fatura satırı. Kategori, satış kanalı ve aracının ürün devamlılığı doğrudan özdeş değil. Aynı eğitim yaşında ve 12 ayın hepsinde satışlı ürünlerde fark sürdü. Bu bulgu nedensel bir paylaştırma sağlamıyor. İlave iki eğitim yılına ihtiyaç olmadan da yüksek işlem yoğunluğu ve düşük miktar oynaklığı ile birlikte büyük hata farkı görüldü. Ayda satışlı olma durumuna göre segment skorları tüm seri WAPE’sinin yanında tutuldu. [Eş geçmiş denetimi](../../backend/app/retail_predictability_audit.py) · [Önceki Dominick’s test kaydı](four-scope-research-report.md#dominicks-12-aylık-ürün-testi)

Küçük aktarım pilotunda yalnız **Eylül 1994 ve öncesi** Dominick’s geliştirme kayıtları, kendi içindeki 12 ay ileri pencerelerde mutlak hataya göre tek mevsim ağırlığını öğrendi. Katsayı **%15,52**. Ürün fiyatı, USD tutarı, müşteri veya ileri Dominick’s test verisi UCI’ye taşınmadı. UCI’de ilk ay %63,82, 6 ay %77,84, 12 ay **%77,82** WAPE. 12 ay MAE £141,55, RMSE £587,94, bias +%19,88. Salt yakın medyan %78,39 ve £612,79, eş ağırlıklı karışım %80,81 ve £583,68, önceki pooled medyan %70,07. UCI’deki mevcut güçlü modelin yerini alacak kanıt yok. Bu, geleceği görmeyen küçük aktarımın ölçülebilir hale gelmesini sağladı. Büyük hazır model indirilmedi. Ön eğitim verilerinin kaynağı ve tarihi açık olmayan sistemlerde bağımsız iddia açık kalır. [Küçük aktarım](../../backend/app/retail_predictability_audit.py) · [Chronos ön eğitim ayrımı](https://arxiv.org/abs/2403.07815)

## Sipariş, adet ve fiyat deneyleri

Aynı fatura ve ürün satırları bir olayda sayıldı. Sabit tahmin, geçmiş ayların miktar ve birim fiyat bileşimlerini birlikte veya birbirinden bağımsız örnekliyor. İki model de aynı sezon ve yakınlık ağırlıklarını kullanıyor. Ayrı örnekleme, aylık miktara satış gerçekleşmiş aylardaki birim fiyat dağılımını uygular. Müşteri düzeyindeki birim fiyat, farklı ürünlerin sepet karışımını da içerir. Fiyatın talep üzerindeki nedensel etkisi çıkarılamaz. Kullanılan 2.403 ürün, 395 müşteri ve hedef ayların gerçekleşmeleri canonical hesapla birebir doğrulandı. [Deney kodu](../../backend/app/order_dependence_research.py) · [Kesintili tahmin dağılımı](https://doi.org/10.1016/S0169-2070(03)00013-X)

İlk 12 eğitim ayında, en az altı pozitif ayı ve değişken değerleri olan serilerde log miktar ile log adet başı değer arasındaki seri içi korelasyonun medyanı üründe **−0,57** (2.313 seri), müşteride **−0,53** (395 seri). Fatura sayısı ile fatura başına adette aynı medyan sırasıyla **+0,18** ve **−0,16**. Miktar ve fiyat için bağımsızlık gözlemlerle uyumlu bir varsayım görünmüyor. Buna rağmen bu kısa tarihçeden ayları eşleyerek bağımlılığı korumak daha iyi WAPE üretmedi. Korelasyon eklenince daha önceki tüm tahmin ve oracle metrikleri birebir yeniden üretildi.

| Kasım 2010 sabit 12 ay | Yöntem | WAPE % | MAE GBP | RMSE GBP | Bias % |
| --- | --- | ---: | ---: | ---: | ---: |
| Ürün | Aynı deneyde etkinlik referansı | 73,69 | 134,04 | 541,87 | +13,83 |
| Ürün | Eşleşen miktar ve fiyat, %50 referans | 73,95 | 134,52 | 550,97 | +13,06 |
| Ürün | Ayrı miktar ve fiyat, %50 referans | 73,89 | 134,41 | 555,48 | +13,11 |
| Ürün | Üç bileşen medyanı çarpımı | 73,62 | 133,91 | 570,57 | +8,24 |
| Müşteri | Aynı deneyde etkinlik referansı | 75,57 | 521,30 | 1.716,90 | −1,78 |
| Müşteri | Eşleşen miktar ve fiyat, %50 referans | 75,76 | 522,60 | 1.714,90 | +0,09 |
| Müşteri | Ayrı miktar ve fiyat, %50 referans | 75,16 | 518,42 | 1.709,70 | −1,25 |
| Müşteri | Üç bileşen medyanı çarpımı | 82,67 | 570,23 | 1.780,12 | +7,82 |

Üç bileşen, fatura sayısı × fatura başına adet × adet başına değer. Tutarın hangi bileşene duyarlı olduğunu görmek için koşullardan biri veya ikisi gerçekleşen değere ayarlandı. Bu hesaplar tahmin tarihinde erişilmeyen bilgi kullanıyor.

- Yalnız gerçekleşen fatura sayısı bilinseydi, referans bileşen tahmini 12 ayda ürün **%36,88**, müşteri **%41,96** verirdi. Fatura sayısı ve fatura başına adet birlikte gerçekleşenden alınırsa ürün **%29,03**, müşteri **%24,79**. Mayıs 2011 başlangıcında aynı iki gerçekleşen bileşenle **%37,12** ve **%20,84**. Bu sonuçlar hata mekanizmasını belirleyen koşullu tanılardır.
- Üründe erken 6 ayda gerçekleşen adet ve son 12 ay ağırlıklı ürün fiyatıyla **%17,59 WAPE**. İlk aşamadaki %17,35 tahmini farklı fiyat referansıyla hesaplanmış önceki tanı. Benzer düzeydeki bu bulgu, fiyat modelini karmaşıklaştırmaktan önce sipariş adedinin ve miktar verisinin erişilebilirliğine bakmayı destekliyor.
- 12 aylık isimli ciroda daha önce görülmemiş **675 ürün %19,72**, **1.584 müşteri %17,41** pay taşıyor. Önceden görülüp uygunluk şartını karşılamayan seri payı üründe **%30,16**, müşteride **%45,03**. Bilinmeyen kimlik ve uygun olmayan geçmiş, canlı uygulamada ayrı hata kodlarıyla ele alınıyor. Şirket cirosu, bu kohortlardan bağımsız olarak bütün geçerli satışları kapsıyor. [Canlı uygunluk](../../backend/app/monthly_sales.py) · [Eğitim kuyruğu](../../backend/app/forecast_jobs.py)

## Dört kapsamın performansı

Ana hedefler şirket <%10, ülke <%15, ürün ve müşteri <%25 WAPE. Kasım 2010 sonundan bütün adaylar pozitif brüt GBP ile ve aynı seri-aylarda değerlendirildi. Eşiklerin hiçbiri bu sabit 12 ayda doğrulanmadı. Şirket ve ülke için gün sayısına dayalı aday tutarlı halde üstün gelmedi ve canlı yöntem korundu.

| Kapsam | Önceki en düşük tarihsel 12 ay WAPE % | Bu aşamadaki 12 ay aday WAPE % | Kabul |
| --- | ---: | ---: | --- |
| Şirket | 11,46 | 11,16 · hafta günü | MAE £97.381,99 ve RMSE £148.313,12, bias −%5,75. Mayıs 2011 başlangıcında %5,43 → %5,68. |
| Ülke | 18,91 | 18,69 · hafta günü | MAE £7.649,88, RMSE £30.649,24, bias −%5,07. Erken RMSE yükseldi, Mayıs %12,66 → %12,86. |
| Ürün | 70,07 | 73,62 · bileşen medyanı | Önceki tarihsel aday korundu. |
| Müşteri | 72,51 | 75,16 · ayrı miktar ve fiyat karışımı | Önceki tarihsel aday korundu. |

Adım ve kümülatif WAPE aynı tablonun her hücresinde sırasıyla verilir. Ülke/şirket için tam hafta günü adayı, ürün/müşteri için %50 referans kullanan ayrı miktar ve fiyat deneyi gösteriliyor. İlk aşamadaki en iyi seriler karşılaştırma için eski raporda duruyor.

| Adım | Şirket % | Ülke % | Ürün % | Müşteri % |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 35,06 / 35,06 | 37,27 / 37,27 | 62,95 / 62,95 | 76,27 / 76,27 |
| 2 | 5,03 / 24,44 | 21,57 / 31,68 | 77,35 / 67,96 | 82,98 / 78,35 |
| 3 | 5,67 / 20,47 | 18,61 / 28,92 | 84,42 / 71,50 | 81,36 / 79,03 |
| 4 | 16,75 / 19,64 | 27,23 / 28,54 | 67,30 / 70,55 | 65,72 / 76,30 |
| 5 | 21,56 / 19,91 | 27,18 / 28,34 | 91,00 / 73,57 | 138,60 / 83,43 |
| 6 | 11,17 / 18,42 | 16,17 / 26,24 | 69,29 / 72,90 | 55,75 / 78,50 |
| 7 | 0,86 / 15,88 | 11,36 / 24,09 | 81,21 / 73,91 | 70,61 / 77,33 |
| 8 | 11,41 / 15,34 | 13,84 / 22,86 | 76,64 / 74,21 | 76,14 / 77,19 |
| 9 | 6,98 / 14,40 | 11,13 / 21,54 | 82,99 / 75,07 | 90,32 / 78,69 |
| 10 | 12,98 / 14,21 | 18,32 / 21,10 | 71,20 / 74,64 | 63,45 / 76,72 |
| 11 | 1,51 / 12,57 | 16,93 / 20,57 | 73,09 / 74,49 | 77,03 / 76,76 |
| 12 | 2,84 / 11,16 | 7,57 / 18,69 | 69,68 / 73,89 | 62,79 / 75,16 |

## Yeni kaynaklar ve erişim

- **Brezilya BPS.** Resmî 2021 ve 2022 CSV arşivleri 14,8 MB ve 174.709 satır. Kayıt tarihi, alım tarihi, tedarikçi ve alıcı CNPJ’si, ürün CATMAT kodu ve tedarik birimi, alıcı eyaleti, adet, fiyat ve toplam mevcut. Satır değerleri fiyat × miktarla 0,01 BRL toleransta eşleşti. Uygun kayıt değerinin **%23,84’ü** 2022 sonundan sonra sisteme girilmiş. 29.965 kayıt alımından 365 günden uzun süre sonra girildi. As-of koşuluyla 24 ayı kapsayan 14 tedarikçi var. Geliştirme protokolündeki 20 ürün, 20 alıcı ve iki bölge koşulunu hiçbiri birlikte geçmedi. Kayıt dönemi bilinirliği, bir veri setinin boyutundan bağımsız bir yeterlilik ölçüsü. [Resmî katalog](https://dadosabertos.saude.gov.br/dataset/bps) · [Kurumun kayıt açıklaması](https://www.gov.br/saude/pt-br/acesso-a-informacao/banco-de-precos)
- **BPS doğrulama tanısı.** İlk iki yılda en güçlü görünen tek tedarikçi, 37 ürün, 9 alıcı ve 7 bölgede donduruldu. 2023 dosyasında aynı adayın 12 ay WAPE’si tedarikçi toplamında **%201,61**, bölgede **%362,76**, üründe **%335,04**, alıcıda **%379,01**. Seasonal naive sırasıyla %246,90, %489,86, %545,14 ve %514,31. Ürün kohortu 2023’te kayıtlı tutarın %29,93’ünü, alıcı kohortu %28,22’sini kapsıyor. Sonuçlar brüt kayıtlı alım tutarlarıdır. Kurum kayıtları tedarikçinin bütün kanallarındaki cirosunu veya tahsilatını kapsamaz. 2024 dosyası açılmadı. [Ön kayıt](../contracts/phase2-bps-procurement-pilot.json) · [2023 kaynağı](https://dadosabertos.saude.gov.br/dataset/bps/resource/cb9c9b51-4569-428b-8d64-7641d01583bf)
- **ChileCompra.** Resmî tarihsel dosyalar 2007’ye uzanıyor. Alıcı, tedarikçi, sipariş, ürün sınıfı, fiyat, miktar ve teslim kabul durumu var. Örnek tarihsel ZIP’e doğrudan erişim doğrulandı. Her ay yaklaşık 30–150 MB. Teslim kabul durumu güçlü bir sonraki filtre. Yine de gönderim zamanı, kabul zamanı ve tahakkuk farklı. Farklı para birimleri ve ürün sınıfının SKU yerine kullanılması önce küçük bir erişim ve veri kalite pilotu gerektiriyor. [Tarihsel kaynak ve sınırlamalar](https://transparenciachc.blob.core.windows.net/oc-da/Instructivo_descargar_historico_OC_LIC.pdf) · [Sipariş veri sözlüğü](https://www.chilecompra.cl/wp-content/uploads/2026/03/Documentacion-API-Mercado-Publico-oc.pdf)
- **San Diego.** Açık arşivde en az 2009’dan başlayan satır bazında sipariş, kategori, miktar, etkin fiyat, tedarikçi ve kurum bölümü var. Bir belediyenin verdiği siparişler tedarikçinin genel satışları ve teslim edilmiş faturalarını temsil etmiyor. 333,68 MB’lık dosya indirilmedi. [Belediye veri sözlüğü ve lisans](https://data.sandiego.gov/datasets/purchase-order-vendors/)
- **Şili SII, Danimarka ve Birleşik Krallık.** Şili elektronik fatura çalışmasında satıcı, alıcı, yer, ürün açıklaması, adet ve fiyat var. Erişim Merkez Bankası’nın araştırma ve veri koşullarına bağlı. Danimarka makalesinde tek bir çokuluslu şirketin 166.183 kurumsal satış satırı incelenmiş, ham dosyanın açık dağıtımı doğrulanamadı. ALSPAC’ın Sainsbury’s kaynağı 244 müşteriye bağlı on yıllık alışveriş geçmişi içeriyor. Araştırma komitesi ve güvenli çalışma alanı gerekiyor. Bu kaynaklar açık ön elemeden daha güçlü akademik erişim adayları. Herhangi bir kurumla iletişim kurulmadı. [Şili çalışması](https://www.amse-aixmarseille.fr/sites/default/files/events/pricing_under_distress.pdf) · [Mikroveri erişimi](https://www.bcentral.cl/documents/33528/3544110/Presentaci%C3%B3n_Acceso_Microdatos.pdf/117db19c-4f41-1d42-33ba-64a8889ee3ed) · [Danimarka çalışması](https://doi.org/10.1007/s10290-023-00506-4) · [ALSPAC veri notu](https://pmc.ncbi.nlm.nih.gov/articles/PMC13760144/)

## Yayın, belgeler ve sınırlar

Eski F12 Compose manifesti `70fdebdb` kaynak revizyonuna aitti. İncelenen `641bc67` revizyonunda backend ve frontend tarafında 41 yol farklıydı. Aynı commit arşivinden kod çıkarıldı, derlendi ve temiz PostgreSQL’de dört sentetik kapsam bir uçtan uca koşuda üretildi. Dump ve model arşivi yeni PostgreSQL’e taşındı. Dört kayıtlı JSON ve yeniden üretilen 12’şer nokta ile model checksum’ları eşleşti.

Yerel commit `480b026` yeni Windows/PostgreSQL manifestini ayrı dosyada tutuyor. `check-release.mjs HEAD` ve iki dosya hash’ini kontrol eden paketli biçimi geçti. Bir baytı dahi değişen model arşivi reddedildi. `--require-compose HEAD`, güncel Compose kanıtı eksik olduğundan geçmiyor. Eski aday etiketi kendi arşivlenmiş kanıtını doğruluyor. Bu ortamda Docker ve WSL kurulu değil. Compose yeniden çalıştırılmış sayılmadı. [Yayın kontrolü](../../scripts/check-release.mjs) · [Yeni yerel manifest](f12-native-demo-manifest.json) · [Yedek üreticisi](../../scripts/native-release-evidence.py)

Teslim PDF’sinin ikinci sayfasında ülke RMSE’si £6.256,58 yerine £15.256,58 olmalı. Poster PDF ve sunum metin katmanlarında sayı yok. Düzeltme ayrı ek olarak hazırlandı. Teslim belgeleri değiştirilmedi. [Teslim düzeltme eki](delivery-country-rmse-erratum.md)

Online Retail II’nin 24 tam ayı, yeni aday için ayrı yıllık doğrulama ve bağımsız test sağlamıyor. Bu aşamada BPS’nin 2024 testi veya Dominick’s’in tüketilmiş testi yeniden açılmadı. Dört kapsamlı satışa ait yeni bağımsız sonuç yok. Daha düşük geçerli hatanın önündeki başlıca eksikler tarihli sipariş/adet bilgisi, müşteri devamlılığı ve yeni satış ayları. Bu, %25’in matematiksel olarak imkânsız olduğunun kanıtı değildir. Ana veri sözleşmesinin değiştirilmesi, lisanslı mikroveriye başvuru ve güncel Compose teslimi farklı onay ve ortam koşulları gerektiriyor. [RAD/SDD izlenebilirliği](rad-sdd-izlenebilirlik.md) · [D01](../decisions/D01-evaluation-policy.md)

Yayın doğrulaması, önceki deneylerden ayrı. İzole Git kaynak kopyasında 129 backend ve dokuz Chrome testi ile TypeScript ve Vite derlemesi geçti. Araştırma çalışma ağacında 163 backend testi, dokuz Chrome testi ve altı Node sözleşme testi geçti. Python lint ve biçim kontrolü sağlandı. Yeni kodlar worker’ın tahmin seçimini, veritabanı şemasını ve API rotalarını değiştirmiyor. 1.041.670 satırlık önceki T10 verisi, 41,607 saniye aktarım ve 79,46 ms p95 ile doğrulandı. Aynı canlı akışın yeni testlerinde kayıtların ve checksum’ların eşleştiği görüldü. Tam aktarım performansı bu aşamada tekrar ölçülmedi. [İlk T10 ve kabul sonuçları](four-scope-research-report.md#uyum-değişiklikler-ve-tekrar-üretim)

### Onay ve sonraki veri kararı

Yeni ana arşiv için tarihli gerçek alıcı ve ürün kimliği, teslim veya fatura durumunu kanıtlayan kayıt, en az 48 aylık gözlem ve 12 aylık mühürlü test öncelikli. Açık kaynakta ChileCompra teslim kabul alanı bir sonraki doğrulanabilir araştırma yolu. Önce küçük geliştirme örneğinde tek tedarikçinin en az 12 ay düzenli alıcı ve ürün kapsamı, fatura veya teslim tarihi, para birimi ve ürün kodu tutarlılığı ölçülmeli. Tam seri ve yeni test bundan sonra seçilebilir. Kurumsal fatura veya ALSPAC verisine geçiş, erişim ve etik onay gerektiriyor. V1 veri setini ve akademik teslim belgesini değiştirmek ayrı yetki gerektiriyor.

### Dosyalar ve tekrar üretim

- **Yerel yayın commit’i.** `scripts/check-release.mjs`, `scripts/native-release-evidence.py`, `docs/DEMO.md` ve `f12-native-demo-manifest.json`. Proje GitHub’a gönderilmedi.
- **Araştırma.** `audit_retail_overlap.py`, `profile_bps_development.py`, `bps_validation_pilot.py`, `order_dependence_research.py`, `retail_predictability_audit.py`, `calendar_exposure_research.py`, sipariş bağımlılığı testleri, iki araştırma sözleşmesi, bu rapor ve RMSE düzeltme eki.
- **Kaynak kullanımı.** Kaynak ZIP arşivi 1,48 MB, yerel demo PostgreSQL dump’ı 39.387 bayt, model arşivi 1.316 bayt. İndirilen üç BPS arşivi toplam 17,83 MB. XLSX denetiminde proje kilidindeki mevcut openpyxl ve et-xmlfile kullanıldı. Yeni model kütüphanesi ve GPU eğitimi yok. Son ölçümde repo ve yerel bulgular 4,13 GiB, disk boşluğu 156,01 GiB.

```powershell
$dir = 'artifacts/evaluations/goal-academic'
$sales = 'data/canonical/online_retail_II.csv'
$profile = 'data/canonical/online_retail_II.profile.json'
$plan = 'docs/contracts/experiment-v1.json'
uv run --project backend --locked --extra data python scripts/audit_retail_overlap.py data/raw/online_retail_II.xlsx $sales "$dir/overlap-reproduction.json"
uv run --project backend --locked --extra forecasting python -m app.order_dependence_research $sales $profile $plan "$dir/order-reproduction.json"
uv run --project backend --locked --extra forecasting python -m app.calendar_exposure_research $sales $profile $plan "$dir/calendar-reproduction.json"
uv run --project backend --locked --extra forecasting python -m app.retail_predictability_audit $sales $profile $plan data/raw/dominicks-oatmeal.zip docs/contracts/dominicks-oatmeal-research.json "$dir/transfer-reproduction.json"
node scripts/check-release.mjs HEAD artifacts/evaluations/release-native-head/verified-native/bundle
```

BPS şema ve dönem denetimi için `scripts/profile_bps_development.py` dosyasına resmî 2021 ve 2022 ZIP’leri verilir. `scripts/bps_validation_pilot.py`, gelişim profili ve 2023 ZIP’i olan dizini kullanır. Yeni çıktı dizininde çalıştırılır. Desteklenmeyen bir dönem geçtiğinde kesim kontrolü durur.

| Yerel kanıt | SHA-256 |
| --- | --- |
| Ham fatura örtüşmesi · `phase2-raw-overlap.json` | `0a291662faa9555ece1a4f6dcaef17e4fe77979e7448ecc2593456c5caa5e2a8` |
| Eş geçmiş ve aktarım · `phase2-retail-transfer-final.json` | `3eb93102b606135f23aa9a5bdf4475cd960d5e436dc11ec1f8890e60860b0bcf` |
| Şirket ve ülke gün maruziyeti · `phase2-calendar-exposure.json` | `afe908268459e895dccbb20fc2aef76c5c19309d219e473576c3839e3d56f08e` |
| Sipariş, fiyat ve miktar · `phase2-order-dependence-final.json` | `b8bb379848d1876345203d0a1560d55ae0e0d63f4df329eab1af37a03fccfea8` |
| BPS geliştirme · `development-profile.json` | `fcfdb6fe8094ed0b844b4ae8f68b270fa9f230e718ca861203be5e724694ef29` |
| BPS 2023 doğrulama · `validation-diagnostic.json` | `1dd92573fa657fec1e9a12f8df418b6998161e48f54bbc0a9b891e25c4db81c0` |
| Güncel yerel yayın · `f12-native-demo-manifest.json` | `c48ba9e120e0f33db84c15bb07bf0f20e42172b5d9f4c78da2e1bb3095798489` |

# Aylık ürün cirosu tahmininde hata azaltma planı

24 Kasım 2026 · Online Retail II · ürün başına GBP cinsinden pozitif satış cirosu · bir ay ileri tahmin

## Hedef ve başlangıç noktası

2.403 üründe satış arası ve son üç kapanmış ayın ürün hatasını kullanan yöntem, seçim döneminde %51,91 WAPE, daha önce incelenmiş kontrol döneminde %44,76 WAPE ve −%3,80 toplam sapma verdi. Aylık hedef en fazla %25 WAPE ve ±%5 toplam sapma. Tarihsel kontrolde sapma sınır içinde, ancak aynı gerçekleşen ciro üzerinden hedefe ulaşmak için toplam mutlak hatanın yaklaşık %44 azalması gerekiyor (19,76 yüzde puan). Fazla ve eksik tahminler toplam sapmada birbirini dengeleyebildiği için ilerlemeyi ürün-ay düzeyinde ölçeceğiz. [Aylık deney sonuçları](evidence/buyer-revenue.md) · [Kabul politikası](decisions/D01-evaluation-policy.md)

## Önceki denemelerden çıkan kararlar

| Deneme | Gözlenen sonuç | Sonraki deney için karar |
|---|---|---|
| Üç ve altı aylık ortalama, TSB | Bir ay ileri doğrulamada sırasıyla %81,51, %90,17 ve %83,05 WAPE | Aynı ayarları yeniden tarama. |
| Büyük faturaları ayırma, geçmiş müşteri sepetine dağıtma | Kontrolde %46,01 ve %46,69. Tekrar alışveriş ve günlük hareketler eklenince %45,77 | Büyük sipariş hipotezine ancak tahmin anında bilinen sipariş bilgisiyle dön. |
| Benzer ürün açıklamaları, takvim düzeltmesi | Kontrolde %46,77 ve %45,79. Takvim düzeltmesi kendi referansına yalnız 0,03 puan kazandırdı. | Bu iki yaklaşımı tek başına yeniden deneme. |
| Son on işlem günündeki satış sıklığı, son 15 gündeki satış tutarı | Tek başlarına kontrolde %46,16 ve %47,95 | Kısa süreli sıçramayı ileri taşımadan önce nedeni ve tekrar sıklığını ölç. |
| Geçmiş ürün hatasını düzeltme | Ölçülü üç aylık düzeltme %44,76 verdi. Tam düzeltme %45,04, ciro dilimlerine göre düzeltme %44,81 verdi. Yakın aylara ağırlık verme kontrolde %44,75, seçimde %52,27 verdi. | Ölçülü düzeltmeyi deney referansı olarak koru. Görülmüş kontroldeki 0,01 puanlık fark aday seçimini değiştirmek için yeterli kanıt sağlamıyor. |

Altı ayı tek başlangıçtan tahmin eden deneyler ayrı ufka ait. Tüm denemelerin dönem ve yöntem ayrıntıları [deney kaydında](evidence/denenmis-yontemler.md).

## Uygulama sırası

1. **Referansı yeniden üret.** Aralık 2010–Mayıs 2011 seçim aylarında aynı ürünler ve aynı tahmin başlangıçları için referansın ürün-ay tahminlerini çıkar. Eksik tahminleri ve sıfır satış aylarını kontrol et. Çıktı olarak gerçekleşen, tahmin, işaretli hata ve mutlak hata içeren tabloyu kaydet. Toplamlardan %51,91 seçim WAPE’si yeniden elde edilmeden aday kıyasına geçme.
2. **Hedefe hangi hataların engel olduğunu ölç.** Seçim döneminde mutlak GBP hatasını ürün ve aya göre büyükten küçüğe sırala. Düzenli satış, uzun satış arası ve geçmişi kısa ürünleri yalnız tahmin tarihinden önceki verilerle ayır. Her grubun mutlak hatasını tüm ürünlerin gerçekleşen cirosuna bölerek WAPE’ye katkısını yüzde puan olarak raporla. Seçimde kapanması gereken fark 26,91 puan. Bir grubun bütün hatası giderilse bile karşılanabilecek farkı hesapla. En büyük katkıyı yapan gruplardan örnek faturaları incele.
3. **Eksik bilgiyi hata nedeniyle eşleştir.** Stok kesintisi şüphesi baskınsa geçmiş stok ve yeniden tedarik planını, toplu alımlar baskınsa tahmin tarihinde açık siparişleri, fiyat değişimi baskınsa önceden ilan edilmiş fiyat ve promosyonları talep et. Mevcut kaynakta stok, promosyon ve planlanan fiyat alanları yok. Veri sahibiyle ürün eşleşmesini, tarihsel kapsamı ve bilginin ilk erişilebilir olduğu zamanı doğrula. Hedef ay sonunda öğrenilen değerleri özelliklerden çıkar. Aynı sırada bağımsız ürün/GBP test dönemi için izinli veri talebini başlat. [Veri kalitesi](evidence/D02-data-quality.md)
4. **Bir hipotezi eşlenmiş deneyle sına.** İlk adayı en büyük açıklanabilir hata grubuna göre seç. Örneğin açık sipariş tutarı erişilebiliyorsa hedef ay için önceden bilinen siparişleri ayır, geçmişteki kalan ciroyu tahmin et ve ikisini topla. Aynı seçim aylarında referansı, ek bilgi olmadan adayı ve ek bilgiyle adayı karşılaştır. Her ay için WAPE, sapma ve kazanılan mutlak GBP hatasını yaz. Veri gelmezse ikinci adımın hata katkısı tablosunu teslim et ve hangi bilginin eksik kaldığını kaydet. Aynı kontrol ayları üzerinde yeni ayar taraması başlatma.
5. **Bağımsız testi bir kez çalıştır.** Seçimde kabul koşullarını karşılayan aday için özellikleri, parametreleri, kohortu ve resmi kıyas yöntemini sabitle. Yeni ürün/GBP döneminin test siciliyle örtüşmediğini doğrula, ardından seçim kaydını mühürle. Her ayı yalnız o tarihte bilinen verilerle tahmin et. Haziran–Kasım 2011 görülmüş kontrol olarak kalır. Uygun yeni dönem bulunamazsa bağımsız doğrulama beklemede kalır. [Test ve yayın süreci](evidence/D07-release-decision.md)
6. **Kararı bütün eşiklerle ver.** Bağımsız aylık testte WAPE ≤ %25 ve mutlak toplam sapma ≤ %5 olmalı. Resmi kıyasa göre genel MAE en az %5 azalmalı, RMSE kötüleşmemeli. Yüksek hacimli segmentte göreli MAE artışı en fazla %5, seyrek segmentte en fazla %10 olabilir. Her koşul için ölçüm ve geçti/kaldı kararını aynı tabloya yaz. Başarısızlıkta mevcut modeli koru, kullanılan ayları sicile işle ve bir sonraki deneyi en büyük kalan hata kaynağına bağla. [Kabul politikası](decisions/D01-evaluation-policy.md)

İlk teslim, ikinci adımdaki sıralı hata tablosu ve onun gerekçelendirdiği tek veri talebidir. Her yeni deney kaydında değişen varsayımı, veri sürümünü, seçim dönemini, kıyas sonucunu ve devam/durdurma kararını birlikte sakla.

24 Kasım 2026 uygulama kaydı — 1. ve 2. adımlar tamamlandı. 3. adım için açık sipariş dökümü talebi hazırlandı. [Ölçümler, fatura örnekleri ve veri gereksinimi](evidence/aylik-urun-secim-hatalari.md)

24 Kasım 2026 — Dört XGBoost ve iki referans düzeltmesi sınandı. Seçimde öne çıkan aday tarihsel kontrolde %45,65 ile referansın gerisinde kaldı. Gerçekleşen adetlerle yapılan tanısal hesap, açık sipariş adetlerinin teminini önceliklendiriyor. [Sonuçlar ve karar](evidence/aylik-urun-yeni-adaylar.md)

### 24 Kasım 2026 · İnternetten veri araması ve takvim deneyi

[UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) fatura tarihini içeriyor. [Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail) aynı tarih aralığının son yılıyla örtüşüyor. Aramada aynı ürün kodlarına bağlanabilen tarih damgalı bir açık sipariş arşivi veya sonraki tam satış dönemi bulunamadı. [Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) başka bir perakende platformunun siparişlerini içeriyor. Mevcut 2.403 ürünün ay başındaki siparişlerini bu kaynaktan belirleyecek bir eşleme bulunamadı.

Dış veri olarak İngiltere ve Galler resmi tatillerini kullandık. Her ay, tatil dışında kalan hafta içi günlerinin oranını önceki yılın aynı ayıyla karşılaştırıp mevcut ürün tahminlerine uyguladık. Bölgesel takvimin perakendecinin işlem günlerini yaklaşık temsil ettiği varsayıldı. [2011 takvimi](https://committees.bolsover.gov.uk/Data/Joint%20ICT%20Committee/20150622/Agenda/report17196.pdf) · [2010 takvim kaydı](https://cabinet.leicester.gov.uk/documents/s13569/08422a%20app%20B%20School%20Term%20HD-CDB%20211008.pdf)

| Dönem | Referans WAPE | Tatil düzeltmesi WAPE | Düzeltilmiş sapma |
|---|---:|---:|---:|
| Seçim, Aralık 2010–Mayıs 2011 | %51,91 | %51,53 | −%0,75 |
| Görülmüş kontrol, Haziran–Kasım 2011 | %44,76 | %44,77 | −%3,77 |

Tanısal sınır için her ayın gerçekleşmelerini gördükten sonra tüm ürünlere uygulanan en iyi tek çarpanı hesapladık. Mutlak hatayı en aza indiren çarpan, gerçekleşen/tahmin oranlarının tahmini ciro ile ağırlıklandırılmış medyanıdır. Kontrol WAPE’sinin bu yöntem sınıfındaki alt sınırı %43,28. %25 için ürünlerin birbirlerine göre tahminlerinin de değişmesi gerekiyor. Bu sınır ürün bazında farklı etkiler öğrenen modelleri kapsamaz. Aday yayınlanmadı. Tekrar üretim için scripts/holiday_revenue.py aracı seçim ve kontrol hata CSV’lerinin her biriyle ayrı çalıştırılır.

24 Kasım 2026 — Ay başında medyan ve satış grubu adayları 5 puanlık düşüşe ulaşmadı. Ay içi güncelleme ilk yedi kapanmış günü ekleyince tarihsel kontrolde %36,24 WAPE verdi (8,52 puan düşüş). [Tahmin başlangıcına göre sonuçlar](evidence/aylik-ciro-guncellemesi.md)

24 Kasım 2026 — Aynı 7. gün kesiminde ek 5 puan hedefi için XGBoost, segmentli karışım ve ürün bazlı hata düzeltmesi denendi. Tarihsel kontrolde en düşük WAPE %34,43, sapma −%9,19. [Aynı gün karşılaştırması](evidence/aylik-ciro-guncellemesi.md)

24 Kasım 2026 — 7. gün deneyleri geçmiş ay başlangıçları, artık hata eğitimi, haftalık bloklar, iadeler ve karışımlarla sürdürüldü. Tarihsel kontrolde en düşük WAPE %33,53. Eşik %31,24. [Yeni sonuçlar](evidence/aylik-ciro-guncellemesi.md)

24 Kasım 2026 — Açık sipariş hareketlerinden yedinci gün durumunu oluşturan ve sipariş özelliklerinin katkısını ölçen araç doğrulandı. Gerçek koşu aynı ürünlerin tarihsel sipariş arşivini bekliyor. [Veri biçimi ve çalıştırma](evidence/aylik-ciro-acik-siparis.md)

24 Kasım 2026 — Olist sipariş ve ürün tabloları indirildi. Açık sipariş özellikleri kendi kontrolünde 16,53 puan WAPE kazandırdı. Online Retail II’ye ortak özelliklerle ön eğitim aktarımı iyileşme sağlamadı. [Dış veri ve aktarım deneyi](evidence/olist-acik-siparis-aktarimi.md)

24 Kasım 2026 — Fatura grupları, ürün fiyatı ve aktivitesi, büyük fatura bileşenleri ve kapanmış aylardan öğrenilen karışımlar sınandı. En düşük tarihsel değer %33,31 WAPE ve −%9,63 sapma. [Son karşılaştırma](evidence/aylik-ciro-guncellemesi.md)

24 Kasım 2026 — Fatura sıklığı ve tutarı, kanal bazlı eğitim ve genişletilmiş karışım sınandı. En düşük 7. gün tarihsel WAPE %33,17. [Ölçümler](evidence/aylik-ciro-guncellemesi.md)

24 Kasım 2026 — Haftalık ve günlük sıra tahminlerinden öğrenilen ürün düzeltmesi, 2.403 ürünün aynı 14.418 tarihsel satırında %33,150497 WAPE ve −%4,914875 toplam sapma verdi. İlk yedinci gün referansına göre düşüş 3,089232 puan. %31,239728 eşiğine 1,910768 puan kaldı. Chronos-Bolt aktarımı ve müşteri modelleri bu sonucu geçmedi. [Deney kodu, ölçümler ve tekrar üretim](evidence/aylik-ciro-guncellemesi.md#online-retail-ii-tahminlerinden-ürün-düzeltmesi)

24 Kasım 2026 — Ham UCI fatura saatleri, haftalık satış tahminleriyle birlikte kullanıldığında aynı kontrolde %33,112237 WAPE ve −%4,914875 toplam sapma verdi. Başlangıca göre düşüş 3,127491 puan. %31,239728 eşiğine 1,872509 puan kaldı. [Kaynak satır eşlemesi ve deney](evidence/aylik-ciro-guncellemesi.md#ham-kaynaktaki-fatura-saati)

24 Kasım 2026 — Dakika bazında birleştirilen faturaların sepet özellikleri ve haftalık tahmin, aynı kontrolde %33,038473 WAPE ve −%4,914875 toplam sapma verdi. Başlangıca göre düşüş 3,201255 puan. %31,239728 eşiğine 1,798745 puan kaldı. [Sepet deneyi](evidence/aylik-ciro-guncellemesi.md#aynı-dakikada-kesilen-faturalar-ve-sepet-yapısı)

24 Kasım 2026 — Kapanmış ay hataları, ortak stok kodları ve müşteri alışveriş takvimi sınandı. Seçim, sepet düzeltmesini tek başına tercih etti. Aynı kontrolde %33,017785 WAPE ve −%4,914875 toplam sapma ölçüldü. İlk referansa göre düşüş 3,221944 puan. Hedefe 1,778056 puan kaldı. [Karşılaştırma ve tekrar üretim](evidence/aylik-ciro-guncellemesi.md#müşterinin-ay-içindeki-alışveriş-takvimi)

24 Kasım 2026 — Sepet modeli için dokuz ay ve 21.627 eğitim satırı eklendi. Kısa ve uzun geçmiş karşılaştırması, eski tahmini girdi olarak almayan kısa geçmişli sepet farkını seçti. Aynı kontrolde %32,999009 WAPE, −%4,914875 toplam sapma ve 3,240719 puan düşüş doğrulandı. Hedefe 1,759281 puan kaldı. [Eğitim geçmişi deneyi](evidence/aylik-ciro-guncellemesi.md#sepet-modelinde-eğitim-geçmişinin-uzunluğu)

24 Kasım 2026 — Önden gelen ürünler, ortak haftalık bileşenler ve mutlak hatayla eğitim mevcut adayı geçmedi. Ürünün kendi geçmişindeki sıra dışı hareketleri kullanan düzeltme aynı kontrolde %32,978863 WAPE ve −%4,914875 sapma verdi. İlk referansa göre düşüş 3,260865 puan. Hedefe 1,739135 puan kaldı. [Geçmiş hareket deneyi](evidence/aylik-ciro-guncellemesi.md#ürünün-kendi-geçmişine-göre-sıra-dışı-satışlar)

24 Kasım 2026 — Alıcı gruplarının ciro ve fatura payları aynı kontrolde WAPE'yi %32,925429'a indirdi. Toplam sapma −%4,914875. İlk referansa göre düşüş 3,314299 puan ve hedefe 1,685701 puan kaldı. Ayrı ciro hedefleri ve daha dar büyük alıcı grubu bu skoru geçmedi. [Alıcı grubu deneyi](evidence/aylik-ciro-guncellemesi.md#düzenli-büyük-alıcıların-satış-içindeki-payı)

24 Kasım 2026 — Ham verideki sıfır fiyatlı miktar hareketleriyle yapılan hedefli düzeltme aynı kontrolde %32,878888 WAPE ve −%4,914875 sapma verdi. Başlangıca göre düşüş 3,360840 puan ve hedefe 1,639160 puan kaldı. [Ham kayıtlar ve tekrar üretim](evidence/aylik-ciro-guncellemesi.md#ham-dosyadaki-sıfır-fiyatlı-miktar-hareketleri)

24 Kasım 2026 — Miktar hareketi sonrası satış hızı, iade oranı ve iptalden sonra eşleşen fatura sinyali sınandı. En iyi yeni aday %32,880977 WAPE verdi. Tarihsel en iyi değer %32,878888 olarak kaldı. [Karşılaştırma ve tekrar üretim](evidence/aylik-ciro-guncellemesi.md#miktar-hareketi-sonrası-satış-hızı-ve-iade-tutarları)

24 Kasım 2026 — Dört ürün düzeltmesi ortak eğitildi, toplam ciro yeniden modellendi ve aynı girdilerle CatBoost denendi. En iyi değer %32,878888 olarak kaldı. Mevcut ürün dağılımını sabit tutan geriye dönük en elverişli toplam düzeltmesi, ±%5 sapmayla ancak %32,316783'e ulaştı. Kalan farkı kapatmak için ürün dağılımı da iyileşmeli. [Ağırlık, toplam ve model ailesi deneyleri](evidence/aylik-ciro-guncellemesi.md#dört-ürün-düzeltmesinin-ortak-eğitimi)

25 Kasım 2026 — Güncel girdilerle kantil üzerinden paylaştırma mevcut adayı geçmedi. Fiyatı yedinci günde bilinen değerde sabitleyip adetten öğrenilen farkı aktarmak aynı kontrolde %32,842238 WAPE ve −%4,914875 sapma verdi. İlk referansa göre düşüş 3,397490 puan. Hedefe 1,602510 puan kaldı. [Adet ve ciro karşılaştırması](evidence/aylik-ciro-guncellemesi.md#aynı-girdilerle-ciro-ve-fiyatı-sabitlenmiş-adet-eğitimi)

25 Kasım 2026 — Aynı sabit fiyatlı adet hedefiyle CatBoost ve XGBoost farkı mevcut tahmine eklendi. Aynı kontrolde %32,779714 WAPE ve −%4,914875 sapma doğrulandı. İlk referansa göre düşüş 3,460014 puan. Hedefe 1,539986 puan kaldı. [CatBoost adet deneyi](evidence/aylik-ciro-guncellemesi.md#sabit-fiyatlı-adet-hedefinde-catboost)

25 Kasım 2026 — Altı ek eğitim ayından öğrenilen fiyat farkı, ilk haftada fiyat eşleşmesi bulunan ürünlere uygulandı. Aynı kontrolde %32,647736 WAPE ve −%4,914875 sapma doğrulandı. İlk referansa göre düşüş 3,591992 puan. Hedefe 1,408008 puan kaldı. [Uzun eğitim geçmişi deneyi](evidence/aylik-ciro-guncellemesi.md#sabit-fiyatlı-catboost-için-altı-ek-eğitim-ayı)

25 Kasım 2026 — Alıcı grupları içinde eşleştirilen fiyat etkisi, büyük düzenli alıcılarda ilk hafta fiyat değişikliği görülen ürünlere uygulandı. Aynı kontrolde %32,613054 WAPE ve −%4,914875 toplam sapma doğrulandı. İlk referansa göre düşüş 3,626674 puan. Hedefe 1,373326 puan kaldı. [Alıcı grubu ve fiyat deneyi](evidence/aylik-ciro-guncellemesi.md#alıcı-grupları-içinde-fiyat-karşılaştırması)

25 Kasım 2026 — Çalışma kullanıcı isteğiyle duraklatıldı. Aynı 14.418 tarihsel kontrol satırında Huber kaybıyla %32,496015 WAPE ve −%4,914875 toplam sapma doğrulandı. İlk referansa göre düşüş 3,743713 puan ve beş puanlık hedefe 1,256287 puan kaldı. Tamamlanan tahmin dosyası yerelde saklandı. Karekökte RMSE koşusunun kontrol sonucu oluşmadı ve `main` dalına push yapılmadı. [Duraklatma kaydı ve tekrar üretim](evidence/aylik-ciro-guncellemesi.md#catboost-kayıp-fonksiyonu-ve-duraklatma-kaydı)

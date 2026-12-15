# GBP-BULK-09 ve DC-OPEN-10 · 14 Aralık 2026

Ön kayıt. İki ayrı tarihsel geliştirme deneyi. Önceden görülmüş veriler. Ağırlık aktarımı, yıllar içinde güncelleme ve üretim seçimi yok. Iowa 2021 kapalı. Her koşu 12 aylık tek başlangıçtan doğrudan aylık ürün tutarlarını tahmin eder.

## GBP-BULK-09

Online Retail II, Aralık 2009–Kasım 2010 geçmişi, Aralık 2010–Kasım 2011 değerlendirmesi, aynı 2.403 ürün ve 395 müşteri. Referans GBP-MIX-08 common (ürün) ve calendar (müşteri). Hipotez, tek bir ürünün fatura satırını kırpmak yerine siparişin tamamının büyüklüğünü ve büyük siparişlerdeki tekrar davranışını ayırmanın RMSE'yi azaltması. Her iç başlangıçta kapanmış tüm şirket fatura toplamlarının %90 kantiliyle iki sınıfı sabitle. Eşik ve tekrar özellikleri yalnız geçmişten. Kimliği bilinmeyen müşteriler müşteri modelinde yok, ürün ve şirket bütçesinde kalır. Satır düzeyinde eşik veya sipariş bilgisi sızdırma yok. Dört ay geçmiş, aylık iç başlangıçlar, kapanmış hedefler. Son dört ufukta eğitim etiketi yok.

Üç aday. Toplamı tek Tweedie ile öğren. Aynı özellikler ile normal ve büyük bileşenleri iki Tweedie ile öğren. Ayrıca iki bileşeni ayıran tahmin ve common eşit ağırlıklı karışım. Ağaç başına derinlik 3, 75 tur, eta 0,06, güç 1,5, tohum 42. calendar ile aynı takvim çarpanı ve tahmin edilen kohort toplamı. İki bileşenin payını koru. Gerçek büyük siparişler bilinse normal tahminle toplamın WAPE'si ne olurdu? Büyük sipariş tutarının yalnız yıllık seri toplamı veya ayı öğrenilirse etkisi ne? Tanılar sadece puanlamada, aday seçimine girmeyecek. Aynı yüksek tutarlı faturaların önceden görülen alıcı ve ürünlerle ilişkisini ayrıca ölç. Bilinmeyen kimlikler ayrı.

Ölçütler %30 WAPE, ±%10 bias, referansa göre en az %5 MAE iyileşmesi, RMSE artmaması. Ürün ve müşteri ayrı. Tek zaman dilimi, tohum 42 ile seri yolları eşleştirilmiş 2.000 bootstrap. CPU yaklaşık 1 dk.

## DC-OPEN-10

DataCo yerel sipariş defteri. Önceki ay başı deneyinin sevk tarihinde kayıtlı pozitif sipariş satır tutarı hedefi. Para birimi doğrulanmadığından kaynak birimi korunur. Nihai durum kullanılmaz. Şubat 2015 ilk tam geçmiş ayı. Şubat 2016–Şubat 2017 aylık 13 başlangıç, Ocak 2018 dahil. Her başlangıçta geçmişte sipariş verilmiş tüm ürünler, sıfırlar dahil. Açık sipariş bilgisi ilk ayı iyileştirse bile yıllık doğrudan katkısı düşük olabilir. Geçen yıl aynı aydaki sevk toplamından, o tahmin yılının başında zaten açık olan siparişlerin o ayda gerçekleşmiş tarihsel sevklerini ayır. Bunların yerine şimdi açık görünen siparişlerin geçmişten bilindiği varsayılan planlı sevk tutarını koy. Planı geçmiş olanları ilk aya al. Gelecekteki siparişlerin tahminini aynı bırak. Ek olarak yalnız tarihsel açık bakiyeyi çıkaran ablasyon. Birincil karşılaştırma geçen yılın aynı ayı ve yeni bakiye. Tüm yıl, ilk ay, 2–12 aylar ve açık tutarların gerçekleşen yıllık payı ayrı. Sevk bilgisinin geçmişte hemen kaydedildiği ve planın değişmediği varsayımı doğrulanamaz. Gelecek sevk zamanları ve nihai durumlar değiştiğinde çıktının aynı kaldığını test et. Aynı %30, ±%10, %5 ve RMSE sınırları ile 11/13 geçiş aranacak. CPU yaklaşık 10 sn. Bu deney GBP veya Iowa ciro doğrulamasına eklenmez.

## DC-COVER-10D · sonuç sonrası tanı

DC-OPEN-10 görüldükten sonra kayıt. Yeni model seçilmeyecek. Hipotez, en kötü başlangıçta ürün karmasının değişmesinin açık siparişlerden daha büyük bir hata kaynağı olması. Aynı 13 kayıt üzerinde güncellenmiş tahminin mutlak hatasını son üç hedef ayda satmayan ürünlere ve kalanlara ayır. Satışsızlık kalıcı çıkış kanıtı sayılmaz. Geçmiş son üç ayda da satışsız olma göstergesinin kapsadığı hatayı ölç. Referansın ilk ayı kusursuz tahmin edilse yıllık MAE en fazla yüzde kaç azalır? %5 ile karşılaştır. Maliyet bir saniye civarı.

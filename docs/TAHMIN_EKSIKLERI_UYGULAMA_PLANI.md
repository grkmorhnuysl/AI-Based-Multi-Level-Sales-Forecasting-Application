# Tahmin bölümü uygulama planı

8 Aralık 2026

Bu plan tahmin incelemesindeki beş bulguyu kapatmak için hazırlanmıştır. Çalışmanın sonunda rapor ile uygulama aynı deney sonuçlarını gösterecek, 21. gün güncellemesi doğrulanabilir satış ve tahmin kayıtlarına dayanacak, kullanıcı tahmin kapsamını görecek ve yıllık model kararı görülmemiş veriden çıkacaktır.

## Uygulama sırası

| Sıra | İş | Teslim edilecek çıktı | Bağımlılık |
| --- | --- | --- | --- |
| 1 | Rapor ve metrik tutarlılığı | Doğrulanmış metrik tablosu, güncel rapor ve sunum | Mevcut F09 çıktısı |
| 2 | 21. gün tahmininde veri kesimi | Kaynak kapsamını ve ay başı tahminini doğrulayan uçtan uca akış | Veri ve API sözleşmesi |
| 3 | Seri ve ürün kapsaması | API ve arayüzde uygunluk, elenme nedenleri ve segment kanıtları | Mevcut uygunluk kuralları ve 21. gün ürün kapsamı |
| 4 | Bağımsız yıllık doğrulama | Dört kapsam için 12 aylık hata ve kapsama raporu | İzinli, yeterli ve görülmemiş satış verisi |
| 5 | Gelişmiş modelin değerlendirilmesi | Önceden kilitlenmiş aday, referans karşılaştırması ve yayın kararı | İş 3 ölçüm tanımları ve iş 4 deney protokolü |

Yeni veri arayışı ilk işlerle birlikte başlar. Yıllık deney planı, referanslar ve aday seçim kuralı test dönemi açılmadan hazırlanır. İş 4 ve 5 aynı kilitli deneyde puanlanabilir. Böylece yeni test ayları aynı model geliştirme döngüsünde bir kez kullanılır.

## 1. Rapor ve metrik tutarlılığı

- API’nin kullandığı `f09-evaluation.json` dosyasındaki ülke test RMSE’sini F09 deney çıktısı ve kaynak özetiyle karşılaştır. Mevcut iki kanıt **£15.256,58** gösteriyor. Final raporundaki **£6.256,58** değerini düzelt.
- Ülke, ürün ve müşteri satırlarının tamamını kontrol et. Kapsam, dönem, ufuk, ölçü birimi ve gözlem sayısını metrikle birlikte eşleştir. Aynı tabloyu kullanan PDF, poster, sunum ve demo ekranlarındaki değerleri denetle.
- Teslim tablolarını mümkün olduğunda deney çıktısından üret. Elle taşınan değerler için kullanılan kaynak ve doğrulama adımını kaydet.

**Kabul ölçütü** Rapor kaynağı, teslim belgeleri ve API aynı deney için yuvarlama düzeyinde aynı değerleri gösterir. Üretilen PDF ve sunumun ilgili sayfaları görsel olarak kontrol edilir.

Mevcut kaynaklar [final raporu](FINAL_REPORT.md#yöntem-ve-deney), [F09 kanıtı](evidence/F09.md#bağımsız-test) ve [API değerlendirme çıktısı](../backend/app/f09-evaluation.json).

## 2. 21. gün tahmininde veri kesimi ve girdi kaynağı

- Veri içe aktarım sözleşmesine kaynak tarafından doğrulanmış son tam satış gününü ekle. Tamlık, kaynak manifestinde tarih aralığıyla kayıtlı olsun. Satış gerçekleşmeyen fakat kapsanan günler ile verisi eksik günler ayrı gösterilsin. Eski veri setlerinde güvenilir gün bilgisi bulunmuyorsa tam ay kaydı veya doğrulanmış kapsam bilgisi kullanılsın.
- API ayın ilk 21 gününün kapsandığını ve yöntemin kullandığı eğitim geçmişinin yeterli olduğunu doğrulasın. Arayüz bu durumu API’den alsın. Bir önceki yılın aynı ayında kullanılan işlem günü bilgisi ancak o tarih aralığı tam ise tahmini ay kapanışını etkileyebilsin.
- Ay başı ürün tahminini kaydedilmiş bir çalışmaya bağla. Kaynak veri sürümü, model sürümü, tahmin kimliği, kapsanan ürünler ve tahminin hangi tarihe kadar bilinen verilerle üretildiği kayıtlı olsun. Harici CSV yolu çalışmaya bağlanabiliyorsa aynı bilgilerle içe alınsın. Kaynağı doğrulanamayan dosyalar için metriklerin durumu ekranda açıkça görünsün. Tarihsel tekrar koşularında gerçek oluşturma tarihi ve modelin veri kesim tarihi ayrı alanlar olsun.
- Sonuçta tahmin başlangıcı, kullanılan son tam satış günü, ay başı tahmin kimliği ve metrik hesabına giren ürün sayısı gösterilsin.

**Kabul ölçütü** 5. güne kadar kapsanan veriyle 21. gün tahmini reddedilir. Kaynağın 21. güne kadar tam olduğunu doğruladığı satışsız gün kabul edilir. 22. günden sonraki satışlar tahmin değerlerini değiştirmez. Gelecek veriyle hazırlanmış ay başı tahmini güvenilir tarihsel değerlendirmede kullanılamaz. Kısmi geçmiş ay, bu ayın kalan cirosunu sıfırlayan bir kapanış işareti olarak kullanılamaz. Bu durumlar API testi ve normal tarayıcı akışıyla doğrulanır.

Mevcut giriş noktaları [veri sözleşmesi](contracts/data-v1.md), [ay sonu tahmini](../backend/app/day21_revenue.py) ve [tahmin ekranı](../frontend/src/routes/Day21Revenue.tsx).

## 3. Seri ve ürün kapsamasını görünür kılma

- Her tahmin kapsamında payda ve payı göster. Payda, tahmin kesiminde kaynakta gözlenen ve kapsama giren kimlikler. Pay, bu kimliklerden uygun bulunan ve tahmin edilen seriler. Kimliği eksik kayıtlar, yetersiz geçmiş ve desteklenmeyen boyutlar kendi nedenleriyle sayılsın.
- 21. gün güncellemesinde seçili ürün listesi ile veri kümesinin ürün kapsamını eşleştir. Kaç ürün tahmin edildiğini, bilinen cironun ne kadarının bu ürünlerde kaldığını ve kapanmış ay değerlendirmesinde WAPE paydasına hangi ürünlerin girdiğini göster.
- Deney raporunda yüksek hacimli, seyrek satışlı ve eğitim sırasında görülmemiş serileri ayrı ölç. Segment tanımlarını eğitim döneminde sabitle. Değerlendirme döneminde ortaya çıkan yeni serileri ayrıca say. Her segmentte seri sayısı, gerçekleşen ciro, MAE, WAPE ve toplam sapma yer alsın. Gerçekleşen ciro toplamı sıfırsa WAPE gerekçesi gösterilsin.

**Kabul ölçütü** API, ekran ve değerlendirme raporu aynı veri kesimi için eşleşen kapsam sayıları verir. Tam kapsam, bir ürün alt kümesi, eksik müşteri boyutu, yeni ürün ve sıfır cirolu segment örnekleri test edilir.

Başlangıç ölçümleri ve açıklar [F04 uygunluk kaydında](evidence/F04.md) ve [değerlendirme ekranı kaydında](evidence/D08-evaluation-monitoring.md) bulunur.

## 4. Bağımsız 12 aylık doğrulama

- Veri edinimini hemen başlat. Mevcut yıllık protokol için en az **36 ardışık tam ay** gerekir. Tercih, aynı işletmenin izinli satış verisi ve sahici şirket, ülke, ürün, müşteri kapsamlarıdır. Kaynak izni, zaman aralığı, veri sürümü, boyut kapsamı ve önceki testlerde kullanılmamış dönem kanıtı kaydedilsin.
- İlk protokolde 12 ay eğitim, 12 ay doğrulama ve 12 ay test ayrılır. Seçilen yöntem testten önce kilitlenir ve ilk 24 ayla yeniden eğitilir. Tek mali yıl başlangıcından 12 aylık tahmin üretilir. Her kapsam için bir aylık, ilk üç aylık, altı aylık, 7–12. ay ve tam yıllık hata ile tahmin edilen seri sayısı raporlanır. Şirket kapsamı da aynı protokolle değerlendirilir.
- Başka bir veri kaynağı bulunursa dayanak ve ölçü birimi ayrı raporlanır. Kaynağın desteklediği boyutlarda elde edilen sonuç, o veri için aktarılabilirlik kanıtı olarak gösterilir. Özgün Online Retail II ciro hedefinin yıllık doğrulaması, uygun satış ayları gelene kadar açık kalır.

**Kabul ölçütü** Test boyunca 12 tam ay ve başlangıçta sabitlenen kapsam kullanılır. Tahmin tarihinden sonraki kayıtlar değiştirilince eğitim ve tahmin sonuçları aynı kalır. Dört kapsamın yıllık sonuçları veya her açık kapsamın somut veri engeli raporda görünür. Kurum içi yıllık ürün kabulü için geçerli WAPE sınırı %30 ve mutlak toplam sapma sınırı %10’dur. Şirket, ülke ve müşteri için iş eşikleri test açılmadan ayrı onaylanır.

Mevcut dayanaklar [deney kabul politikası](decisions/D01-evaluation-policy.md) ve [mühürlü test süreci](evidence/D07-release-decision.md).

## 5. Gelişmiş modelin katkısını değerlendirme

- Yayımdaki yöntemi, geçen yılın aynı ayını kullanan referansı ve uygun bir basit alternatifi sabitle. Araştırma kayıtlarından en fazla iki gelişmiş aday seç. Adayların ay başı veya 7. gün gibi hangi anda hangi girdileri kullanabildiğini yaz. Aynı hedefi, aynı tahmin tarihini ve aynı ürün, ülke ya da müşteri satırlarını karşılaştır.
- Model ailesi, özellikler, parametreler ve kalibrasyonu doğrulama döneminde belirle. Kod, veri ve seçim kaydını kilitle. Yıllık tahmin, ay başındaki bir ay ileri tahmin ve 7. veya 21. gün ay sonu güncellemesi için ayrı deney kimlikleri ve sonuç tabloları kullan.
- Yayın kararını mevcut koşullarla ver. Aday aynı satırlarda referansa göre **en az %5 MAE iyileşmesi** sağlamalı ve RMSE’yi artırmamalı. Ürün cirosunda ilgili ufkun WAPE, toplam sapma ve segment sınırları da birlikte geçilmeli. 7. gün araştırmasında daha önce belirlenen **%30’un altında WAPE ve en fazla %5 mutlak toplam sapma** ayrı izlenir. 7. günde aynı işletmenin tarih damgalı açık siparişleri temin edilirse, bu bilgiyle ve bu bilgi olmadan eğitilen eş adayları karşılaştır.
- Sonuç geçişi desteklerse model sürümünü, tahmin API akışını ve geri dönüşü doğrula. Eşikleri karşılamayan aday için sonuç tablosu ve karar gerekçesini kaydet. Varsayılan yöntem seçim kaydına göre belirlenir.

**Kabul ölçütü** Gelişmiş modelin katkısı, görülmemiş dönemde aynı satır ve tahmin koşullarıyla ölçülür. Her eşik için ölçülen değer ve karar gösterilir. Model yayını yapılıyorsa uygulamadaki yöntem ve rapordaki yöntem aynı sürüme işaret eder.

Yöntem seçimi için [ilk model karşılaştırması](evidence/F09.md), [7. gün deneyleri](WAPE_30_ARASTIRMA_VE_DENEY_PLANI.md) ve [açık sipariş veri sözleşmesi](evidence/aylik-ciro-acik-siparis.md) kullanılır.

## Teslime hazır sayılma koşulu

- Rapor, sunum ve uygulama metrikleri doğrulanmış kaynaktan eşleşir.
- 21. gün akışı satış tamamlığını ve ay başı tahmininin kaynağını doğrular.
- Tahmin edilen ve kapsam dışında kalan seriler ölçülebilir.
- Yıllık doğrulamanın ve gelişmiş model karşılaştırmasının veri, yöntem, sonuç ve karar kayıtları teslim paketinden izlenebilir.
- Uygun yeni veri henüz sağlanmadıysa bağımsız yıllık doğrulama ve model yayını açık iş olarak kalır. Teslimde mevcut altı aylık kanıt, 12 aylık demo ve sonradan yapılan araştırmanın sonuçları kendi dönemleriyle sunulur.

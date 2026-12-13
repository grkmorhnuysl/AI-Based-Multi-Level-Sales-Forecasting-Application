# 12 aylık ciro tahminini iyileştirme planı

13 Aralık 2026 · Öncelik ürün, ikinci kapsam müşteri. Bu belge deney önerisidir. Mevcut varsayılan modeli ve kabul sözleşmesini değiştirmez.

## Başarıyı nasıl ölçeceğiz?

Tek bir kapanışta gelecek 12 ayın her biri için GBP ciro tahmini üret. Arada gerçekleşen satışlarla tahmini yenileme. Tüm seri-aylarda WAPE = 100 × Σ|tahmin − gerçek| / Σgerçek. Sapma aynı formülde mutlak değer olmadan hesaplanır. Ürün ve müşteri ayrı raporlanır. Ay içindeki 15–28. gün güncellemeleri ayrı deneydir.

[Proje kararı](decisions/D01-evaluation-policy.md) ve [yıllık ürün sözleşmesi](contracts/experiment-v2.json) WAPE ≤ %30 ve mutlak sapma ≤ %10 istiyor. Önceki çalışmadaki ±%5 sapmayı daha sıkı ikinci hedef olarak izle. Mevsimsel referansa göre MAE en az %5 azalsın, RMSE artmasın. Yüksek hacimli ve seyrek gruplarda MAE kötüleşmesi sırasıyla %5 ve %10'u aşmasın. Müşteri için aynı sınırlar öneridir ve ayrı deney kimliği gerekir.

## Mevcut hatanın kaynağı

[Önceki deney](evidence/forward-gbp.md) çıktısı artifacts/evaluations/forward-gbp.csv, başlangıç 2010-11, Aralık 2010–Kasım 2011. Önceden görülmüş geliştirme dönemi.

| Ölçü | 2.403 ürün | 395 müşteri |
|---|---:|---:|
| WAPE ve sapma | %69,89 / −%9,84 | %82,42 / −%13,65 |
| İlk 6 ay / son 6 ay WAPE | %68,14 / %71,60 | %85,50 / %79,91 |
| Satışsız ayların WAPE’ye katkısı | 10,02 puan | 21,63 puan |
| En çok hata yapan 100 serinin hatadaki payı | %45,87 | %71,55 |
| %30 için azaltılması gereken mutlak hata | £2.092.382 | £1.713.803 |

En hatalı 100 seri sonradan belirlendi. Bu listeyi model girdisi yapma. Satışsız aylardaki hatanın tamamı giderilse bile diğer hatalar aynı kaldığında ürün WAPE’si yaklaşık %59,88 olur. Bu nedenle hem sipariş oluşumunu hem sipariş tutarını ele al.

## Uygulama sırası

1. **Veriyi ve karşılaştırmayı kilitle.** [Görülmüş dönemleri](contracts/seen-periods-v2.json) kontrol et. Online Retail II’deki 24 tam ayı geliştirmede kullan. İlk 12 ayla eğitilen mevcut [betikte](../scripts/forward_gbp.py) altı aylık geçmiş gerektiğinden 7–12. aylar için eğitim örneği yok. En az 18 eğitim ayıyla her ufuk için örnek üret, mümkünse 24 veya daha fazla ay kullan. Her örnekte hedef dönemin sonu eğitim kesiminden önce veya kesimde olmalı. Ürün ve müşteri kodlarını kaynaklar arasında eşleme.
2. **Dört adayı önceden tanımla.** Yeni sözleşmede mevsimsel referans, mevcut XGBoost, iki aşamalı model ve dış veride ön eğitimli iki aşamalı model olsun. Mevcut dört temel yöntem sözleşmesini değiştirme. İki aşamalı modelde satış olasılığı ile pozitif ciro dağılımını ayrı öğren. 1–3, 4–6 ve 7–12 ayı ayrı izle. Geçmiş satış sıklığı, son siparişten geçen süre, tekrar alıcı payı, olağan sepet tutarı, büyük fatura payı ve mevsimi kullan. Uç değer eşiklerini yalnız eğitimden öğren. Gerçek tutarları ölçümde kırpma.
3. **Aktarımı sınayarak seç.** Dış kaynakta yalnız ölçekten bağımsız oranları ve zaman örüntülerini öğren. Son tahmin katmanını GBP geçmişinde eğit. Dış verili ve dış verisiz adayların özelliklerini, eğitim bütçesini ve tarihlerini eşitle. Ön eğitim doğrulama WAPE’sini düşürmüyor veya sapma sınırını bozuyorsa çıkar. Müşteri kimliği bulunmayan kaynağı müşteri eğitimine katma.
4. **Aşırı uyumu denetle.** Eğitim içinde ileri yürüyen bölmeler kullan. Normalizasyon, eksik değer kuralları, erken durdurma ve kalibrasyon her bölmenin geçmişinde öğrenilsin. Rastgele satır bölme yapma. Kesim sonrası satışları değiştirince aynı tahminlerin üretildiğini test et. Kohortu geliştirme sonunda sabitle, yeni serileri ve kapsanan ciro oranını ayrıca göster. Mümkünse birden fazla yıllık başlangıçta hataları karşılaştır. Örtüşen dönemleri bağımsız sayma.
5. **Tek seferlik kabul.** Tercihen aynı işletmeden 48 ardışık tam ay edin. İlk 24 ay eğitim, sonraki 12 ay seçim, son 12 ay hiç görülmemiş test olsun. İlk 24 ayda daha önce incelenmiş tarihleri kullanabilirsin. En az 12 ay doğrulama ve 12 ay testin görülmemiş olduğunu teyit et. Önce doğrulamada sınırları geçen en düşük WAPE’li adayı kilitle. Veri, kohort, kod ve parametre özetlerini kaydet. Sonra eğitim ve doğrulamayla yeniden eğitip testi bir kez aç. Test başarısızsa varsayılanı koru ve dönemi görülmüş olarak kaydet. Yeni denemeler için yeni test penceresi gerekir.

## Dış veri ve kullanım sınırı

[UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online_retail%2Bii) 9 Aralık 2011’de bitiyor. Aynı satışların başka bir kopyasını bağımsız doğrulama sayma. Ek GBP verisinde kapanış tarihleri, anonim ürün ve alıcı kimlikleri, fatura, miktar, fiyat ve iptal bilgisi iste. Özellikle tahmin anında kayıtlı açık sipariş, stok ve kampanya bilgilerini [özellik sözleşmesine](contracts/feature-availability-v1.json) göre kontrol et.

[Chicago Booth Kilts Center, Dominick’s](https://www.chicagobooth.edu/research/kilts/research-data/dominicks) akademik araştırma verisi. Yerel wtbr.csv ile geliştirme, yeni Bath Soap kategorisiyle kategori aktarımı sınanabilir. Aynı zincirin iki kategorisi işletmeler arası bağımsız test sayılmaz. Parasal serileri GBP ile toplama. Haftalık fiyat, paket adedi ve kalite kodlarını kod kitabından doğrula. Takvim eşlemesi doğrulanmadan aylık puan yayımlama.

- Yeni CSV arşivi data/raw/dominicks/wbat-csv.zip, SHA-256 EC4B8E296B950B48FA658F2AA9FF11B539667061C2774AE176D2236B6E49AF0A. ZIP CRC geçti. 1.644.557 satır, 600 UPC, 93 mağaza, 266 hafta. UPC–mağaza–hafta anahtarında tekrar yok. Arşivdeki wbat.csv kullanılacak. wbat.zip aynı kategorinin eski SAS biçimi, ikinci kaynak sayılmaz.
- 262–265 ve 284–285. haftalar eksik. Sıfırla doldurma. 128–261 ve 286–399 aralıklarında mağaza sürekliliğini ayrıca doğrula. İlk blokta geliştirme, ikinci blokta önceden kilitlenen modelle kategori testi yap. Örneklerin girdi ve hedef pencereleri aynı kesintisiz blokta kalsın. Bu plan hazırlanırken yalnız kimlikler ve hafta kapsamı incelendi.
- M5 adedi, Olist siparişleri ve geçmiş Dominick’s departman sonuçları yardımcı araştırmadır. Bunlardan GBP doğruluk iddiası çıkarma.

## İlk teslim

Önce veri kapsamı ve sızıntı testleri, ardından dış verisiz iki aşamalı model, sonra eş koşullu aktarım karşılaştırması. Her aday için WAPE, sapma, MAE, RMSE, seri sayısı, kapsama, ufuk ve segment tablosu üret. %30 sağlanamazsa kalan hatayı GBP olarak açıkla. Ürünleri eleyerek veya ayları tek yıllık toplamda birleştirerek hedefi geçmiş sayma.

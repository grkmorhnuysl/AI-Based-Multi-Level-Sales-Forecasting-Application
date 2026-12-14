# İkinci aşama · 13 Aralık 2026

İlk deneyden sonra ve aşağıdaki koşulardan önce yazıldı. Her ikisi de geliştirme. Test yok.

## CER-MIX-02

Yoğun SALE sınıfı sonradan bilinince %29,60 görüldü. Geçmişten zamanlama öğrenilebilirse ciro dağılımına ek bilgi sağlayabilir. CER-DIST-01 ile birebir aynı kohort, dönem, sıfır ve maske, middle ve peer55 kıyası. İki ayrı sınıf ormanının koşullu dağılımlarını geçmişten eğitilen lojistik XGBoost olasılığıyla karıştır ve %55 kantili al. Sabit geçmiş olasılıkla karşılaştır. Sınıf içi büyüklük ormanları önceki ayarlarda. Sınıflandırıcı 60 tur derinlik 3 öğrenme 0,06. Aynı kabul sınırları. Koşu tahmini 3 dk, iki CPU iş parçacığı. Gerçek sınıfla ayrıca hesaplanan senaryo salt tanı.

## IA-REV-01

Iowa Department of Revenue toptan aylık ürün net USD. Ocak 2012–Aralık 2013 döneminde hiç eksik tutarlı ayı olmayan ve en az 6 pozitif ayı olan tüm ürünleri dondur. Mağaza sipariş defterinde tüm kaynak ayı mevcutsa kayıtsız ürün-ay sıfır kabul edilir. Eksik tutarlı satır varsa ilgili ürün-ay bilinmiyor. Negatif gerçekleşmeler korunur. Raporlama değişimi riski ayrıca değerlendirilecek. 2014-01 … 2016-01 aylık 25 sabit başlangıç, kesime kadar genişleyen eğitim, her birinde 12 çıktı. Sonraki yıllar fiziksel olarak kapalı. 2012 öncesi, diğer işletmeler ve para birimleri eğitime girmeyecek.

Hipotez, satış yapılan mağaza sayısındaki değişim ve geçmiş mağaza başı ciro, ürün yaşam döngüsünü 12 ay önceki tutardan iyi yansıtır. Referans mevsimsel naif, eksikse geçmiş yıllık ortalama. Adaylar geçmiş 12 ay medyanı, yakın dönem ağırlıklı seviye ve geçmişten ortak mevsim endeksi, yalnız geçmiş tutarlarla global %50 kantil, mağaza ve birim değişimi eklenmiş %50 kantil ve aynı özelliklerle Tweedie ortalaması. Son iki tahminin sabit eşit karışımı medyan ve ortalama arasındaki ödünleşimi sınar. Her ağaç modeli derinlik 4, 80 tur, öğrenme 0,07, tohum 42, yaklaşık 5 dakika CPU ve 3 GiB hedef. Eğitim başlangıçları üç ay aralıklı, 12 aylık geçmiş ve yalnız kapanmış etiketler. Doğrulama sonuçlarına göre ayar yapılmaz. Birincil WAPE eşit başlangıç ortalaması, MAE/RMSE ve bias havuzda. Araştırma kapısı %30, ±%10, en az 20/25, MAE ≥ %5 iyileşme, RMSE artmaması, geçmiş son yıl ilk %20 ve bilinen ayların en az yarısında pozitif satış olmayan segmentte sırasıyla %5 ve %10 MAE koruması. Bağımsız yıl ancak kalite, seçim kilidi ve geliştirme kapıları geçerse açılabilir. Ayrı bir işletme ve hedef, GBP veya WCER sonucunun yerine geçmez.

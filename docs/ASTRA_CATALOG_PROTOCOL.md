# IA-CATALOG-04 · 14 Aralık 2026

İlk çalıştırma öncesi plan. 2018, 2019 ve 2020 Ocak başlangıçları görülmüş geliştirmedir. Yeni test açılmayacak. 2012 başından bir önceki Aralık sonuna dek en az bir işlem satırı olan **her ürün kodu** dahil. Satıştan kalkmış olanlar dahil 12 ayrı ileri ay tek seferde verilecek. İlk kez hedef yılda görünen kodlar için kimlik tahmini yok. Tutar ve adetleri ayrı göster. Defterde kayıtsız ay, aylık kaynak bütünlüğü varsayımıyla sıfır kayıtlı sipariş. Açık tutar eksikliğini bilinmiyor olarak koru. Yalnız değerlendirme için her ay sipariş bildirimi olan mağazaların ciro payını ölç. Bu koşulu eğitime veya ürün seçimine uygulama.

Referans geçen yılın aynı ayı. Eski 2.166 üründe IA-FWD-03 çıktıları değişmeyecek. İlave ürünlerde üç seçenek önceden sabit.

1. Mevsimsel yedek. Eski modelin toplam kazanca katkısını ayırır.
2. Eski store50 ağacını geçmişi kısa ürünlerde yeniden eğitmeden uygula. Ortak takvim endeksini orijinal gruptan al.
3. Yaşam döngüsü. 2013'ten itibaren her üç ayda geçmişte görülen ek ürünlerden, yalnız kapanmış aylık etiketlerle ayrı global medyan öğren. İlk görülmeden beri süre, mağaza kapsamı, etkin fiyat ve satış boşluğuyla kısa geçmişteki yıllık ortalama yanlılığını azaltmayı bekliyoruz. Ölçek son yıl içinde ilk kayıttan itibaren bilinen aylık ortalama, alt sınır 1 USD. Aynı XGBoost derinlik 4, eta 0,07, 80 tur, 42 tohum. Ağırlık ölçek. Sonradan parametre araması yok. Yaklaşık 3 dakika, en çok iki model iş parçacığı.

Başarı ölçüleri tüm bilinen ürünlerde ve ayrıca ek ürünlerde mevsimsele karşı ortalama WAPE ≤ %30, havuz mutlak bias ≤ %10, en az %5 MAE kazancı, RMSE artmaması, 3/3 WAPE geçişi. Yüksek hacim ve seyrek MAE toleransı %5 ve %10. Son 12 ayda ilk kez görülen ürünler ayrıca raporlanacak. Önceki çalışmanın WAPE paydasını değiştirme. Ürün yollarını koruyan 2.000 örnekli eşleştirilmiş bootstrap. Kapsamı genişletmek önceki bağımsız kanıtı genişletmez. Açık ürün kodlu gelecek kataloğu olmadığı için tüm ciroya göre sıfır yedekli duyarlılık analizi ayrıca yapılır. Üretim terfisi yok.

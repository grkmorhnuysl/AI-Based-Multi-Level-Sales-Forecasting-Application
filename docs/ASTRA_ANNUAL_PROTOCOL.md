# IA-ANNUAL-18 · 14 Aralık 2026

Hipotez — yıllık ürün payını ayrı öğrenmek aylık gürültüyü azaltır. [Athanasopoulos vd.](https://otext.robjhyndman.com/publications/temporal-hierarchies/) farklı zaman ölçeklerini birleştirmeye dayanak sağlıyor. Burada basit oransal dağıtım kullanılır.

Iowa USD, 2012 başlangıcı, Ocak 2018/19/20 genişleyen geliştirme pencereleri. 2021 ve sonrası okunmaz. Her çeyrek en az 24 ay geçmiş ve tam 12 ay kapanmış etiket. Son 12 ay ≥9 pozitif ay düzenli, diğer bilinen kodlar risk_mix. Tüm bilinen kodlar birincil, sabit kohort ikincil. Bilinmeyenler sıfır tanısı. Ana referans risk_mix, ek karşılaştırma repeat_tw.

Birincil annual — şirket yıllık cirosundaki payın yıllık değişim çarpanı, geçmiş ciro ağırlıklı Tweedie 1,5 ve mevcut takvim bütçesi. Dağılım repeat_tw aylık oranları. Ayrıştırma için yalnız şirket takvimi (calendar), %50 yıllık uzlaştırma (half) ve aynı dağılımda önceki yılın sabit payı (persist). Yıllık seviye hatası ayrıca raporlanır. Tanı modellerinden seçim yok. Tohum 42, 80 tur, derinlik 4, iki CPU iş parçacığı, hedef 2 dakika.

Üçünde de WAPE ≤ %30, mutlak birleşik bias ≤ %10, birleşik MAE kazancı ≥ %5, RMSE artışı yok. Hacimli ve seyrek MAE artışı en fazla %5 ve %10. Eşleştirilmiş 2.000 ürün yolu bootstrap WAPE farkı üst sınırı sıfır altında. Ek katkı için repeat_tw karşısında ortalama WAPE ve birleşik RMSE kötüleşmemeli. Bağımsız test ve üretime geçiş yok.

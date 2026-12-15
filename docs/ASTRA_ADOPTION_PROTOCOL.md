# IA-ADOPTION-21 · 14 Aralık 2026

Ön tanı risk_mix, 2018–2020. İlk kez önceki 12 ayda görülen 2.383 kodun 764'ü hedef yılda sıfır. Yıllara göre cironun %2,63–4,11'i ve mutlak hatanın %8,09–8,80'i. IA-REPEAT-05 tekrar oranı ilk sipariş tarihine göre izleme süresini eşitlemedi. [Deneme ve tekrar ayrımı](https://www.brucehardie.com/papers/eks.pdf) tüketici düzeyinde ele alınmış. Burada birim mağaza, ilk gözlem ürünün gerçek lansman tarihi olmayabilir.

Hipotez — ilk kez sipariş veren mağazaların izleyen 1 ve 3 ayda tekrar sipariş oranı, ilk sipariş miktarına göre yenileme hacmi ve yeni mağaza akışı ilk stoklama ile kalıcı talebi ayırabilir. Tam izleme süresi olmayan mağaza oran paydasına girmeyecek. Takip yoksa eksik değer, uygun mağazada hiç tekrar yoksa sıfır. Kesimde mevcut sipariş kayıtları dışında planlı dağıtım veya stok bilgisi varsayılmayacak.

Iowa USD 2012–2020, her üç ayda 12 ay geçmiş ve kapanmış 12 hedef ay. Genişleyen Ocak 2018/19/20, bağımsız test yok. Son 12 ayda ilk kez sipariş kaydı görülen tüm kodlar. Diğerleri aynen risk_mix. Ana aday snapshot + eşit izleme özellikli XGBoost medyan. Aynı uzman yalnız snapshot ve aynı tam tasarım Tweedie ortalama tanıları. Parametreler mevcut PARAM ve MEAN, 80 tur, tohum 42. İki CPU iş parçacığı, yaklaşık 2 dakika.

Ana referans risk_mix. Yeni kodlarda birleşik MAE en az %5 düşmeli, RMSE ve mutlak bias artmamalı. Üç başlangıçta da WAPE düşmeli, 2.000 eşleştirilmiş ürün yolu bootstrap farkı üst sınırı negatif olmalı. Ek özellikler yalnız snapshot karşısında da MAE düşürmeli. Tüm bilinenlerde ayrıca WAPE ≤ %30 üç başlangıçta, mutlak bias ≤ %10, MAE en az %5 düşüş ve RMSE artmama koşulları. 2021 ve sonrasını kullanma.

Skorlar incelenmeden yapılan düzeltme — ilk deneme 762f509edd4d0bb5 geçersiz. 2012 başlangıcında daha önceki kayıtlar bilinmediği için ilk 12 ayda görülen yerleşik ürünleri lansman gibi öğrenme riski var. İlk eğitim kesimi 24 ay. Önceki yıl boyunca kaydı olmayan ve izleyen 12 ayda ilk kez görülen kodlar. 2014 Ocak itibarıyla her eğitim kohortunun öncesinde en az bir yıl kayıt var. Daha eski kesintiler hâlâ ayırt edilemez.

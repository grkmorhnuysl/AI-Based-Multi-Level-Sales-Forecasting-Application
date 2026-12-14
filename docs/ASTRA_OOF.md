# IA-OOF-02 · geliştirme protokolü

13 Aralık 2026. 2017 kilitli modelin RMSE bozulması görüldükten sonra tasarlandı. O yılın skorları hiçbir ağırlıkta, eğitimde veya bu deneyin karşılaştırmasında kullanılmayacak. Bu tasarım seçim yanlılığı riskini tamamen kaldıramaz. 2018 ve sonrası kapalı kalır.

Hipotez, seri bazında geçmişteki büyük hataların güvenilirlik ağırlığını belirlemesiyle store50 ve seasonal arasındaki seçimin iyileşmesi. Önce 2014-01 tahminlerinin 12 ayının kapanmasını bekle. Ocak 2015–Ocak 2016 arasında 13 başlangıçta kapanmış eski tahminlerden ürün başına tek ağırlık öğren. Her hedef ay için yalnız en eski tahmini alarak aynı gerçekleşmeyi iki kez sayma. Karesel hatayı minimize eden [0,1] aralığındaki store50 ağırlığını global en küçük kareler ağırlığına doğru 12 gözlem kadar daralt. Global ağırlık tek başına ayrıştırma kontrolü. Aynı kapalı hatalardan geçmiş yıllık ortalamaya göre ölçekli mutlak hata %80 kantilini hacim ve ufuk katmanında store50 için hesapla. Aralığın hedefi yaklaşık %80 ampirik kapsama. Bağımsızlık veya dağılımdan bağımsız garanti yok.

Aynı sabit 2.166 ürün, iki referans. Yeni kapı store50 karşısında hem MAE hem RMSE azalsın, seasonal karşısında ana kurallar ve en az 11/13 WAPE geçişi sağlansın. Tek örtüşmeyen tam pencere ile yeni test açma gerekçesi oluşturmaz. CPU birkaç saniye, model eğitimi gerektirmez, rastlantısallık yok.

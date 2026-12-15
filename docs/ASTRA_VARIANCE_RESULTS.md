# ASTRA 28–30 · 14 Aralık 2026

[28 ve 29 protokolü](ASTRA_VARIANCE_PROTOCOL.md) · [30 protokolü](ASTRA_ANALOG_PROTOCOL.md). Tümü geliştirme verisidir. Varsayılan değişmedi.

## IA-VARIANCE-28

astra_inner.py ile üç aylık aralıklarla kapanmış geçmiş tahminler ve astra_variance.py ile oynaklığa göre iki ağırlık vektörü öğrenildi. artifacts/evaluations/astra/iowa/catalog/variance/e6d0ab7c982b7069. Ocak 2018–20 ortalama WAPE %25,194, price3 %25,217, phase %25,185. MAE 902,03 → 901,10, RMSE 7.687,50 → 7.719,66 ve bias −%6,45 → −%6,55. Eşleşmiş fark aralığı [−0,084, +0,037] puan. İki yıl geçti, 2020 %31,14 ve −%11,46 bias. Dokuz ek başlangıçta %24,789 ile iki referansın her birini 8/9 geçti. Tek ağırlık vektörü %24,790. Farklı yedek kuralları ve örtüşen ufuklar nedeniyle ek başlangıçlar ayrı tutuldu. Risk ağırlığı katkısı zayıf ve ana RMSE kötüleşti. 2021 veya sonrasına geçilmedi.

## GBP-BOUND-29

astra_gbp_bound.py · artifacts/evaluations/astra/gbp/bounds29. Online Retail II, 2.403 ürün, Aralık 2010–Kasım 2011 tek görülmüş yıl. Mevsimsel naif %93,552, ortak kantil %64,783, takvim %66,205 WAPE. Gerçekleşmeyle her ürüne kusursuz sabit çarpan seçilse sırasıyla %47,42, %46,26 ve %45,88. Her hücrede bu üç ham tahmin arasındaki en iyi konveks birleşim bile %39,245. En yüksek tahmini geçen gerçekleşmeler 22,103 puan getiriyor. Bu hesap sadece belirli adayların sınırını gösterir. Gerçekleşmeden yararlandığı için tahmin veya genel tahmin edilebilirlik sınırı olarak kullanılamaz.

## GBP-ANALOG-30

astra_analog.py · artifacts/evaluations/astra/gbp/analog30_gbp. İlk analog30 çıktısı ölçek hatası nedeniyle geçersiz. Dönüşüm ve bütçe interpolasyonu için test eklendi. Aynı dönem ve kohortta yalnız gecikme ve ölçek %68,896, alışveriş geçmişi eklenince %68,546. Bias −%9,84. Ortak kantile göre MAE 117,84 → 124,68 £, RMSE 520,45 → 558,61 £. Ürün yolu bootstrap WAPE farkı [2,74, 4,99] puan. Seyrek MAE %24,62 arttı. Satın alma değişkenleri küçük katkı sağladı. İlk yıl içinde 9–12 aylık kapalı hedef bulunmadığından bu ufuklarda sekizinci ay dağılımı kullanıldı. Bütçe sabitken ürünler arası dağıtım daha kötü. Aynı karışımda yeni ağırlık arayışı yerine uzun perakende geçmişi ve tahmin anında belgelenmiş sipariş veya promosyon planı gerekiyor.

# Yüksek cirolu SKU hata analizi

2024 ve Ocak–Ağustos 2025 tahminleri özgün kohortlarıyla değerlendirildi. Aşağıdaki farklar SKU'yu çıkarmadan hesaplanır. WAPE katkısı, SKU'nun mutlak hata toplamındaki model eksi referans farkının kohortun gerçek USD cirosuna oranıdır. Bias katkısı işaretli hata farkına aynı paydayı uygular. RMSE, SKU'nun o dönemdeki ayları üzerinden hesaplanır.

| Dönem | SKU | SKU RMSE Seasonal Naive → model, USD | Birleşik WAPE farkına katkı, puan | Birleşik bias farkına katkı, puan | Gerçek ciro payı |
| --- | --- | ---: | ---: | ---: | ---: |
| 2024 | 38178 Tito's Handmade Vodka | 182.887 → 395.050 | +0,505 | −0,020 | %2,96 |
| 2024 | 1799 Captain Morgan Original Spiced Barrel | 138.281 → 480.507 | +0,607 | −0,219 | %1,75 |
| 2024 | 38008 Smirnoff 80PRF PET | 45.201 → 216.656 | +0,277 | −0,033 | %0,65 |
| 2025 Oca–Ağu | 38178 Tito's Handmade Vodka | 153.964 → 338.726 | +0,462 | −0,600 | %3,13 |
| 2025 Oca–Ağu | 1799 Captain Morgan Original Spiced Barrel | 91.725 → 292.542 | +0,474 | −0,054 | %1,33 |
| 2025 Oca–Ağu | 38008 Smirnoff 80PRF PET | 61.714 → 140.360 | +0,166 | +0,021 | %0,59 |

Üç SKU, SKU bazındaki pozitif kare hata artışlarının 2024'te %92,47'sini ve 2025 sekiz ayda %87,91'ini taşıdı. 2024 ürün WAPE'si %27,82'den %24,40'a, 2025 WAPE'si %29,52'den %25,06'ya indi. Aynı dönemlerin ürün RMSE'si sırasıyla 11.041,93 → 14.842,26 ve 12.330,53 → 13.097,29 USD oldu.

## Satış hacmi ve işaret

- **38178:** Ağustos 2025 gerçek ciro 1.858.656 USD, Seasonal Naive 2.202.566 USD ve model 1.205.840 USD. Şişe sayısı yıllık %15,61 düştü. Şişe başı satış 28,50 USD düzeyinde kaldı. Model daha sert bir düşüş tahmin etti.
- **1799:** Mart 2025 gerçek ciro 1.383.782 USD, Seasonal Naive 1.383.389 USD ve model 708.364 USD. Şişe sayısı %2,73 artarken şişe başı satış %2,63 azaldı. Kasım 2024'te model 762.825 USD, gerçek 2.129.433 USD oldu. Mart ayındaki eksik tahmine rağmen sekiz aylık model bias katkısı +0,187 puan. Diğer aylar işaretli hatayı dengeleyebiliyor.
- **38008:** Mart 2025 gerçek ciro 626.434 USD, Seasonal Naive 457.560 USD ve model 258.315 USD. Şişe sayısı %36,91 arttı ve şişe başı satış 22,13 USD'de kaldı. Net dönem bias katkısı Seasonal Naive'a kıyasla +0,021 puan değişti. Tek büyük ay ile toplam işaretli hata farklı bilgi taşır.

Kayıtlar büyük hacimli aylarda eksik tahmini ve bu hücrelerin kare hata etkisini gösteriyor. Göreli hedefi önceki ölçeğe bölen ve MAE kaybını en aza indiren model, çoğunluk için mutlak hatayı düşürürken yüksek hacimdeki uç değerleri yakalayamayabilir. Kampanya, stok veya dağıtım etkisi gözlenmediği için mekanizma hipotez düzeyinde kaldı.

Yüksek cirolu ürünler için önceden tanımlanmış RMSE takibi, hibrit model, ağırlıklı kayıp ve fallback gelecekte araştırılabilir. Bu denetim orijinal sonuçları ve tüm serileri korudu. [SKU düzeyinde sayısal kanıt](scientific-evidence.json) · [Model yöntemi](../../scripts/iowa_phase_five_models.py)

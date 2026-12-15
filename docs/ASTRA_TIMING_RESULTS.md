# Satış ayının ve tutarının ayrı öğrenilmesi

14 Aralık 2026 · [Iowa dağılım protokolü](ASTRA_TIMING_PROTOCOL.md) · [Ağırlıklar](ASTRA_RISK_PROTOCOL.md) · [GBP deneyi](ASTRA_GBP_PROTOCOL.md)

**Karar.** Üç deney de geliştirme aşamasında kaldı. 2018–2020 Iowa ve Aralık 2010–Kasım 2011 Online Retail II dönemleri önceden görüldü. Bağımsız test açılmadı. Her Ocak Iowa'da ve Kasım 2010 kapanışında GBP'de tek seferde 12 ayrı ay üretildi. Yıllar içinde gerçekleşmelerle güncelleme yapılmadı.

## Iowa · geniş ürün listesi

2.166 sabit ürünün kilitli tahminleri aynen korundu. Ek ürünler tahmin tarihinde bilinen diğer bütün kodlar. Yeni alt grup, önceki 12 ayda ilk kez görünenler. Hedef yılda ortaya çıkan bilinmeyen kodlar ayrı [kapsam raporunda](ASTRA_CATALOG_RESULTS.md). Tabloda WAPE üç başlangıcın eşit ortalaması, bias ve hata tutarları ürün-aylar havuzunda. Ürün bazındaki iadeli örnekleme aralıkları üç yılı aynı yolda tutuyor. Ortak takvim şoklarını kapsamıyor.

| Ek ürünlerde yöntem | WAPE % | Bias % | MAE USD | RMSE USD | MAE kazancı % |
|---|---:|---:|---:|---:|---:|
| Yaşam döngüsü (life) | 47,697 | −21,70 | 430,37 | 3.985,945 | — |
| Geçmiş sipariş aralıkları | 47,630 | −21,85 | 429,81 | 3.998,172 | 0,13 |
| Aralıklar, kategori ve tedarikçi | 47,634 | −21,57 | 429,58 | 3.995,621 | 0,18 |
| İki aşamalı medyan (hurdle) | 45,622 | −20,46 | 411,90 | 4.040,003 | 4,29 |
| Tek ağırlık grubu | 46,873 | −18,87 | 423,07 | 3.937,531 | 1,70 |
| Olasılık grupları, kısıtlı | 45,513 | −18,83 | 411,00 | 3.985,941 | 4,50 |
| Olasılık grupları, kısıtsız | 45,525 | −19,05 | 411,13 | 3.987,779 | 4,47 |

### IA-TIMING-06

Ek ürünlerin 218.808 ürün-ayının %17,63'ünde pozitif işlem tutarı var. Satış olasılığı Brier skoru 0,0546, son yıl pozitif ay oranıyla 0,0717. Ölçek ağırlıklı eğitim sınıf oranı 0,4422 Brier verdi. Bu sabit oran yüksek cirolu ürünlere ağırlık verdiği için eşit ağırlıklı Brier için zayıf bir kıyas. Kategori kodu sayısı 2016'dan 2017'ye 98'den 53'e düştü. Kodların zaman içindeki anlamlarının korunduğu doğrulanamadı. Akran özellikleri sadece ek grupta aynı son gözlenen kodu paylaşan diğer ürünlerin geçmişinden hesaplandı.

Koşullu medyanın yaşam döngüsüne göre ortalama WAPE farkı −2,075 puan. 2.000 eşleştirilmiş ürün örneğinde aralık [−2,785, −1,366]. Ancak havuz WAPE'sinin %48,208'den %46,139'a düşüşünün 2,041 puanı sıfır gerçekleşen aylara daha düşük tahmin verilmesinden geldi. Pozitif aylardaki katkı 42,599'dan 42,571 puana indi. Yıllık ürün toplamı yaşam döngüsü tahmininde sabit tutulduğunda havuz WAPE %48,070. Kazanç büyük ölçüde satış hacmini değiştiriyor.

Yeni alt grupta ortalama WAPE %77,39 → %71,96. Buna karşılık sıfır tahmin verilen hücrelerin gerçek ciro payı %1,22 → %20,05. RMSE 228,42 USD yükseldi. Pozitif satışların zamanlaması hâlâ riskli.

### IA-RISK-07

2014, 2015 ve 2016 Ocak başlangıçları için geçmişten yeniden eğitilen 1.913, 2.854 ve 3.615 ek üründeki kapanmış 12 aylık tahminlerden ağırlıklar öğrenildi. 2017 ve sonraki hedefler ağırlık öğrenimine katılmadı. Modeller sonraki tarihlerde geçmiş verilerden yeniden eğitildi. Kısıtlı ağırlıklar kalibrasyonda MAE'yi %5,16, RMSE'yi %2,48 düşürdü. Optimizasyon yedek modele dönmedi.

| Satış olasılığı | life | hurdle | Tweedie |
|---|---:|---:|---:|
| %50 altı | %0 | %100 | %0 |
| %50 dahil, %90 altı | %48,65 | %8,10 | %43,24 |
| %90 ve üzeri | %41,28 | %24,17 | %34,54 |

Ek grupta yaşam döngüsü karşısında üç başlangıçta da WAPE geriledi. Ortalama fark için ürün bootstrap aralığı [−2,689, −1,727] puan. MAE kazancı %4,50 ile %5'in altında kaldı. RMSE farkı bir sentten küçük. Son yıl ilk kez görünenlerde MAE %6,18 düştü fakat RMSE 237,71 USD arttı.

| Tüm bilinen kodlar | WAPE % | Bias % | 1–3 / 4–6 / 7–12 ay WAPE % |
|---|---:|---:|---|
| 2018 | 22,65 | −5,59 | 20,05 / 21,58 / 24,21 |
| 2019 | 24,54 | −3,31 | 22,01 / 24,71 / 25,48 |
| 2020 | 33,07 | −10,96 | 25,05 / 39,60 / 33,12 |

296.784 tahminde ortalama WAPE %26,751, standart sapma 4,534 puan, havuz WAPE %27,079, toplam bias −%6,822. Tüm bilinen ürünler için yaşam döngüsüne göre MAE %1,47 düştü. WAPE geçişi 2/3. %80 süreklilik yok. Önceki yalnız çekirdeği ölçen %22,61 ayrı tutuldu.

## GBP-MIX-08 · Online Retail II

Aynı ay ve kapsam içinde her modele calendar ile aynı tahmin bütçesi verildi. Müşteri ve ürün toplamları birbirine veya şirket cirosuna eşitlenmedi. Tahmin edilen bir ayın toplamı değişmediğinden kapsam bias'ı da değişemez. Yalnız şirket geçmişi, yerel işlemler ve kapanmış eğitim etiketleri kullanıldı. Iowa'dan veri veya ağırlık taşınmadı.

| Kapsam | Yöntem | WAPE % | Bias % | MAE £ | RMSE £ |
|---|---|---:|---:|---:|---:|
| Ürün | calendar | 66,205 | −9,841 | 120,43 | 513,27 |
| Ürün | Oransal medyan | 65,032 | −9,841 | 118,29 | 522,69 |
| Ürün | Ortak kantil | 64,783 | −9,841 | 117,84 | 520,45 |
| Ürün | Eşit karışım | 65,364 | −9,841 | 118,90 | 515,62 |
| Müşteri | calendar | 76,080 | −13,646 | 524,80 | 1.734,47 |
| Müşteri | Oransal medyan | 76,714 | −13,646 | 529,17 | 1.771,44 |
| Müşteri | Ortak kantil | 76,259 | −13,646 | 526,03 | 1.770,83 |
| Müşteri | Eşit karışım | 75,969 | −13,646 | 524,03 | 1.749,23 |

Ürün ortak kantilinde MAE %2,15 düştü ve WAPE farkının ürün örnekleme aralığı [−2,283, −0,378] puan. Sıfır satışların katkısı 8,774 → 6,813 puana indi, pozitif satış hatası ise 57,431 → 57,969 puana yükseldi. Ufuk WAPE değerleri %60,24 / %71,15 / %64,48. Müşteri eşit karışımının fark aralığı [−0,880, +0,678]. Müşteri satışlarını iyileştirdiği sonucuna varılamaz. 12 aylık eğitim ile dört aylık geçmiş gerektiren örneklerde en uzun öğrenilen ufuk sekiz ay. Son dört ay yalnız ağacın genellemesine ve önceki yıl takvimine dayanıyor.

## Karar

Hiçbir aday üretim için seçilmedi. Sıfırların daha iyi sınıflandırılması ile pozitif satışların büyüklük ve zamanlama hatasını ayrı takip et. Gelecek araştırmada büyük pozitif tutarların önceden bilinen sipariş veya dağıtım verisiyle ayrıştırılmasını önceliklendir. Aynı görülmüş dönemlerde eşik taramasıyla yeni kanıt üretilmez.

# Mağaza ve müşteri trafiği deneyleri · 14 Aralık 2026

Kilts Center for Marketing at the University of Chicago Booth School of Business, [Dominick’s](https://www.chicagobooth.edu/research/kilts/research-data/dominicks), yalnız akademik kullanım. wcer ürün cirosu USD. [Önceki referans](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/ASTRA_PHASE36_RESULTS.md) own. 194 sabit UPC, her başlangıçta tek seferde 12 tahmin. Önceden görülmüş 29 örtüşen başlangıç, 67.512 tahmin, 52.938 ölçülebilir hücre. WAPE başlangıç ortalaması, bias ve parasal hatalar birleşik hücrelerden. Eksik haftası olan ürün-ayın tutarı bilinmiyor, kayıtlı sıfır korunuyor.

| Model | WAPE % | Bias % | MAE USD | RMSE USD | ≤ %30 | own karşısında daha düşük mutlak hatalı UPC |
|---|---:|---:|---:|---:|---:|---:|
| middle | 32,421 | −11,05 | 4.950,45 | 12.921,35 | 0 | 27 |
| own | 31,992 | −11,20 | 4.886,05 | 12.822,71 | 0 | — |
| codes | 32,004 | −11,12 | 4.887,80 | 12.821,43 | 0 | 80 |
| stores | 31,995 | −11,11 | 4.886,69 | 12.816,58 | 0 | 72 |
| coverage | 32,001 | −12,01 | 4.885,38 | 12.857,89 | 0 | 91 |
| traffic | 32,050 | −11,76 | 4.893,27 | 12.851,69 | 0 | 75 |
| reach | 31,996 | −10,85 | 4.887,37 | 12.819,33 | 1 | 67 |

## [CER-STORE-40](ASTRA_STORE40_PROTOCOL.md)

Geçmiş kampanya türlerini ayırmak (codes) ve kampanyalı mağazaları geçmiş kampanyasız ciro ortalamasına göre ağırlıklandırmak (stores) denendi. İkincisi 14 başlangıçta own WAPE değerini iyileştirdi. Brier aynı anda yalnız 5 başlangıçta düştü. Brier own 0,099382, codes 0,099452, stores 0,099453. En iyi RMSE stores, azalma 6,13 USD. Yüksek hacimli 39 üründe WAPE %32,108, ilk on hariç %30,239. 1–3 / 4–6 / 7–12 ay %28,661 / %31,605 / %33,949. WAPE standart sapması 1,57 puan, en kötü %36,49. own farkı %95 aralık [−0,020, +0,025] puan. Küçük RMSE kazanımı MAE, WAPE ve olay olasılığına yansımadı.

## [CER-TRAFFIC-41](ASTRA_TRAFFIC_PROTOCOL.md)

[ccount](evidence/dominicks-usd-holdout.md) SHA-256 b55d28f83a27447f551a9d60776b4f6b4fe5ed817bc2a58f446ff838963a7086. Bu çalışmada yalnız mağaza, tarih, hafta ve günlük müşteri sayısı kullanıldı. Departman cirosu eğitim girdisi yapılmadı. 14 Eylül 1989–30 Nisan 1996 tarih ve mağaza filtresinde 203.394 günlük satır, hafta eşlemesinde sıfır çelişki, 96 mağazada 26.725 tam hafta. 2.904 mağaza haftası yedi benzersiz güne sahip tekil tam kayıt koşulunu sağlamadı. Tamamen kayıtsız mağaza haftaları bu sayıya dahil değildir. Son haftanın tam olması ve ilgili tahmin kesiminden önce kapanması gerekir. Yayın zamanları doğrulanamıyor. [Görülen dönemler](contracts/seen-periods-v2.json) güncellendi.

Karşılaştırma coverage yalnız eşleşme oranı ve kapsamı kullanır. traffic ek olarak ziyaret sayısını, ziyaret başına ürün cirosunu ve aynı mağazada yıllık değişimi kullanır. İki aday aynı dondurulmuş olasılıkları kullanır. traffic ilk 21 başlangıçta %31,411, son sekizde %33,727 WAPE. Genel standart sapma 1,64 puan, en kötü %37,11. İlk üç ay %28,705 ve son altı ay %34,031. own farkı [+0,015, +0,099] puan. Ürünün satış yaptığı mağazadaki tüm ziyaretçiler o ürünün alıcısı sayılamaz. Bu değişkenlerle ek katkı görülmedi.

## [CER-FOOTPRINT-42](ASTRA_FOOTPRINT_PROTOCOL.md)

Son 6 ve 26 gözlenen haftanın kayıtlı mağaza oranı ile düzeltme (reach) 15 başlangıçta WAPE'yi azalttı. Tek geçiş Temmuz 1992, %29,84 ve −%7,67 bias, 2.088 ölçülebilir hücre. Genel standart sapma 1,58 puan, en kötü %36,34. own farkı [−0,073, +0,075] puan.

Ayrı tanıda hedef ayın gerçekleşmiş mağaza sayısıyla aynı oransal düzeltme %32,011 WAPE ve −%9,92 bias verdi. Geleceği kullandığından yayın dışıdır. Önceki 26 gözlenen haftada ürünü kaydetmemiş mağazalar ölçülen cironun %1,29'unu sağlıyor. Eksik tahminle bu tutarın ürün-ay bazında örtüşmesi en çok %3,55. Kayıt mevcudiyeti raf bulunurluğunu, yeni kayıt mağaza açılışını kanıtlamaz. Sonuç, yeni mağazaları bu yolla eklemenin sınırlı katkısı olduğunu gösteriyor.

## Karar ve yeniden üretim

2.000 eşleşmiş UPC yolu örneklemesinde başlangıçlar birlikte taşındı, paydalar yeniden hesaplandı. Aralıklar yeni yıllara ve ortak şoklara ilişkin belirsizliği kapsamaz. İlk puanlama girişimi matris yönü hatasıyla durdu. Ürün boyutu düzeltilerek dondurulmuş çıktılar tekrar puanlandı. Müşteri trafiği işlevinde döngü değişkenleri açıkça bağlandıktan sonra eğitim tekrarlandı, önceki 5db5f80c642bc3b7 koşusuyla tüm 29 başlangıçta parasal tahminler ve olasılıklar birebir eşleşti. Tek deney sayıldı. 159 test geçti, bir bağımlılık uyarısı. Eğitim ve tahmin toplam süreleri mağaza 146 saniye, trafik 137 saniye. Kapsam düzeltmesi önceden üretilen tahminleri kullanır.

    python scripts/astra_store40.py
    python scripts/astra_cereal_matched.py artifacts/evaluations/astra/store40/c77d4209e6f93bb7 codes stores
    python scripts/astra_traffic41.py
    python scripts/astra_cereal_matched.py artifacts/evaluations/astra/traffic41/7cabfc6a69c257d4 coverage traffic
    python scripts/astra_footprint42.py

Son deney dizini artifacts/evaluations/astra/footprint42/b7d0f350da596fb8. Her dizinde NPZ başlangıç kayıtları, manifest.json, audit.json, board.csv, origins.csv ve products.csv bulunur. Kapsam tanısı diagnostic_only.csv içinde ayrı tutulur.

Hiçbir aday güçlü eşikleri veya yıllık GBP yayın koşullarını sağlamadı. 29 dönem geliştirme örneğidir. MMO 2025 ve Iowa 2022+ kullanılmadı. Üretim varsayılanı korundu. Sonraki incelemede mağaza sayısına yeni çarpanlar eklemek yerine mevcut mağazaların fiyat ve kampanya kararlarının tahmin anında kayıtlı bulunduğu kaynaklara öncelik ver.

# Modeller ve karar mantığı

[AutoML kaydı](../backend/app/automl.py) 20 aday içerir. [Tahmin hesaplayıcısı](../backend/app/automl_estimators.py) 19 yöntemi çalıştırır. Ürüne özgü quantity_price doğrudan _fit içinde hesaplanır. Her aday her seride açılmaz. x son gözlem, x₁ ilk gözlem, n ay sayısı, h 1–12 arası tahmin adımı, S geçen yılın aynı ayı, M son 12 ayın medyanıdır. Ciro hesaplarında 1 GBP = 10.000 birim. Ortak estimate çıkışında en yakın tam birime yuvarlama ve sıfır alt sınırı uygulanır.

## Referanslar ve sezgisel yöntemler

| Kimlik | Hesap | Neyi sınar, nerede zorlanır? |
|---|---|---|
| naive | x | Güncel seviye korunuyorsa güçlüdür. Aykırı son ayı tekrarlar. |
| seasonal_naive | S | Yıllık tekrar için ana referans. Düzey değişimini kaçırır. |
| median_12 | M | Tekil sıçramalara dayanır. Mevsimi düzleştirir. |
| moving_average | Son üç ay toplamı / 3 | Kısa dalgalanmayı azaltır. Yön değişimine geç tepki verir. |
| weighted_average | (xₙ₋₂ + 2xₙ₋₁ + 3x) / 6 | Yakın aya daha duyarlıdır. Son ay gürültüsünden etkilenir. |
| half_mean_3 | round(son üç ay ortalaması) / 2 | Seyrek ürünlere özel düzeltme. Normal düzey sürerse düşük kalır. |
| half_seasonal_median | (S + M) / 2 | Geçmiş zirveyi yumuşatır. Gerçek zirveyi de bastırabilir. |
| drift | x + h(x − x₁)/(n − 1) | Sabit artışa uyar. Başlangıç ve bitişteki sıra dışı değerlere duyarlıdır. |
| calendar | Son yılın medyan günlük hızı × hedef ayın gün sayısı | Ay uzunluğu etkisine uygundur. Tatil ve hafta içi etkisini ayırmaz. |
| quantity_price | Geçen yılın adedi × son yılda adedi sıfır olmayan ayların medyan birim fiyatı | Adet ritmi ve fiyat kararlıysa anlamlıdır. Gelecekteki fiyat değişimini bilmez. |

## Düzey, eğilim ve kesikli talep

Başlangıç düzeyi ilk değer, eğilim sıfırdır. L yeni düzey, B yeni eğilim olsun. L = α·gözlem + (1−α)·(önceki L + önceki B). B = β·(L−önceki L) + (1−β)·önceki B. Tahmin L + hB olur.

| Kimlik | Uygulama | Yorum |
|---|---|---|
| ses | β=0, varsayılan α=0,3. Manuel α 0,1–0,9 | Sabit düzeyde yararlı. Trend ve mevsimi ileri taşımaz. |
| holt | α=0,3 ve β=0,1 | Yakın eğilimi öğrenir. Eğilim kırılırsa hatayı ileri taşır. |
| theta | Mevsimsiz toplamsal uyarlama. b = doğrusal regresyon eğimi / 2. SES düzeyine b·((1−(1−α)ⁿ)/α−1) ekler, sonra hb ekler. | Ilımlı doğrusal gelişimi taşır. Otomatik mevsim ayrıştırması yoktur. |
| sba | Syntetos–Boylan yaklaşımı. 0,9 × düzeltilmiş büyüklük / düzeltilmiş aralık | Satış oluşunca iki ortalama 0,2 ağırlıkla güncellenir. Ürün kaybolduğunda tahmin kalabilir. |
| tsb | Teunter–Syntetos–Babai. Büyüklük × gerçekleşme olasılığı | Her ay olasılık 0,8p + 0,2·satış göstergesi olur. Uzun sessizliğe uyum sağlar, mevsimsel boşlukta fazla düşebilir. |
| hurdle | (Pozitif ay sayısı / 12) × pozitif medyan, pozitif yoksa sıfır | Basit iki parçalı yaklaşım. Seyrek talebi ayırır, satışın hangi ay olacağını öğrenmez. |

## İç doğrulama ve öğrenme

| Kimlik | Hesap | Sınır |
|---|---|---|
| adaptive_median | S ve M arasından iç yıllarda toplam mutlak hatası düşük olan | Az iç yılda karar oynaktır. Eşitlikte ilk aday seçilir. |
| tuned_ses | α için 0,1 / 0,3 / 0,5 / 0,7 / 0,9 taraması | Kapsamlı modda farklı tepki hızlarını sınar. Kısa geçmişe aşırı uyabilir. |
| ensemble | S, M ve SES(0,3) yollarının 1/(1+toplam mutlak hata) ile normalize edilmiş ortalaması | Birbirini dengeleyen adaylara uygundur. Ortak sapma kalır. |
| extra_trees | [Özel Extra Trees](../backend/app/forecasting/extra_trees.py) 24 ağacın yaprak ortalamalarını birleştirir. Derinlik 4, yaprak alt sınırı 2, tohum 42. | Doğrusal olmayan bağıntıları öğrenir. Tekrarlı tahminde hata birikebilir. |

İç doğrulamada eğitim geçmişinden en çok üç yıllık pencere çıkarılır. Ağaçlar 1, 3, 12 ay gecikme, üç aylık ortalama, yıllık medyan ve pozitif ay sayısını kullanır. Her düğümde altı özellikten dördü denenir. Rastgele eşikler arasında kare hatayı en çok azaltan geçerli bölme seçilir. Her yeni tahmin geçmişe eklenir.

## Otomatik seçim nasıl açıklanır?

1. _prefix son kesintisiz bölümü tutar. _cuts en az 36 ayda son yılı geriye dönük kontrol için ayırır. Bu kontrol bağımsız dış test olarak raporlanmaz.
2. Quick, auto, full ve manual en fazla 3, 5, 8 ve 5 başlangıç kullanır. İlk eğitimde çoğu aday 12, son dört iç doğrulama ve öğrenme adayı 24 tam ay ister. Kesikli adaylar için ilk kesitte en az %20 sıfır aranır.
3. WAPE = 100 × Σ|gerçek − tahmin| / Σgerçek. Örneğin [10,30] ve [15,25] için %25. Gerçek toplam sıfırsa değer tanımsızdır. Her kat için ayrı yüzde ortalaması ile toplu WAPE farklı olabilir.
4. _gate en az üç kesit, hesaplanabilir WAPE, toplu ve ortalama WAPE en fazla %30, mutlak sapma en fazla %10, başarılı dönem oranı en az %80, WAPE standart sapması en fazla 10 puan ister. Her referansa karşı en az %5 MAE kazanımı ve artmayan RMSE gerekir. Referans MAE sıfırsa bu kazanım sağlanamaz.
5. run önce manuel seçimi, sonra uygun öneriyi, sonra referansı kullanır. Özel 24 aylık şirket geri dönüşü ilk altı ayın mutlak hatalarını karşılaştırır. Klasik [choose_baseline](../backend/app/baseline_experiment.py) ayrı bir deney yoludur.

## Diğer tahmin akışları

[Sentetik karşılaştırma](../backend/app/synthetic.py) on yöntemi son yılda adet ve ciro için ayrı ölçer. [Ay içi ciro](../backend/app/day21_revenue.py) takvim planı ile gerçekleşeni birleştirir. day21_calendar_v1 kalan bütçeyi takvimden alır. day21_tempo_v1, early_tempo_v1 ve daily_tempo_v1 beklenen satış pozitifse hız oranını 0,3–1,7 aralığına sınırlar ve farkın yarısını bütçeye uygular. Erken yöntem 17. gün, diğerlerinin varsayılanı 21. gündür. Araştırma komutları ve deney raporları için [dizin](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/ARASTIRMA_DIZINI.md).

## Deney kodunu canlı yöntemlerden ayırma

- [Klasik seçim](../backend/app/baseline_experiment.py) aynı doğrulama aylarında naive ve seasonal_naive toplam mutlak hatasını karşılaştırır. Eşitlik mevsimsel yönteme gider. Bu seçim algoritmasına Theta dahil değildir.
- [Ciro araştırması](../backend/app/revenue_exploration.py) üç ve altı aylık ortalamayı, mevsimsel tahmini ve TSB'yi karşılaştırır. Deneyde TSB başlangıç olasılığı 1, miktarı ilk gözlemdir. Canlı yöntemde ilk pozitif aya kadar geçen süre hesaba katılır. Bu iki uygulamayı birleştirmek sıfırla başlayan serileri değiştirirdi.
- [Birleşik XGBoost deneyi](../backend/app/pooled_experiment.py) varlık kodu, gecikmeler, son üç ay ortalaması ve takvim sinüs/kosinüs değerlerinden ortak ağaç modeli kurar. Ardışık ağaçlar önceki hatayı düzeltir. Bu, canlı Extra Trees içindeki bağımsız rastgele bölmelerden farklıdır. Az geçmişli varlıklar ortak örneklerden yararlanabilir. Birbirinden çok farklı varlıklar ortak örüntüyü zayıflatabilir.
- [Alıcı ve sipariş etkinliği](../backend/app/buyer_revenue.py) geçmiş başlangıç ve ufuk çiftlerinden örnekler çıkarır. Kesim sonrasını eğitim etiketi olarak kullanmaz. Ağırlıklı ve log dönüşümlü XGBoost deneylerini burada inceleyin.
- [Doğrudan ve tekrarlı deneyler](../backend/app/backtest_strategies.py) özellik gruplarının etkisini karşılaştırır. [Yıllık değerlendirme](../backend/app/forecast_promotion.py) 36 ayı ilk eğitim, doğrulama ve test için kullanır. Test öncesi eğitim ilk 24 ayı kapsar. Bu düzen AutoML kesitlerinden ayrıdır.

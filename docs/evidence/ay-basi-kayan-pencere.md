# Ay başında ürün cirosu tahmini

29 Kasım 2026. Online Retail II verisinde, Kasım 2010 sonunda belirlenen 2.403 ürün için ayın ilk işleminden önce bir aylık ciro tahmini üretildi. Her iki dönemde de 14.418 ürün-ay kaydı kullanıldı. Referans, mevcut `gap_bias_adjusted_calibrated` tahmini. [Önceki ay başı deneyleri](buyer-revenue.md) · [Aynı ayın ilk haftası sonrası yapılan deneyler](aylik-ciro-guncellemesi.md)

Yeni XGBoost adayları, haftalık aralıklarla başlayan 28 günlük ciro pencerelerinden öğrenir. Eğitimde hedef penceresi tahmin tarihine kadar kapanmış örnekler kullanılır. Girdiler geçmiş ciro, adet, fatura sayısı, birim fiyat ve aktif satış günlerinin yanı sıra hedef pencerenin takvimini içerir. Bazı adaylar geçen yılın karşılık gelen satış penceresini de kullanır. Aralık 2010–Mayıs 2011 seçiminde log ciro modeli %25 ağırlıkla referansa katıldı. Ürün tahminleri karıştırılmadan önce adayın aylık toplamı referans toplamına ölçeklendi. Bu ayar Haziran–Kasım 2011 kontrolüne sabit olarak uygulandı.

- Seçim WAPE değeri %51,91’den %51,54’e düştü.
- Tarihsel kontrol WAPE değeri %44,76’dan %43,56’ya düştü. Kazanç 1,20 yüzde puanı. Toplam sapma −%3,80.
- Kontrol aylarında WAPE kazanımı Haziran’dan Kasım’a sırasıyla 1,97, 1,23, 1,01, 1,06, 1,94 ve 0,44 yüzde puanı.
- En yüksek hacimli 481 üründe kontrol WAPE değeri %40,86’dan %39,56’ya düştü. Kalan ürünlerde %63,30’dan %62,54’e düştü.
- Kontrol MAE değeri 82,35 GBP’den 80,14 GBP’ye, RMSE 347,88 GBP’den 344,58 GBP’ye düştü.

## Sıfır fiyatlı stok hareketleri

Ham çalışma kitabındaki pozitif ve negatif miktar hareketleri ile hasar veya kayıp açıklamaları modele eklendi. Hareketten önceki satış hızı ve hareket sonrasında tahmin tarihine kadar gözlenen satışlar kullanıldı. Stok sinyalleri açık ve kapalı modeller aynı eğitim pencereleriyle karşılaştırıldı. Seçim dönemi karekök ciro hedefini ve %25 karışım ağırlığını tercih etti. Eş model stok sinyalleri kapalıyken seçimde %51,42, kontrolde %43,75 WAPE verdi. Sinyaller açıkken seçimde **%51,27**, kontrolde **%43,50** WAPE ve **−%3,80** toplam sapma elde edildi. Referansa göre toplam iyileşme **1,26 yüzde puanı**. Kontrolün altı ayında da WAPE düştü.

## Tekrar siparişleri

Alıcı–ürün modeli son 112 günde alışveriş yapan veya son 196 günde en az üç alışveriş günü bulunan çiftleri değerlendirir. Çiftin geçmiş sipariş sıklığı ve tutarı ile alıcının mağazadaki genel hareketi kullanılır. Tweedie modeli bu çiftlerden beklenen ciroyu tahmin eder. Diğer satışlar ayrı öğrenilir. Her ayın gerçekleşmeleri izleyen ayların eğitimine girer. Seçim dönemi, tekrar siparişi düzeltmesini stok hareketli tahmine %25 ağırlıkla ekledi ve aylık toplamı korudu.

Seçim WAPE’si %51,27’den %51,19’a, Haziran–Kasım kontrol WAPE’si **%43,50’den %43,08’e** düştü. İlk %44,76 referansına göre toplam iyileşme **1,68 yüzde puanı**. Altı kontrol ayının her birinde tekrar siparişi düzeltmesi hatayı azalttı. Toplam sapma **−%3,80**. Adet ve fatura adedini cirodan ayrı tahmin eden adaylar ile satış olasılığını ve pozitif ciroyu ayrı tahmin eden adaylar seçim döneminde kendi referanslarını geçemedi.

## %25 hedefine kalan fark

%25 WAPE’ye ulaşmak için tarihsel kontrolde mutlak hatanın 479.612 GBP daha azalması gerekiyor. Kasım 2010’a kadar belirlenen en yüksek hacimli 481 ürün, tekrar siparişi adayındaki mutlak hatanın %74,91’ini ve %43,08 WAPE’nin 32,27 puanını oluşturdu. Hedefe kalan farkın tamamı bu gruptan karşılanırsa, grubun mutlak hatasında yaklaşık %56 azalma gerekir.

Gerçekleşmeler kullanılarak yalnız aylık toplam çarpanları en iyi biçimde ayarlansa bile, ±%5 toplam sapma sınırı altında mevcut ürün dağılımıyla erişilen en düşük WAPE %42,41. Gerçekleşen adetleri tahmin tarihinden önceki birim fiyatlarla değerleyen ayrı tanı hesabı %17,35 WAPE ve +%6,05 sapma verdi. Her iki hesap da sonradan öğrenilen gerçekleşmeleri kullanır. Stok ve açık sipariş kayıtları tarihli olarak temin edilirse, ay başında bilinen adetlerin katkısı ayrı bir deneyde ölçülebilir. [UCI veri alanları](https://archive.ics.uci.edu/dataset/502/online+retail+ii)

Ayın 21. gününün sonunda yayınlanan ayrı güncellemenin tarihsel kontrol sonucu %17,59 WAPE ve −%4,87 sapma. Bu güncelleme ilk 21 günün gerçekleşen cirosunu kullanır. Seçim döneminde %23,13 WAPE ve +%8,10 sapma verdi. [Ay içi güncelleme kaydı](aylik-ciro-guncellemesi.md)

Ay başında %25 WAPE hedefi ve 5 yüzde puanı iyileşme eşiği karşılanmadı. Kontrol ayları önceki araştırmalarda kullanıldığı için sonuç tarihsel karşılaştırmadır. Kod yerel deney dalında bırakıldı.

## Katalog komşuları ve stok kodu varyantları

CatBoost ve XGBoost adaylarına ürün açıklaması benzer ürünlerin ve aynı stok kodu ailesindeki varyantların yakın dönem cirosu eklendi. Ürün benzerlikleri ilk eğitim penceresinden önce görülen açıklamalarla hesaplandı. Eğitimde her tahmin tarihi itibarıyla kapanmış haftalık ve takvim aylık pencereler kullanıldı. Aralık–Mayıs seçimi, karekök ciro hedefli CatBoost adayını tekrar siparişi referansına %25 ağırlıkla ekledi. Karışımda aylık toplamlar referanstan alındı.

Aynı 14.418 tarihsel kontrol satırında WAPE **%43,08’den %42,82’ye** düştü. Toplam sapma **−%3,80**. MAE 79,26 GBP’den 78,78 GBP’ye düştü. RMSE 336,33 GBP’den 341,42 GBP’ye yükseldi ve Eylül WAPE’si arttı. %25 WAPE hedefi için mutlak hatanın yaklaşık 472.795 GBP daha azalması gerekiyor. Katalog adayı araştırma çıktısı olarak değerlendirildi.

## Tekrar üretim

README’deki resmî UCI arşivinden canonical CSV ile profilini hazırlayın. Bu koşunun canonical CSV SHA-256 değeri `417bf65ca7dd5db6b53e7360de3ac6890a9c1aa8dddeb13e731fa698296c6deb`. Başlangıç commit’i `ca590b5`, XGBoost sürümü `3.4.1`. Aşağıdaki çıktı yolları yeni dosyalar olmalıdır. Tahmin dökümü 1/10.000 GBP cinsindendir ve Git’in yok saydığı deney dizinine yazılır.

```powershell
$sales = 'data/canonical/online_retail_II.csv'
$profile = 'data/canonical/online_retail_II.profile.json'
$dir = 'artifacts/evaluations'
uv run --project backend --locked --extra forecasting python -m app.buyer_revenue $sales $profile docs/contracts/experiment-v1.json --rolling --selection-errors "$dir/selection-errors.csv" --control-errors "$dir/control-errors.csv"
uv run --project backend --locked --extra forecasting python -m app.product_window_revenue $sales "$dir/selection-errors.csv" "$dir/control-errors.csv" --output "$dir/product-windows.csv"
uv run --project backend --locked --extra data --extra forecasting --with 'pandas==3.1.1' python scripts/month_start_stock_revenue.py $sales "$dir/selection-errors.csv" "$dir/control-errors.csv" --archive data/raw/online_retail_II.zip --output "$dir/product-windows-stock.csv"
$stock = Import-Csv "$dir/product-windows-stock.csv"
$stock | Where-Object partition -eq selection | Select-Object product,month,actual_units,forecast_units | Export-Csv "$dir/selection-stock-reference.csv" -NoTypeInformation -Encoding utf8
$stock | Where-Object partition -eq historical_control | Select-Object product,month,actual_units,forecast_units | Export-Csv "$dir/control-stock-reference.csv" -NoTypeInformation -Encoding utf8
uv run --project backend --locked --extra forecasting --with 'pandas==3.1.1' python scripts/month_start_repeat_revenue.py $sales "$dir/selection-stock-reference.csv" "$dir/control-stock-reference.csv" --output "$dir/product-windows-repeat.csv"
$repeat = Import-Csv "$dir/product-windows-repeat.csv"
$repeat | Where-Object partition -eq selection | Export-Csv "$dir/selection-repeat-reference.csv" -NoTypeInformation -Encoding utf8
$repeat | Where-Object partition -eq historical_control | Export-Csv "$dir/control-repeat-reference.csv" -NoTypeInformation -Encoding utf8
uv run --project backend --locked --extra data --extra forecasting --with 'catboost==1.2.10' python scripts/month_start_peer_revenue.py $sales "$dir/selection-repeat-reference.csv" "$dir/control-repeat-reference.csv" --archive data/raw/online_retail_II.zip --output "$dir/peer-month-start.csv"
```

## Ay başında bilinen açık siparişleri sınama

Gerçek sipariş arşivi temin edildiğinde, aynı tahminleri sipariş özelliği açık ve kapalı modellerle karşılaştırmak için aşağıdaki komut kullanılabilir. Her sipariş satırı için ayın ilk anından önce kaydedilmiş son durum alınır. Bu durumdaki beklenen fatura ayı hedef ayla eşleşir ve açık adet pozitiftir. Zaman kesimi `Europe/London` saat dilimindedir. İlk üç ay eğitim için kullanılır. Sonraki her ayda yalnız kapanmış aylar eğitime girer ve modeller aynı ürün-ay satırlarında ölçülür.

- `order-events.csv` sütunları `order_line_id`, `product_id`, `recorded_at`, `expected_invoice_month`, `open_quantity`, `open_revenue_gbp`. Kayıt zamanı UTC ofsetli ISO 8601 olmalıdır. Erteleme, iptal ve kapanış için eski kayıt ile yeni durumun ikisi de tutulur. Kapalı satırın açık adedi ve cirosu sıfırdır.
- `order-coverage.csv` sütunları `month`, `complete`. `complete=true`, ilgili ay başında kohort için açık sipariş durumunun kayıtlardan eksiksiz kurulabildiğini belirtir.

```powershell
uv run --project backend --locked --extra forecasting --with 'pandas==3.1.1' python scripts/open_order_revenue.py "$dir/product-windows-repeat.csv" data/raw/order-events.csv data/raw/order-coverage.csv "$dir/month-start-open-orders.csv" --month-start
```

Sentetik testler zaman kesimini, son sipariş durumunu ve eş ürün-ay karşılaştırmasını doğrular. Yayınlanan UCI veri seti fatura işlemlerini içerir. Ay başı açık sipariş arşivi olmadan bu modelin WAPE değeri ölçülmedi. [UCI veri alanları](https://archive.ics.uci.edu/dataset/502/online+retail+ii)

## Eylül ve Kasım sapmaları

Kuş süsünün (84879) Ağustos cirosunun 5.579,60 GBP’si bir alıcıdan geldi. Aynı alıcının Eylül ayında satış kaydı yoktu. Ekimden Kasıma ürünün fatura sayısı 145’ten 205’e çıktı ve Ağustostaki büyük alıcı 1.740 GBP tutarında geri döndü. Önceki yılın Ekim–Kasım karşılaştırmasında da fatura sayısı 153’ten 235’e çıkmıştı. Tüm ürünlerde Eylül cirosu %13,92 eksik tahmin edilirken kuş süsü 2.037,62 GBP fazla tahmin edildi.

420 günlük geçmiş ve bir yıl öncenin yakın takvim günleriyle uzun aradan dönen alıcılar tekrar sipariş modeline alındı. Geçen yılın aynı ayındaki fatura sayısı da girdi oldu. Bu adaylar seçim döneminde %43,08 kontrol WAPE’si veren mevcut yöntemi değiştirecek iyileşme göstermedi.

Ayrı adayda her ürün için önceki 168 günden yüksek fatura eşiği öğrenildi. Son 56 günün aşırı fatura tutarı ile olağan aşırı fatura hızının farkı kullanıldı. Geçen yılın fatura sıklığına dayanan mevsimsellik de ayrı aday olarak sınandı. Seçim, yakın büyük fatura düzeltmesini %75 ağırlıkla eski tahmine ekledi. Kuş süsünde Eylül tahmini 7.031,14 yerine 6.264,97 GBP, Kasım tahmini 7.380,28 yerine 7.740,24 GBP oldu. Her iki değer gerçekleşmeye yaklaştı.

Aynı 14.418 tarihsel kontrol satırında **%43,073 WAPE ve −%2,524 toplam sapma** ölçüldü. Referans WAPE’sine göre kazanım **0,0085 yüzde puanı**. RMSE 336,33 GBP’den 333,18 GBP’ye indi. Tüm ürünlerde Eylül WAPE’si %46,75’ten %47,15’e yükseldi. Kasım WAPE’si %36,46’dan %35,46’ya indi. Adaylar tarihsel araştırma çıktısıdır.

```powershell
uv run --project backend --locked --extra forecasting --with 'pandas==3.1.1' python scripts/month_start_repeat_revenue.py $sales "$dir/selection-repeat-reference.csv" "$dir/control-repeat-reference.csv" --seasonal-return --output "$dir/seasonal-return.csv"
uv run --project backend --locked --extra forecasting --with 'pandas==3.1.1' python scripts/month_start_bulk_revenue.py $sales "$dir/selection-repeat-reference.csv" "$dir/control-repeat-reference.csv" --output "$dir/ordinary-bulk.csv"
```

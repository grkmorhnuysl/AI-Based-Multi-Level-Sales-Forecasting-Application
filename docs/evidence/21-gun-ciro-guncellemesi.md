# Ürün cirosu için 21. gün güncellemesi

Ay başındaki tahmin bütçe ve stok planlamasında kullanılır. Ayın 21. günü kapanınca aynı ay için ürün bazında güncel bir tahmin üretilebilir. Bu tahmin, kapanan 21 günün gerçekleşen cirosu ile kalan günler için tahmin edilen cironun toplamıdır. Projenin şirket, ülke, ürün ve müşteri bazındaki kayıtlı 12 aylık tahmin akışı kendi kapsamını korur.

## Yöntem

Kalan ciro toplamı, ay başı tahmininin satış beklenen kalan günlere düşen bölümüdür. Haftanın günleri son 84 günde gözlenen ciroya göre ağırlıklandırılır. Bir önceki yılın aynı ayında son beş veya daha fazla takvim günü boyunca satış durmuşsa, kapanış günü satış takvimine yansıtılır. Kalan ciro ürünlere iki eşit payla dağıtılır. Bir pay önceki 12 ayın ay sonu satış dağılımı ile ay başı tahminine, diğeri o ayın ilk 21 günündeki gerçekleşen ciro paylarına dayanır.

## Tarihsel doğrulama

Online Retail II verisinde aynı 2.403 ürünün her dönemdeki 14.418 ürün-ay kaydı kullanıldı. Ay başı girdisi, [tekrar siparişi eklenen adaydan](ay-basi-kayan-pencere.md) alındı. Takvim ve dağıtım yöntemi Aralık 2010–Mayıs 2011 seçim döneminde ±%5 toplam sapma koşulu altında belirlendi. Haziran–Kasım 2011 kontrolünde aynı ayarlar kullanıldı.

- Seçim döneminde önceki 21. gün yönteminin WAPE değeri %23,04 ve sapması +%8,00. Yeni yöntemin WAPE değeri **%17,06** ve sapması **+%3,91**.
- Tarihsel kontrolde önceki 21. gün yönteminin WAPE değeri %17,44 ve sapması −%4,80. Yeni yöntemin WAPE değeri **%17,21** ve sapması **+%0,32**.

İki dönemde de %25 WAPE ve ±%5 toplam sapma eşikleri sağlandı. Bu sayılar ürün cirosunun 21. gün kapanışındaki güncellemesine ait. Ay başı kontrol WAPE’si %43,08. Kontrol ayları önceki deneylerde de kullanıldığı için bağımsız doğrulama ve üretim yayını açık. Tek ay için çalıştırılan komut, karşılaştırma çıktısındaki 2.403 tahmini bire bir yeniden üretti. Sentetik kontrolde 21. gün satışları hesaba katıldı ve sonraki işlemler değiştirildiğinde tahmin aynı kaldı.

## Çalıştırma

Proje kökünde [ay başı deneyini](ay-basi-kayan-pencere.md#tekrar-üretim) çalıştırın. `product-windows-repeat.csv` kaynak dosyasında ay başı tahmini `forecast_units` alanındadır. Satış arşivi kesintisiz geçmişi ve hedef ayın ilk 21 tamamlanmış gününü kapsamalıdır. `--complete-through` veri hazırlayan kişinin teyit ettiği son tam günü belirtir. Çıktı tutarları 1/10.000 GBP cinsindendir.

```powershell
$sales = 'data/canonical/online_retail_II.csv'
$dir = 'artifacts/evaluations'
$monthStart = "$dir/product-windows-repeat.csv"
uv run --project backend --locked --extra forecasting python scripts/monthly_revenue_nowcast.py issue $sales $monthStart 2011-11 "$dir/nowcast-2011-11.csv" --complete-through 2011-11-21

$prior = Import-Csv $monthStart
$prior | Where-Object partition -eq selection | Export-Csv "$dir/nowcast-selection.csv" -NoTypeInformation -Encoding utf8
$prior | Where-Object partition -eq historical_control | Export-Csv "$dir/nowcast-control.csv" -NoTypeInformation -Encoding utf8
uv run --project backend --locked --extra forecasting python scripts/monthly_revenue_nowcast.py backtest $sales "$dir/nowcast-selection.csv" "$dir/nowcast-control.csv" "$dir/nowcast-backtest.csv"
```

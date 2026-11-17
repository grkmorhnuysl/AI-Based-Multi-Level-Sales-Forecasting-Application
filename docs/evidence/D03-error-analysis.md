# D03 ortak ölçüm başlangıcı

Yeni metrik modülü, aynı deney, fold, kapsam ve birimdeki gözlemleri
kabul eder. Her satır entity, origin, hedef ay, ufuk, gerçekleşen ve
tahmin değerini taşır. Karşılaştırma iki yöntemde gözlem kimliklerinin
ve gerçekleşenlerin birebir eşleşmesini gerektirir.

MAE, RMSE, WAPE, bias ve koşullu MAPE ortak hesaplanır. Sıfır
gerçekleşen toplamında WAPE ve bias null döner. Hatalı ufuk, mükerrer
satır, negatif veya sonlu olmayan değerler reddedilir. Seri ve ufuk
bazında rapor ile origin toplamı hatası ayrı hesaplanır. İki ayın
ters yönlü hataları toplamda birbirini silse bile aylık hata korunur.

İlk tüketici forecast_promotion.py dosyasındaki mevcut yıllık ve
tarihsel karşılaştırma girişidir. Eski alan adları korunur. Tarihsel
Online Retail II karşılaştırması tekrarlandığında bütün metrikler
1e-12 göreli veya 1e-10 mutlak tolerans içinde eşleşti.

Elle hesaplanan örnek, eşleşmeyen actual, sıfır referans MAE, sıfır
payda, eksik ufuk ve karışık birim regresyonları eklendi. D03.01'in
diğer deney dosyalarına geçişi, D03.03'ün ham satır depolaması ve
D03.04–05 segment/seri teşhisi açık. Bu çalışma yeni model başarısı
veya kalibrasyon iyileşmesi iddiası içermez.

PostgreSQL 16 test veritabanı hazırlandıktan sonra tam paket 75 test geçti.
İlk koşu kapalı test servisi nedeniyle bağlantı hatası verdi.
Ruff kontrolü geçti.

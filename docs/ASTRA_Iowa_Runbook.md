# Iowa yıllık ürün tahmini · IA-FWD-03

[Veri ve lisans](ASTRA_IOWA.md) · [Ön kayıt](ASTRA_FORWARD_PROTOCOL.md) · [Kontrol sonuçları](ASTRA_REPLICATION.md)

2012–2013'te sabitlenen 2.166 kodun 2018–2020 toptan sipariş tutarı için geçen yılın aynı ayına göre MAE %8,75 ve RMSE %7,35 düştü. Ortalama WAPE %22,61. Farklı ürün listeleri, GBP ve son tüketici satışları için aynı sonucu varsayma. 2017 ilk adayında RMSE yükseldiği için bu tasarım 2017 görüldükten sonra geliştirildi. Eski protokollerdeki kapalı tarih ifadeleri o aşamayı anlatır. 2018–2020 artık görülmüş dönemlerdir.

## Temiz dizinde tekrar üretim

Proje kökünden Python 3.11 veya üzeri ile çalıştır. Deney sürümleri pandas 3.1.1, NumPy 2.5.4 ve XGBoost 3.4.1. Iowa kaynaklarından 2012–2020 yıllık ZIP dosyalarını data/raw/iowa altında yıl adıyla sakla. Ham veriler, kilitler ve model ağırlıkları Git dışında tutuluyor. İlk komutlar aylık geçmişi ve 25 geliştirme başlangıcını üretir.

~~~powershell
$py='backend/.venv/Scripts/python.exe'
& $py scripts/astra_iowa_data.py 2012 2013 2014 2015 2016
& $py scripts/astra_iowa.py
~~~

İkinci betiğin yazdığı koşu yolunu $run değişkenine ata. Aşağıdaki üç çağrı her seferinde bir sonraki Ocak tahminini kilitler. Mevcut kilitlerle farklı koşuları karıştırma. 2020 tekrarları için tekilleştirme adımını temiz dizinde bir kez uygula. Kaynak, kod, sürüm veya satır sonu değişikliği özetleri etkileyebilir.

~~~powershell
& $py scripts/astra_compare.py $run
& $py scripts/astra_oof.py $run
& $py scripts/astra_forward.py $run
& $py scripts/astra_forward.py $run
& $py scripts/astra_forward.py $run
& $py scripts/astra_verify_export.py
& $py scripts/astra_verified_run.py $run
& $py scripts/astra_export.py $run
~~~

Son betik üç tahminin yeniden üretildiğini denetler ve 2020 sonuna kadarki veriden 2021 için 12 aylık araştırma tahmini çıkarır. 2021 gerçekleşmeleri kullanılmaz. 2021.json dosyası MODEL_ARTIFACT_DIR altındaki astra-iowa dizininde olmalıdır. Varsayılan kök artifacts/models, sunucu çalışma dizinine göre çözülür. ASTRA_IOWA_2021_SHA256 tanımsızken araştırma rotası kapalıdır. Yalnız güvenilen yerel dışa aktarımın SHA-256 değeriyle etkinleştirip sunucuyu yeniden başlattığında GET /api/v1/research/iowa/2021/{item} salt okunur sonuç döndürür. Geri almak için değişkeni kaldırıp yeniden başlat. Üretim modeli ve kayıt defteri değişmez.

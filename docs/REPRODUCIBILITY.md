# Tekrarlanabilir kurulum

## İlk çalışma

Windows'ta Docker Desktop Linux motoru açıkken depo kökünde **baslat.bat** çalıştırın. [kurulum.ps1](../kurulum.ps1) mevcut .env dosyasını korur, yoksa yerel rastgele parola oluşturur. İlk derlemede internet gerekir. Demo için Python, Node, model dosyası veya gerçek satış dosyası gerekmez. Varsayılan arayüz http://127.0.0.1:5173 adresindedir.

Diğer sistemlerde .env.example dosyasını .env adına kopyalayın ve yerel parola atayın. Ardından `docker compose --profile web up -d --build --wait` çalıştırın. Mevcut Vite geliştirme akışı için web profilini açmadan arka ucu başlatabilirsiniz. Aynı portta iki arayüz çalıştırmayın.

## İsteğe bağlı büyük veri

[UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) için uv ve Python 3.12 ile kök dizinde çalıştırın.

```powershell
uv run --project backend --locked --extra data python scripts/fetch_online_retail.py
```

Yaklaşık 46 MB arşiv, geçici Excel, 114 MB CSV ve profil oluşur. Dönüşüm birkaç dakika sürebilir. Arşiv, Excel ve CSV için beklenen SHA-256 değerleri [betikte](../scripts/fetch_online_retail.py) sabittir. Değer değişirse inceleme gerekir. Kaynak lisansı ve atıf bilgilerini veri sağlayıcısından kontrol edin. Büyük dosyalar, gizli ayarlar ve eğitilmiş modeller Git dışında tutulur.

## Tekrar deneyi

- Python bağımlılıkları backend/uv.lock, web bağımlılıkları frontend/package-lock.json ile kilitlidir. Docker temel imajları özet kimliğiyle sabitlenmiştir. CPU, tohum 42 ve tek iş parçacıklı sayısal kütüphane ayarları kullanılır.
- Aynı CSV baytları, metadata kapsamı, hedef, varlık, kod özetleri, geçmiş sürüm durumu, eğitim modu ve parametreleri eşleştirin. Yeni deney karşılaştırmasında boş bir Compose projesi veya aynı etkin model geçmişi kullanın. Bir dosyayı kopyalamak bağımsız veri oluşturmaz.
- Sabit imajda aynı seçimi ve 1/10000 GBP biriminde aynı tahminleri bekliyoruz. Platformlar arası inceleme eşiği tahmin başına 0,0001 GBP ve yüzde ölçülerinde 0,000001 puandır. Bu bir kabul hedefidir. Birden fazla donanımda deney yapılmadı. UUID, zaman, bellek, çalışma süresi ve sürüm tarihleri eşitlik karşılaştırmasına girmez.
- Klasik F09 sözleşmesi ve kendi toleransları ayrıca geçerlidir.

## Geliştirici testleri

Aşağıdaki PostgreSQL yalnız test amaçlıdır. Önce .env oluşturulmuş olmalıdır. Uygulama web profiliyle çalışıyor olmalıdır.

```powershell
docker compose -f compose.test.yaml up -d --wait
$env:TEST_DATABASE_URL='postgresql://sales_forecasting_test:local-test-only@127.0.0.1:55432/sales_forecasting_test'
Set-Location backend
uv run --locked --extra data --extra forecasting python -m pytest -q
Set-Location ../frontend
npm ci
npm run build
$env:PLAYWRIGHT_CHANNEL='chrome'
$env:PLAYWRIGHT_BASE_URL='http://127.0.0.1:5173'
npm run test:e2e
Set-Location ..
docker compose -f compose.test.yaml down
```

Chrome kurulu olmalıdır. Tarayıcı testleri uygulama veritabanına örnekler ekler. Ayrı bir Compose proje adı ve boş volume kullanın. Test ortamındaki ek araştırma bağımlılıkları demo imajına yüklenmez.

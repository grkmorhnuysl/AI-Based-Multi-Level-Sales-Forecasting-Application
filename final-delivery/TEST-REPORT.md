# Test raporu

30 Kasım 2026. Windows native, Python 3.12.14, Node.js 24.22.3, PostgreSQL 16, Chrome. Kaynak ayrı finalizasyon worktree’sinde, testler için ayrı veritabanı ve model klasörü kullanıldı. Uygulama ve ön yüz paketleri kilitli yerel önbellekten kuruldu. Araştırma regresyonları için makinedeki araştırma bağımlılıkları kullanıldı.

| Kontrol | Sonuç |
| --- | --- |
| PostgreSQL şeması | Boş veritabanında 001–006 başarılı |
| Ruff ve format | Başarılı |
| Backend | 173 başarılı, 1 mevcut Starlette/httpx deprecation uyarısı |
| Veri sözleşmeleri | 6 başarılı |
| TypeScript ve Vite üretim derlemesi | Başarılı |
| Chrome Playwright | 10 başarılı |
| Gerçek 2024 Iowa ZIP sistemi | SHA-256 doğrulandı, 2.587.992 kabul, 12 aylık kayıtlı şirket tahmini, kayıtlı sonuç API’si ve geçmiş grafiği |
| Gerçek 2019–2023 Iowa paneli | 270.702 aylık gözlem, dört Aşama 5 yöntemi, fallback olmadan 12 aylık kayıt ve okuma |
| Görsel teslim | Dört rapor sayfası, A2 poster ve yedi sunum slaytı işlendi ve incelendi |

Backend testleri tüm kapsamları, aralık kalibrasyonunu, aynı sentetik girdiyle üç CatBoost yolu ve CPI’lı şirket reel modelinin araştırma işlevleriyle eşitliğini, dış veri bilinirlik sınırını, yedek yöntemi, hatalı arşiv ve hash’i, çelişkili kimliği, karantinayı, parçalı işlem geri alımını, worker kilidi ve iyileşmesini kapsar. Tarayıcı akışı Online Retail II UC-01–UC-11 ve ayrı Iowa yükleme, eğitim, tahmin, senaryo ve CSV doğrulamasını içerir. Iowa uçtan uca testinde sentetik seriyle işlevler, gerçek arşivde yerel aktarım ve şirket seasonal naive ölçüldü.

İlk Windows koşusunda üç tarihsel test uzun geçici dosya yolu nedeniyle başarısız oldu. Son koşuda kısa geçici klasörle aynı testler geçti. Iowa tarayıcı testinde ilk seçim alanı sorgusu zaman aşımına uğradı. Erişilebilir combobox sorgusuyla yeniden koşulan 10 test geçti. Bir kurulum denemesinde eksik araştırma paketleri, bir diğerinde araştırma paketlerinin aynı adlı eski `app` modülünü öne alması koleksiyonu engelledi. Son koşu finalizasyon kaynaklarını öncelikli kullandı. Kapalı profil testi makinedeki geçici `ENABLE_IOWA` değerinden bağımsızlaştırıldı. CPI testi aynı isteğin eski model kaydını koruduğunu ve yeni veri kimliğiyle bilinebilir snapshot yolunu doğruladı.

## Tekrar çalıştırma

Kritik testlerde `TEST_DATABASE_URL` uygulama veritabanından farklı bir PostgreSQL veritabanı göstermelidir. Windows’ta `--basetemp` için yeni ve kısa bir geçici klasör seçin. [Kurulum](INSTALLATION-GUIDE.md)

```text
uv run --project backend --locked --extra data --with-requirements docs/reproducibility/requirements-research.lock.txt python -m pytest backend/tests -q
node --test scripts/contracts.test.mjs
npm --prefix frontend run build
npm --prefix frontend run test:e2e
```

Tarayıcı koşusu için API, worker ve frontend’i başlatın. `E2E_IOWA=1` ve `ENABLE_IOWA=1` kullanın. Kurulu Chrome için `PLAYWRIGHT_CHANNEL=chrome`. Ayrı servis adresleri için `PLAYWRIGHT_BASE_URL` ve `API_PROXY_TARGET`. Mevcut kilitlere uygun paketlerle çalıştırın.

## Açık doğrulamalar

Docker ve WSL Linux bu makinede bulunmadı. Yeni Compose imajlarının temiz kurulumu, Linux çalıştırması ve çok yıllı ham arşivin tek yüklemesi açık. Yeni bağımsız test açılmadı. [Performans](PERFORMANCE-REPORT.md) · [Bilinen sınırlamalar](KNOWN-LIMITATIONS.md)

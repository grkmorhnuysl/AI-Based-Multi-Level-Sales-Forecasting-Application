# Push öncesi ekip değerlendirmesi

30 Kasım 2026 · `research/phase-5` · İnceleme için yerel aday. Başlangıç `main` ve yereldeki `origin/main` referansı `ca590b5`. Dal mevcut araştırma tabanı `480b026` üzerinden ayrıldı. Buradaki kapsam ve sonuçlar araştırma ve ekip kurulumu içindir.

## Veri ve yeniden üretim

- [Envanter](datasets.json) 84 girdi kaydı içeriyor. 58 girdinin resmî indiricisi tanımlı. 45 kayıt tarihli ALFRED sürümü. Dosya düzeyinde dönem, erişim koşulu, rol, kayıt sayısı, boyut ve SHA-256 tutuluyor. Eksik tarihi metaveri `null` olarak işaretli.
- [Kaynak kılavuzu](data-sources.md) lisansları, manuel erişimi, görülen dönemleri, karantinayı, dış girdi ve aday tarama ayrımını açıklar. Tam 2025 arşivleri karantinada kalır. Ocak–Ağustos tek doğrulanmış test penceresi, Eylül–Aralık karantinada. Orijinal 2024 ve 2025 mühürlerinin SHA-256 değerleri yeniden kontrol edildi.
- [Ekip kılavuzu](../../TEAM_GUIDE.md) Windows ve Linux girişleri, güvenli çevre değişkenleri örneği, PostgreSQL 16, API aktarımı ve yeniden eğitim komutlarını içerir. [Araştırma çalıştırma sırası](research-replay.md) uygulamadan ayrıdır. [Özgün Iowa tekrar girdileri](frozen-iowa-2025.json) checkout ve özel kopya için 79 ayrı hash tanımlar. Küçük özetlerde bireysel işlem ve kohort kimlikleri bulunmuyor.

## Temiz Windows kopyası

- Python 3.12.14 ve uv 0.11.7 ile kilitli backend ve ayrı araştırma paketleri kuruldu. Ruff ve biçim kontrolü geçti. Yeni PostgreSQL 16 kümesinde beş göç çalıştı. PostgreSQL bağlantılı API, aktarım, model worker’ı ve araştırma testleri dahil 163 Pytest testi geçti.
- Node.js 24.22.3 ile `npm ci` ve üretim derlemesi tamamlandı. Altı sözleşme testi geçti. Vite, React Router içindeki `use client` hakkında derlemeyi durdurmayan bir uyarı verdi. TestClient bağdaştırıcısı bir deprecation uyarısı verdi.
- Küçük ALFRED kaynağı resmî URL’den alınarak beklenen SHA-256 ile eşleşti. Üç sentetik fixture, Iowa 2024, iki Iowa 2025 karantina ZIP’i, Ocak–Ağustos ZIP’i ve UCI ZIP’i SHA-256 denetiminden geçti. ZIP üyeleri için CRC kontrolü çalıştı.
- Yerel UCI ZIP’inden workbook ayırıldı. Canonical CSV iki kez üretildi ve 114.180.978 baytlık tarihsel kopyanın SHA-256 değeriyle eşleşti. API için oluşturulan metadata, backend şemasından geçti.
- Özgün dondurulmuş 2025 tahminleri ve kaynak girdileri yeni çalışma kopyasına gözlemlenen 79 hash ile taşındı. Ocak–Ağustos bütünlük ve puanlama dizisi yeniden çalıştı. Üretilen `scores.json` özgün dosyayla bayt düzeyinde eşleşti. SHA-256 `d30272861fd7b9b0fb3b1205a4024645b79e36534d31bb22a21d780339d765d5`. Bu çalışma tarihsel tekrar. Özgün nokta tahminleri yeniden eğitilmedi.

## Frontend ve backend etkisi

Frontend kaynakları, npm bağımlılık kilidi, Compose, PostgreSQL göçleri ve API/worker giriş noktaları ana dal ile aynı. Önceden mevcut yerel backend araştırma değişiklikleri paylaşılan metriklere bir fonksiyon ekliyor ve sepet listesini döndüren eski çağrıyı uyumlu tutuyor. Bu çağrılar test edildi. Ürün cirosu backtest ve nowcast de çevrimdışı komutlar. Uygulamada seçili Online Retail II veri akışı, şema ve dört kapsam korunuyor.

Araştırma testleri pandas ve CatBoost kullanıyor. Ekip ve CI kontrol komutu kilitli araştırma gereksinimlerini test için yüklüyor. Docker üretim imajı ve uygulama bağımlılık kilitleri aynı kalıyor. İlk tam kontrol, önbellek yoksa ek araştırma wheel’leri indirir.

## Açık işler ve ortak kararlar

1. **Özel kopya erişimi.** 2024/2025 katalog snapshot’ları ve özgün dondurulmuş paket için ekip içi konum ve erişim yetkisi seçilsin. Yerelde hazırlanan paket 69 dosyayı ve 920.651.404 baytı manifestteki hash’lerle doğruladı. Kendi kurum hesabıyla alınması gereken Kilts ve Kaggle girdilerinin şartlarını ekip teyit etsin. Paket ve ham dosyalar Git dışında kalır.
2. **Bağımsız ortam doğrulaması.** Bu makinede Docker ve WSL/Linux yok. Linux kurulum komutları ve kilit hazır. İlk ekip üyesi ayrı Linux veya Compose ortamında kurulum ve tarayıcı akışını doğrulasın. 2013–2024 tam model eğitimi temiz kopyada baştan çalıştırılmadı. Özgün Windows mühürlerinin yeniden puanlaması doğrulandı.
3. **Eksik kaynak metaverisi.** Bazı arşivlerin tam bayt veya satır sayısı tarihsel kayıtta bulunmuyor. Bunlar özellikle M5, Dominick’s mağaza sayımı ve DataCo için geçerli. ChileCompra tam ayları yerine aralık örnekleri incelendi. Kaynağın ilk kopyası elde edilirse envantere ölçülen değerler ve koşullar eklenebilir. BPS 2024 rezervi ve Iowa 2025 karantinası kapalı kalır.
4. **Git inceleme kapsamı.** Dal, ana daldan ilerideki yerel araştırma ve release-evidence commit’lerini de içeriyor. Ekip önce dal diff’ini ve araştırma dosyalarını incelesin, sonra PR kapsamı ve inceleyenler üzerinde anlaşsın. Uygulama veri seti, model terfisi ve Eylül–Aralık’ı açma kararları ayrı değerlendirilir.
5. **Commit kimlikleri.** Önceden var olan `641bc67` ve `480b026` commit’lerinin yazar ve kaydeden alanları birlikte kontrol edildi. İki commit de iki alanında birden GitHub no-reply kimliği kullanmıyor. Ekip, bu commit’ler yayımlanmadan önce görünürlük ve kaynak revizyonuna bağlı demo kanıtına etkisi üzerinde anlaşsın. Önceki commit kimlikleri korundu.

Git taraması ham arşivleri, model dosyalarını, yerel verileri, tanınan gizli anahtar biçimlerini ve makineye özgü yolları kontrol eder. Yayın öncesi indeks taramasını ve insan incelemesini birlikte kullan. [Paylaşım komutları](../../TEAM_GUIDE.md#kontroller-ve-paylaşım)

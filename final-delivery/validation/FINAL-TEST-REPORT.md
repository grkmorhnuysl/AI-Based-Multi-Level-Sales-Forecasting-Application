# Final test raporu

## FR-07 ve PostgreSQL rolü kapanış koşusu

Windows native, Python 3.12.14, PostgreSQL 16.16, Chrome ve kilitli XGBoost 3.4.1 kullanıldı. PostgreSQL ayrı bir geçici kümede TCP loopback ve SCRAM kimlik doğrulamasıyla çalıştı. Backend testleri ayrı şemalarda, tarayıcı testleri ayrı uygulama kimliği ve model klasöründe çalıştı.

| Kontrol | Durum | Kanıt |
| --- | --- | --- |
| Backend ve PostgreSQL | PASS | 181 test, sıfır hata ve atlama. Odaklı 11 test de geçti. |
| FR-07 | PASS | Üç kapsamda uygun kohort, 180 özellik satırı, dört sabit ayar, doğrulama döneminden 120 seri-ay gözlemi ve yüklenebilir hash'li booster. Ret ve eşiği geçme durumları ayrı test edildi. Gelecek aylar ve kesimden sonra beliren seri aday hesabı dışında kaldı. |
| Çalışma rolü | PASS | Şema 001–006 uygulandı, rol iki kez yapılandırıldı. Ayrı SCRAM oturumu, gerekli tablo işlemleri ve geçici COPY geçti. DDL, kaynak silme, TRUNCATE, migration günlüğü ve yetkisiz sütun güncellemesi reddedildi. |
| Chrome | PASS | 11 test, sıfır hata ve atlama. Özgün akış, gerçek XGBoost karşılaştırması, baseline mali yıl tahmini ve isteğe bağlı Iowa akışı aynı çalışma rolüyle geçti. |
| Sözleşmeler ve üretim derlemesi | PASS | 6 Node testi, TypeScript/Vite, Ruff lint ve format. OpenAPI farkı, `TrainingRequest.method` seçeneklerine `xgboost` eklenmesiyle sınırlı. |
| Compose ve Linux statik | PASS | Üç YAML belgesi parse edildi. Anchor/override birleştirme, migration bağımlılığı, rol ortamı, loopback, volume, readiness, Linux imaj girdileri ve kilitli paket seçenekleri denetlendi. |
| Temiz Compose ve Linux runtime | BLOCKED | Docker/Podman motoru ve Linux dağıtımı yok. [Ekip doğrulama adımları](../INSTALLATION-GUIDE.md#linux-ve-compose-doğrulaması) |
| Araştırma ve dallar | PASS | 120 korunan SHA-256 önceki manifestle aynı. Main, araştırma ve önceki entegrasyon dalı referansları eşleşti. [Bütünlük kanıtı](closure-integrity.json) |

İlk tarayıcı koşusunda yeni test, otomatik mali yıl alanı yüklenmeden düğmeye bastığı için ilerlemedi. Test tarih alanını bekleyecek şekilde düzeltildi. Tam tekrar 11 testle geçti. Uygulama davranışı ve kabul koşulları korundu. [Kapanış makine kanıtı](closure-evidence.json)

## Önceki kalite koşusu

30 Kasım 2026 · Ayrı Windows worktree, Python 3.12.14, uv 0.11.7, Node 24.22.3, npm 10.9.2, yerel PostgreSQL 16 ve Chrome. Paket kurulumu kilitli yerel paket önbelleğiyle temiz klasörde yapıldı. Araştırma testleri için bu makinede zaten bulunan araştırma bağımlılıkları kullanıldı.

| Kontrol | Durum | Kanıt |
| --- | --- | --- |
| Unit, backend, entegrasyon, API, hata kurtarma | PASS | 176 test, sıfır hata/atlama. Çalışan geçici PostgreSQL'de temiz test şemaları. |
| Şema ve kalıcılık | PASS | Göç 001–006, uyumsuz model/kapsam reddi, hash ve kaydedilmiş nokta testleri. |
| Frontend, E2E, hata ve erişilebilirlik | PASS | 10 Chrome. Özgün UC-01–11 ve Iowa aktarım → worker → tahmin → senaryo → CSV. |
| Veri sözleşmeleri ve üretim derlemesi | PASS | 6 sözleşme testi. Vite/TypeScript, Ruff ve format geçti. |
| Güvensiz veya eksik girişler | PASS | Bütçe, üstbilgi, bozuk biçim, path traversal engeli, çelişkili kimlik, uygunsuz dönem ve hatalı SHA için mevcut testler. |
| Arşiv okuma/DB hata sözleşmesi | PASS | Yeni iki arşiv testi `912e37c` üzerinde beklenen 422 yerine 500 döndüğünü gösterdi. Düzeltmeden sonra 422 geçti. Üçüncü test mevcut 503 sözleşmesini ve tanı gizliliğini doğruladı. |
| OpenAPI | PASS | Tabanla eşit, kanonikleştirilmiş SHA-256 makine kanıtında. |
| Yeniden başlatma | PASS | API, worker ve aynı geçici PostgreSQL yeniden açıldı. Önceki iki kayıt aynı kimlik ve yanıt içeriğiyle okundu. |
| Çok yıllı ham aktarım ve gecikme | PASS | 5.528.090 ham satır ve önceki kaynak makbuzuyla uyumlu 24 ay. Çekirdek GET p95 112,24 ms. [Final performans raporu](FINAL-PERFORMANCE-REPORT.md) |
| Kurulu bağımlılıklar ve frontend güvenlik taraması | PASS | uv 31 paket uyumlu, npm ağaç denetimi temiz. Resmî npm üretim paketi sorgusunda sıfır bildirim. |
| Temiz Docker imaj/Compose ve Linux runtime | BLOCKED | Docker/Podman motoru bulunmadı. WSL'nin kurulu olmadığı yerel komutla doğrulandı. |
| Eşzamanlı yük, rol ayrımı ve tam felaket kurtarma | Önceki koşuda açık | Rol ayrımı üstteki kapanış koşusunda doğrulandı. Yük ve felaket kurtarma ölçülmedi. |

İlk koşu 173 backend ve 10 tarayıcı testini tamamladı. Yeniden açma kontrolünde psql test rolü varsayılan işletim sistemi rolüne düştü. Koşucu yerel PostgreSQL kullanıcısını açıkça ayarlayınca iki profilin kalıcılığı doğrulandı. Bu fark uygulamanın mevcut kayıtlarıyla ilgili değildi.

Starlette TestClient deprecation ve React Router paketleme uyarıları görüldü. Runtime sürümleri ve kilitleri değişmedi. npm güvenlik sorgusu üretim bağımlılıklarını kapsar. Python için doğrulanan kontrol kurulu sürüm uyumluluğudur. Delil kaydı yalnız sentetik test adları, kaynak özetleri ve sonuç durumlarını içerir. [Makine kanıtı](native-evidence.json) · [Sistem ve bulgular](FINAL-TECHNICAL-AUDIT.md)

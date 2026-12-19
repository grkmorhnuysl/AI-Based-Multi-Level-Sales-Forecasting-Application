# Yeniden düzenleme ve doğrulama raporu

## Kapsam ve geri dönüş

Çalışma dizini `C:\workspace\BitirmeSunum`, dal `refactor/sunum-kod-rehberi`. Asıl Bitirme deposunda .git yazma izni yoktu. Aynı geçmişten bağımsız yerel bir depo kuruldu. Asıl dizindeki kaydedilmemiş dosyalar, çıktı klasörleri, kişisel sunum arşivi ve .env yerinde bırakıldı. Yerel uygulama, testler, araştırma ve belgeler c59eb39 ile kaydedildi. Çalışan veritabanı kopyalanmadı. Git dışında tutulan Online Retail II veri dosyaları ayrı çalışma dizininde yerel olarak mevcut.

Yerel main 6c1f732, GitHub main kontrol anında 2394895 idi. Dört committe değişen 20 dosyadan 18 tanesinin Git nesne kimliği eşleşti. Eksik MonthExplorer.tsx ve month-explorer.spec.ts GitHub içeriğiyle eşitlendi. ecc93ab test başlangıcıdır. Bu bir içerik eşitlemesidir. Uzak dört commitin geçmişi birleştirilmedi. İleride main ile birleştirmeden önce geçmiş farkını inceleyin. Push veya main güncellemesi yapılmadı.

Başlangıcı ayrı klasörde açmak için bu depoda `git worktree add --detach ../BitirmeReferans ecc93ab` kullanılabilir. En baştaki yerel kod için c59eb39 seçilir.

## Eski ve yeni yerler

| Önce | Sonra | Değişiklik |
|---|---|---|
| frontend/src/routes/CompanyPages.tsx | SalesData.tsx, Training.tsx, Forecast.tsx, PageShared.tsx | 666 satırlık dosyanın ekranları ve ortak parçaları aynı routes dizininde ayrıldı. Eski dosya kaldırıldı. |
| frontend/src/routes/Lab.tsx | Lab.tsx ve Account.tsx | Oturum kapısı ve çıkış ayrıldı. api.ts içindeki post işlevi artık iptal sinyalini de taşıyor. |
| backend/app/main.py | main.py, schemas.py, training.py, ready_datasets.py, synthetic.py | 565 satırdan 510 satıra indi. İstek tipleri, eğitim yönlendirmesi, tekrar kontrolü ve senaryo puanlaması taşındı. Alan hatası yanıtı ortaklaştırıldı. |
| backend/app/automl_estimators.py | Aynı dosya ve forecasting/extra_trees.py | Ağaç eğitimi ayrıldı. SES, Holt ve Theta için forecast_smoothed oluşturuldu. |
| backend/app/automl.py | Aynı dosyada rank_candidates | Ham birinci ve eşikleri geçen öneri ayrıldı. Doğrulama yıllarına açıklayıcı isimler verildi. |
| backend/.gitkeep, frontend/.gitkeep | Kaldırıldı | Her iki dizinde de izlenen kaynaklar bulunduğu için boş yer tutucular gereksizdi. |
| scripts/day_seven_apply_conditional_shares.py | [day_seven_apply_conditional_shares.py](research/day_seven/day_seven_apply_conditional_shares.py) | Bağımsız deney. İçerik aynı, belgelerdeki yol güncellendi. |
| scripts/day_seven_group_share_selection.py | [day_seven_group_share_selection.py](research/day_seven/day_seven_group_share_selection.py) | Bağımsız deney. İçerik aynı, belgelerdeki yol güncellendi. |
| scripts/day_seven_low_probability.py | [day_seven_low_probability.py](research/day_seven/day_seven_low_probability.py) | Bağımsız deney. İçerik aynı, belgelerdeki yol güncellendi. |
| scripts/day_seven_product_effect.py | [day_seven_product_effect.py](research/day_seven/day_seven_product_effect.py) | Bağımsız deney. İçerik aynı, belgelerdeki yol güncellendi. |
| scripts/day_seven_service_revenue.py | [day_seven_service_revenue.py](research/day_seven/day_seven_service_revenue.py) | Bağımsız deney. İçerik aynı, belgelerdeki yol güncellendi. |
| scripts/day_seven_uncertainty_calibration.py | [day_seven_uncertainty_calibration.py](research/day_seven/day_seven_uncertainty_calibration.py) | Bağımsız deney. İçerik aynı, belgelerdeki yol güncellendi. |

**Temizlik sınırı.** Yürütülen kod backend/app ve frontend/src altında, testler backend/tests ve frontend/tests altında, kurulum Compose, Dockerfile, .github ve kurulum betiklerinde. Diğer araştırma komutları scripts altında. Aralarındaki yerel importları ve deney yollarını korumak için topluca taşınmadılar. [Deney ve modül dizini](docs/ARASTIRMA_DIZINI.md) inceleme içindir. docs mevcut kanıtları, artifacts üretilen çıktıları, data ham ve standartlaştırılmış girdileri tutar. Önbellekler, derleme ürünleri ve yerel bağımlılıklar kaynak kapsamına alınmadı. Birbirine benzeyen ama farklı başlangıç koşulları kullanan deneyler korunmuştur. Kullanımı belirsiz dosya silinmedi.

## Sayısal karşılaştırma

[Regresyon testi](backend/tests/test_refactor_parity.py) ve [referans değerler](backend/tests/model_paths.json) üç adet 84 aylık yapay seri kullanır. Tohum 42. Eğilimli ve yıllık döngülü seri, üç ayda bir satış ve tamamen sıfır satış. Her seride 20 yöntemin 12 değeri eşit çıktı. Yöntemlerin doğrudan çağrılması arayüzde her durumda seçilebilir oldukları anlamına gelmez. İlk iki seride dört kapsam × iki seçim modu ile 16 ek kontrolde yöntem, yol, doğrulama kesimleri ve seçilen yöntemin ölçümleri eşleşti. Süre ve bellek hariç sayısal tolerans kullanılmadı.

| Örnek | Seçilen | Önce WAPE | Sonra WAPE |
|---|---|---:|---:|
| Eğilimli şirket, otomatik | seasonal_naive | %4,546905 | %4,546905 |
| Eğilimli şirket, manuel | theta | %31,343923 | %31,343923 |
| Kesikli ürün, otomatik | seasonal_naive | %25,806452 | %25,806452 |
| Kesikli ürün, manuel | theta | %121,302796 | %121,302796 |

Tablo yalnızca okunabilirlik için yuvarlandı. Bunlar davranış karşılaştırmalarıdır. Gerçek satışta gelecek dönem başarısını göstermez.

## Docker doğrulaması · 20 Aralık 2026

**182 test geçti. Başarısız veya atlanan test yok.** API, worker ve arayüz, düzenlenen dalın kodlarıyla ayrı bir Compose projesinde çalıştı. Veritabanı geçişi tamamlandı ve /api/v1/health/ready yanıtı ready oldu. Uygulama için 15241, API için 18241 ve PostgreSQL testleri için 55432 portları kullanıldı.

| Test | Sonuç | Süre |
|---|---|---|
| Backend ve PostgreSQL | 159/159 başarılı. Daha önce bağlantı kuramayan 31 test dahil | 20,26 sn |
| Chrome ve Playwright | 23/23 başarılı. Önceki 11 başarısız senaryo dahil | 49,9 sn |
| Model karşılaştırması | 720 değer ve 16 seçim senaryosu birebir eşit. Backend testlerine dahil | — |
| API şeması | 27 işlem değişmedi | — |

### Koşular arasındaki fark

İlk yerel denemede 31 PostgreSQL testi bağlantı kuramadı ve 11 Chrome senaryosu başarısız oldu. Docker Desktop üzerinden çalışan test veritabanına erişilince 159 backend testi geçti. İlk Docker tarayıcı koşusunda 22 başarı ve bir mobil zaman aşımı görüldü. [Sunum testinin](frontend/tests/presentation.spec.ts) veri taklidi yalnızca veri seti uçlarına daraltıldı. Oturum sorgusu gerçek API üzerinden geçti. İkinci sayfaya gitmeden önce sunum rehberinin görünürlüğünü doğrulayan ek bir beklentiyle son koşu tamamlandı. Hiçbir test veya mevcut beklenti çıkarılmadı.

### Test edilen işlevler

- Kullanıcı kaydı, oturum, örnek hesaplar, çıkış, sentetik senaryo karşılaştırması, aynı verinin yeniden açılması.
- CSV doğrulama, hazır veri seçimi, adet ve ciro geçmişi, şirket ve alt kapsamlar, ay içi güncelleme.
- Otomatik ve manuel eğitim, değerlendirme, etkin modelin değiştirilmesi ve önceki sürüme dönüş.
- Worker ile tahmin oluşturma, kayıtlı tahminlerin yeniden açılması, aylık grafik, gerçekleşme takibi, dar ekran ve slaytlar.

Chrome paketi canlı uçtan uca testler ile kontrollü API yanıtları kullanan arayüz testlerini birlikte içerir. FastAPI TestClient için httpx kullanımına ilişkin bir uyumluluk uyarısı var. Kaynak araştırma deneylerinin tamamı yeniden eğitilmedi.

### Mevcut kayıtlar

Asıl veritabanında salt okunur işlemle 7 veri seti, 1.042.591 satış, 34 model, 29 tamamlanmış tahmin ve 348 aylık nokta sayıldı. Model ve tahmin tabloları birleştirilince aynı 29 tahmin ve 348 değer okundu. Asıl veritabanı üzerinde yazma veya geçiş yapılmadı. Canlı eğitim ve kaydetme denemeleri ayrı test ortamında yapıldı.

### Yeniden çalıştırma

Docker Desktop açıkken [dogrula-sunum.bat](dogrula-sunum.bat) ile testleri çalıştırın. Backend test bağımlılıkları ve Chrome ile frontend bağımlılıkları kurulu olmalıdır. Gerekirse TEST_PYTHON değişkeniyle sanal ortamın python.exe yolunu belirtin. [Compose ek ayarları](compose.check.yaml) test imajını asıl uygulamadan ayırır. test-results/docker-check.log komut çıktısını tutar.

[Doğrulama kayıtları](docs/evidence/docker-sunum-testleri.md)

## Sunum kullanımı

[Kod rehberinden](KOD_REHBERI.md) sembol adını bulun. VS Code içinde Ctrl+P ile dosyayı, Ctrl+Shift+O ile sembolü açın. Örneğin model seçimi için önce rank_candidates, ardından run içindeki selected ve reason satırlarını gösterin. [Hızlı erişim](docs/SUNUM_HIZLI_ERISIM.md) kısa yanıtlarla aynı gezintiyi destekler.

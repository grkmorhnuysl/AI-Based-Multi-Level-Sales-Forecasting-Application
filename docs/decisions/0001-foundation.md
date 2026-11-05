# K01–K12 karar kaydı

Tarih: 5 Kasım 2026. Teknik başlangıç kararları; ekip onayı henüz alınmadı.

| ID | Fark / belirsizlik | Yaklaşım ve gerekçe | Sahip | Etkilenen belge | Durum |
|---|---|---|---|---|---|
| K01 | RAD başlığında v1.0 / 8 Ekim, SDD atfında RAD v1.1 / 12 Ekim yazıyor | F00'da onaylı RAD sürümünü kayda geçir; FR/UC kimliklerini koru, sürüm bilgisini sessizce değiştirme. | Tüm ekip | RAD/SDD/UC; yol haritası §3.2 K01 | Açık: resmi teyit bekleniyor |
| K02 | Eski notlarda Mayıs 2027; RAD metninde Ocak 2027 teslimi ve daha ileri aylara uzanan Gantt işaretleri var | Ocak teslimini çalışma hedefi al; resmi güncel ders duyurusuyla teyit et. Gantt ve metni aynı takvime getir. | Tüm ekip | RAD/SDD/UC; yol haritası §3.2 K02 | Açık: resmi teyit bekleniyor |
| K03 | UC belgesi partial import seçeneğini açık bırakıyor | Güncel SDD'ye göre whole-file rejection uygula; tek hatalı canonical satırda `committed_count=0`. | Tüm ekip | RAD/SDD/UC; yol haritası §3.2 K03 | Sözleşmeye aktarıldı; ekip incelemesi bekleniyor |
| K04 | RAD/mock-up sıfır veya negatif olmayan değerlerden bahsediyor; SDD pozitif satış kohortu istiyor | Referans politika `quantity > 0`, `unit_price > 0`, `revenue > 0`; sıfır satış ayı işlem satırı olarak değil aylık seride temsil edilir. | Tüm ekip | RAD/SDD/UC; yol haritası §3.2 K04 | Sözleşmeye aktarıldı; ekip incelemesi bekleniyor |
| K05 | Eski notlar bölge hiyerarşisi ima ediyor | Gerçek alan `country`; arayüz etiketi Country/Ülke. Müşterinin ikamet ülkesi, mağaza bölgesi veya teslimat konumu değildir. | Tüm ekip | RAD/SDD/UC; yol haritası §3.2 K05 | Sözleşmeye aktarıldı; ekip incelemesi bekleniyor |
| K06 | Mock-up SARIMA, şirket XGBoost ve Ocak–Aralık dönemleri gösteriyor | SDD'deki uygunluk kuralları ve Aralık–Kasım mali yılı esas alınacak; örnek puan ve tarihleri uygulamaya taşımayacağız. | Tüm ekip | RAD/SDD/UC; yol haritası §3.2 K06 | Sözleşmeye aktarıldı; ekip incelemesi bekleniyor |
| K07 | UC-04 operatör seçimi; SDD validation kuralıyla kilitli seçim tanımlıyor | Sistem validation sonucuyla yöntemi önerip kilitler; kullanıcı değerlendirmeyi görür ve seçimi onaylar. Teste bakarak yöntem değiştirme yok. Ayrı deney amaçlı seçim varsa ayrı kayıt. | Tüm ekip | RAD/SDD/UC; yol haritası §3.2 K07 | Sözleşmeye aktarıldı; ekip incelemesi bekleniyor |
| K08 | RAD gelişmiş modeli Must sayıyor; SDD bazı scope'larda uygun olmayabileceğini belirtiyor | Ürün/müşteri/ülke uygunluğunu F04'te ölç. En az bir uygun scope'ta gerçek XGBoost deneyi hedefle. Hiçbiri uygun değilse danışmanla veri/protokol kararı al; tamamlandı deme. | Tüm ekip | RAD/SDD/UC; yol haritası §3.2 K08 | Açık: F04 uygunluk ölçümü, Görkem + danışman |
| K09 | Çeşitli metinlerde `date`, `sale_date`, `region_id`, `country` kullanılıyor | Tek canonical sözleşme ve tek API enum'u sabitle; kaynak farklılıklarını adapter'da dönüştür. | Tüm ekip | RAD/SDD/UC; yol haritası §3.2 K09 | Sözleşmeye aktarıldı; ekip incelemesi bekleniyor |
| K10 | İki yıllık veriden yıllık başarı iddiası çıkarılabilir | Altı aylık validation/test ile 12 aylık demo üretimini ayrı raporla. 2026 için gerçek gelecek tahmini yapıldığı izlenimini verme. | Tüm ekip | RAD/SDD/UC; yol haritası §3.2 K10 | Sözleşmeye aktarıldı; ekip incelemesi bekleniyor |
| K11 | Genel CSV ürününde kaynak metadata'sının nasıl taşınacağı eksik | CSV yanında policy/source metadata alanlarını F00'da belirle; yerel UCI manifestinden otomatik aktarım yolu ekle. | Tüm ekip | RAD/SDD/UC; yol haritası §3.2 K11 | Sözleşmeye aktarıldı; ekip incelemesi bekleniyor |
| K12 | Seri uygunluğu cutoff bazlı; deney kohortu sabit olmalı | Validation/test için geliştirme cutoff'unda dondurulmuş kohort; final refit'te yeni uygunlaşan varlıkları ilk sürümde otomatik yayınlama. Sonradan ayrı değerlendirme politikası gerekir. | Tüm ekip | RAD/SDD/UC; yol haritası §3.2 K12 | Sözleşmeye aktarıldı; ekip incelemesi bekleniyor |

D01 — Para: NUMERIC(20,4); fazla hassasiyet sessiz yuvarlanmaz. Sahip: Görkem + Koray; F02 kaynak profili ile teyit edilecek.
D02 — Eligibility ayrı GET endpoint. Sahip: Koray + Elif.
F00.02 — Resmi ders duyurusu bulunmadı. 2 Ocak 2027 ve 8 Ocak 2027 çalışma hedefidir. Mayıs takvimi aktif değildir.

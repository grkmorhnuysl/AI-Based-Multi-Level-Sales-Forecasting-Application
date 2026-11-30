# Değişiklik günlüğü

## feature/final-project-integration · ekip inceleme taslağı

- Online Retail II satış geçmişi için trend ve mevsimsellik özeti eklendi.
- İsteğe bağlı Iowa profili, ZIP/CSV doğrulama, PostgreSQL COPY, aylık toplulaştırma, iş kuyruğu ve kayıtlı USD tahminlerini ekler. İlçe/FIPS ve mağaza kimliği kaynak profiliyle saklanır.
- Aşama 5 model yolları, satışa dayalı fallback, yayımlanma tarihli CPI arşivi, kalibreli aralık ve ayrı senaryo kayıtları eklendi.
- Araştırma mühürleri ve 2025 Eylül–Aralık karantinası korunur. [Final teslim](final-delivery/FINAL-STATUS.md)

## research/phase-5 · yerel hazırlık

- Ekip kurulumu, PostgreSQL aktarımı, yeniden eğitim, kaynak envanteri, indirme ve bütünlük denetimi tek kılavuza bağlandı. Uygulama ve araştırma paketleri ayrı kilitlerden kurulur. Kalıcı ham girdiler ve araştırma çıktıları Git dışında tutulur. [Ekip kılavuzu](TEAM_GUIDE.md)
- Iowa beşinci aşamada 12–120 aylık geçmiş duyarlılığı, takvim etkisi, gecikmeli ALFRED vintageleri ve kontrollü yöntem karşılaştırmaları 2020–2023 geliştirme origin’lerinde sınandı. 2024 aralık kalibrasyonu açılıştan önce sabitlendi. Resmî 2024 ihracı doğrulandı ve özgün ve phase-five kohortları ayrı skorlandı. [Beşinci aşama](docs/evidence/iowa-phase-five.md)
- Iowa 2025’te 516.979 satırlık tekrar üyesi ayrıldı. 35.988 çelişkili fatura kimliği Eylül–Aralık’ta kaldı. Özgün tahminlere dokunulmadan Ocak–Ağustos için 1.627.818 ham kayıt doğrulandı. Dört kapsamda aylık ve birleşik hatalar, seasonal naive karşılaştırması, tahmin aralıkları ve 2018/2024 ilk sekiz ay karşılaştırmaları kaydedildi. Test sekiz ayla sınırlı. [2025 değerlendirmesi](docs/evidence/iowa-2025-jan-aug.md) · [Toplu metrikler](docs/reproducibility/evidence/iowa-2025-jan-aug-metrics.json)

## Dördüncü araştırma aşaması

- Online Retail II’de ciro bileşimi, ürün–müşteri karşılıklı yapı ve tekrarlanan satış adayları incelendi. Rolling-origin sonuçları ve kullanılabilir geleceğe dönük veri sınırları belgelendi.
- Iowa uzun geçmiş pilotunda 2013–2017 ve 2019–2023 geliştirme pencereleri ayrıldı. 2018 holdout açıldı. 2024 için ayrı tahminler ve özgün değerlendirme hattı mühürlendi. [Ciro bileşimi](docs/evidence/phase4-mixture-revenue.md) · [Iowa uzun geçmiş](docs/evidence/iowa-long-history.md)

## Üçüncü araştırma aşaması

- Dört kapsamda segment ayrıştırması, müşteri ve ürün tahsis adayları ve yöntemlerin istikrarı ölçüldü. ChileCompra tarihsel ay öneklerinden alan, tutar ve teslim uygunluğu profili çıkarıldı. [Akademik sonuçlar](docs/evidence/phase3-academic-results.md)

## İkinci araştırma aşaması

- Online Retail II çalışma kitabı, canonical işlem tekrarı ve sipariş bağımlılığı incelendi. Takvim exposure, aktarım kanıtı ve veri kalitesi sınırları kayda alındı. BPS’de 2021–2023 geliştirme/doğrulama denetimi yapıldı, 2024 rezerv kaldı. [Stratejik sonuçlar](docs/evidence/phase2-strategic-results.md)

## Birinci araştırma aşaması

- Şirket, ülke, ürün ve müşteri seviyelerinde metrik ve kohort denetimi yapıldı. Dominick’s Oatmeal ile ürün, Open Ecommerce ile para birimi ve kapsamı ayrı aday kaynaklar incelendi. DataCo ve diğer kaynaklar uygunluk açısından tarandı. [Dört kapsam araştırması](docs/evidence/four-scope-research-report.md)

## İlk GitHub sürümünden uygulama adayına

- `ef3d3c1` yol haritası, F00 veri ve deney sözleşmeleri, F01 araç zinciri. PostgreSQL şema geçişleri, atomik canonical CSV aktarımı, satış ve uygunluk API’leri eklendi.
- Eğitim ve tahmin kuyruğu, dört uygulama kapsamı, tahmin metrikleri, izleme, React iş akışı, dışa aktarım ve demo kontrolleri tamamlandı. `v0.1.0-rc.1` ilk yayın adayı. [F12 doğrulaması](docs/evidence/F12.md)
- Daha sonraki Git çalışmaları M5 ve Dominick’s deneyini, ürün cirosu rolling backtest ve gün-21 nowcast’i, kaynak revizyonuna bağlı native demo kontrolünü ekledi. `641bc67` ve `480b026` base main’den ilerideki iki yerel commit. Araştırma deneyleri uygulama model sürümleri olarak yayımlanmadı. [Uygulama README](README.md)

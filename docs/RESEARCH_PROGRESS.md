# ASTRA · 13 Aralık 2026

## Sonuç

[IA-FWD-03](ASTRA_REPLICATION.md) 2.166 sabit Iowa ürününün üç ayrı Ocak başlangıcında 12 aylık toptan USD cirosunu tahmin etti. WAPE ortalaması %22,61, havuz toplam bias −%4,07. Üç başlangıçta da WAPE ≤ %30. Mevsimsele göre MAE %8,75 ve RMSE %7,35 azaldı. Ürün örneklemesi ve yeniden eğitim doğrulandı. 2020 ikinci çeyreği ve düşen ciro kapsamı risk. İlk modelin 2017'de başarısız olduğu kayıtta tutuldu.

| Ölçüt | Karar |
|---|---|
| Iowa güçlü öneri | Sayısal sınırlar ve ürün örneklemesi geçti. Üç zaman penceresiyle uzun dönem istatistiksel güvence sınırlı. |
| İdeal %25 WAPE ve ±%5 bias | Iowa ortalaması ve toplamında geçti, 2020'de ikisi de aşılır. |
| Resmî GBP v2 | Kaynak, para birimi ve kohort farklı. Terfi yok. |
| Dominick’s WCER | Yeni yöntemler %30 hedefini sürekli sağlamadı. |
| Online Retail II | Yeniden eğitimde ürün %66,20 ve müşteri %76,08. Şirket, ülke ve ay içi varsayılanlar korunuyor. |

## Teslim

[Plan](ASTRA_RESEARCH_PLAN.md) · [Literatür](ASTRA_LITERATURE.md) · [Envanter](ASTRA_INVENTORY.md) · [Deney kaydı](EXPERIMENT_REGISTRY.md) · [Sıralama](MODEL_LEADERBOARD.md) · [Sızıntı denetimi](DATA_LEAKAGE_AUDIT.md) · [İstikrar](MODEL_STABILITY_REPORT.md) · [Devam](NEXT_SESSION_HANDOFF.md)

İsteğe bağlı salt okunur Iowa araştırma API'si ve 2021 tahmin dosyası hazır. 2021 tahmini ölçülmedi. Model üretim varsayılanı, worker, veritabanı şeması ve frontend değişmedi. Geçici PostgreSQL 16 ile 187 Python, Chrome ile 10 Playwright ve 6 Node sözleşme testi geçti. Frontend derlendi. FastAPI TestClient için httpx kullanımdan kalkma uyarısı ve derlemede React Router yönerge uyarısı vardı. Test konteyneri kaldırıldı. Git'e ham veri eklenmedi, commit veya push yapılmadı.

## 14 Aralık 2026

[Ürün kapsamı genişletildi](ASTRA_CATALOG_RESULTS.md). Görülmüş yıllarda tüm bilinen ürünler yıllık cironun %96,91–97,36'sını temsil ediyor. Ortalama WAPE %27,15, toplam bias −%7,36. 2020 WAPE %33,57 ve güçlü eşik yalnız 2/3. Mağaza tekrarı ve Tweedie ek deneyleri başarısız. Önceki çekirdek tahminleri aynı kaldı. 47 araştırma betiği testi geçti. 2021 kapalı. API ve üretim modeli değişmedi.

## 14 Aralık · sonraki üç deney

[IA-TIMING-06, IA-RISK-07 ve GBP-MIX-08](ASTRA_TIMING_RESULTS.md) tamamlandı. Geniş Iowa kataloğunda %26,75 WAPE ve −%6,82 bias, 2020'de %33,07 WAPE. GBP ürün %64,78 ve müşteri %75,97. Bunlar görülmüş dönemlerdeki en düşük yeni aday skorlarıdır. RMSE ve kararlılık kapıları nedeniyle yayın yapılmadı. 56 araştırma testi geçti. 2021 açılmadı.

## [GBP-BULK-09 ve DC-OPEN-10](ASTRA_BULK_RESULTS.md) · 14 Aralık 2026

Büyük fatura tutarı ve zamanlaması ayrıştırıldı. DataCo ilk ay kusursuz olsa yıllık MAE iyileşmesi en çok %4,36. 58 betik testi geçti. Üretim değişmedi.

[IA-FAMILY-11](ASTRA_FAMILY_RESULTS.md) · Iowa 2018–2020 geliştirme. iowa/catalog/family/29bc475854e15887. Karma kayıpta ek ürün WAPE %47,03, risk_mix %45,51. RMSE koruması sağlanmadı. Ret. 2013 iç başlangıçlarında sonradan belirlenen grup yerine o gün bilinen tüm kodlar alındı. 2021 kapalı.

## [Iowa 12–16 · 14 Aralık 2026](ASTRA_RECURRENCE_RESULTS.md)

IA-RECURRENCE-15 birincil Tweedie adayında önceki modele göre 3/3 WAPE, MAE, RMSE kazanımı. WAPE sınırını geçen 2/3. 69 test geçti.

## [IA-LOCK-17 · 14 Aralık 2026](ASTRA_2021_RESULTS.md)

2021 değerlendirmesi tamamlandı. Bias −%0,54 olsa da MAE %1,18, RMSE %2,13 arttı. Üretim değişmedi.

## [Iowa 18–20 · 14 Aralık 2026](ASTRA_ANNUAL_RESULTS.md)

Adet-fiyat ayrımı Ocak başlangıçlarında küçük iyileşme gösterdi. Dokuz ek kesimde korunmadı. 111 test geçti.

## [Iowa 21–22 · 14 Aralık 2026](ASTRA_ADOPTION_RESULTS.md)

Mağaza tekrarında eşit izleme süresi ve mağaza sayısı × birim ciro denendi. Referans korundu. 114 test geçti.

## [Iowa 23–25 · 14 Aralık 2026](ASTRA_PULSE_RESULTS.md)

Büyük sipariş, takvim ve geçmiş grup hataları sınandı. 2020 tek ortak katsayı sınırı %30,68. Model değişmedi.

## [Iowa 26–27 · 14 Aralık 2026](ASTRA_QUANTITY_RESULTS.md)

Aylık adet ve üç eğitim takvimi kısmi WAPE iyileşmesi sağladı. RMSE ve istikrar koşulları geçmedi. 128 test geçti.

## 14 Aralık 2026 · 28–30 ve UK MMO

134 test geçti. MMO 2024 sonuçları iki hesapla doğrulandı. 2025 açılmadı. Üretim varsayılanı korundu.

[Deneyler 28–30](ASTRA_VARIANCE_RESULTS.md) · [UK MMO veri ve sonuçları](ASTRA_MMO_RESULTS.md)

## [CER-PLAN-31 ve CER-CYCLE-32 · 14 Aralık 2026](ASTRA_PLAN_RESULTS.md)

Geçmiş senaryo %33,47, 52 haftalık takvim %32,32 WAPE. İki aday elendi. %27,93 yalnız gerçekleşmiş fiyat ve kampanya tanısıdır. Sonraki araştırma için tahmin öncesi tarihli plan verisi aranmalı. MMO 2025 ve Iowa 2022+ kapalı.

## [CER-RIVAL-33, CER-CHOICE-34 ve CER-TIMING-35 · 14 Aralık 2026](ASTRA_RIVAL_RESULTS.md)

Rakipli %32,129, rakipsiz %32,127 WAPE. İkisi de 0/29 geçiş. Aynı beş tahmini konveks birleştirmede en iyi olası ortalama %30,986. Gerçek sıçrama zamanı ile %23,955 yalnız tanı. Sıradaki araştırma için tahmin öncesi kayıtlı plan ve sipariş sinyallerine öncelik ver. GBP varsayılanı korundu.

## [CER-PHASE-36, CER-ALERT-37 ve CER-SIZE-38 · 14 Aralık 2026](ASTRA_PHASE36_RESULTS.md)

Ürün döngüleriyle %31,992 WAPE, −%11,20 birleşik bias, 0/29 geçiş. %1 yanlış alarm sınırındaki sıralama tanısında %8,35 duyarlılık. Tutar modeline ek fayda görülmedi. Dış doğrulama yok. Sıradaki hipotez geçmişte kapanmış tahminlerle parasal kayıp farkı öğrenimi. GBP varsayılanı korundu.

[CER-COST-39](ASTRA_PHASE36_RESULTS.md) kapanmış geçmişin bulunduğu 17 başlangıçta değişiklik yapmadı. Ek kazanç yok. 151 test geçti.

## [CER-STORE-40, CER-TRAFFIC-41 ve CER-FOOTPRINT-42 · 14 Aralık 2026](ASTRA_STORE40_RESULTS.md)

Kampanyalı mağaza ağırlığı %31,995, müşteri trafiği %32,050, mağaza kapsamı %31,996 WAPE. Referans own %31,992. Kapsam düzeltmesi yalnız Temmuz 1992 başlangıcında %30 altına indi. ccount geçmiş müşteri sayısı kullanımı kaydedildi. GBP varsayılanı değişmedi.

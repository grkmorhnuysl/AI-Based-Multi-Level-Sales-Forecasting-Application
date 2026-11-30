# Finalizasyon karar kaydı

30 Kasım 2026 · `feature/final-project-integration` · Taban `research/phase-5` (`5ec78ed`).

Bu kayıt ekip incelemesi sürerken karar verilmesi gereken konuları listeler. Aşağıdaki maddelerin durumu **açık**. Final master promptuna göre isteğe bağlı Iowa teknik hattı geliştiriliyor. Tez kapsamı ve varsayılan model kararı bu teknik uygulamadan ayrı değerlendirilir.

## Ekip ve danışman incelemesi

1. **Veri kapsamı.** Online Retail II’nin GBP ve ülke kapsamı yanına Iowa’nın USD ve ilçe kapsamı eklenecekse kaynak, para birimi, hedef ve bölge türü API, arayüz ve dışa aktarımda nasıl temsil edilecek? Kaynak erişimi, özel Iowa paketi ve yeniden dağıtım koşulları ekip tarafından doğrulanmalı. [Veri sözleşmesi](../contracts/data-v1.md) · [Veri kaynakları](../reproducibility/data-sources.md)
2. **Model terfisi.** Araştırma modelinin uygulamada isteğe bağlı kullanımına, varsayılan modele veya tezde başarı iddiasına geçiş ayrı kararlardır. Aynı veri, dönem ve kohortta seasonal naive karşılaştırması ile WAPE, RMSE, bias ve ciro kapsaması birlikte değerlendirilmeli. [Terfi kararı](../evidence/D07-release-decision.md) · [Iowa beşinci aşama](../evidence/iowa-phase-five.md)
3. **Bağımsız test ve karantina.** Iowa Ocak–Ağustos 2025 tüketilmiş sekiz aylık bağımsız testtir. Eylül–Aralık 2025 karantinasını açmak yeni kaynak ve kimlik bütünlüğü kanıtı ile ayrı bir protokol kararı gerektirir. Tarihsel tekrar, yeni bağımsız doğrulama olarak sınıflandırılmaz. [Görülmüş dönemler](../contracts/seen-periods-v2.json) · [Sekiz aylık kanıt](../evidence/iowa-2025-jan-aug.md)
4. **Dış veriler, aralıklar ve senaryolar.** Ürün kapsamına alınacak girdiler için yayımlanma zamanı, kesim kuralı ve eksik giriş davranışı belirlenmeli. Senaryoların varsayımları, tahmin aralığı kalibrasyonu ve arayüzde gösterilecek ifadeler ayrıca onaylanmalı. [Haricî kaynaklar](../evidence/iowa-phase-five-sources.md) · [Senaryo sözleşmesi](../contracts/iowa-phase-five-scenarios.json)
5. **RAD, SDD ve kabul ölçütleri.** Onaylanan kapsam için veri, sözleşme, arayüz, model, performans ve test gereksinimleri izlenebilirlik kaydına bağlanmalı. Akademik teslim metni ve danışman kabulü ekip incelemesinden sonra kesinleşir. [RAD ve SDD izlenebilirliği](../evidence/rad-sdd-izlenebilirlik.md) · [Uygulama API sözleşmesi](../contracts/api-v1.md)

## Geriye uyumluluk ve yayın

- Yeni bir entegrasyon için varsayılan uygulama akışı, mevcut API istemcileri, önceki veri yüklemeleri ve kayıtlı tahminlerin okunması başlangıç regresyonuyla karşılaştırılır. İsteğe bağlı yolun açıldığı ve kapalı kaldığı durumlar ayrı doğrulanır.
- Windows başlangıç kontrolü, PostgreSQL göçleri, API ve worker regresyonu, sözleşme testleri ve frontend derlemesi için taban alınır. Linux, Compose ve tarayıcı doğrulaması kendi kanıtıyla kaydedilir. [Ekip kurulum kılavuzu](../../TEAM_GUIDE.md)
- Ekip incelemesinden gelen değişiklikler bu dalda değerlendirilir. Push ve merge için açık kullanıcı onayı gerekir.

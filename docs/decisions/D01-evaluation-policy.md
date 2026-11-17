# D01 — Deney v2 değerlendirme politikası

17 Kasım 2026 · Durum: teknik sözleşme ve proje kabul sınırları hazır; bağımsız veri açık.

## Deney kimliği ve sürümleme

[experiment-v2.json](../contracts/experiment-v2.json) iki ayrı ürün-ciro
deneyi için doldurulabilir taslaktır: `revenue-annual-v2` sabit origin'den
12 ay, `revenue-monthly-v2` her ay geçmiş gerçekleşenlerle yenilenen h=1.
Aylık deneyin 12 değerlendirme ayı, sabit origin 12 aylık başarı olarak
sunulamaz. Yeni kapsam/hedef veya aday listesi ayrı deney kimliği gerektirir.
Ürün kapsamı ilk çalışma odağıdır; diğer kapsamlar için karar türetilmez.

`backend/app/experiment_v2.py` bu sözleşmenin yürütülebilir alan ve zaman
doğrulayıcısıdır. Eksik zorunlu alan veya hatalı tip/değer reddedilir;
izin verilen `null` değerler taslağın test açmasını engelleyen gerekçelerdir.
Bu modül şimdilik çevrimdışı araştırma aracıdır. V1 worker/API, mevcut
`forecast_promotion.py`, DB kayıtları ve v1 artifact formatı değiştirilmedi.
V2 test yürütücüsü ve uygulamaya yayın bağlantısı D07 işidir. Bu araçtaki
hazırlık kontrolünden geçmek, modelin sayısal terfi kapısını geçtiği anlamına gelmez.

| Alan | Sözleşme |
|---|---|
| `experiment_id`, `mode`, `horizon` | Tekil kimlik; fixed_origin/12 veya rolling_origin/1 |
| `target`, `unit`, `scope` | revenue/GBP veya quantity/units; dört kapsamdan biri |
| `data.source_id` | Veri kaynağının soy kimliği; yeniden dosya oluşturmak kimliği değiştirmez |
| `canonical_sha256`, `profile_sha256` | Aynı veri snapshot'ını tanımlayan SHA-256 değerleri |
| `complete_months`, `partial_months` | Ayrık, tekrarsız YYYY-MM listeleri; eksik ay sıfır satış sayılmaz |
| `test_unseen_attestation` | Veri sahibi/inceleyen kişi, tarih ve görülmemiş test gerekçesine referans |
| `windows` | En az 12 ay train + 12 ay validation + 12 ay test; ardışık ve ayrık |
| `origins` | Yıllıkta her partition öncesi tek ay; aylıkta her hedef aydan bir önceki ay |
| `cohort` | Geliştirme cutoff'unda dondurulmuş manifest hash'i, uygunluk kuralı, ayrı cold-start raporu |
| `feature_version`, `candidates`, `candidate_budget`, `seed` | Önceden tanımlı özellik, aday listesi/bütçe ve tekrar üretim seed'i |
| `reference`, `incumbent` | Seasonal naive her zaman referans; yürürlükteki yöntem ayrıca karşılaştırılır |
| `metrics` | Birim ayrı tutulan MAE/RMSE, WAPE/bias, seri, ufuk, origin toplamları ve kapsama |
| `acceptance` | Validation seçimi, göreli iyileşme, RMSE ve işletme/segment sınırları |

Görülmüş dönemlerin kayıt yeri [seen-periods-v2.json](../contracts/seen-periods-v2.json).
Online Retail II ve M5'in D00'da incelenmiş ayları kayıtlıdır. Kayıt source_id
ile eşleşir; yeni dosya hash'i aynı dönemi bağımsız yapmaz. Kaynak kimliğinin
doğruluğu ve bildirilmemiş incelemeler otomatik olarak kanıtlanamaz; D02 veri
manifesti ve ekip kaydı gerekir. Test son 12 tam ay olmalıdır; kısmi aylar
test sınırını ileri taşımaz. Gerçek veri henüz atanmadığından taslakta tarih
uydurulmadı. Yıllık protokolün 36 ayı yalnız asgari gereksinimdir.

## Seçimi testten önce sabitleme

1. Veri/coverage manifestini ve kaynak soyunu D02'de doğrula. İşletme
   kararlarını ve aday bütçesini geliştirmeden önce kaydet; testi açma.
2. D03/D04 değerlendirmesinde aynı seri-ay gözlemleriyle validation
   adayını seç; dönüşüm, segment sınırları, kalibrasyon ve ensemble
   ağırlıklarını yalnız geliştirme verisiyle öğren.
3. `seal_selection` ile deney hash'i, görülmüş dönem kaydı hash'i, seçilen
   yöntem, bütün öğrenilmiş parametreler, validation artifact hash'i,
   kaynak commit/çalışma ağacı ve bağımlılık kilidi hash'ini sabitle.
   `write_selection` mevcut dosyanın üzerine yazmaz. Git dışındaki
   `artifacts/evaluations/v2/<experiment-id>/selection.json` konumunu kullan.
4. Ayrı test sürecinde `verify_selection` ile parametre, eşik, protokol ve
   veri kimliği değişmediğini kontrol et. Testten öğrenilen hiçbir çarpanı
   mevcut kilide ekleme. Test yalnız kilitli aday ve referanslar için açılır.
5. Test kullanımını kalıcı kayda geçir, başarısız sonucu da koru. Tek kullanımlık
   tüketim kaydı, atomik test çıktısı ve yayın/geri dönüş D07'de bağlanacak.

Hash bütünlüğü zaman sırasını veya bağımsızlığı tek başına kanıtlamaz. Gerçek
validation adayı henüz yok; bu oturumda gerçek seçim kilidi oluşturulmadı.
Kilit yardımcıları sentetik fixture ile doğrulanır. Araştırma, veri veya iş
eşiği eksikken yapılabilir; `seal_selection` ile test açmaya hazır seçim
oluşturulamaz. `fitted_parameters` tüm kalibrasyon/karışım parametrelerini
içermelidir; bunun modelle eşleşmesini D07 yükleyicisi doğrulayacaktır.

## Proje kabul sınırları — 17 Kasım 2026

Ana kural aynı gözlemlerde yürürlükteki yönteme göre en az %5 göreli MAE
azalması ve RMSE'de kötüleşmeme; %10 ek araştırma hedefidir. Referans MAE
sıfırsa otomatik terfi yoktur. WAPE ve bias toplam actual sıfırken gerekçeli
null olmalıdır; null değer kabul sınırını geçmiş sayılmaz.

Kullanıcı bu oturumda sınırları belirleme kararını devretti: “ideal kabul
edilen sınır neyse onu belirle”. Aşağıdaki değerler bu yetkiyle proje için
seçildi. Evrensel bilimsel standart veya ölçülmüş başarı iddiası değildir;
gerçek stok/maliyet verisi olmayan projede ilk varsayılan model yayını için
temkinli başlangıç kapılarıdır. Eski deneyleri geçirecek şekilde seçilmedi.

| Kapı | Ürün cirosu, sabit origin 12 ay | Ürün cirosu, aylık h=1 |
|---|---:|---:|
| WAPE üst sınırı | %30 | %25 |
| Mutlak toplam bias üst sınırı | %10 | %5 |
| Yüksek hacimli segmentte en fazla göreli MAE kötüleşmesi | %5 | %5 |
| Seyrek segmentte en fazla göreli MAE kötüleşmesi | %10 | %10 |
| Genel göreli MAE azalması | En az %5 | En az %5 |
| Genel RMSE | Kötüleşemez | Kötüleşemez |

Yıllık planlama daha uzun ufuk belirsizliği taşır; aylık model yeni
gerçekleşenlerle güncellendiğinden daha dar hata ve sapma sınırı seçildi.
Yüksek hacimli ürünlerde daha küçük bozulmaya izin verilmesi toplam planı
korur. Seyrek segmentin daha oynak olması %10 tolerans gerekçesidir.
İki segmentin baseline MAE'si sıfırsa göreli bozulma tanımsızdır; otomatik
terfi durur. Segment tanımı/sınırları yalnız eğitimden D03'te çıkarılacaktır.

WAPE ve mutlak bias yüzde puanı, segment MAE kötüleşmesi oran olarak
saklanır (0.10 = %10). Eşikler tekil ürün-ay gözlemlerinin ortak kohortu
içindir; toplam ciro düzeyine veya müşteri/ülke kapsamına taşınamaz.
Her iki segment ve genel kapı birlikte geçmelidir. Sınırları aşan aday
keşif sonucu olarak kalır. Test başarısızlığından sonra bu eşikler aynı
testi geçmek için gevşetilmez; değişiklik yeni deney sürümü ve yeni
görülmemiş test gerektirir.

Metrik seçimi için [Hyndman'ın WAPE incelemesi](https://otext.robjhyndman.com/hyndsight/wape.html)
ve [AWS metrik açıklaması](https://docs.aws.amazon.com/forecast/latest/dg/metrics.html)
kontrol edildi. WAPE tek başına yeterli değildir; sıfır toplamlar ve zaman
serisinin özellikleri yorumunu sınırlar. Bu kaynaklar yukarıdaki sayıları
bir standart olarak önermiyor; sayısal sınırlar proje kararıdır.

`business_decision` bu kayda referans verir. Test fixture'ındaki farklı
sayılar yalnız yazılım doğrulamasıdır. Gelecekte yeni deney taslağında
eşikler eksik bırakılırsa doğrulayıcı kilit oluşturmayı reddetmeye devam eder.

| Açık karar | Önerilen sahip | Tamamlanma kanıtı |
|---|---|---|
| Yüksek hacimli ve seyrek segment tanımları | Görkem + Koray | D03'te yalnız eğitimden belirlenen segment sınırları |
| Görülmemiş en az 36 tam aylık aynı işletme ciro verisi | Görkem | D02 kaynak/izin/hash/coverage ve bağımsızlık kaydı |

Yeterli geliştirme origin'i olduğunda en az üçün ikisinde MAE iyileşmesi
araştırılacak; örtüşen pencereler bağımsız örnek sayılmayacak. İlk taslak tek
yıllık validation origin'i içerir. Çok-origin dayanıklılık kanıtı bu taslakla
sağlanmış sayılmaz; D03'te ayrı fold planı ve gerekçesi kilitlenecek.

Cold-start serileri dondurulmuş kohorta sessizce eklenmez veya rapordan
silinmez; seri sayısı, ciro kapsamı ve yeni/dışlanan kimlikler ayrı raporlanır.
Ham tahminler ve kişisel kimlikler Git'e konmaz. V2 koşu manifesti ayrıca
süre, başarısız denemeler ve gerçekten çalıştırılan aday sayısını tutacaktır.

## Mevcut durumun kontrolü

Repo kökünden:

```powershell
backend/.venv/Scripts/python.exe -m app.experiment_v2 docs/contracts/experiment-v2.json docs/contracts/seen-periods-v2.json
```

Çıkış 0: sözleşme test hazırlık kontrollerinden geçti. Çıkış 2: hatalı
sözleşme veya listelenen eksikler. Mevcut taslakta iki deney de
veri kimliği, kohort hash'i, bağımsızlık beyanı ve dönemler eksik olduğu için
2 döner. Bu beklenen sonuçtur; başarı ölçümü değildir.

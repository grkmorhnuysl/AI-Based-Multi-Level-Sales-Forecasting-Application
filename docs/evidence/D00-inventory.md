# D00 — Başlangıç envanteri

17 Kasım 2026. Kaynak commit: `00173313e34b29c2297ac5905996e062c6076f4d`.
Oturum başlangıcında `README.md` değiştirilmiş ve yeni doğruluk yol haritası
izlenmeyen dosyaydı. Bu kullanıcı değişiklikleri korundu. Bu çalışma model
eğitimi veya yeni başarı ölçümü değildir.

## Yeniden üretilebilir dosya kaydı

`scripts/capture-inventory.py`, kaynak commit/dal, Git çalışma ağacı,
tracked fark SHA-256, izlenmeyen dosya SHA-256 değerleri, paket kilitleri,
v1 sözleşmeleri, ham/canonical veri ve mevcut değerlendirme/model dosyalarının
boyut ve SHA-256 değerlerini kaydeder. İçerikleri veya müşteri satırlarını
kopyalamaz. Önceki çıktı üzerine yazmayı reddeder. V2 çıktı ağacı envanter
girdisi değildir; her yeni snapshot farklı bir dosyaya yazılır.

Başlangıç snapshot'ı: `artifacts/evaluations/v2/d00-start/inventory.json`.
Bu yerel dosya Git tarafından dışlanır. Canlı DB ve Docker volume'ları bu
envantere dahil değildir; çalışan servisteki ModelVersion kimlikleri doğrulanmadı.

| Başlangıç dosyası | SHA-256 |
|---|---|
| `backend/uv.lock` | `bcc38c8da3f83c345c640eef1813a6707cc980f69c322803d3ffe5be9532f057` |
| `frontend/package-lock.json` | `9f61cd8bbaa241b15e70e2857d733199df434a1dcd14d15a28549ec10da82a7b` |
| Canonical Online Retail II | `417bf65ca7dd5db6b53e7360de3ac6890a9c1aa8dddeb13e731fa698296c6deb` |

Doğrulama: 78 dosya boyutu eşleşti; canonical hash F09 veri kilidiyle,
iki v1 sözleşmesinin hash'leri birbiriyle eşleşti. Var olan snapshot'a ikinci
yazma `FileExistsError` ile reddedildi ve ilk dosyanın baytları korundu.
Ruff lint ve format kontrolü geçti. Uygulama/model testleri bu D00
envanter değişikliği kapsamında yeniden çalıştırılmadı. Snapshot, rapor ve
betiğin son biçimlendirmesinden önce alınan başlangıç durumunu temsil eder.

```powershell
backend/.venv/Scripts/python.exe scripts/capture-inventory.py artifacts/evaluations/v2/d00-start/inventory.json
```

## Uygulamadaki yöntem

[Worker](../../backend/app/forecast_jobs.py) v1 sözleşmesini yükler.
Eşleşen Online Retail II verisinde ülke/ürün/müşteri için F09 kilidindeki
`seasonal_naive` korunur. Şirket ve kilitle eşleşmeyen veri için validation
üzerinden naive/seasonal naive seçilir; bütün veriler için tek sabit model yoktur.
`median_12` yalnız eşleşen ürün/müşteri verisinde açıkça istenen deneysel
seçenektir. Yeni varsayılan yöntem yayınlanmadı.

## Deney kaydı ve görülmüş dönemler

Aşağıdaki sonuçlar kayıtlı raporlardan alınmıştır; bu oturumda yeniden hesaplanmadı.
Tüm Online Retail II ciro deneyleri GBP, M5 deneyleri adet hedefindedir.

| Deney / kaynak | Kapsam ve ufuk | Seçim / değerlendirme dönemi | D00 statüsü ve sonuç |
|---|---|---|---|
| [F09](F09.md), yerel `f09-experiment/{selection,validation,test}.json` | Ülke, ürün, müşteri; sabit origin 6 ay | Validation 2010-12–2011-05; test 2011-06–11 | İlk koşuda kilitli bağımsız test; şimdi tarihsel test. XGBoost üç kapsamda da baseline'ı geçemedi. |
| [Medyan terfi](forecast-promotion.json) / [açıklama](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/evidence/forecast-promotion.md) | Ürün/müşteri; sabit origin 6 ay | Seçim 2010-12–2011-05; karşılaştırma 2011-06–11 | Tarihsel test; MAE azalması %33,08 / %22,21. Yeni bağımsız başarı değil. |
| [Shrinkage](seasonal-shrinkage.json) / [açıklama](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/evidence/seasonal-shrinkage.md) | Dört kapsam; origin 2010-11, h=1…6 | Seçim 2010-12–2011-02; kontrol 2011-03–05 | Keşif; ürün/müşteri medyan WAPE %75,37 / %82,68. |
| [Rolling](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/evidence/rolling-revenue.md), yerel `rolling-revenue.json` | Ürün/müşteri ve kohort toplamları; aylık h=1 | Seçim 2010-12–2011-02; kontrol 2011-03–05 | Keşif; seçilen tekil aday WAPE %64,76 / %71,32; kalibrasyon ve TSB de denenmiş. |
| [Recency](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/evidence/recency-revenue.md), yerel `recency-revenue-daily.json` | Ürün/müşteri; aylık h=1, günlük girdiler | Seçim 2010-12–2011-02; kontrol 2011-03–05 | Keşif; WAPE %51,65 / %67,18, bias −%32,43 / −%15,03. |
| [M5 CA_1](m5-annual-quantity.json), [tüm mağazalar](m5-annual-all-stores.json) / [açıklama](m5-annual-quantity.md) | Ürün adedi; sabit origin 12 ay | Eğitim 2012-12–2013-11; seçim 2013-12–2014-11; test 2014-12–2015-11 | Artık görülmüş tarihsel test; karma aday MAE azalması %11,44 / %7,81. Ciro başarısına taşınamaz. |
| [F09 demo refit](F09.md) | Ülke/ürün/müşteri; 12 ay demo | Fit 2009-12–2011-11; sonraki 12 ay | Demo; 12 aylık gerçekleşen test kanıtı değil. |

Online Retail II 2009-12–2010-11 eğitim, 2010-12–2011-05 geliştirme ve
2011-06–11 tarihsel test aylarının tamamı görülmüştür. 2011-12 kısmi aydır,
tam ay testine alınamaz. M5'in yukarıdaki 36 ayı da artık görülmüştür.
Yeni aday bu dönemlerle araştırılabilir; aynı dönem yeniden bağımsız test
etiketi alamaz. Validation ile seçim yapılması bu durumu değiştirmez.

## Devralınan açık işler

Sahipler eski plandaki rol önerileridir; yeni kişisel taahhüt alınmadı.

| Açık iş | Sahip | Yeni takip ve gerekli kanıt |
|---|---|---|
| F12.07 başka ekip üyesiyle temiz kurulum | Koray + kurulumu yapan ekip üyesi | D09.02; makine/kişi/tarih ve kurulum sonucu |
| F12.09 süreli 8–10 dakikalık demo | Koray + tüm ekip | D09.02; süre ve senaryo kaydı |
| F13.10 ekip anlatım doğrulaması | Tüm ekip | D09.04; katılımcı ve prova kaydı |
| Resmi teslim tarihi ve RAD sürümü (K01/K02) | Tüm ekip, danışman teyidi | D09.04; resmi teyit kaynağı |
| Kuruma teslim | Tüm ekip | D09.04; teslim sürümü ve alındı kaydı |

Kaynak: [STATUS](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/STATUS.md), [F12](F12.md),
[eski iş listesi](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/GELISTIRME_YOL_HARITASI.md). Eski kutular değiştirilmedi.

## Sonraki iş

D01: hedef/birim ve yıllık/aylık deneyleri ayıran v2 sözleşmesi, görülmüş
pencere kaydı ve test öncesi seçim kilidi. İşletme WAPE/bias/segment eşikleri
henüz kararlaştırılmadı. Mevcut 24 tam aylık ciro verisi yeni bağımsız 12 aylık
test sağlamaz; araştırma devam edebilir, varsayılan modele terfi kapalıdır.

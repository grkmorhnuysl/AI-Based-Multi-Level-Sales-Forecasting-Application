# Sipariş sayısı ve sipariş tutarıyla ciro tahmini

**29 Kasım 2026 · Online Retail II · Geriye dönük araştırma**

Önceki çalışmadaki aynı 2.403 ürün ve 395 müşteri serisi, pozitif brüt GBP cirosu ve tam aylar kullanıldı. Kasım 2010 sonundan 6/12 ay ve Mayıs 2011 sonundan 6 ay tahmin edildi. İki pencerenin gerçekleşmeleri daha önce görülmüş. Kasım 2010 sonunda dondurulan kohort iki başlangıçta da aynı kaldı. [Önceki deney](pooled-absolute-revenue.md) · [SDD deney sözleşmesi](../contracts/experiment-v1.json)

## Ölçüm yöntemi

Aynı faturanın aynı ürüne ait satırları tek sipariş tutarı olarak toplandı. Müşteri görünümünde faturanın tüm ürün satırları müşterinin işlemine girdi. Toplanan ciro, eğitim ve hedef pencerelerinde mevcut canonical aylık ciroyla karşılaştırıldı. Tahmin girdileri geçmiş fatura sayısı, ortalama fatura tutarı, son üç ayın bu göstergeleri ve en büyük faturanın aynı aydaki ciro payını içeriyor. Fatura sayısı ve tutarını ayrı tahmin etme hipotezi, müşteri harcaması ve kesintili talep literatüründen uyarlandı. [Fader, Hardie ve Lee](https://doi.org/10.1509/jmkr.2005.42.4.415) · [Snyder, Ord ve Beaumont](https://www.sciencedirect.com/science/article/pii/S0169207011000781)

Karşılaştırma aynı derinlik, ağaç sayısı ve sabit seed ile yapıldı. Önceki medyan modeli normalleştirilmiş ciro hatasını ciro ölçeğinin kareköküyle ağırlıklandırıyor. Yeni seçenek tam ciro ölçeğiyle ağırlıklandırarak GBP mutlak hatasına denk kaybı hedefliyor. Bu iki seçenek hem fatura özellikli hem ciro özellikli ölçüldü. Ayrıca önceki aktif medyanın %75’i ve tam GBP ağırlıklı fatura modelinin %25’i ile bir karışım değerlendirildi.

Ayrı bileşen adaylarında fatura sayısı için son 6 ve 12 ay medyanlarının ortalaması, tutar için pozitif aylardaki ortalama fatura tutarlarının medyanı kullanıldı. Mevsimsel aday, sayı tahmininin dörtte birini önceki yılın aynı ayındaki fatura sayısından aldı. İki bileşenin çarpımı ciro tahminini verdi.

## Sıçramaların bileşenleri

Sıçrama, eğitimdeki pozitif aylık medyan cironun iki katını aşan gerçekleşme olarak tanımlandı. Yalnız hata analizi için kullanılan ayrıştırma, aylık cironun fatura sayısı × ortalama fatura tutarı eşitliğine dayanıyor. Değişim, iki unsurun sırayla değiştirilmesinden elde edilen etkiler ortalanarak paylaştırıldı. Başlangıç değerleri geçmiş aylık fatura sayısı medyanı ve geçmiş fatura başına ortalama ciro. En büyük faturanın gerçekleşen cirodaki payı ikinci bir gösterge olarak raporlandı. Bir sıçrama iki göstergeye de girebilir.

- **Ürün, 12 ay:** 2.996 sıçramanın 2.243’ünde fatura sayısı etkisi daha yüksek (%74,87). 817 sıçramada en büyük fatura aylık cironun en az yarısıydı (%27,27). Sıçramalar toplam ürün cirosunun %31,57’sini oluşturdu.
- **Müşteri, 12 ay:** 333 sıçramanın 186’sında fatura sayısı etkisi daha yüksek (%55,86). 250 sıçramada en büyük fatura aylık cironun en az yarısıydı (%75,08). Sıçramalar toplam müşteri cirosunun %32,73’ünü oluşturdu.
- **Mayıs başlangıcı, 6 ay:** Ürün sıçramalarının 1.222/1.551’inde fatura sayısı etkisi daha yüksek (%78,79). Müşteri sıçramalarının 128/183’ünde tek fatura, aylık cironun en az yarısıydı (%69,95).

## Model sonuçları

| Başlangıç | Ay | Kapsam | Yöntem | WAPE % | MAE GBP | RMSE GBP | Bias % |
| --- | ---: | --- | --- | ---: | ---: | ---: | ---: |
| Kasım 2010 | 6 | Ürün | Önceki pooled ciro medyanı | 68,28 | 122,78 | 511,34 | +3,65 |
| Kasım 2010 | 6 | Ürün | %25 GBP ağırlıklı fatura karışımı | 72,71 | 130,76 | 519,75 | +14,09 |
| Kasım 2010 | 12 | Ürün | Önceki pooled ciro medyanı | **70,07** | 127,46 | 538,19 | +1,66 |
| Kasım 2010 | 12 | Ürün | %25 GBP ağırlıklı fatura karışımı | 73,30 | 133,33 | 526,46 | +14,58 |
| Kasım 2010 | 6 | Müşteri | Önceki %25 pooled ciro karışımı | 77,68 | 480,30 | 1.506,25 | +1,54 |
| Kasım 2010 | 6 | Müşteri | %25 GBP ağırlıklı fatura karışımı | 78,89 | 487,77 | 1.502,02 | +8,42 |
| Kasım 2010 | 12 | Müşteri | Önceki %25 pooled ciro karışımı | **74,26** | 512,27 | 1.712,61 | −7,79 |
| Kasım 2010 | 12 | Müşteri | %25 GBP ağırlıklı fatura karışımı | 75,35 | 519,75 | 1.711,54 | −1,63 |
| Mayıs 2011 | 6 | Ürün | Önceki aktif medyan | 60,57 | 111,43 | 496,54 | −0,86 |
| Mayıs 2011 | 6 | Ürün | Önceki %25 pooled ciro karışımı | 58,90 | 108,36 | 515,44 | −11,33 |
| Mayıs 2011 | 6 | Ürün | %25 GBP ağırlıklı fatura karışımı | **58,69** | 107,98 | 508,44 | −9,99 |
| Mayıs 2011 | 6 | Müşteri | Önceki aktif medyan | **66,69** | 507,72 | 1.907,88 | −20,12 |
| Mayıs 2011 | 6 | Müşteri | %25 GBP ağırlıklı fatura karışımı | 66,76 | 508,23 | 1.965,98 | −32,94 |

Fatura özellikli karekök ağırlıklı model, Kasım 2010 başlangıcında müşteri WAPE’sini önceki tekil medyana göre %77,20’den %75,15’e indirdi. RMSE £1.791,50’den £1.764,84’e düştü, toplam bias −%26,59 oldu. Önceki karışımın %74,26 WAPE’si daha düşük kaldı. Mayıs başlangıcında fatura karışımı ürün WAPE’sini önceki karışıma göre 0,21 yüzde puan azalttı, aktif medyanın RMSE’sini geçemedi. Tam GBP ağırlığı Kasım başlangıcında her iki kapsamın tekil medyan WAPE’sini yükseltti. Adaylar canlı modele alınmadı.

Ayrı bileşen modelinin 12 aylık WAPE’si üründe %75,90, müşteride %81,08. Fatura sayısının mevsimsel karışımı bu hataları sırasıyla %74,20 ve %81,02’ye indirdi. Mayıs başlangıcında mevsimsel çarpım ürün/müşteri WAPE’sinde %59,92/%71,10 elde etti. Müşteri hatasında işlem tutarlarını medyanla yumuşatmak büyük faturaları yakalamaya yetmedi. Bu sonuçlar, sıçrama analiziyle bulunan bileşenleri ayrı izlemenin faydasını gösteriyor. Geçmişten tahmin edilen iki bileşeni çarpmak ise önceki en iyi ciro tahminini geçmedi.

## Yeniden üretim ve uyumluluk

Fatura özelliklerinin her eğitim satırında iç tahmin başlangıcından önceki aylardan üretildiği, ileri tarihteki fatura sayısı ve tutarı değiştirilerek sınandı. Çevrimdışı aday değişikliği API, worker, şema, üretim seçimi ve dört kapsamın sözleşmesine ek işlem getirmiyor. [Deney kodu](../../backend/app/invoice_revenue_research.py) · [Sızıntı ve toplama testleri](../../backend/tests/test_invoice_revenue_research.py) · [RAD/SDD izlenebilirliği](rad-sdd-izlenebilirlik.md)

```powershell
uv run --project backend --locked --extra forecasting python -m app.invoice_revenue_research data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json docs/contracts/experiment-v1.json artifacts/evaluations/invoice-revenue-comparison.json
```

Yerel koşu çıktısı `artifacts/evaluations/goal-academic/invoice-revenue-final.json`. SHA-256 `86f343f469d01b4a08044eeba23765ebc867b72d297207db4684ff4b0586252d`. Tüm adayların WAPE, MAE, RMSE, bias ve gözlem sayıları, tahmin başlangıçları ve sıçrama sayıları bu çıktıda bulunur. İki başlangıçta da ciro medyanı, aktif medyan ve önceki karışımın tüm metrikleri ve gözlem sayıları arşivdeki sonuçlarla birebir eşleşti.

Son araştırma sürümünde PostgreSQL 16.16 ile 143 backend testi, FastAPI ve worker ile 9 Chrome testi ve 6 Node sözleşme testi geçti. Ruff lint ve yeni dosyalar için biçim kontrolü geçti. Yeni adayların daha önce görülmemiş bir test penceresinde doğrulanması açık.

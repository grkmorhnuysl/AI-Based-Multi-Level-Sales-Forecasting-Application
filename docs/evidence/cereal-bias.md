# Karma modelin eksik ciro tahmini

[İstikrar çalışması](cereal-stability.md) · [Deney kodu](../../scripts/cereal_bias.py) · [Testler](../../scripts/test_cereal_bias.py)

Dominick’s gevrek satışlarında 194 ürün, USD. Her başlangıçta tek seferde 12 ay tahmin edildi. 1992-01 ile 1993-09 arasındaki 21 ve 1995-10 ile 1996-05 arasındaki 8 başlangıç eşit ağırlıkta. Pencereler örtüşüyor ve daha önce görüldü. GBP modeline veya yeni bir bağımsız teste ilişkin sonuç çıkarılamaz.

| Yöntem | Ortalama WAPE | Ortalama sapma | Sapma ±%10 içinde | Ortalama RMSE (USD) |
|---|---:|---:|---:|---:|
| İki XGBoost yüzdeliğinin ortalaması | %32,42 | −%11,77 | 9/29 | 12.989 |
| Ortak düzeltme | %34,81 | −%2,02 | 29/29 | 12.686 |
| Ürün bazında ağırlıklı düzeltme | %34,64 | −%2,02 | 29/29 | 12.618 |
| Yarım ortak düzeltme | %33,16 | −%6,89 | 20/29 | 12.795 |
| Yalnızca eksik beklenen ürünlere düzeltme | %33,13 | −%6,89 | 22/29 | 12.646 |

Düzeltmeler son 26 gözlenen haftanın ortalamasını tahmin edilen haftalık tutarla karşılaştırır. Kategori düzeyindeki farkı hesaplarken son 12 haftada kaydı olmayan ürünler dışarıda tutulur. Puanlamada bütün yöntemler aynı ürün-ayları kullanır. İlk düzeltmede geçmiş satış hızının %94’ü hedef alınır ve artış %20 ile sınırlıdır. Ürün bazındaki ağırlıkta geçmiş ortalamanın tahmine oranı kullanılır. Sonradan eklenen sınırlı düzeltme %89 hedef ve %15 artış üst sınırı kullanır. Yalnızca yakın dönemde gözlenen ve tahmini geçmiş ortalamanın altında kalan ürünler artırılır. Bunlar deney ayarlarıdır.

Sonraki 8 başlangıçta sınırlı düzeltme ortalama sapmayı −%19,15’ten −%9,25’e indirdi, ancak yalnızca 4 başlangıçta ±%10 içinde kaldı. WAPE %34,18’den %35,94’e yükseldi. Kasım 1996’dan başlayan ayrı altı aylık kontrolde sapma −%18,51’den −%8,66’ya, WAPE %33,45’ten %37,10’a geldi.

**Karar.** Ürün düzeyinde %30 WAPE ve ±%10 toplam sapmayı aynı anda karşılayan başlangıç yok. Sınırlı düzeltme önceki kampanya yöntemini 26/29, düzeltilmemiş karma modeli yalnız 1/29 kez WAPE’de geçti. Varsayılan model değişmedi.

```powershell
$env:PYTHONPATH='backend;scripts'
backend/.venv/Scripts/python.exe scripts/cereal_bias.py
backend/.venv/Scripts/python.exe -m pytest -q scripts/test_cereal_bias.py
```

Çıktı artifacts/evaluations/repeat-gbp/cereal-bias.csv dosyasında. Kampanya karşılaştırması önceki stability/origins.csv sonuçlarıyla eşleşen başlangıçlardan hesaplandı.

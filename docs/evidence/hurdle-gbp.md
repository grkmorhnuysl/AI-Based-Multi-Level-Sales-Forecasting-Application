# İki aşamalı satış tahmini ve dış veriden aktarım

13 Aralık 2026 · [Plan](../12_AYLIK_WAPE_30_PLANI.md) · [Deney kodu](../../scripts/hurdle_gbp.py)

**Karar.** Varsayılan model değişmedi. Yıllık ürün ve müşteri WAPE hedefi sağlanamadı. İlk altı ve son altı ay ayrı bağımsız testler değildir. Kasım 2010 başlangıcı 12 ayı, Mayıs 2011 başlangıcı son 6 ayı kapsar. Her iki dönem de geliştirmede daha önce görüldü. Bu çalışma aşırı uyumun ortadan kalktığını kanıtlamaz.

## GBP sonuçları

Kohort Kasım 2010 sonunda sabitlendi. 2.403 ürün yıllık şirket cirosunun %50,11’ini, 395 müşteri %31,24’ünü temsil ediyor. Bu paylar birbiriyle örtüşür. Sıfır satış ayları hesaba katıldı.

- seasonal geçen yılın aynı ayı, xgb önceki [ileri tahmin deneyi](forward-gbp.md).
- hurdle iki ayrı modelle satış olasılığını ve pozitif tutarı tahmin ediyor. Satış tutarı son altı dönemdeki satışlı dönem ortalamasına bölünüyor. Her aşamada 60 ağaç var. Altı dönemdir satmayan seride geçmiş ortalamanın %10’u kullanılıyor.
- transfer her aşamada dış veride 25, yerel veride 60 ağaç kullanıyor. local85 aynı sayıda ağacı sadece yerel veride eğitiyor. Müşteri kimliği olmayan veriden müşteriye aktarım yapılmadı.
- allocated ekli satırlarda aylık toplam önceki XGBoost tahminine eşitlendi. Bu sonradan eklenen karşılaştırma toplam tahmin hatasıyla ürün dağılımı hatasını ayırıyor. Gerçekleşen toplamlar kullanılmadı.

| Kapsam | Başlangıç | Yöntem | WAPE % | Sapma % | MAE £ | RMSE £ |
|---|---|---|---:|---:|---:|---:|
| product | 2010-11 | seasonal | 93.552 | +39.848 | 170.17 | 695.44 |
| product | 2010-11 | xgb | 69.891 | -9.841 | 127.13 | 568.89 |
| product | 2010-11 | hurdle | 112.114 | +73.586 | 203.93 | 712.02 |
| product | 2010-11 | hurdle_allocated | 72.070 | -9.841 | 131.09 | 559.46 |
| product | 2010-11 | transfer | 106.887 | +65.513 | 194.43 | 678.85 |
| product | 2010-11 | transfer_allocated | 72.298 | -9.841 | 131.51 | 557.63 |
| product | 2010-11 | local85 | 113.486 | +75.162 | 206.43 | 721.47 |
| product | 2010-11 | local85_allocated | 72.306 | -9.841 | 131.52 | 560.57 |
| product | 2011-05 | seasonal | 91.991 | +44.082 | 169.24 | 726.62 |
| product | 2011-05 | xgb | 64.174 | +12.236 | 118.06 | 494.04 |
| product | 2011-05 | hurdle | 59.995 | -19.505 | 110.37 | 529.61 |
| product | 2011-05 | hurdle_allocated | 64.410 | +12.236 | 118.50 | 468.87 |
| product | 2011-05 | transfer | 59.945 | -19.259 | 110.28 | 529.64 |
| product | 2011-05 | transfer_allocated | 63.858 | +12.236 | 117.48 | 463.09 |
| product | 2011-05 | local85 | 59.596 | -18.342 | 109.64 | 525.84 |
| product | 2011-05 | local85_allocated | 63.975 | +12.236 | 117.70 | 466.85 |
| customer | 2010-11 | seasonal | 93.252 | +20.739 | 643.25 | 2125.11 |
| customer | 2010-11 | xgb | 82.416 | -13.646 | 568.50 | 1809.28 |
| customer | 2010-11 | hurdle | 114.780 | +68.356 | 791.75 | 2126.72 |
| customer | 2010-11 | hurdle_allocated | 83.262 | -13.646 | 574.34 | 1849.25 |
| customer | 2011-05 | seasonal | 88.783 | +14.099 | 675.93 | 2376.41 |
| customer | 2011-05 | xgb | 72.301 | -15.396 | 550.45 | 2085.21 |
| customer | 2011-05 | hurdle | 78.302 | -28.405 | 596.13 | 2237.08 |
| customer | 2011-05 | hurdle_allocated | 77.384 | -15.396 | 589.14 | 2122.97 |

## Kategori kontrolü

[Chicago Booth Kilts Center](https://www.chicagobooth.edu/research/kilts/research-data/dominicks) verisi [kod kitabındaki](https://www.chicagobooth.edu/-/media/enterprise/centers/kilts/datasets/dominicks-dataset/dominicks-manual-and-codebook_kiltscenter) PRICE × MOVE / QTY tanımıyla işlendi. OK=0 ve eksik haftalar dışlandı. Birim, mağaza ve ürün başına dört haftalık USD satışıdır. GBP serilerine ham fiyat ya da kimlik eklenmedi.

Diş fırçasında 1–84 ve 85–168. haftalardan 2.745 tam eğitim penceresi kullanıldı. İlk 96 hafta denemesinde yalnız 99 tam seri bulunmuştu. Sabun kategorisinde başlangıçtaki 24 blokta tam eğitim serisi çıkmadığı için o koşu geçersiz sayıldı ve boş eğitim engellendi. 128–211. haftalarda 3.165 tam seri kullanıldı. 286–341. hafta geçmişiyle 342–389. haftalara tahmin yapıldı. 3.065 uygun serinin 36.171 hedefi ölçülebildi (%98,34). Eksik hedefler sıfıra çevrilmedi. Bu dönemler artık görülmüştür.

Eşit ağaç sayısında sabun WAPE’si %83,64’ten %83,37’ye indi. Yıllık GBP ürün tahmininde eşit aylık toplamlarla fark 0,01 puandan az. Bu sonuç aktarımı devreye almak için yetersiz.

## Tekrar çalıştırma

Proje kökünde PowerShell ile çalıştırılır. Ham dosyalar yerel data/raw/dominicks dizininde olmalıdır. SHA-256 değerleri betikte doğrulanır.

```powershell
$env:PYTHONPATH='backend;scripts'
backend/.venv/Scripts/python.exe scripts/hurdle_gbp.py
backend/.venv/Scripts/python.exe -m pytest -q scripts/test_hurdle_gbp.py
```

artifacts/evaluations/hurdle-gbp klasöründe metrics.csv ufuk ve segmentleri, coverage.csv ciro kapsamını, category.csv kategori kontrolünü içerir. lead=0 bütün ufukları, high eğitim cirosunda üst onda birlik grubu, sparse eğitim aylarının en fazla %60’ında satış yapanları gösterir. Kesim sonrası satışları değiştiren test sekiz adayın tahminlerini karşılaştırır. Gelecek dönemi ilk kez gören ayrı bir GBP testi için ek veri gerekir.

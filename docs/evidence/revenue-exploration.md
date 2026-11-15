# Ürün ve müşteri cirosu için keşif deneyi

Aralık 2010–Mayıs 2011 validation döneminde, Kasım 2010 cutoff'unda
dondurulan 2.403 ürün ve 395 müşteri serisi kullanıldı. Bir aylık koşu,
her tahminden önce o tarihte bilinen gerçekleşen aylarla modeli
yeniledi. Altı aylık koşu tek Kasım 2010 başlangıcında üretildi ve
gelecek gerçekleşenleri geri beslemedi. TSB için satış olasılığı ve
pozitif tutar düzleştirme katsayıları 0,20 seçildi. Her yöntemin
karşılaştırıldığı gözlemler aynıydı.

| Kapsam ve ufuk | Seasonal naive | Son 3 ay ortalaması | Son 6 ay ortalaması | TSB |
| --- | ---: | ---: | ---: | ---: |
| Ürün, bir ay | %95,15 | %81,51 | %90,17 | %83,05 |
| Ürün, altı ay | %95,15 | %116,65 | %96,76 | %99,50 |
| Müşteri, bir ay | %98,76 | %100,06 | %96,37 | %91,21 |
| Müşteri, altı ay | %98,76 | %116,80 | %98,70 | %99,64 |

Değerler WAPE'dir. Geliştirme dönemindeki ciroya göre üst %20'de
bir aylık TSB ürünlerde %79,17'den %74,22'ye ve müşterilerde
%88,61'den %82,96'ya indi. Altı aylık müşteri koşusunda son altı
ay ortalamasının farkı 0,06 yüzde puanıydı.

Haziran–Kasım 2011 kilitli test raporu ayrı tutuldu. Bu sonuçlar keşifsel
validation karşılaştırmasıdır. Üretimdeki yöntem seçimine değişiklik
uygulanmadı.

```powershell
uv run --project backend --locked python -m app.revenue_exploration data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json docs/contracts/experiment-v1.json artifacts/evaluations/revenue-exploration.json
```

# Olist sipariş verisi ve aktarım deneyi

24 Kasım 2026. Olist’in kamuya açık sipariş ile ürün satırı tabloları indirildi. Sipariş tablosunda 99.441 kayıt, ürün satırı tablosunda 112.650 kayıt var. Kaynak eğitim ve araştırma için CC BY-NC-SA 4.0 koşullarıyla kullanıldı. Ham dosyalar yerel data/raw/olist dizinindedir. [Olist veri seti](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) · [Kullanılan sıkıştırılmış kopya](https://github.com/infobarbosa/dataset-olist)

| Dosya | SHA-256 |
|---|---|
| olist_orders_dataset.csv.gz | 568f79f75ada2731fe7b0757d681da42dd7fdb96d450261e472f75fed5a86183 |
| olist_order_items_dataset.csv.gz | 9f6a286ffe90cd96f44d635672eb1d9b5dcc67cd3ca57579737be55483099d41 |

## Olist üzerinde açık sipariş diyagnostiği

Hedef, teslimat ayına göre teslim edilen ürünlerin toplam etiket fiyatı (BRL, kargo hariç). İlk altı ayın teslimat tutarıyla 500 ürün seçildi. Temmuz 2017–Mart 2018 model seçimi, Nisan–Temmuz 2018 tarihsel kontrol. Her ayın modeli yalnız kapanmış aylardan öğrendi.

Model, yedinci gün kapanışında oluşturulmuş ve o ana dek teslim edilmemiş siparişlerin tahmini teslimat ayını kullanır. Kaynakta tarihsel iptal zamanı ve tahmini teslimat tarihinin revizyon geçmişi bulunmadığı için bu özellikler açık sipariş durumunun yaklaşık temsilidir. Teslimat tarihi gerçekleşme ölçümünde ve yalnız kesimden önce gerçekleşen teslimatları ayırmak için kullanıldı. Nihai sipariş durumu özelliğe alınmadı.

| Seçim döneminde belirlenen aday | Seçim WAPE | Kontrol WAPE | Kontrol sapması |
|---|---:|---:|---:|
| Sipariş özellikleri kapalı XGBoost | %66,89 | %58,85 | +%3,42 |
| Sipariş özellikleri açık XGBoost | %45,21 | %42,33 | +%7,23 |

İki model ailesinde de aynı üç eğitim hedefi aday olarak kullanıldı. Seçimde önce mutlak sapması en fazla %5 olan adaylar tercih edildi, sonra en düşük WAPE seçildi. Siparişli model kontrol WAPE’sinde 16,53 puan kazandı. Sabit log hedefiyle eşleştirilmiş karşılaştırmada kazanım 22,70 puan (%65,03 → %42,33). Siparişli modelin kontrol sapması ±%5 sınırını aştı.

## Online Retail II’ye aktarım

Olist’te her iki kaynakta bulunan satış geçmişi oranlarıyla 50 XGBoost ağacı önceden eğitildi. Her Online Retail II tahmininde bu ağaçlara daha önce kapanmış GBP aylarıyla 75 ağaç eklendi. Eş model baştan ve yalnız GBP verisiyle 125 ağaç eğitti. İki model aynı 2.403 ürünü ve aynı yedinci gün kesimini kullandı.

| Online Retail II adayı | Kontrol WAPE | Kontrol sapması |
|---|---:|---:|
| Yalnız Online Retail II, referansın aylık toplamı korundu | %37,30 | −%5,77 |
| Olist ön eğitimi, referansın aylık toplamı korundu | %37,38 | −%5,77 |
| Mevcut yedinci gün referansı | %36,24 | −%5,77 |

Olist ön eğitimi eş modele göre kontrolde 0,08 puan kötüleşti. Mevcut projenin %33,53 olan en düşük tarihsel WAPE’si bu koşuyla geçilmedi. Olist sicili, ürünleri ve para birimi ayrı olduğu için GBP koşusuna açık sipariş durumu eklenemedi.

## Tekrar üretim

~~~powershell
$py = 'backend/.venv/Scripts/python.exe'
$dir = 'artifacts/evaluations'
& $py scripts/olist_delivery_revenue.py data/raw/olist "$dir/olist-day-seven.csv"
& $py scripts/olist_transfer_revenue.py data/raw/olist data/canonical/online_retail_II.csv "$dir/monthly-revenue-refresh-v2.csv" "$dir/olist-transfer-day-seven.csv"
~~~

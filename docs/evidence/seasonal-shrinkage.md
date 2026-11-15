# Sabit başlangıçlı ciro tahmininde medyan karşılaştırması

Online Retail II üzerinde 12 aylık medyan ve seasonal naive ile
medyanın eşit ağırlıklı ortalaması denendi. Üç adayın girdileri Aralık
2009–Kasım 2010 tam aylarıyla sınırlı. Ülke, ürün ve müşteri kohortları
Kasım 2010 cutoff kuralıyla belirlendi. Tahmin başlangıcı tüm adaylarda
Kasım 2010 sonu. Aralık 2010–Şubat 2011 MAE değeri yöntemi seçti.
Mart–Mayıs 2011 gerçekleşmeleri yalnız seçilmiş yöntemi ve seasonal
naive referansını karşılaştırmak için kullanıldı.

| Kapsam | Seri | Seçilen yöntem | Mart–Mayıs seasonal naive WAPE | Mart–Mayıs seçilen WAPE |
| --- | ---: | --- | ---: | ---: |
| Şirket | 1 | Seasonal naive | %18,28 | %18,28 |
| Ülke | 21 | Seasonal naive | %25,21 | %25,21 |
| Ürün | 2.403 | 12 aylık medyan | %102,25 | %75,37 |
| Müşteri | 395 | 12 aylık medyan | %104,53 | %82,68 |

WAPE, toplam mutlak hatanın toplam gerçekleşen ciroya oranıdır.
Yüzde 100'ün üzerine çıkabilir. Kontrol ayları daha önce F09
doğrulamasında kullanıldı. Sonuç keşifseldir ve 12 aylık hata
iyileşmesini kanıtlamaz. F09'un kilitli bağımsız testi yeniden
açılmadı. Canlı yöntem değişimi için daha yeni ve bağımsız tam
ay verisinde, aynı kohort ve tahmin başlangıcıyla karşılaştırma gerekir.

Canlı doğrulama artık altı ayın tamamını gerektirir. Bir kısmi veya
eksik ay, kalan aylardan model seçmek yerine doğrulamayı durdurur.
Tamamlanmış tahmin ekranı model değerlendirmesine doğrudan bağlanır.

```powershell
uv run --project backend --locked python -m app.seasonal_shrinkage data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json docs/contracts/experiment-v1.json docs/evidence/seasonal-shrinkage.json
```

[Metrikler ve veri SHA-256](seasonal-shrinkage.json)

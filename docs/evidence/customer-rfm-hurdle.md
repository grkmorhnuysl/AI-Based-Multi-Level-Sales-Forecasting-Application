# Müşteri cirosu için RFM ve Hurdle

Müşteri tahminini iki parçaya ayırdık. İlk model bir müşterinin o ay en az bir alışveriş yapma olasılığını öğrenir. İkinci model, alışveriş gerçekleşen ayların cirosunu tahmin eder. Tahmin, olasılık ile koşullu cironun çarpımıdır. RFM girdileri son alışverişten bu yana geçen tam aylar, fatura ve aktif ay sayıları, geçmiş ciro ve aktif aylardaki ortalama harcamadır.

İki yaklaşımı karşılaştırdık. Birincisi sonraki ayı öğrenir ve alışveriş olasılığını gelecekteki aylara taşır. İkincisi tahmin ufkunu doğrudan girdi olarak alır. Eğitilen en uzun doğrudan ufuk dokuz ay olduğundan sonraki üç ayda dokuzuncu ayın ufuk değeri kullanıldı. Model, Aralık 2009–Kasım 2010 arasındaki 4.266 müşterinin işlemlerinden öğrendi. Değerlendirme Kasım 2010 sonunda dondurulan aynı 395 müşteri üzerinde yapıldı. 6 ay Aralık 2010–Mayıs 2011, 12 ay Aralık 2010–Kasım 2011 dönemidir. İki ufuk aynı başlangıçtan üretilen tahminleri kullanır.

## Tarihsel sonuçlar

- **Etkinlik düzeltmeli mevsimsel medyan:** 6 ay %79,28 WAPE ve +%7,80 sapma. 12 ay %75,57 WAPE ve −%1,78 sapma.
- **Bir aylık RFM ve Hurdle, koşullu medyan:** 6 ay %107,10 WAPE ve +%52,29 sapma. 12 ay %95,51 WAPE ve +%36,52 sapma.
- **Vade girdili RFM ve Hurdle, koşullu medyan:** 6 ay %101,64 WAPE ve +%45,98 sapma. 12 ay %92,80 WAPE ve +%33,22 sapma.
- **Aylık toplamı koruyan %25 RFM karışımı:** 6 ay %79,00 WAPE ve +%7,80 sapma. 12 ay %75,84 WAPE ve −%1,78 sapma.

12 ay boyunca bir aylık modelin ortalama satın alma olasılığı yaklaşık %73,4. Gerçekleşen müşteri-ay kayıtlarının %52,7’sinde satış var. RFM adayları uzun vadeli etkinliği fazla tahmin etti. Aylık toplamı referansla eşitleyen karışım 6 ayda küçük bir kazanım sağladı ve 12 ayda referansın gerisinde kaldı. Bu koşu tarihsel araştırmadır. Üretim seçimi için bağımsız dönem doğrulaması açık.

## Tekrar üretim

Çıktı için yeni bir dosya yolu kullanın.

```powershell
uv run --project backend --locked --extra forecasting python -m app.customer_rfm_hurdle data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json docs/contracts/experiment-v1.json artifacts/evaluations/customer-rfm-hurdle-comparison.json
```

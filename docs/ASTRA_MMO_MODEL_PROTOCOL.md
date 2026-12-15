# UK-MMO-02 · 14 Aralık 2026

[Veri protokolü](ASTRA_MMO_PROTOCOL.md). Yalnız 2012–2023 aylık geliştirme CSV'si. Ocak 2016–2023 sekiz ayrık 12 aylık genişleyen başlangıç. İlk yılda belirlenen kohort aynen kalır. Seyrek grupta son 12 ayda en çok altı pozitif ay, hacimde üst %20. Hedef ürün türü ilk satış değeri GBP. Tahmin tarihinden sonraki tonaj ve fiyat yok. Başka piyasa verisi yok.

Hipotez — yıllar arasında hareket eden av sezonu ve fiyat eğilimi, tek geçmiş Ocak yerine birden fazla yıllık mevsimsellik ve ciro, ağırlık, birim değer özellikleriyle öğrenilebilir. Mevsimsel naif referans. Son 3 yılın aynı ayı medyanı, ayrıca geriye doğru 24 ay ve her çeyrek kapanmış aylık hedeflerle global XGBoost Tweedie 1,5. Aday eşit ağırlıklı mevsimsel medyan ve global model. Ablasyon ağırlık ve fiyat girdilerini çıkar. Ciro ölçeği geçmiş 12 ve 24 ay ortalamasının büyüğü, alt sınır 1 GBP. Ağırlık ölçek. Tohum 42, 80 tur, derinlik 4, eta 0,07, iki CPU iş parçacığı, 1 dk.

Ortalama WAPE ≤ %30, en az 7/8, birleşik mutlak bias ≤ %10, referansa göre MAE ≥ %5 düşüş ve RMSE artmaması, yüksek hacim ve seyrek MAE bozulması en fazla %5 ve %10. 2.000 tür yolu ile eşleşmiş bootstrap fark üst sınırı negatif. 2024 ve 2025 açılmaz. Bu alanda gelişme perakende varsayılanını değiştirmez.

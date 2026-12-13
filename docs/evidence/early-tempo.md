# Ürün cirosu · 17. gün güncellemesi

Online Retail II, 2.403 ürün, dönem başına 14.418 ürün-ay. 1–21. günler tarandı. İki dönemde de WAPE ≤ %25 ve mutlak toplam sapma ≤ %5 sağlayan ilk kapanış 17. gündü. Haziran–Kasım 2011 daha önce incelenmiş tarihsel kontroldür. Sonuç yeni aylar için garanti vermez.

| Dönem | Gün | WAPE | Sapma |
|---|---:|---:|---:|
| Aralık 2010–Mayıs 2011 | 16 | %26,050 | %+1,538 |
| Aralık 2010–Mayıs 2011 | 17 | %23,661 | %+2,627 |
| Haziran–Kasım 2011 | 16 | %24,976 | %-5,688 |
| Haziran–Kasım 2011 | 17 | %23,746 | %-4,960 |
| 2011-06 | 17 | %24,323 | %+2,088 |
| 2011-07 | 17 | %26,464 | %-10,306 |
| 2011-08 | 17 | %22,210 | %+1,616 |
| 2011-09 | 17 | %25,624 | %-12,728 |
| 2011-10 | 17 | %26,291 | %-2,745 |
| 2011-11 | 17 | %19,619 | %-5,639 |

Gerçekleşen satışlar korunur. Kalan ciro için takvim ve satış temposuyla hesaplanan bütçeye %10 indirim uygulanır. Ürün payı ay başı planından %25, ay içi satışlardan %25 ve son 28 günden %50 ağırlık alır. Bunlar deneysel ayarlardır. Gün, toplu ölçütlere göre seçildi.

Proje kökünden PowerShell ile yeniden çalıştırma

```powershell
$env:PYTHONPATH='backend'
backend/.venv/Scripts/python.exe scripts/daily_tempo.py
```

Girdiler data/canonical/online_retail_II.csv ve artifacts/evaluations altında selection-errors.csv ile control-errors.csv. Günlük hata toplamları aynı klasörde daily-tempo.csv dosyasına yazılır.

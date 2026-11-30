# Veri seti manifesti

| Profil ve dosya | Kaynak / ölçü | SHA-256 |
| --- | --- | --- |
| Online Retail II ZIP | UCI, CC BY 4.0, GBP, 2009-12 – 2011-12, 1.067.371 ham satır, 45.622.418 bayt | `572e36277c2390fbfde10664750731e0a86f55e33470d91919085f0408e67bfb` |
| Online Retail II canonical CSV | Pozitif brüt satış v1, 1.041.670 satır, 114.180.978 bayt | `417bf65ca7dd5db6b53e7360de3ac6890a9c1aa8dddeb13e731fa698296c6deb` |
| Iowa 2024 resmî ZIP | Iowa katalog 1261, CC BY 4.0, USD, 2.590.975 ham satır, 551.568.920 bayt | `3217c0d6abdbdbfe3e267a8a1c8cf004873d4552198b56a055bc834b1877ad69` |
| Iowa 2019–2023 aylık geliştirme paneli | Resmî Iowa kaynaklarından türetilmiş, 10.114.309 bayt, performans koşusunda 270.702 pozitif aylık gözlem | `8a9efc65877457d31f2e7c0e863e29efdfd8b7006f4b12f7832bea67eccde9d6` |
| Iowa 2025 Ocak–Ağustos türetilmiş ZIP | Iowa katalog 1262, CC BY 4.0, 1.627.818 doğrulanmış ham satır, 52.282.618 bayt | `444825501b49e8fedc9e2a97b0b824c68458dcbb12dff7d7659163a51fdc5b48` |

Iowa profili Class E toptan kanalı, county FIPS, ürün SKU’su ve lisanslı mağaza kimliği kullanır. Ciro aylık nominal USD pozitif brüt satış tutarıdır. Negatif veya sıfır miktar/tutar hedef dışında kalır. Eşlenemeyen ilçe satışları şirket toplamında kalır.

Iowa katalog CSV’sinde `invoice_id`, `ordered_on`, `county_fips_code`, `item_no`, `store_no`, `sales_bottles`, `sales_dollars` bulunmalı. ZIP düzeyinde şifreleme, dizin üyesi ve CSV harici dosya reddedilir. Ham arşivi olduğu gibi ekip veritabanına göndermeden önce hash doğrulayın. Eylül–Aralık 2025 kayıtları API ve DB kısıtıyla engellenir.

[UCI](https://archive.ics.uci.edu/dataset/502/online%2Bretail%2Bii) · [Iowa 2024](https://data.iowa.gov/catalog/dataset/1261) · [Iowa 2025](https://data.iowa.gov/catalog/dataset/1262) · [Bütün veri envanteri](../docs/reproducibility/datasets.json) · [Manuel ve otomatik kurulum](../docs/reproducibility/data-sources.md)

Ayrı görülen dönemler ve özel Iowa paketi için [araştırma tekrar kılavuzu](../docs/reproducibility/research-replay.md). Ekip içi paylaşım konumu ve dağıtım yetkisi açık karar kaydında.

Gerçek geliştirme paneli performans ölçümünde kullanıldı. 2023-12-31 tarihli CPIAUCNS snapshot’ının kaynak ve SHA-256 kaydı [ALFRED ve performans kanıtında](performance.json).

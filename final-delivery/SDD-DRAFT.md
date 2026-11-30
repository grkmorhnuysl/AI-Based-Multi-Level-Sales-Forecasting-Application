# SDD güncelleme taslağı

## Bileşenler ve sınırlar

FastAPI, PostgreSQL, worker ve React çekirdeği. Extension, `/api/v1/iowa` içinde özellik flag’iyle açılır. Dataset profili para birimi, coğrafya, müşteri türü ve hedef tanımını tutar. Orijinal `dataset` tablosu GBP profilinde kalır. Iowa raw ve aylık tabloları ayrıdır.

## Akış ve dayanıklılık

HTTP gövdesi geçici dosyaya parçalı yazılır. Üye bütçesi, içerik hash’i, biçim ve kimlik denetimi COPY staging ve atomik yayınla bağlanır. Worker model başına advisory lock alır. İşlem kesildiğinde yeni bağlantı işin kaydını yeniden alabilir. Artifact SHA-256 forecast kaydından önce doğrulanır. Ayrı senaryo kayıtları baz noktaları değiştirmez.

## Bilimsel iz

Özellikler origin öncesi satış ve erişilebilir snapshot’lardan. Modele kapsam, seri uygunluğu, fit dönemi, hash, parametre, ölçülebilen geliştirme hatası ve fallback kaydı bağlanır. Aralıklar yalnız geliştirme hedefleriyle kalibre edilir. Önceki testler tarihsel kanıt olarak tutulur.

[Bileşen](diagrams/architecture.mmd) · [ER](diagrams/er.mmd) · [UML sıra](diagrams/iowa-sequence.mmd) · [API](../docs/contracts/iowa-api-v1.md)

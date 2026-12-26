"""HTTP isteği doğrulandıktan sonra klasik deney veya AutoML kuyruğunu seçer.
Bağlantının işlem sınırını main yönetir. Asıl eğitimi worker başlatır.
"""
from app import automl_store
from app.forecast_jobs import enqueue_training
from app.monthly_sales import SeriesError
from app.schemas import TrainingRequest


# BÖLÜM | MODEL EĞİTİMİ
# mode verilirse automl_store.enqueue, klasik deneyde forecast_jobs.enqueue_training çalışır.
# İki yöntemin ayarları karışırsa istek reddedilir.
def submit_training(connection, body: TrainingRequest):
    """Manuel algoritma ve parametrelerin klasik deneyde sessizce yok sayılmasını engelle."""
    if body.mode:
        if body.method:
            raise SeriesError(
                422, "InvalidMethod", "AutoML için algorithm alanını kullanın."
            )
        # AutoML aynı ayarlarla başlatılmış uygun bir iş bulursa onun kimliğini döndürür.
        # Böylece aynı eğitim gereksiz yere tekrarlanmaz.
        return automl_store.enqueue(connection, body)
    if body.params or body.algorithm or body.force:
        raise SeriesError(422, "InvalidMode", "AutoML eğitim modu gerekli.")
    return enqueue_training(
        connection,
        body.dataset_id,
        body.scope,
        body.target,
        body.entity_id,
        body.method,
        experiment_version=body.experiment_version,
    )

"""main içindeki eğitim ve tahmin uçları için JSON sözleşmeleri. FastAPI, kuyruğa geçmeden
    önce doğrular."""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

Mode = Literal["quick", "auto", "full", "manual"]

Scope = Literal["company", "country", "product", "customer"]


class ModelParameters(BaseModel):
    model_config = ConfigDict(extra="forbid")
    alpha: float = Field(ge=0.1, le=0.9)


# method eski deney yolunu, mode AutoML yolunu seçer. İkisini birden servis reddeder.
# BÖLÜM | EĞİTİM FORMU
# FastAPI eğitimden önce veri seti kimliğini, kapsamı ve yöntem alanlarını doğrular.
# Bu istek yalnızca ciro hedefini kabul eder.
class TrainingRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dataset_id: UUID
    scope: Scope
    target: Literal["revenue"]
    experiment_version: Literal["1"]
    entity_id: str | None = None
    method: Literal["median_12", "adaptive_median"] | None = None
    mode: Mode | None = None
    algorithm: str | None = None
    params: ModelParameters | None = None
    force: bool = False


# BÖLÜM | TAHMİN FORMU
# Tahmin için veri seti, model kimliği, kapsam, hedef ve başlangıç tarihi gerekir.
# FastAPI, beklenmeyen alanları kuyruğa ulaşmadan reddeder.
class ForecastRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dataset_id: UUID
    model_id: UUID
    scope: Scope
    target: Literal["revenue", "quantity"]
    entity_id: str | None = None
    fiscal_start: str

import json
import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ReadyDataset:
    id: str
    csv_path: str
    metadata_path: str
    is_profile: bool = False

    def metadata(self, root: Path) -> dict:
        metadata = json.loads((root / self.metadata_path).read_bytes())
        if not self.is_profile:
            return metadata
        return {
            "schema_version": "1",
            "policy_version": metadata["policy_version"],
            "canonical_sha256": metadata["canonical_sha256"],
            "currency": "GBP",
            "date_convention": "source-local-calendar-date",
            "source": {"kind": "uci", "raw_sha256": metadata["raw_sha256"]},
            "coverage": metadata["coverage"],
        }


DATASETS = (
    ReadyDataset(
        "company-demo", "fixtures/company_demo.csv", "fixtures/company_demo.metadata.json"
    ),
    ReadyDataset(
        "online-retail-ii",
        "canonical/online_retail_II.csv",
        "canonical/online_retail_II.profile.json",
        is_profile=True,
    ),
    ReadyDataset("automl-demo", "fixtures/automl_demo.csv", "fixtures/automl_demo.metadata.json"),
)


def data_root() -> Path:
    default = Path(__file__).resolve().parents[2] / "data"
    return Path(os.environ.get("READY_DATASETS_DIR", default))


def available_datasets(root: Path) -> list[ReadyDataset]:
    return [
        item
        for item in DATASETS
        if (root / item.csv_path).is_file() and (root / item.metadata_path).is_file()
    ]

import json
from zipfile import ZipFile

import astra_score_2021 as scoring
import numpy as np
import pytest


def fixture(path, extra="", n=12):
    lines = ["invoice_id,item_no,store_no,ordered_on,sales_dollars,sales_bottles"]
    lines.extend(
        f"INV-{m}-{d},001,02,2021-{m:02}-{d:02},1.05,1"
        for m in range(1, n + 1)
        for d in range(1, 16)
    )
    if extra:
        lines.append(extra)
    with ZipFile(path, "w") as z:
        z.writestr("test.csv", "\n".join(lines) + "\n")


def test_ledger_counts_once_and_preserves_codes(tmp_path):
    path = tmp_path / "synthetic.zip"
    fixture(path, "INV-1-1,001,02,2021-01-01,1.05,1")
    t, a = scoring.ledger(path)
    assert a["duplicates"] == 1 and a["rows"] == 180
    np.testing.assert_array_equal(t.loc["001"].to_numpy(), np.full(12, 15.75))


@pytest.mark.parametrize(
    ("extra", "months"),
    [
        ("INV-1-1,001,02,2021-01-01,1.06,1", 12),
        ("", 11),
        ("INV-99,001,02,2021-01-17,,1", 12),
        ("INV-99,001,02,2021-01-17,1.009,1", 12),
    ],
)
def test_ledger_refuses_corruption(tmp_path, extra, months):
    path = tmp_path / "synthetic.zip"
    fixture(path, extra, months)
    with pytest.raises(ValueError):
        scoring.ledger(path)


def test_tampering_is_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(scoring, "ROOT", tmp_path)
    item = tmp_path / "issue.npz"
    item.write_bytes(b"locked")
    (tmp_path / "lock.json").write_text(
        json.dumps({"files": {str(item): scoring.digest(item)}})
    )
    scoring.seal()
    scoring.verify()
    item.write_bytes(b"changed")
    with pytest.raises(ValueError):
        scoring.verify()
    with pytest.raises(FileExistsError):
        scoring.seal()

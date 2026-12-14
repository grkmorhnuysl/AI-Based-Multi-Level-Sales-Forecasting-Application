"""Opt-in, read-only research vintage. No access to the production model registry."""

import hashlib
import json
import math
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException


def register_iowa_research(app: FastAPI) -> None:
    expected = os.getenv("ASTRA_IOWA_2021_SHA256")
    if not expected:
        return
    path = (
        Path(os.environ.get("MODEL_ARTIFACT_DIR", "artifacts/models")) / "astra-iowa" / "2021.json"
    )

    @app.get("/api/v1/research/iowa/2021/{item}", tags=["research"])
    def read_iowa(item: str):
        # Resolve only a server-configured file. The item is a lookup key.
        try:
            raw = path.read_bytes()
            if hashlib.sha256(raw).hexdigest() != expected:
                raise ValueError
            data = json.loads(raw)
            if (
                data["model"] != "IA-FWD-03"
                or data["origin"] != "2021-01"
                or data["currency"] != "USD"
                or data["research_only"] is not True
                or not isinstance(data["products"], dict)
                or len(data["products"]) != 2166
            ):
                raise ValueError
            products = data["products"]
            if item not in products:
                raise HTTPException(404, "Outside the frozen cohort")
            values = products[item]
            if (
                not isinstance(values, list)
                or len(values) != 12
                or not all(type(v) in (float, int) and math.isfinite(v) and v >= 0 for v in values)
            ):
                raise ValueError
        except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
            raise HTTPException(503, "Research forecast unavailable") from exc
        return {
            "model": "IA-FWD-03",
            "research_only": True,
            "dataset": "Iowa wholesale",
            "currency": "USD",
            "item": item,
            "through": "2020-12",
            "source": "Iowa Department of Revenue, CC BY 4.0",
            "points": [{"month": f"2021-{i:02d}", "revenue": v} for i, v in enumerate(values, 1)],
        }

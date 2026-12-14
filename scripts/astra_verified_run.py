"""Route only the duplicate-checked export to the original locked scorer."""

import json
import sys
from pathlib import Path

import astra_forward
from astra_iowa_data import RAW, digest


class VerifiedSources:
    def __truediv__(self, filename):
        if filename == "2020.zip":
            source = RAW / "verified" / filename
            audit = json.loads((source.parent / "audit.json").read_text())
            if (
                digest(source) != audit["derived"]
                or digest(RAW / filename) != audit["raw"]
            ):
                raise ValueError("Unexpected file")
            return source
        return RAW / filename


if __name__ == "__main__":
    root = Path(sys.argv[1])
    if not all(
        (root / "forward" / f"lock-{year}.json").exists() for year in range(2018, 2021)
    ):
        raise ValueError("All forecasts must have been issued")
    astra_forward.RAW = VerifiedSources()
    astra_forward.run(root)

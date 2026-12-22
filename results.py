"""Demoların sonuçlarını JSON olarak yazar; otomatik testler bu dosyaları okuyup doğrular."""
import json
from pathlib import Path


def write(path: str | None, result: dict) -> None:
    if path:
        Path(path).write_text(json.dumps(result, indent=2), encoding="utf-8")

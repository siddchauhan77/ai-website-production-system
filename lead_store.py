"""Idempotent local lead store used by the preview server and tests."""

import json
from pathlib import Path


def save_lead(path: Path, payload: dict) -> tuple[dict, bool]:
    key = payload.get("idempotency_key")
    if not key:
        raise ValueError("idempotency_key is required")
    existing = []
    if path.exists():
        existing = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    match = next((item for item in existing if item["idempotency_key"] == key), None)
    if match:
        return match, False
    record = {k: payload.get(k, "") for k in ("idempotency_key", "name", "email", "service", "details")}
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as handle:
        handle.write(json.dumps(record, sort_keys=True) + "\n")
    return record, True


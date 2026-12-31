"""Saved solutions, one JSON file each in the results directory."""

import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

ID_PATTERN = re.compile(r"^\d{8}T\d{6}-[0-9a-f]{8}$")


class ResultStore:
    def __init__(self, directory: str):
        self.directory = Path(directory)

    def save(self, result: dict) -> dict:
        now = datetime.now(timezone.utc)
        result = {"id": f"{now:%Y%m%dT%H%M%S}-{uuid.uuid4().hex[:8]}",
                  "created_at": now.isoformat(timespec="seconds"), **result}
        self.directory.mkdir(parents=True, exist_ok=True)
        (self.directory / f"{result['id']}.json").write_text(json.dumps(result), "utf-8")
        return result

    def _path(self, result_id: str) -> Optional[Path]:
        if not ID_PATTERN.match(result_id):
            return None
        path = self.directory / f"{result_id}.json"
        return path if path.is_file() else None

    def get(self, result_id: str) -> Optional[dict]:
        path = self._path(result_id)
        return json.loads(path.read_text("utf-8")) if path else None

    def delete(self, result_id: str) -> bool:
        path = self._path(result_id)
        if path:
            path.unlink()
        return bool(path)

    def list(self, limit: int = 50) -> List[dict]:
        entries = []
        for path in sorted(self.directory.glob("*.json"), reverse=True):
            if not ID_PATTERN.match(path.stem):
                continue
            try:
                data = json.loads(path.read_text("utf-8"))
                entries.append({k: data[k] for k in
                                ("id", "created_at", "date", "solver", "summary")})
            except (OSError, ValueError, KeyError):
                continue
            if len(entries) == limit:
                break
        return entries

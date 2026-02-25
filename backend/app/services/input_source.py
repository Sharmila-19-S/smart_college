from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path


STATE_FILE = "current_input.json"
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp"}
VIDEO_EXTS = {".mp4", ".mov", ".avi"}


def media_type_from_suffix(suffix: str) -> str:
    suffix = (suffix or "").lower()
    if suffix in VIDEO_EXTS:
        return "video"
    return "image"


def set_current_input(upload_dir: Path, stored_name: str, original_name: str, media_type: str) -> None:
    upload_dir.mkdir(parents=True, exist_ok=True)
    state = {
        "stored_name": stored_name,
        "original_name": original_name,
        "media_type": media_type,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    (upload_dir / STATE_FILE).write_text(json.dumps(state), encoding="utf-8")


def get_current_input(upload_dir: Path) -> dict | None:
    state_path = upload_dir / STATE_FILE
    if not state_path.exists():
        return None
    try:
        data = json.loads(state_path.read_text(encoding="utf-8"))
    except Exception:
        return None

    stored_name = data.get("stored_name", "")
    if not stored_name:
        return None
    if not (upload_dir / stored_name).exists():
        return None
    return data

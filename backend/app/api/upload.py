from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, Response, UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.schemas.control import IpCamDetectIn, UploadResponse
from app.services.detector import encode_frame_jpeg, read_frame_from_camera_url, run_detection, run_detection_from_camera_url
from app.services.input_source import get_current_input, media_type_from_suffix, set_current_input
from app.services.ws_manager import ws_manager
from app.services.zone_control import apply_detection_to_zones

router = APIRouter(tags=["upload"])


@router.post("/upload", response_model=UploadResponse)
async def upload_file(request: Request, file: UploadFile = File(...), db: Session = Depends(get_db)):
    suffix = Path(file.filename).suffix.lower()
    if suffix not in {".jpg", ".jpeg", ".png", ".bmp", ".mp4", ".mov", ".avi"}:
        raise HTTPException(status_code=400, detail="Unsupported file type")

    out_dir = Path(settings.upload_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"{uuid4().hex}{suffix}"
    file_path = out_dir / safe_name
    content = await file.read()
    file_path.write_bytes(content)
    media_type = media_type_from_suffix(suffix)
    set_current_input(out_dir, safe_name, file.filename, media_type)

    det = run_detection(file_path)
    zone_counts = det["zone_counts"]
    # Each new input should trigger corresponding IoT endpoints for this source.
    active_zones, energy_saved, cost_saved = apply_detection_to_zones(
        db,
        zone_counts,
        force_trigger=True,
        reset_manual_override=True,
    )
    input_url = f"{str(request.base_url).rstrip('/')}/uploads/{safe_name}"

    payload = {
        "type": "upload_processed",
        "input_url": input_url,
        "media_type": media_type,
        "zone_counts": zone_counts,
        "active_zones": active_zones,
        "estimated_energy_saved": energy_saved,
        "estimated_cost_saved": cost_saved,
    }
    await ws_manager.broadcast_json(payload)

    return UploadResponse(
        filename=file.filename,
        input_url=input_url,
        media_type=media_type,
        zone_counts=zone_counts,
        active_zones=active_zones,
        estimated_energy_saved=energy_saved,
        estimated_cost_saved=cost_saved,
    )


@router.post("/detect-ipcam")
async def detect_ipcam(payload: IpCamDetectIn, db: Session = Depends(get_db)):
    det = run_detection_from_camera_url(payload.camera_url)
    zone_counts = det["zone_counts"]
    active_zones, energy_saved, cost_saved = apply_detection_to_zones(
        db,
        zone_counts,
        force_trigger=False,
        reset_manual_override=False,
    )

    await ws_manager.broadcast_json(
        {
            "type": "ipcam_processed",
            "camera_url": payload.camera_url,
            "zone_counts": zone_counts,
            "active_zones": active_zones,
            "estimated_energy_saved": energy_saved,
            "estimated_cost_saved": cost_saved,
            "has_frame": det.get("has_frame", False),
        }
    )

    return {
        "ok": bool(det.get("has_frame", False)),
        "camera_url": payload.camera_url,
        "zone_counts": zone_counts,
        "active_zones": active_zones,
        "estimated_energy_saved": energy_saved,
        "estimated_cost_saved": cost_saved,
    }


@router.post("/detect-ipcam-preview")
async def detect_ipcam_preview(payload: IpCamDetectIn):
    det = run_detection_from_camera_url(payload.camera_url)
    zone_counts = det["zone_counts"]
    active_zones = det["active_zones"]
    has_frame = bool(det.get("has_frame", False))
    total_count = sum(int(v) for v in zone_counts.values())
    return {
        "ok": has_frame,
        "has_frame": has_frame,
        "camera_url": payload.camera_url,
        "zone_counts": zone_counts,
        "active_zones": active_zones,
        "total_count": total_count,
    }


@router.get("/ipcam-frame")
async def ipcam_frame(camera_url: str = Query(..., min_length=1, max_length=2048)):
    frame = read_frame_from_camera_url(camera_url)
    if frame is None:
        raise HTTPException(status_code=404, detail="Frame not available")

    jpg = encode_frame_jpeg(frame)
    if not jpg:
        raise HTTPException(status_code=500, detail="Failed to encode frame")

    return Response(content=jpg, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@router.get("/current-input")
def current_input(request: Request):
    out_dir = Path(settings.upload_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    data = get_current_input(out_dir)
    if not data:
        return {"has_input": False}

    input_url = f"{str(request.base_url).rstrip('/')}/uploads/{data['stored_name']}"
    return {
        "has_input": True,
        "filename": data.get("original_name", data["stored_name"]),
        "media_type": data.get("media_type", "image"),
        "input_url": input_url,
        "updated_at": data.get("updated_at"),
    }

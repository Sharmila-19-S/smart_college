from __future__ import annotations

from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen

import numpy as np

from app.core.config import settings

try:
    import cv2
except Exception:
    cv2 = None

try:
    from ultralytics import YOLO
except Exception:
    YOLO = None


_MODEL = None


def _zone_from_center(cx: int, cy: int, w: int, h: int) -> int:
    if cx < w / 2 and cy < h / 2:
        return 1
    if cx >= w / 2 and cy < h / 2:
        return 2
    if cx < w / 2 and cy >= h / 2:
        return 3
    return 4


def _get_model():
    global _MODEL
    if _MODEL is not None:
        return _MODEL
    if YOLO is None:
        return None
    try:
        _MODEL = YOLO(settings.detector_model_path)
    except Exception:
        _MODEL = None
    return _MODEL


def _iou(box_a: list[int], box_b: list[int]) -> float:
    x_a = max(box_a[0], box_b[0])
    y_a = max(box_a[1], box_b[1])
    x_b = min(box_a[2], box_b[2])
    y_b = min(box_a[3], box_b[3])
    inter_w = max(0, x_b - x_a + 1)
    inter_h = max(0, y_b - y_a + 1)
    inter_area = inter_w * inter_h
    area_a = (box_a[2] - box_a[0] + 1) * (box_a[3] - box_a[1] + 1)
    area_b = (box_b[2] - box_b[0] + 1) * (box_b[3] - box_b[1] + 1)
    union = area_a + area_b - inter_area
    if union <= 0:
        return 0.0
    return inter_area / union


def _nms_boxes(boxes: list[list[int]], scores: list[float], iou_thresh: float = 0.45) -> list[int]:
    idxs = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
    keep: list[int] = []
    while idxs:
        i = idxs.pop(0)
        keep.append(i)
        idxs = [j for j in idxs if _iou(boxes[i], boxes[j]) < iou_thresh]
    return keep


def _extract_boxes(result):
    if not hasattr(result, "boxes") or len(result.boxes) == 0:
        return np.array([]), np.array([]), np.array([])
    try:
        xyxy = result.boxes.xyxy.cpu().numpy()
        cls = result.boxes.cls.cpu().numpy().astype(int)
        conf = result.boxes.conf.cpu().numpy()
    except Exception:
        xyxy = result.boxes.xyxy.numpy()
        cls = result.boxes.cls.numpy().astype(int)
        try:
            conf = result.boxes.conf.numpy()
        except Exception:
            conf = np.ones(len(xyxy), dtype=np.float32)
    return xyxy, cls, conf


def _tiled_person_boxes(frame, model) -> list[list[int]]:
    h, w = frame.shape[:2]
    tile_size = int(settings.detector_tile_size)
    overlap = float(settings.detector_tile_overlap)
    conf = float(settings.detector_conf)

    stride = int(tile_size * (1.0 - overlap))
    if stride <= 0:
        stride = tile_size

    ys = list(range(0, max(1, h - tile_size + 1), stride))
    xs = list(range(0, max(1, w - tile_size + 1), stride))
    if ys[-1] + tile_size < h:
        ys.append(h - tile_size)
    if xs[-1] + tile_size < w:
        xs.append(w - tile_size)

    boxes_all: list[list[int]] = []
    scores_all: list[float] = []

    for y in ys:
        for x in xs:
            x2 = min(x + tile_size, w)
            y2 = min(y + tile_size, h)
            tile = frame[y:y2, x:x2]
            if tile.size == 0:
                continue

            res = model(tile, conf=conf, verbose=False)[0]
            xyxy, cls, scores = _extract_boxes(res)
            if len(xyxy) == 0:
                continue

            for (bx1, by1, bx2, by2), c, s in zip(xyxy, cls, scores):
                if int(c) != 0:
                    continue
                boxes_all.append([int(bx1) + x, int(by1) + y, int(bx2) + x, int(by2) + y])
                scores_all.append(float(s))

    if not boxes_all:
        return []

    keep = _nms_boxes(boxes_all, scores_all, iou_thresh=0.45)
    return [boxes_all[i] for i in keep]


def _standard_person_boxes(frame, model) -> list[list[int]]:
    res = model(frame, conf=float(settings.detector_conf), verbose=False)[0]
    xyxy, cls, _scores = _extract_boxes(res)
    boxes = []
    for (x1, y1, x2, y2), c in zip(xyxy, cls):
        if int(c) != 0:
            continue
        boxes.append([int(x1), int(y1), int(x2), int(y2)])
    return boxes


def _infer_zone_counts(frame) -> dict[str, int]:
    model = _get_model()
    if model is None:
        return {"1": 0, "2": 0, "3": 0, "4": 0}

    h, w = frame.shape[:2]
    zone_counts = {"1": 0, "2": 0, "3": 0, "4": 0}
    try:
        # Tiled inference is far more reliable for top-view/small people in classroom images.
        boxes = _tiled_person_boxes(frame, model)
        if not boxes:
            boxes = _standard_person_boxes(frame, model)

        for x1, y1, x2, y2 in boxes:
            cx = int((x1 + x2) / 2)
            cy = int((y1 + y2) / 2)
            z = _zone_from_center(cx, cy, w, h)
            zone_counts[str(z)] += 1
        return zone_counts
    except Exception:
        return {"1": 0, "2": 0, "3": 0, "4": 0}


def _read_frame(file_path: Path):
    suffix = file_path.suffix.lower()
    if cv2 is None:
        return None
    if suffix in {".jpg", ".jpeg", ".png", ".bmp"}:
        return cv2.imread(str(file_path))
    if suffix in {".mp4", ".mov", ".avi"}:
        cap = cv2.VideoCapture(str(file_path))
        ok, frm = cap.read()
        cap.release()
        if ok:
            return frm
    return None


def _read_frame_from_camera_url(camera_url: str):
    if cv2 is None:
        return None

    url = (camera_url or "").strip()
    if not url:
        return None

    # Snapshot endpoints are more reliable with direct byte download.
    try:
        parsed = urlparse(url)
        path = (parsed.path or "").lower()
    except Exception:
        path = ""

    looks_like_snapshot = path.endswith((".jpg", ".jpeg", ".png", ".bmp")) or "shot" in path or "snapshot" in path
    if looks_like_snapshot:
        try:
            with urlopen(url, timeout=4.0) as resp:
                raw = resp.read()
            if raw:
                arr = np.frombuffer(raw, dtype=np.uint8)
                frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                if frame is not None:
                    return frame
        except Exception:
            pass

    cap = cv2.VideoCapture(url)
    if not cap.isOpened():
        cap.release()
        return None
    ok, frame = cap.read()
    cap.release()
    if ok:
        return frame
    return None


def read_frame_from_camera_url(camera_url: str):
    return _read_frame_from_camera_url(camera_url)


def encode_frame_jpeg(frame):
    if cv2 is None or frame is None:
        return None
    ok, buf = cv2.imencode(".jpg", frame)
    if not ok:
        return None
    return buf.tobytes()


def run_detection(file_path: Path) -> dict:
    frame = _read_frame(file_path)
    if frame is None:
        zone_counts = {"1": 0, "2": 0, "3": 0, "4": 0}
        active_zones = []
        return {"zone_counts": zone_counts, "active_zones": active_zones}

    zone_counts = _infer_zone_counts(frame)
    active_zones = [int(k) for k, v in zone_counts.items() if v > 0]
    return {"zone_counts": zone_counts, "active_zones": active_zones}


def run_detection_from_camera_url(camera_url: str) -> dict:
    frame = _read_frame_from_camera_url(camera_url)
    if frame is None:
        zone_counts = {"1": 0, "2": 0, "3": 0, "4": 0}
        active_zones = []
        return {"zone_counts": zone_counts, "active_zones": active_zones, "has_frame": False}

    zone_counts = _infer_zone_counts(frame)
    active_zones = [int(k) for k, v in zone_counts.items() if v > 0]
    return {"zone_counts": zone_counts, "active_zones": active_zones, "has_frame": True}

#!/usr/bin/env python3
import argparse
import sys
import time
from pathlib import Path
from ultralytics import YOLO
import cv2
import numpy as np
import http.client
try:
    import serial
except Exception:
    serial = None

DEFAULT_ESP_IP = "10.214.166.211"


def zone_from_center(cx, cy, W, H):
    if cx < W / 2 and cy < H / 2:
        return 1
    elif cx >= W / 2 and cy < H / 2:
        return 2
    elif cx < W / 2 and cy >= H / 2:
        return 3
    else:
        return 4


def build_zone_polygons(layout, W, H):
    """Return dict of zone_id -> polygon (numpy int32 array) in image coords.
    - 'grid': simple quadrants across full frame.
    - 'perspective': four trapezoids covering the lower 65% of the frame (seating area).
    Zones in 'perspective' follow classroom perspective: narrower at the top, wider at the bottom.
    """
    zones = {}
    if layout == "grid":
        zones[1] = [(0, 0), (W // 2, 0), (W // 2, H // 2), (0, H // 2)]
        zones[2] = [(W // 2, 0), (W, 0), (W, H // 2), (W // 2, H // 2)]
        zones[3] = [(0, H // 2), (W // 2, H // 2), (W // 2, H), (0, H)]
        zones[4] = [(W // 2, H // 2), (W, H // 2), (W, H), (W // 2, H)]
    else:
        seating_top = 0.35
        seating_mid = 0.55
        seating_bottom = 0.98

        frac = {
            1: [(0.05, seating_top), (0.48, seating_top), (0.55, seating_mid), (0.20, seating_mid)],
            2: [(0.52, seating_top), (0.95, seating_top), (0.80, seating_mid), (0.55, seating_mid)],
            3: [(0.05, seating_mid), (0.48, seating_mid), (0.55, seating_bottom), (0.20, seating_bottom)],
            4: [(0.52, seating_mid), (0.95, seating_mid), (0.80, seating_bottom), (0.55, seating_bottom)],
        }
        for z, pts in frac.items():
            zones[z] = [(int(x * W), int(y * H)) for (x, y) in pts]

    zones_np = {z: np.array(pts, dtype=np.int32) for z, pts in zones.items()}
    return zones_np


def point_to_zone(cx, cy, zones_polys):
    """Return zone id containing point (cx,cy) or None.
    Points above the seating area (top 35%) are ignored (return None).
    """
    min_y = min(pt[1] for poly in zones_polys.values() for pt in poly.tolist())
    if int(cy) < int(min_y):
        return None

    for z, poly in zones_polys.items():
        if cv2.pointPolygonTest(poly, (int(cx), int(cy)), False) >= 0:
            return z
    return None


def iou(boxA, boxB):
    xA = max(boxA[0], boxB[0])
    yA = max(boxA[1], boxB[1])
    xB = min(boxA[2], boxB[2])
    yB = min(boxA[3], boxB[3])
    interW = max(0, xB - xA + 1)
    interH = max(0, yB - yA + 1)
    interArea = interW * interH
    boxAArea = (boxA[2] - boxA[0] + 1) * (boxA[3] - boxA[1] + 1)
    boxBArea = (boxB[2] - boxB[0] + 1) * (boxB[3] - boxB[1] + 1)
    union = boxAArea + boxBArea - interArea
    if union <= 0:
        return 0.0
    return interArea / union


def nms_boxes(boxes, scores, iou_thresh=0.45):
    idxs = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
    keep = []
    while idxs:
        i = idxs.pop(0)
        keep.append(i)
        remove_idxs = []
        for j in idxs:
            if iou(boxes[i], boxes[j]) > iou_thresh:
                remove_idxs.append(j)
        idxs = [k for k in idxs if k not in remove_idxs]
    return keep


def tiled_inference(frame, model, conf=0.25, tile_size=640, overlap=0.2):
    H, W = frame.shape[:2]
    stride = int(tile_size * (1.0 - overlap))
    boxes_all = []
    scores_all = []
    classes_all = []
    if stride <= 0:
        stride = tile_size
    ys = list(range(0, max(1, H - tile_size + 1), stride))
    xs = list(range(0, max(1, W - tile_size + 1), stride))
    if ys[-1] + tile_size < H:
        ys.append(H - tile_size)
    if xs[-1] + tile_size < W:
        xs.append(W - tile_size)

    for y in ys:
        for x in xs:
            x2 = min(x + tile_size, W)
            y2 = min(y + tile_size, H)
            tile = frame[y:y2, x:x2]
            if tile.size == 0:
                continue
            res = model(tile, conf=conf, verbose=False)[0]
            if not hasattr(res, "boxes") or len(res.boxes) == 0:
                continue
            try:
                xyxy = res.boxes.xyxy.cpu().numpy()
                cls = res.boxes.cls.cpu().numpy().astype(int)
                scores = res.boxes.conf.cpu().numpy()
            except Exception:
                xyxy = res.boxes.xyxy.numpy()
                cls = res.boxes.cls.numpy().astype(int)
                try:
                    scores = res.boxes.conf.numpy()
                except Exception:
                    scores = [1.0] * len(xyxy)

            for (bx1, by1, bx2, by2), c, s in zip(xyxy, cls, scores):
                abs_box = [int(bx1) + x, int(by1) + y, int(bx2) + x, int(by2) + y]
                boxes_all.append(abs_box)
                scores_all.append(float(s))
                classes_all.append(int(c))

    if not boxes_all:
        return [], [], []

    keep = nms_boxes(boxes_all, scores_all, iou_thresh=0.45)
    boxes_keep = [boxes_all[i] for i in keep]
    scores_keep = [scores_all[i] for i in keep]
    classes_keep = [classes_all[i] for i in keep]
    return boxes_keep, scores_keep, classes_keep


def send_arduino_zone(ser, zone, is_on):
    if ser is None:
        return
    cmd = f"Z{zone}_{'ON' if is_on else 'OFF'}\n"
    try:
        ser.write(cmd.encode("ascii"))
        ser.flush()
    except Exception as e:
        print(f"Warning: failed to send Arduino command '{cmd.strip()}': {e}")


def send_esp_zone(esp_ip, zone, is_on, timeout_sec=2.0, port=80, retries=2):
    if not esp_ip:
        return False
    action = "on" if is_on else "off"
    path = f"/fan{zone}_{action}"

    for attempt in range(1, retries + 1):
        conn = None
        try:
            conn = http.client.HTTPConnection(esp_ip, port=port, timeout=timeout_sec)
            conn.request("GET", path, headers={"Host": esp_ip, "Connection": "close"})
            resp = conn.getresponse()
            _ = resp.read(128)
            ok = 200 <= int(resp.status) < 300
            if ok:
                print(f"ESP OK: GET http://{esp_ip}:{port}{path} -> {resp.status}")
                return True
            print(f"ESP WARN: GET http://{esp_ip}:{port}{path} -> {resp.status} {resp.reason}")
        except Exception as e:
            print(f"ESP ERROR (attempt {attempt}/{retries}) GET http://{esp_ip}:{port}{path}: {e}")
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
        time.sleep(0.15)
    return False


def main():
    parser = argparse.ArgumentParser(description="YOLOv8 person zone detector")
    parser.add_argument("input", nargs="?", default="input.mp4", help="path to input video or image")
    parser.add_argument("--model", default="yolov8n.pt", help="path to YOLOv8 model file")
    parser.add_argument("--conf", type=float, default=0.25, help="confidence threshold")
    parser.add_argument("--layout", choices=["grid", "perspective"], default="perspective", help="zone layout to use")
    parser.add_argument("--max-width", type=int, default=1200, help="maximum display window width (pixels)")
    parser.add_argument("--max-height", type=int, default=800, help="maximum display window height (pixels)")
    parser.add_argument("--tiles", action="store_true", help="use tiled inference (helps detect small/top-view people)")
    parser.add_argument("--tile-size", type=int, default=640, help="tile size in pixels for tiled inference")
    parser.add_argument("--tile-overlap", type=float, default=0.2, help="overlap fraction between tiles (0-0.9)")
    parser.add_argument("--topview", action="store_true", help="enable top-view heuristics (auto enable tiles)")
    parser.add_argument("--detect-fan", action="store_true", help="try to detect physical fan objects if model has 'fan' class")
    parser.add_argument("--fan-class", type=int, default=-1, help="class id for fan if known (overrides automatic lookup)")
    parser.add_argument("--arduino-port", default="COM5", help="Arduino serial port (default: COM5)")
    parser.add_argument("--arduino-baud", type=int, default=9600, help="Arduino serial baud rate")
    parser.add_argument("--no-arduino", action="store_true", help="disable Arduino serial output")
    parser.add_argument("--esp-ip", default=DEFAULT_ESP_IP, help="ESP8266 IP address for HTTP control, e.g. 10.214.166.211")
    parser.add_argument("--esp-port", type=int, default=80, help="ESP8266 HTTP port (default: 80)")
    parser.add_argument("--esp-timeout", type=float, default=2.0, help="ESP8266 HTTP timeout in seconds")
    parser.add_argument("--no-esp", action="store_true", help="disable ESP8266 HTTP output")
    args = parser.parse_args()

    image_exts = (".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff")
    is_image = str(args.input).lower().endswith(image_exts)

    input_path = Path(args.input).expanduser()
    input_abs = str(input_path.resolve(strict=False))

    img = None
    cap = None
    if is_image:
        if not input_path.is_file():
            print(f"Error: image file not found: {args.input}")
            print(f"Resolved path: {input_abs}")
            print(f"Current working directory: {Path.cwd()}")
            sys.exit(1)

        img = cv2.imread(str(input_path))
        if img is None:
            print(f"Error opening image file: {args.input}")
            print(f"Resolved path: {input_abs}")
            sys.exit(1)
        H, W = img.shape[:2]
        if args.layout == "perspective":
            print("Note: image input detected -> switching to 'grid' layout for top-down zones.")
            args.layout = "grid"
    else:
        if not input_path.is_file():
            print(f"Error: video file not found: {args.input}")
            print(f"Resolved path: {input_abs}")
            print(f"Current working directory: {Path.cwd()}")
            sys.exit(1)

        cap = cv2.VideoCapture(str(input_path))
        if not cap.isOpened():
            print(f"Error opening video file: {args.input}")
            print(f"Resolved path: {input_abs}")
            sys.exit(1)
        W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    model = YOLO(args.model)

    if args.no_esp:
        args.esp_ip = ""

    arduino = None
    if not args.no_arduino and not args.esp_ip:
        if serial is None:
            print("Warning: pyserial not installed. Run 'pip install pyserial' to enable Arduino control.")
        else:
            try:
                arduino = serial.Serial(args.arduino_port, args.arduino_baud, timeout=1)
                time.sleep(2)
                print(f"Arduino connected on {args.arduino_port} @ {args.arduino_baud}")
            except Exception as e:
                print(f"Warning: could not open Arduino port {args.arduino_port}: {e}")
    elif not args.no_arduino and args.esp_ip:
        print("Info: ESP mode is enabled; skipping Arduino serial open to avoid COM port lock.")

    if args.esp_ip:
        print(f"ESP HTTP control enabled at: http://{args.esp_ip}")
    elif args.no_arduino:
        print("Warning: both Arduino serial and ESP HTTP are disabled; fan control commands will not be sent.")

    def send_zone_command(zone, is_on):
        if args.esp_ip:
            send_esp_zone(args.esp_ip, zone, is_on, args.esp_timeout, args.esp_port)
            return
        send_arduino_zone(arduino, zone, is_on)

    detect_fan = args.detect_fan
    fan_class_id = None
    if detect_fan:
        if args.fan_class >= 0:
            fan_class_id = int(args.fan_class)
        else:
            try:
                names = model.names
                for cid, name in names.items():
                    if isinstance(name, str) and name.lower() == "fan":
                        fan_class_id = int(cid)
                        break
            except Exception:
                fan_class_id = None

        if fan_class_id is None:
            print("Warning: fan detection requested but no 'fan' class found in model. Fan detection disabled.")
            detect_fan = False

    print(f"Input: {args.input}  Resolution: {W}x{H}")
    print("Press ESC to quit")

    win_name = "Classroom Zones"
    cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)
    max_w = int(args.max_width)
    max_h = int(args.max_height)

    prev_zone_on = {1: False, 2: False, 3: False, 4: False}
    prev_fan_here = {1: False, 2: False, 3: False, 4: False}

    zones_polys = build_zone_polygons(args.layout, W, H)

    init_zone_counts = {1: 0, 2: 0, 3: 0, 4: 0}
    init_fan_counts = {1: 0, 2: 0, 3: 0, 4: 0}
    frame_for_init = None
    if is_image:
        frame_for_init = img.copy()
    else:
        ret, frame_for_init = cap.read()
        if not ret:
            frame_for_init = None
        else:
            try:
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            except Exception:
                pass

    if frame_for_init is not None:
        use_tiles = args.tiles or args.topview or (is_image and args.layout == "grid")
        if use_tiles:
            bxs, scs, clss = tiled_inference(frame_for_init, model, conf=args.conf, tile_size=args.tile_size, overlap=args.tile_overlap)
            for (x1, y1, x2, y2), cls in zip(bxs, clss):
                cx = (x1 + x2) // 2
                cy = (y1 + y2) // 2
                z = point_to_zone(cx, cy, zones_polys)
                if z is None:
                    z = zone_from_center(cx, cy, W, H)
                if int(cls) == 0:
                    init_zone_counts[z] += 1
                elif detect_fan and fan_class_id is not None and int(cls) == fan_class_id:
                    init_fan_counts[z] += 1
        else:
            init_results = model(frame_for_init, conf=args.conf, verbose=False)[0]
            if hasattr(init_results, "boxes") and len(init_results.boxes) > 0:
                try:
                    xyxy = init_results.boxes.xyxy.cpu().numpy()
                    classes = init_results.boxes.cls.cpu().numpy().astype(int)
                except Exception:
                    xyxy = init_results.boxes.xyxy.numpy()
                    classes = init_results.boxes.cls.numpy().astype(int)

                for (x1, y1, x2, y2), cls in zip(xyxy, classes):
                    x1, y1, x2, y2 = map(int, (x1, y1, x2, y2))
                    cx = (x1 + x2) // 2
                    cy = (y1 + y2) // 2
                    z = point_to_zone(cx, cy, zones_polys)
                    if z is None:
                        z = zone_from_center(cx, cy, W, H)
                    if int(cls) == 0:
                        init_zone_counts[z] += 1
                    elif detect_fan and fan_class_id is not None and int(cls) == fan_class_id:
                        init_fan_counts[z] += 1

    for z in range(1, 5):
        if init_zone_counts[z] > 0:
            print(f"Students in Zone {z} -> Fan {z} ON")
            prev_zone_on[z] = True
        else:
            print(f"Zone {z} Empty -> Fan {z} OFF")
            prev_zone_on[z] = False
        send_zone_command(z, prev_zone_on[z])
        if detect_fan and fan_class_id is not None:
            prev_fan_here[z] = init_fan_counts[z] > 0

    zone_color = (0, 200, 0)

    use_tiles = args.tiles or args.topview or (is_image and args.layout == "grid")

    while True:
        if is_image:
            frame = img.copy()
        else:
            ret, frame = cap.read()
            if not ret:
                break

        zone_counts = {1: 0, 2: 0, 3: 0, 4: 0}
        fan_counts = {1: 0, 2: 0, 3: 0, 4: 0}

        if use_tiles:
            bxs, scs, clss = tiled_inference(frame, model, conf=args.conf, tile_size=args.tile_size, overlap=args.tile_overlap)
            for (x1, y1, x2, y2), cls in zip(bxs, clss):
                cx = (x1 + x2) // 2
                cy = (y1 + y2) // 2
                zone = point_to_zone(cx, cy, zones_polys)
                if zone is None:
                    zone = zone_from_center(cx, cy, W, H)
                if int(cls) == 0:
                    zone_counts[zone] += 1
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    cv2.circle(frame, (cx, cy), 3, (0, 0, 255), -1)
                    cv2.putText(frame, f"Person Z{zone}", (x1, y1 - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
                elif detect_fan and fan_class_id is not None and int(cls) == fan_class_id:
                    fan_counts[zone] += 1
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 165, 255), 2)
                    cv2.putText(frame, f"Fan Z{zone}", (x1, y1 - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 165, 255), 1)
        else:
            results = model(frame, conf=args.conf, verbose=False)[0]
            if hasattr(results, "boxes") and len(results.boxes) > 0:
                try:
                    xyxy = results.boxes.xyxy.cpu().numpy()
                    classes = results.boxes.cls.cpu().numpy().astype(int)
                except Exception:
                    xyxy = results.boxes.xyxy.numpy()
                    classes = results.boxes.cls.numpy().astype(int)

                for (x1, y1, x2, y2), cls in zip(xyxy, classes):
                    x1, y1, x2, y2 = map(int, (x1, y1, x2, y2))
                    cx = (x1 + x2) // 2
                    cy = (y1 + y2) // 2
                    zone = point_to_zone(cx, cy, zones_polys)
                    if zone is None:
                        zone = zone_from_center(cx, cy, W, H)

                    if int(cls) == 0:
                        zone_counts[zone] += 1
                        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                        cv2.circle(frame, (cx, cy), 3, (0, 0, 255), -1)
                        cv2.putText(frame, f"Person Z{zone}", (x1, y1 - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
                    elif detect_fan and fan_class_id is not None and int(cls) == fan_class_id:
                        fan_counts[zone] += 1
                        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 165, 255), 2)
                        cv2.putText(frame, f"Fan Z{zone}", (x1, y1 - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 165, 255), 1)

        overlay = frame.copy()
        for z, poly in zones_polys.items():
            cv2.polylines(frame, [poly], True, zone_color, 2)
            cv2.fillPoly(overlay, [poly], (0, 255, 0))
            M = cv2.moments(poly)
            if M["m00"] != 0:
                lx = int(M["m10"] / M["m00"])
                ly = int(M["m01"] / M["m00"])
                cv2.putText(frame, f"Zone {z}", (lx - 20, ly), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.addWeighted(overlay, 0.15, frame, 0.85, 0, frame)

        for z in range(1, 5):
            currently_on = zone_counts[z] > 0
            if currently_on and not prev_zone_on[z]:
                print(f"Students in Zone {z} -> Fan {z} ON")
                send_zone_command(z, True)
            elif not currently_on and prev_zone_on[z]:
                print(f"Zone {z} Empty -> Fan {z} OFF")
                send_zone_command(z, False)
            prev_zone_on[z] = currently_on

        if detect_fan and fan_class_id is not None:
            for z in range(1, 5):
                fan_present = fan_counts[z] > 0
                if fan_present and not prev_fan_here[z]:
                    print(f"Fan detected in Zone {z}")
                elif not fan_present and prev_fan_here[z]:
                    print(f"Fan removed from Zone {z}")
                prev_fan_here[z] = fan_present

        scale = min(1.0, max_w / float(W), max_h / float(H))
        if scale < 1.0:
            disp_w = int(W * scale)
            disp_h = int(H * scale)
            disp = cv2.resize(frame, (disp_w, disp_h))
        else:
            disp = frame

        cv2.imshow(win_name, disp)
        key = cv2.waitKey(0 if is_image else 1) & 0xFF
        if key == 27 or is_image:
            break

    if cap is not None:
        cap.release()
    if arduino is not None:
        arduino.close()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

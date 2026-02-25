#!/usr/bin/env python3
import os
import re
import http.client
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

ESP_IP = os.getenv("ESP_IP", "10.214.166.211")
ESP_PORT = int(os.getenv("ESP_PORT", "80"))
ESP_TIMEOUT = float(os.getenv("ESP_TIMEOUT", "2.5"))

FAN_IDS = [1, 2, 3, 4]
last_known_state = {fan_id: False for fan_id in FAN_IDS}


def _esp_get(path: str):
    conn = None
    try:
        conn = http.client.HTTPConnection(ESP_IP, ESP_PORT, timeout=ESP_TIMEOUT)
        conn.request("GET", path, headers={"Host": ESP_IP, "Connection": "close"})
        resp = conn.getresponse()
        body = resp.read().decode("utf-8", errors="ignore")
        ok = 200 <= int(resp.status) < 300
        return ok, resp.status, body
    except Exception as exc:
        return False, 0, str(exc)
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def _refresh_state_from_root():
    ok, status, body = _esp_get("/")
    if not ok:
        return False, status

    # Supports lines like: "Fan 1: ON"
    for fan_id in FAN_IDS:
        m = re.search(rf"Fan\s*{fan_id}\s*:\s*(ON|OFF)", body, flags=re.IGNORECASE)
        if m:
            last_known_state[fan_id] = m.group(1).upper() == "ON"
    return True, status


@app.route("/")
def index():
    return render_template("dashboard.html")


@app.route("/api/health", methods=["GET"])
def api_health():
    ok, status, _ = _esp_get("/")
    return jsonify(
        {
            "ok": ok,
            "esp_ip": ESP_IP,
            "esp_port": ESP_PORT,
            "http_status": status,
        }
    )


@app.route("/api/status", methods=["GET"])
def api_status():
    ok, status = _refresh_state_from_root()
    return jsonify(
        {
            "ok": ok,
            "http_status": status,
            "fans": {str(k): v for k, v in last_known_state.items()},
        }
    )


@app.route("/api/fan/<int:fan_id>/<action>", methods=["POST"])
def api_fan_action(fan_id: int, action: str):
    if fan_id not in FAN_IDS:
        return jsonify({"ok": False, "error": "Invalid fan id"}), 400
    if action not in {"on", "off"}:
        return jsonify({"ok": False, "error": "Invalid action"}), 400

    ok, status, body = _esp_get(f"/fan{fan_id}_{action}")
    if ok:
        last_known_state[fan_id] = action == "on"
    return jsonify(
        {
            "ok": ok,
            "fan_id": fan_id,
            "action": action,
            "http_status": status,
            "message": body[:180],
            "fans": {str(k): v for k, v in last_known_state.items()},
        }
    ), (200 if ok else 502)


@app.route("/api/all/<action>", methods=["POST"])
def api_all_action(action: str):
    if action not in {"on", "off"}:
        return jsonify({"ok": False, "error": "Invalid action"}), 400

    result = {}
    all_ok = True
    for fan_id in FAN_IDS:
        ok, status, body = _esp_get(f"/fan{fan_id}_{action}")
        result[str(fan_id)] = {"ok": ok, "http_status": status, "message": body[:120]}
        if ok:
            last_known_state[fan_id] = action == "on"
        else:
            all_ok = False

    return jsonify(
        {
            "ok": all_ok,
            "action": action,
            "result": result,
            "fans": {str(k): v for k, v in last_known_state.items()},
        }
    ), (200 if all_ok else 502)


@app.route("/api/config", methods=["GET"])
def api_config():
    return jsonify(
        {
            "esp_ip": ESP_IP,
            "esp_port": ESP_PORT,
            "esp_timeout": ESP_TIMEOUT,
        }
    )


if __name__ == "__main__":
    host = os.getenv("DASHBOARD_HOST", "127.0.0.1")
    port = int(os.getenv("DASHBOARD_PORT", "5000"))
    debug = os.getenv("DASHBOARD_DEBUG", "0") == "1"
    app.run(host=host, port=port, debug=debug)

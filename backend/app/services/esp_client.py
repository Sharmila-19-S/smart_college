import http.client

from app.core.config import settings


def _call_endpoint(path: str) -> bool:
    conn = None
    try:
        conn = http.client.HTTPConnection(settings.esp_ip, settings.esp_port, timeout=settings.esp_timeout_sec)
        conn.request("GET", path, headers={"Host": settings.esp_ip, "Connection": "close"})
        resp = conn.getresponse()
        _ = resp.read(64)
        return 200 <= int(resp.status) < 300
    except Exception:
        return False
    finally:
        if conn:
            try:
                conn.close()
            except Exception:
                pass


def trigger_zone_devices(zone_id: int, fan_on: bool, light_on: bool) -> dict:
    fan_path = f"/fan{zone_id}_{'on' if fan_on else 'off'}"
    result = {"fan": False, "light": False}

    for _ in range(max(1, int(settings.esp_retries))):
        if _call_endpoint(fan_path):
            result["fan"] = True
            break

    if settings.esp_enable_light_endpoint:
        light_path = f"/light{zone_id}_{'on' if light_on else 'off'}"
        for _ in range(max(1, int(settings.esp_retries))):
            if _call_endpoint(light_path):
                result["light"] = True
                break

    return result

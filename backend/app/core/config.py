from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Smart College Automation API"
    api_prefix: str = "/api"
    secret_key: str = "change-me"
    admin_username: str = "admin"
    admin_password: str = "admin123"
    cors_origins: str = (
        "http://localhost:3000,http://127.0.0.1:3000,"
        "http://localhost:3001,http://127.0.0.1:3001"
    )
    database_url: str = "sqlite:///./smart_college.db"
    upload_dir: str = "uploads"
    esp_ip: str = "10.214.166.211"
    esp_port: int = 80
    esp_timeout_sec: float = 0.6
    esp_retries: int = 1
    esp_enable_light_endpoint: bool = False
    detector_model_path: str = "yolov8n.pt"
    detector_conf: float = 0.25
    detector_tile_size: int = 640
    detector_tile_overlap: float = 0.2
    zone_count: int = 4
    fan_watts: int = 75
    light_watts: int = 40

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()

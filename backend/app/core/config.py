from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "StyloAI API"
    app_version: str = "0.1.0"
    app_env: str = "development"
    app_debug: bool = False
    log_level: str = "INFO"

    database_url: str = "postgresql+asyncpg://stylo:stylo_dev_password@localhost:5432/styloai"
    redis_url: str = "redis://localhost:6379/0"

    s3_endpoint_url: str = "http://localhost:9000"
    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin_dev_secret"
    s3_bucket_name: str = "styloai-private"
    s3_region: str = "auto"
    s3_presigned_ttl_seconds: int = 900
    s3_sse_mode: str = "AES256"
    storage_backend: str = "memory"

    body_photo_max_bytes: int = 10 * 1024 * 1024
    body_photo_max_dimension: int = 1024
    photo_retention_inactive_days: int = 365
    enable_retention_scheduler: bool = False
    retention_sweep_interval_seconds: int = 86400

    jwt_secret_key: str = "dev-only-jwt-secret-change-in-env-min-32-bytes"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 30

    phone_encryption_key: str = ""
    pii_hmac_secret: str = "dev-only-pii-hmac-secret-change-in-env-32b"

    cors_allowed_origins: str = "http://localhost:3000,http://localhost:8000"
    sms_provider: str = "console"
    sms_api_key: str = ""
    sms_sender_id: str = "STYLOAI"

    login_max_failed_attempts: int = 5
    account_lockout_minutes: int = 15
    otp_expire_seconds: int = 300
    otp_max_attempts: int = 3

    product_allowed_domains: str = (
        "trendyol.com,ty.gl,hepsiburada.com,hb.biz,zara.com,mango.com,"
        "hm.com,lcw.com,koton.com,defacto.com.tr,mavi.com,boyner.com.tr,beymen.com"
    )
    product_fetch_timeout_seconds: float = 5.0
    product_fetch_max_bytes: int = 2 * 1024 * 1024
    product_max_redirects: int = 3
    product_screenshot_max_bytes: int = 10 * 1024 * 1024
    product_screenshot_max_dimension: int = 1024
    product_cache_ttl_seconds: int = 86400
    product_parse_daily_limit: int = 30
    product_low_confidence_threshold: float = 0.7

    ai_provider: str = "heuristic"
    ai_api_key: str = ""
    ai_model: str = "gpt-4o-mini"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_allowed_origins.split(",") if o.strip()]

    @property
    def product_allowed_domains_list(self) -> list[str]:
        return [d.strip().lower() for d in self.product_allowed_domains.split(",") if d.strip()]

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()

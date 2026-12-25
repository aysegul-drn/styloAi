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
    jwt_active_kid: str = "k1"
    jwt_previous_keys: str = ""
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 30

    phone_encryption_key: str = ""
    phone_encryption_legacy_keys: str = ""
    pii_hmac_secret: str = "dev-only-pii-hmac-secret-change-in-env-32b"

    max_json_body_bytes: int = 262_144
    kvkk_support_email: str = "kvkk@styloai.app"
    kvkk_data_controller_name: str = "StyloAI Teknoloji A.Ş."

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

    outfit_cache_ttl_seconds: int = 7 * 86400
    outfit_llm_timeout_seconds: float = 4.0
    affiliate_enabled: bool = False
    affiliate_trendyol_param: str = ""
    affiliate_hepsiburada_param: str = ""
    affiliate_boyner_param: str = ""

    tryon_provider: str = "fake"
    tryon_api_key: str = ""
    tryon_api_base_url: str = "https://queue.fal.run/fal-ai/fashn/tryon/v1.5"
    tryon_queue_backend: str = "inprocess"
    tryon_queue_name: str = "vton"
    tryon_job_hard_timeout_seconds: float = 90.0
    tryon_retry_max_attempts: int = 1
    tryon_retry_backoff_seconds: float = 1.0
    tryon_sse_heartbeat_seconds: float = 15.0
    tryon_daily_limit: int = 5
    tryon_monthly_limit: int = 30
    tryon_active_lock_ttl_seconds: int = 120
    tryon_result_ttl_days: int = 30
    tryon_dedup_window_days: int = 30
    tryon_quality_flag_threshold: int = 3
    tryon_output_max_skin_ratio: float = 0.65
    garment_image_max_bytes: int = 10 * 1024 * 1024
    garment_image_max_dimension: int = 1024

    # F11-3: Database, Redis & HTTP connection pool tuning
    db_pool_size: int = 20
    db_max_overflow: int = 10
    db_pool_recycle_seconds: int = 1800
    db_pool_timeout_seconds: int = 10
    redis_max_connections: int = 50
    redis_socket_timeout_seconds: float = 2.0
    redis_socket_connect_timeout_seconds: float = 2.0
    http_client_max_connections: int = 100
    http_client_max_keepalive_connections: int = 20
    http_client_keepalive_expiry_seconds: float = 30.0

    # F11-4: Circuit breaker thresholds
    circuit_breaker_failure_threshold: int = 5
    circuit_breaker_recovery_timeout_seconds: float = 30.0
    circuit_breaker_half_open_max_calls: int = 2

    # F11-5: Worker resilience, zombie reaper & DLQ
    enable_tryon_reaper: bool = False
    tryon_reaper_stale_seconds: int = 120
    tryon_reaper_interval_seconds: int = 30
    worker_heartbeat_ttl_seconds: int = 60

    # F11-7 & F11-8: Cost telemetry & automatic budget guard
    daily_ai_budget_usd: float = 25.0
    monthly_ai_budget_usd: float = 500.0
    budget_alert_webhook_url: str = ""
    budget_alert_email: str = ""
    ai_llm_input_cost_per_1m_usd: float = 0.15
    ai_llm_output_cost_per_1m_usd: float = 0.60
    vton_unit_cost_usd: float = 0.075
    product_image_extra_domains: str = (
        "dsmcdn.com,cdn.dsmcdn.com,mncdn.com,hepsiburada.net,productimages.hepsiburada.net,"
        "static.zara.net,st.mngbcn.com,lp2.hm.com,img-lcwaikiki.mncdn.com,koton.com"
    )

    @property
    def product_image_allowed_domains_list(self) -> list[str]:
        extra = [
            d.strip().lower()
            for d in self.product_image_extra_domains.split(",")
            if d.strip()
        ]
        return list(dict.fromkeys([*self.product_allowed_domains_list, *extra]))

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

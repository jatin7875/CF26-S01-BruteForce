from functools import lru_cache

from pydantic import AliasChoices, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = Field("CityPulse API", alias="APP_NAME")
    app_env: str = Field("development", alias="APP_ENV")
    debug: bool = Field(True, alias="DEBUG")
    api_prefix: str = Field("/api", alias="API_PREFIX")
    database_url: str = Field(..., alias="DATABASE_URL")
    frontend_url: str = Field("http://localhost:3000,http://localhost:5173", alias="FRONTEND_URL")
    secret_key: str = Field(..., validation_alias=AliasChoices("JWT_SECRET_KEY", "SECRET_KEY"))
    access_token_expire_minutes: int = Field(60, alias="ACCESS_TOKEN_EXPIRE_MINUTES")
    poll_interval_seconds: int = Field(5, alias="POLL_INTERVAL_SECONDS")
    kafka_bootstrap_servers: str = Field("localhost:9092", alias="KAFKA_BOOTSTRAP_SERVERS")
    kafka_city_events_topic: str = Field("city-events", alias="KAFKA_CITY_EVENTS_TOPIC")
    kafka_dead_letter_topic: str = Field("city-events-dead-letter", alias="KAFKA_DEAD_LETTER_TOPIC")
    kafka_consumer_group: str = Field("citypulse-event-processors", alias="KAFKA_CONSUMER_GROUP")
    kafka_client_id: str = Field("citypulse-api", alias="KAFKA_CLIENT_ID")
    kafka_embedded_consumer: bool = Field(True, alias="KAFKA_EMBEDDED_CONSUMER")
    kafka_retry_seconds: int = Field(5, alias="KAFKA_RETRY_SECONDS")
    kafka_max_processing_retries: int = Field(3, alias="KAFKA_MAX_PROCESSING_RETRIES")
    kafka_publish_timeout_seconds: float = Field(4, alias="KAFKA_PUBLISH_TIMEOUT_SECONDS")
    redis_url: str = Field("redis://localhost:6379/0", alias="REDIS_URL")
    dedup_ttl_seconds: int = Field(86_400, alias="DEDUP_TTL_SECONDS")
    service_heartbeat_ttl_seconds: int = Field(30, alias="SERVICE_HEARTBEAT_TTL_SECONDS")
    cache_ttl_seconds: int = Field(60, alias="CACHE_TTL_SECONDS")
    correlation_radius_km: float = Field(1.0, alias="CORRELATION_RADIUS_KM")
    correlation_window_minutes: int = Field(10, alias="CORRELATION_WINDOW_MINUTES")
    correlation_score_threshold: int = Field(40, alias="CORRELATION_SCORE_THRESHOLD")
    late_event_threshold_seconds: int = Field(60, alias="LATE_EVENT_THRESHOLD_SECONDS")
    max_delivery_retries: int = Field(5, alias="MAX_DELIVERY_RETRIES")
    websocket_enabled: bool = Field(True, alias="WEBSOCKET_ENABLED")
    simulator_api_key: str | None = Field(None, alias="SIMULATOR_API_KEY")
    max_event_payload_bytes: int = Field(262_144, alias="MAX_EVENT_PAYLOAD_BYTES")
    login_rate_limit_per_minute: int = Field(10, alias="LOGIN_RATE_LIMIT_PER_MINUTE")
    ingestion_rate_limit_per_minute: int = Field(1200, alias="INGESTION_RATE_LIMIT_PER_MINUTE")
    load_testing_mode: bool = Field(False, alias="LOAD_TESTING_MODE")
    replay_max_delay_seconds: float = Field(2.5, alias="REPLAY_MAX_DELAY_SECONDS")
    dev_admin_password: str | None = Field(None, alias="CITYPULSE_ADMIN_PASSWORD")
    dev_operator_password: str | None = Field(None, alias="CITYPULSE_OPERATOR_PASSWORD")
    dev_viewer_password: str | None = Field(None, alias="CITYPULSE_VIEWER_PASSWORD")

    # City Location Config
    city_name: str = Field("Nagpur", alias="CITY_NAME")
    city_latitude: float = Field(21.1458, alias="CITY_LATITUDE")
    city_longitude: float = Field(79.0882, alias="CITY_LONGITUDE")
    city_timezone: str = Field("Asia/Kolkata", alias="CITY_TIMEZONE")

    # Source Toggles & Config
    enable_real_weather: bool = Field(True, alias="ENABLE_REAL_WEATHER")
    weather_provider: str = Field("open-meteo", alias="WEATHER_PROVIDER")
    weather_poll_interval_seconds: int = Field(300, alias="WEATHER_POLL_INTERVAL_SECONDS")

    enable_air_quality: bool = Field(True, alias="ENABLE_AIR_QUALITY")
    air_quality_provider: str = Field("open-meteo", alias="AIR_QUALITY_PROVIDER")

    enable_real_traffic: bool = Field(False, alias="ENABLE_REAL_TRAFFIC")
    traffic_provider: str = Field("tomtom", alias="TRAFFIC_PROVIDER")
    traffic_api_key: str | None = Field(None, alias="TRAFFIC_API_KEY")
    traffic_poll_interval_seconds: int = Field(60, alias="TRAFFIC_POLL_INTERVAL_SECONDS")

    enable_ambulance_simulator: bool = Field(True, alias="ENABLE_AMBULANCE_SIMULATOR")
    enable_emergency_simulator: bool = Field(True, alias="ENABLE_EMERGENCY_SIMULATOR")

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        if self.app_env.lower() in {"production", "prod"}:
            weak = {"change-me", "replace-with-a-long-random-secret", "secret"}
            if len(self.secret_key) < 32 or self.secret_key.lower() in weak:
                raise ValueError("JWT_SECRET_KEY must be at least 32 characters and non-default in production")
            if self.debug:
                raise ValueError("DEBUG must be false in production")
            if self.simulator_api_key and self.simulator_api_key.lower() in weak:
                raise ValueError("SIMULATOR_API_KEY must be non-default in production")
        return self

    @property
    def frontend_origins(self) -> list[str]:
        return [origin.strip() for origin in self.frontend_url.split(",") if origin.strip()]

    @property
    def kafka_servers(self) -> list[str]:
        return [server.strip() for server in self.kafka_bootstrap_servers.split(",") if server.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]


settings = get_settings()

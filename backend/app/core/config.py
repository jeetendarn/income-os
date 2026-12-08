from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = "sqlite:///./incomeos.db"
    jwt_secret: str = "dev-secret-change-me-dev-secret-change-me"
    app_login_email: str = "abc@abc"
    app_login_password: str = "abc"
    static_dir: str = ""
    cors_origins: str = "http://localhost:5173"

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()

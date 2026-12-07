from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./run-quest.db"
    secret_key: str = "troque-esta-chave-em-producao"
    token_expire_minutes: int = 60 * 24 * 14
    # o primeiro usuario sempre pode se cadastrar (vira admin); os demais so com isto ligado
    allow_registration: bool = False
    # endereco publico do app, usado no retorno do OAuth do Strava
    public_url: str = "http://localhost:8080"
    strava_client_id: str = ""
    strava_client_secret: str = ""


settings = Settings()

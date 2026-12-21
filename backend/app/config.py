from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    secret_key: str
    upload_dir: str = "uploads"

    frontend_url: str = "http://localhost:5173"
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    mail_from: str = "FlatProof <no-reply@flatproof.local>"
    cookie_secure: bool = False  
    session_days: int = 14

settings = Settings()
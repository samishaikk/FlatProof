from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    secret_key: str
    upload_dir: str = "uploads"

    frontend_url: str = "http://localhost:5173"
    cookie_secure: bool = False
    session_days: int = 14
    landlord_link_days: int = 14

    smtp_host: str = "localhost"
    smtp_port: int = 1025
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_starttls: bool = False
    mail_from: str = "FlatProof <no-reply@flatproof.local>"

settings = Settings()
from pathlib import Path

from app.config import settings

def upload_dir() -> Path:
    path = Path(settings.upload_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path

def file_path(name: str) -> Path:
    return upload_dir() / name

def save_file(name: str, data: bytes) -> None:
    file_path(name).write_bytes(data)

def delete_file(name: str) -> None:
    file_path(name).unlink(missing_ok=True)
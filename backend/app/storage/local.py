from __future__ import annotations

import shutil
from pathlib import Path

from flask import current_app

from app.storage.base import PhotoStorage


class LocalPhotoStorage(PhotoStorage):
    def __init__(self, upload_dir: str):
        self.upload_dir = Path(upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def save_bytes(self, filename: str, data: bytes) -> str:
        dest = self.upload_dir / filename
        dest.write_bytes(data)
        return filename

    def copy_sample(self, sample_name: str, dest_name: str) -> str:
        sample_dir = Path(current_app.config["SAMPLE_PHOTO_DIR"])
        src = sample_dir / sample_name
        dest = self.upload_dir / dest_name
        shutil.copyfile(src, dest)
        return dest_name

    def path_for(self, filename: str) -> Path:
        return self.upload_dir / filename

    def reset(self) -> None:
        if self.upload_dir.exists():
            for child in self.upload_dir.iterdir():
                if child.is_file():
                    child.unlink()
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        sample_dir = Path(current_app.config["SAMPLE_PHOTO_DIR"])
        if sample_dir.exists():
            for sample in sample_dir.glob("*.jpg"):
                shutil.copyfile(sample, self.upload_dir / sample.name)

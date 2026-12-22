from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path


class PhotoStorage(ABC):
    @abstractmethod
    def save_bytes(self, filename: str, data: bytes) -> str:
        raise NotImplementedError

    @abstractmethod
    def copy_sample(self, sample_name: str, dest_name: str) -> str:
        raise NotImplementedError

    @abstractmethod
    def path_for(self, filename: str) -> Path:
        raise NotImplementedError

    @abstractmethod
    def reset(self) -> None:
        raise NotImplementedError

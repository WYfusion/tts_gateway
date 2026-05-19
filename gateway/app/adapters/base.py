from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any
from app.schemas import TTSRequest

class TTSAdapter(ABC):
    @abstractmethod
    async def synthesize(self, *, voice_id: str, voice: dict[str, Any], reference: dict[str, Any], req: TTSRequest, aux_references: list[dict[str, Any]]) -> tuple[bytes, str]:
        """Return (audio_bytes, media_type)."""
        raise NotImplementedError

from __future__ import annotations
from typing import Any
from app.schemas import TTSRequest
from .base import TTSAdapter

class MockAdapter(TTSAdapter):
    async def synthesize(self, *, voice_id: str, voice: dict[str, Any], reference: dict[str, Any], req: TTSRequest, aux_references: list[dict[str, Any]]) -> tuple[bytes, str]:
        # 极小的 WAV header 并不是真实可播放音频，只用于接口连通性测试。
        return b'RIFF\x24\x00\x00\x00WAVEfmt ', 'audio/wav'

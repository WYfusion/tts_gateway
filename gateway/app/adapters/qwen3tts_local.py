from __future__ import annotations
from typing import Any
import httpx
from fastapi import HTTPException
from app.schemas import TTSRequest
from .base import TTSAdapter

class Qwen3TTSLocalAdapter(TTSAdapter):
    """Qwen3-TTS 适配器骨架。

    建议做法：单独起一个只监听 127.0.0.1 的 qwen3tts_server，负责加载 qwen-tts 模型。
    Gateway 通过 HTTP 调它，避免把大模型加载在 Gateway 进程里。

    你只需要让 qwen3tts_server 暴露：
      POST /api/v1/tts -> 返回音频二进制
    """
    def __init__(self, registry):
        self.registry = registry

    async def synthesize(self, *, voice_id: str, voice: dict[str, Any], reference: dict[str, Any], req: TTSRequest, aux_references: list[dict[str, Any]]) -> tuple[bytes, str]:
        endpoint = voice['endpoint'].rstrip('/')
        media_type = req.format or 'wav'
        payload = {
            'text': req.text,
            'language': req.text_lang,
            'voice_prompt': req.voice_prompt or reference.get('voice_prompt'),
            'reference_audio_path': reference.get('audio_path'),
            'prompt_text': reference.get('prompt_text'),
            'format': media_type,
            'speed': req.speed,
            'streaming': req.streaming,
            'extra': req.extra,
        }
        timeout = self.registry.settings.get('request_timeout_sec', 300)
        async with httpx.AsyncClient(timeout=timeout) as client:
            r = await client.post(f'{endpoint}/api/v1/tts', json=payload)
        if r.status_code >= 400:
            raise HTTPException(status_code=502, detail='Qwen3-TTS synth failed: ' + r.text[:1000])
        return r.content, f'audio/{media_type}'

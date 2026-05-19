from __future__ import annotations
from typing import Any
import httpx
from fastapi import HTTPException
from app.schemas import TTSRequest
from .base import TTSAdapter

class CosyVoiceHTTPAdapter(TTSAdapter):
    """CosyVoice/CosyVoice2 HTTP 适配器骨架。

    不同部署方式的接口可能不完全一样：
    - 阿里云 PAI CosyVoice2 文档使用 /api/v1/audio/reference_audio 上传参考音频。
    - 自建 CosyVoice WebUI/Frontend 可能有自己的推理接口。

    本适配器默认假设你在 endpoint 后面提供了一个统一的 /api/v1/tts 接口。
    如果你的 CosyVoice 服务接口不同，只需要改这里，不需要改手机端和 Gateway API。
    """
    def __init__(self, registry):
        self.registry = registry

    async def synthesize(self, *, voice_id: str, voice: dict[str, Any], reference: dict[str, Any], req: TTSRequest, aux_references: list[dict[str, Any]]) -> tuple[bytes, str]:
        endpoint = voice['endpoint'].rstrip('/')
        media_type = req.format or 'wav'
        headers = {}
        if voice.get('api_token'):
            headers['Authorization'] = 'Bearer ' + str(voice['api_token'])
        payload = {
            'text': req.text,
            'text_lang': req.text_lang,
            'prompt_text': reference.get('prompt_text', ''),
            'prompt_lang': reference.get('prompt_lang', req.text_lang),
            'reference_audio_path': reference.get('audio_path'),
            'format': media_type,
            'speed': req.speed,
            'streaming': req.streaming,
            'extra': req.extra,
        }
        timeout = self.registry.settings.get('request_timeout_sec', 300)
        async with httpx.AsyncClient(timeout=timeout) as client:
            r = await client.post(f'{endpoint}/api/v1/tts', json=payload, headers=headers)
        if r.status_code >= 400:
            raise HTTPException(status_code=502, detail='CosyVoice HTTP synth failed: ' + r.text[:1000])
        return r.content, f'audio/{media_type}'

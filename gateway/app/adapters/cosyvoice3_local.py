from __future__ import annotations

from typing import Any

import httpx
from fastapi import HTTPException

from app.schemas import TTSRequest

from .base import TTSAdapter


class CosyVoice3LocalAdapter(TTSAdapter):
    """Thin adapter for a local CosyVoice3 HTTP bridge."""

    def __init__(self, registry):
        self.registry = registry

    async def synthesize(
        self,
        *,
        voice_id: str,
        voice: dict[str, Any],
        reference: dict[str, Any],
        req: TTSRequest,
        aux_references: list[dict[str, Any]],
    ) -> tuple[bytes, str]:
        del aux_references

        endpoint = voice['endpoint'].rstrip('/')
        media_type = req.format or 'wav'
        reference_audio_path = reference.get('audio_path')
        if not reference_audio_path:
            raise HTTPException(status_code=400, detail='Reference audio_path missing for CosyVoice3')

        payload = {
            'text': req.text,
            'text_lang': req.text_lang,
            'reference_audio_path': reference_audio_path,
            'prompt_text': reference.get('prompt_text', ''),
            'prompt_lang': reference.get('prompt_lang', req.text_lang),
            'prompt_text_prefix': voice.get('prompt_text_prefix'),
            'format': media_type,
            'speed': req.speed,
            'streaming': req.streaming,
            'synthesis_mode': req.synthesis_mode,
            'voice_prompt': req.voice_prompt,
            'extra': req.extra,
        }
        timeout = self.registry.settings.get('request_timeout_sec', 300)
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(f'{endpoint}/api/v1/tts', json=payload)
        if response.status_code >= 400:
            raise HTTPException(status_code=502, detail='CosyVoice3 synth failed: ' + response.text[:1000])
        return response.content, f'audio/{media_type}'

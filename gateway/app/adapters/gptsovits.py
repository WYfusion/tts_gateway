from __future__ import annotations
from typing import Any
import asyncio
import httpx
from fastapi import HTTPException
from app.schemas import TTSRequest
from .base import TTSAdapter
from pathlib import Path

_cold_locks: dict[str, asyncio.Lock] = {}
_cold_loaded_voice: dict[str, str] = {}

class GPTSoVITSAdapter(TTSAdapter):
    def __init__(self, registry):
        self.registry = registry

    async def _ensure_cold_voice_loaded(self, voice_id: str, voice: dict[str, Any]) -> str:
        mode = voice.get('mode', 'hot')
        if mode != 'cold':
            return voice['endpoint']

        pool_id = voice.get('cold_pool')
        if not pool_id:
            raise HTTPException(status_code=500, detail='Cold voice missing cold_pool')
        pool = self.registry.cold_pools.get(pool_id)
        if not pool:
            raise HTTPException(status_code=500, detail=f'Cold pool not found: {pool_id}')

        endpoint = pool['endpoint'].rstrip('/')
        lock = _cold_locks.setdefault(pool_id, asyncio.Lock())
        async with lock:
            if _cold_loaded_voice.get(pool_id) == voice_id:
                return endpoint
            gpt = voice.get('gpt_weights')
            sovits = voice.get('sovits_weights')
            if not gpt or not sovits:
                raise HTTPException(status_code=500, detail='Cold voice missing gpt_weights/sovits_weights')
            timeout = self.registry.settings.get('request_timeout_sec', 300)
            async with httpx.AsyncClient(timeout=timeout) as client:
                if not Path(str(gpt)).exists():
                    raise HTTPException(status_code=500, detail=f'Cold voice gpt_weights not found: {gpt}')

                if not Path(str(sovits)).exists():
                    raise HTTPException(status_code=500, detail=f'Cold voice sovits_weights not found: {sovits}')
                
                r1 = await client.get(f'{endpoint}/set_gpt_weights', params={'weights_path': gpt})
                if r1.status_code >= 400:
                    raise HTTPException(status_code=500, detail='set_gpt_weights failed: ' + r1.text)
                r2 = await client.get(f'{endpoint}/set_sovits_weights', params={'weights_path': sovits})
                if r2.status_code >= 400:
                    raise HTTPException(status_code=500, detail='set_sovits_weights failed: ' + r2.text)
            _cold_loaded_voice[pool_id] = voice_id
        return endpoint

    async def synthesize(self, *, voice_id: str, voice: dict[str, Any], reference: dict[str, Any], req: TTSRequest, aux_references: list[dict[str, Any]]) -> tuple[bytes, str]:
        endpoint = (await self._ensure_cold_voice_loaded(voice_id, voice)).rstrip('/')
        media_type = req.format or self.registry.settings.get('default_media_type', 'aac')
        streaming_mode = 1 if req.streaming else 0

        audio_path = reference.get('audio_path')
        if not audio_path:
            raise HTTPException(status_code=400, detail='Reference audio_path missing for GPT-SoVITS')
        print(
            f"[gptsovits] voice_id={voice_id} "
            f"ref_audio_path={audio_path} "
            f"prompt_text={reference.get('prompt_text', '')[:60]} "
            f"prompt_lang={reference.get('prompt_lang', req.text_lang)}",
            flush=True,
        )
        payload = {
            'text': req.text,
            'text_lang': req.text_lang,
            'ref_audio_path': audio_path,
            'prompt_text': reference.get('prompt_text', ''),
            'prompt_lang': reference.get('prompt_lang', req.text_lang),
            'aux_ref_audio_paths': [r['audio_path'] for r in aux_references if r.get('audio_path')],
            'text_split_method': self.registry.settings.get('default_text_split_method', 'cut5'),
            'batch_size': 1,
            'media_type': media_type,
            'streaming_mode': streaming_mode,
            'speed_factor': req.speed,
            'seed': req.seed,
            'top_k': req.extra.get('top_k', 15),
            'top_p': req.extra.get('top_p', 1),
            'temperature': req.extra.get('temperature', 1),
            'parallel_infer': req.extra.get('parallel_infer', True),
            'repetition_penalty': req.extra.get('repetition_penalty', 1.35),
        }
        timeout = self.registry.settings.get('request_timeout_sec', 300)
        async with httpx.AsyncClient(timeout=timeout) as client:
            r = await client.post(f'{endpoint}/tts', json=payload)
        if r.status_code >= 400:
            raise HTTPException(status_code=502, detail='GPT-SoVITS /tts failed: ' + r.text[:1000])
        return r.content, f'audio/{media_type}'

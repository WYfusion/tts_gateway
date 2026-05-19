from __future__ import annotations

from typing import Any

from fastapi import HTTPException

from app.adapters.cosyvoice_http import CosyVoiceHTTPAdapter
from app.adapters.cosyvoice3_local import CosyVoice3LocalAdapter
from app.adapters.gptsovits import GPTSoVITSAdapter
from app.adapters.mock import MockAdapter
from app.adapters.qwen3tts_local import Qwen3TTSLocalAdapter
from app.schemas import TTSRequest
from .catalog import VoiceCatalog


class SynthesisService:
    def __init__(self, catalog: VoiceCatalog, repository):
        self.catalog = catalog
        self.repository = repository
        self.adapters = {
            'gptsovits': GPTSoVITSAdapter(catalog),
            'cosyvoice_http': CosyVoiceHTTPAdapter(catalog),
            'cosyvoice3_local': CosyVoice3LocalAdapter(catalog),
            'qwen3tts_local': Qwen3TTSLocalAdapter(catalog),
            'mock': MockAdapter(),
        }

    def _resolve_reference(self, owner: str, voice_id: str, reference_id: str | None) -> tuple[str, dict[str, Any]]:
        if reference_id and reference_id.startswith('user_ref_'):
            ref = self.repository.get_uploaded_reference(owner, reference_id)
            if not ref:
                raise HTTPException(status_code=404, detail='Uploaded reference not found')
            if ref['voice_id'] != voice_id:
                raise HTTPException(status_code=400, detail='Uploaded reference does not belong to selected voice')
            return reference_id, ref
        try:
            return self.catalog.find_reference(voice_id, reference_id)
        except KeyError as e:
            raise HTTPException(status_code=404, detail=str(e))

    async def synthesize(self, owner: str, req: TTSRequest) -> tuple[bytes, str]:
        try:
            voice = self.catalog.get_voice(req.voice_id)
            if req.speaker_id:
                self.catalog.find_speaker(req.voice_id, req.speaker_id)
        except KeyError as e:
            raise HTTPException(status_code=404, detail=str(e))

        if req.reference_id and req.reference_id.startswith('user_ref_'):
            _, ref = self._resolve_reference(owner, req.voice_id, req.reference_id)
        elif req.prefer_uploaded_reference:
            latest_uploaded = self.repository.get_latest_uploaded_reference(owner, req.voice_id)
            if latest_uploaded:
                ref = latest_uploaded
            else:
                _, ref = self._resolve_reference(owner, req.voice_id, req.reference_id)
        else:
            _, ref = self._resolve_reference(owner, req.voice_id, req.reference_id)

        try:
            inferred_speaker_id, _ = self.catalog.find_speaker_for_reference(req.voice_id, ref)
        except KeyError as e:
            raise HTTPException(status_code=404, detail=str(e))
        if req.speaker_id and inferred_speaker_id and req.speaker_id != inferred_speaker_id:
            raise HTTPException(status_code=400, detail='Selected reference does not belong to selected speaker')

        aux_refs: list[dict[str, Any]] = []
        for aux_id in req.aux_reference_ids:
            _, aux_ref = self._resolve_reference(owner, req.voice_id, aux_id)
            aux_refs.append(aux_ref)

        backend = voice.get('backend')
        adapter = self.adapters.get(backend)
        if not adapter:
            raise HTTPException(status_code=500, detail=f'Unsupported backend: {backend}')
        return await adapter.synthesize(
            voice_id=req.voice_id,
            voice=voice,
            reference=ref,
            req=req,
            aux_references=aux_refs,
        )

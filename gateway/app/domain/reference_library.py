from __future__ import annotations

from pathlib import Path

from app.schemas import ReferenceOut, UpdateUploadedReferenceIn, UploadReferenceOut
from .catalog import VoiceCatalog


class ReferenceLibraryService:
    def __init__(self, catalog: VoiceCatalog, repository):
        self.catalog = catalog
        self.repository = repository

    def _uploaded_display_name(self, ref: dict) -> str:
        return (ref.get('meta') or {}).get('display_name') or ('我的录音 ' + ref['reference_id'])

    def list_references(self, owner: str, voice_id: str) -> list[ReferenceOut]:
        voice = self.catalog.get_voice(voice_id)
        refs: list[ReferenceOut] = []
        for ref in self.repository.list_uploaded_references(owner, voice_id):
            refs.append(
                ReferenceOut(
                    reference_id=ref['reference_id'],
                    name=self._uploaded_display_name(ref),
                    type='uploaded',
                    speaker_id=ref.get('speaker_id'),
                    prompt_text=ref.get('prompt_text'),
                    prompt_lang=ref.get('prompt_lang'),
                    preview_url=f'/api/ref-audios/{ref["reference_id"]}/audio',
                    duration_ms=(ref.get('meta') or {}).get('duration_ms'),
                    created_at=ref.get('created_at'),
                )
            )
        for ref_id, ref in voice.get('references', {}).items():
            refs.append(
                ReferenceOut(
                    reference_id=ref_id,
                    name=ref.get('name', ref_id),
                    type=ref.get('type', 'preset'),
                    speaker_id=ref.get('speaker_id'),
                    prompt_text=ref.get('prompt_text'),
                    prompt_lang=ref.get('prompt_lang'),
                    voice_prompt=ref.get('voice_prompt'),
                )
            )
        return refs

    def create_uploaded_reference(
        self,
        owner: str,
        *,
        voice_id: str,
        audio_path: str,
        prompt_text: str,
        prompt_lang: str,
        original_filename: str | None,
        duration_ms: int,
    ) -> UploadReferenceOut:
        voice = self.catalog.get_voice(voice_id)
        if not voice.get('supports_user_reference', False):
            raise ValueError('Selected voice does not support uploaded reference')
        ref_id = self.repository.create_uploaded_reference(
            owner=owner,
            voice_id=voice_id,
            speaker_id=None,
            audio_path=audio_path,
            prompt_text=prompt_text,
            prompt_lang=prompt_lang,
            meta={
                'original_filename': original_filename,
                'duration_ms': duration_ms,
                'display_name': '我的录音',
            },
        )
        return UploadReferenceOut(
            reference_id=ref_id,
            name='我的录音',
            prompt_text=prompt_text,
            prompt_lang=prompt_lang,
            duration_ms=duration_ms,
        )

    def get_uploaded_audio_path(self, owner: str, reference_id: str) -> str:
        ref = self.repository.get_uploaded_reference(owner, reference_id)
        if not ref or not ref.get('audio_path'):
            raise KeyError('uploaded reference not found')
        return ref['audio_path']

    def update_uploaded_reference(self, owner: str, reference_id: str, req: UpdateUploadedReferenceIn) -> ReferenceOut:
        ref = self.repository.update_uploaded_reference(
            owner,
            reference_id,
            prompt_text=req.prompt_text,
            prompt_lang=req.prompt_lang,
            display_name=req.name.strip(),
        )
        if not ref:
            raise KeyError('uploaded reference not found')
        return ReferenceOut(
            reference_id=ref['reference_id'],
            name=self._uploaded_display_name(ref),
            type='uploaded',
            speaker_id=ref.get('speaker_id'),
            prompt_text=ref.get('prompt_text'),
            prompt_lang=ref.get('prompt_lang'),
            preview_url=f'/api/ref-audios/{ref["reference_id"]}/audio',
            duration_ms=(ref.get('meta') or {}).get('duration_ms'),
            created_at=ref.get('created_at'),
        )

    def delete_uploaded_reference(self, owner: str, reference_id: str) -> dict[str, str | bool]:
        ref = self.repository.delete_uploaded_reference(owner, reference_id)
        if not ref:
            raise KeyError('uploaded reference not found')
        audio_path = ref.get('audio_path')
        if audio_path:
            Path(audio_path).unlink(missing_ok=True)
        return {'ok': True, 'reference_id': reference_id}


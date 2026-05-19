from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass
class VoiceCatalog:
    raw: dict[str, Any]

    @classmethod
    def load(cls, path: str) -> 'VoiceCatalog':
        data = yaml.safe_load(Path(path).read_text(encoding='utf-8'))
        if not data or 'voices' not in data:
            raise ValueError('Invalid voices config: missing voices')
        return cls(data)

    @property
    def voices(self) -> dict[str, Any]:
        return self.raw.get('voices', {})

    @property
    def cold_pools(self) -> dict[str, Any]:
        return self.raw.get('cold_pools', {})

    @property
    def settings(self) -> dict[str, Any]:
        return self.raw.get('settings', {})

    def get_voice(self, voice_id: str) -> dict[str, Any]:
        voice = self.voices.get(voice_id)
        if not voice:
            raise KeyError(f'Voice not found: {voice_id}')
        if voice.get('enabled', True) is False:
            raise KeyError(
                f'Voice is disabled: {voice_id}. Configure real endpoint/weights and set enabled=true first.'
            )
        return voice

    def find_reference(self, voice_id: str, reference_id: str | None) -> tuple[str, dict[str, Any]]:
        voice = self.get_voice(voice_id)
        refs = voice.get('references', {})
        if not reference_id:
            reference_id = voice.get('default_reference_id')
        if not reference_id or reference_id not in refs:
            raise KeyError(f'Reference not found: {reference_id}')
        return reference_id, refs[reference_id]

    def find_speaker(self, voice_id: str, speaker_id: str | None) -> tuple[str | None, dict[str, Any] | None]:
        voice = self.get_voice(voice_id)
        speakers = voice.get('speakers', {})
        if not speaker_id:
            return None, None
        if speaker_id not in speakers:
            raise KeyError(f'Speaker not found: {speaker_id}')
        return speaker_id, speakers[speaker_id]

    def find_speaker_for_reference(self, voice_id: str, reference: dict[str, Any]) -> tuple[str | None, dict[str, Any] | None]:
        voice = self.get_voice(voice_id)
        speaker_id = reference.get('speaker_id') or voice.get('default_speaker_id')
        return self.find_speaker(voice_id, speaker_id)


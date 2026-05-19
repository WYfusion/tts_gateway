from __future__ import annotations

from app.schemas import SpeakerOut, VoiceOut
from .catalog import VoiceCatalog


class VoiceQueryService:
    def __init__(self, catalog: VoiceCatalog):
        self.catalog = catalog

    @staticmethod
    def _supports_zero_shot(voice: dict) -> bool:
        if 'supports_zero_shot' in voice:
            return bool(voice.get('supports_zero_shot'))
        return bool(voice.get('supports_user_reference') or voice.get('default_reference_id'))

    def list_voices(self) -> list[VoiceOut]:
        outs: list[VoiceOut] = []
        for voice_id, voice in self.catalog.voices.items():
            if voice.get('enabled', True) is False:
                continue
            speakers = [
                SpeakerOut(
                    speaker_id=sp_id,
                    name=sp.get('name', sp_id),
                    default_reference_id=sp.get('default_reference_id'),
                )
                for sp_id, sp in voice.get('speakers', {}).items()
            ]
            outs.append(
                VoiceOut(
                    voice_id=voice_id,
                    name=voice.get('name', voice_id),
                    description=voice.get('description'),
                    backend=voice.get('backend', 'unknown'),
                    languages=voice.get('languages', []),
                    supports_user_reference=bool(voice.get('supports_user_reference', False)),
                    supports_aux_reference=bool(voice.get('supports_aux_reference', False)),
                    supports_streaming=bool(voice.get('supports_streaming', False)),
                    supports_voice_design=bool(voice.get('supports_voice_design', False)),
                    supports_zero_shot=self._supports_zero_shot(voice),
                    supports_cross_lingual=bool(voice.get('supports_cross_lingual', False)),
                    supports_instruction_control=bool(voice.get('supports_instruction_control', False)),
                    default_speaker_id=voice.get('default_speaker_id'),
                    default_reference_id=voice.get('default_reference_id'),
                    speakers=speakers,
                )
            )
        return outs

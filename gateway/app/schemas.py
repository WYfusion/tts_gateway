from typing import Any, Literal

from pydantic import BaseModel, Field

class SpeakerOut(BaseModel):
    speaker_id: str
    name: str
    default_reference_id: str | None = None

class VoiceOut(BaseModel):
    voice_id: str
    name: str
    description: str | None = None
    backend: str
    languages: list[str] = []
    supports_user_reference: bool = False
    supports_aux_reference: bool = False
    supports_streaming: bool = False
    supports_voice_design: bool = False
    supports_zero_shot: bool = False
    supports_cross_lingual: bool = False
    supports_instruction_control: bool = False
    default_speaker_id: str | None = None
    default_reference_id: str | None = None
    speakers: list[SpeakerOut] = []

class ReferenceOut(BaseModel):
    reference_id: str
    name: str
    type: str
    speaker_id: str | None = None
    prompt_text: str | None = None
    prompt_lang: str | None = None
    preview_url: str | None = None
    voice_prompt: str | None = None
    duration_ms: int | None = None
    created_at: int | None = None

class TTSRequest(BaseModel):
    voice_id: str
    text: str = Field(min_length=1)
    text_lang: str = 'zh'
    speaker_id: str | None = None
    reference_id: str | None = None
    prefer_uploaded_reference: bool = True
    aux_reference_ids: list[str] = []
    format: Literal['wav', 'aac', 'ogg', 'raw'] = 'aac'
    streaming: bool = False
    speed: float = Field(default=1.0, ge=0.5, le=2.0)
    seed: int = -1
    synthesis_mode: Literal['zero_shot', 'cross_lingual', 'instruction_control'] = 'zero_shot'
    # Qwen3-TTS / CosyVoice 等可使用的高级字段，默认不暴露给用户也可以。
    voice_prompt: str | None = None
    extra: dict[str, Any] = {}

class TTSJobOut(BaseModel):
    job_id: str
    status: Literal['queued', 'running', 'done', 'failed']
    audio_url: str | None = None
    error: str | None = None

class UploadReferenceOut(BaseModel):
    reference_id: str
    type: str = 'uploaded'
    status: str = 'ready'
    name: str | None = None
    prompt_text: str
    prompt_lang: str
    duration_ms: int | None = None


class UpdateUploadedReferenceIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    prompt_text: str = Field(min_length=1, max_length=400)
    prompt_lang: str = 'zh'

from pathlib import Path

from .container import repository

DB_PATH = Path(repository.db_path)


def init_db() -> None:
    repository.init_db()


def create_uploaded_reference(owner: str, voice_id: str, speaker_id: str | None, audio_path: str, prompt_text: str, prompt_lang: str, meta: dict) -> str:
    return repository.create_uploaded_reference(owner, voice_id, speaker_id, audio_path, prompt_text, prompt_lang, meta)


def get_uploaded_reference(owner: str, reference_id: str) -> dict | None:
    return repository.get_uploaded_reference(owner, reference_id)


def list_uploaded_references(owner: str, voice_id: str, speaker_id: str | None = None) -> list[dict]:
    return repository.list_uploaded_references(owner, voice_id, speaker_id)


def get_latest_uploaded_reference(owner: str, voice_id: str, speaker_id: str | None = None) -> dict | None:
    return repository.get_latest_uploaded_reference(owner, voice_id, speaker_id)


def update_uploaded_reference(owner: str, reference_id: str, *, prompt_text: str, prompt_lang: str, display_name: str) -> dict | None:
    return repository.update_uploaded_reference(
        owner,
        reference_id,
        prompt_text=prompt_text,
        prompt_lang=prompt_lang,
        display_name=display_name,
    )


def delete_uploaded_reference(owner: str, reference_id: str) -> dict | None:
    return repository.delete_uploaded_reference(owner, reference_id)


def create_job(owner: str, meta: dict) -> str:
    return repository.create_job(owner, meta)


def update_job(job_id: str, status: str, audio_path: str | None = None, error: str | None = None) -> None:
    repository.update_job(job_id, status, audio_path, error)


def get_job(owner: str, job_id: str) -> dict | None:
    return repository.get_job(owner, job_id)

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from app.audio_utils import save_and_normalize_upload
from app.container import reference_library
from app.schemas import ReferenceOut, UpdateUploadedReferenceIn, UploadReferenceOut
from app.security import require_token

router = APIRouter()


@router.get('/api/references')
async def list_references(voice_id: str, speaker_id: str | None = None, owner: str = Depends(require_token)):
    del speaker_id
    try:
        return {'references': reference_library.list_references(owner, voice_id)}
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post('/api/ref-audios/upload', response_model=UploadReferenceOut)
async def upload_reference(
    voice_id: str = Form(...),
    speaker_id: str | None = Form(default=None),
    prompt_text: str = Form(...),
    prompt_lang: str = Form(default='zh'),
    consent: bool = Form(default=False),
    audio_file: UploadFile = File(...),
    owner: str = Depends(require_token),
):
    del speaker_id
    if not consent:
        raise HTTPException(status_code=400, detail='consent=true is required')
    normalized_path, duration_ms = await save_and_normalize_upload(audio_file, owner)
    try:
        return reference_library.create_uploaded_reference(
            owner,
            voice_id=voice_id,
            audio_path=normalized_path,
            prompt_text=prompt_text,
            prompt_lang=prompt_lang,
            original_filename=audio_file.filename,
            duration_ms=duration_ms,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get('/api/ref-audios/{reference_id}/audio')
async def get_uploaded_reference_audio(reference_id: str, owner: str = Depends(require_token)):
    try:
        audio_path = reference_library.get_uploaded_audio_path(owner, reference_id)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return FileResponse(audio_path, media_type='audio/wav')


@router.patch('/api/ref-audios/{reference_id}', response_model=ReferenceOut)
async def update_uploaded_reference(reference_id: str, req: UpdateUploadedReferenceIn, owner: str = Depends(require_token)):
    try:
        return reference_library.update_uploaded_reference(owner, reference_id, req)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete('/api/ref-audios/{reference_id}')
async def delete_uploaded_reference(reference_id: str, owner: str = Depends(require_token)):
    try:
        return reference_library.delete_uploaded_reference(owner, reference_id)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))


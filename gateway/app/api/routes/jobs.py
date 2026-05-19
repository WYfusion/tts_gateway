import asyncio
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from app.container import repository, synthesis_service
from app.schemas import TTSJobOut, TTSRequest
from app.security import require_token
from app.settings import settings

router = APIRouter()


@router.post('/api/jobs', response_model=TTSJobOut)
async def create_tts_job(req: TTSRequest, owner: str = Depends(require_token)):
    job_id = repository.create_job(owner, req.model_dump())
    asyncio.create_task(_run_job(owner, job_id, req))
    return TTSJobOut(job_id=job_id, status='queued')


async def _run_job(owner: str, job_id: str, req: TTSRequest):
    repository.update_job(job_id, 'running')
    try:
        audio, media_type = await synthesis_service.synthesize(owner, req)
        del media_type
        suffix = req.format or settings.default_audio_format
        out_dir = settings.resolve_path(settings.output_dir) / owner
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / f'{job_id}.{suffix}'
        out_path.write_bytes(audio)
        repository.update_job(job_id, 'done', str(out_path))
    except Exception as e:
        repository.update_job(job_id, 'failed', error=str(e))


@router.get('/api/jobs/{job_id}', response_model=TTSJobOut)
async def get_job(job_id: str, owner: str = Depends(require_token)):
    job = repository.get_job(owner, job_id)
    if not job:
        raise HTTPException(status_code=404, detail='job not found')
    audio_url = None
    if job['status'] == 'done':
        audio_url = f'{settings.public_base_url}/api/audio/{job_id}'
    return TTSJobOut(job_id=job_id, status=job['status'], audio_url=audio_url, error=job['error'])


@router.get('/api/audio/{job_id}')
async def get_audio(job_id: str, owner: str = Depends(require_token)):
    job = repository.get_job(owner, job_id)
    if not job or not job.get('audio_path'):
        raise HTTPException(status_code=404, detail='audio not found')
    return FileResponse(job['audio_path'])

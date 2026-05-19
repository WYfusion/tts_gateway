from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.routes.health import health, router as health_router
from .api.routes.jobs import create_tts_job, get_audio, get_job, router as jobs_router
from .api.routes.references import (
    delete_uploaded_reference,
    get_uploaded_reference_audio,
    list_references,
    router as references_router,
    update_uploaded_reference,
    upload_reference,
)
from .api.routes.synthesis import router as synthesis_router, tts
from .api.routes.voices import list_voices, router as voices_router
from .container import catalog as registry
from .container import repository as storage_repository
from .container import synthesis_service as synth_router
from .schemas import TTSRequest, UpdateUploadedReferenceIn
from .settings import settings

app = FastAPI(title=settings.app_name)
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'] if settings.app_env == 'dev' else [],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)
app.include_router(health_router)
app.include_router(voices_router)
app.include_router(references_router)
app.include_router(synthesis_router)
app.include_router(jobs_router)


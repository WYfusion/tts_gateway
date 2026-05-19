from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response

from app.container import synthesis_service
from app.schemas import TTSRequest
from app.security import require_token
from app.settings import settings

router = APIRouter()


@router.post('/api/tts')
async def tts(req: TTSRequest, owner: str = Depends(require_token)):
    if len(req.text) > settings.max_text_chars:
        raise HTTPException(status_code=400, detail=f'text too long, max {settings.max_text_chars}')
    audio, media_type = await synthesis_service.synthesize(owner, req)
    return Response(content=audio, media_type=media_type)


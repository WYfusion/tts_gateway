from fastapi import APIRouter, Depends

from app.container import voice_queries
from app.security import require_token

router = APIRouter()


@router.get('/api/voices')
async def list_voices(owner: str = Depends(require_token)):
    return {'voices': voice_queries.list_voices()}


from fastapi import APIRouter

from app.settings import settings

router = APIRouter()


@router.get('/api/health')
async def health():
    return {'ok': True, 'app': settings.app_name}


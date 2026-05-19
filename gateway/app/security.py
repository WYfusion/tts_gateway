from fastapi import Header, HTTPException, status
from .settings import settings

async def require_token(authorization: str | None = Header(default=None)) -> str:
    """极简 Bearer token 鉴权。生产环境可替换为 JWT、OAuth 或自己的登录态。"""
    if settings.app_env == 'dev' and settings.api_token == 'change-me-dev-token':
        return 'dev-user'
    if not authorization or not authorization.startswith('Bearer '):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Missing bearer token')
    token = authorization.removeprefix('Bearer ').strip()
    if token != settings.api_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid token')
    return 'default-user'

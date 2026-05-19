from __future__ import annotations

from .domain.catalog import VoiceCatalog
from .domain.reference_library import ReferenceLibraryService
from .domain.synthesis_service import SynthesisService
from .domain.voice_queries import VoiceQueryService
from .infrastructure.sqlite_gateway_repository import SqliteGatewayRepository
from .settings import settings


settings.ensure_dirs()
repository = SqliteGatewayRepository.from_settings(settings)
repository.init_db()
catalog = VoiceCatalog.load(str(settings.resolve_path(settings.voice_config)))
voice_queries = VoiceQueryService(catalog)
reference_library = ReferenceLibraryService(catalog, repository)
synthesis_service = SynthesisService(catalog, repository)

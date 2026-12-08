from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from reqai.api.errors import install_error_handlers
from reqai.api.v1.router import router as v1_router
from reqai.api.v1.routes.health import router as health_router
from reqai.application.ports.llm_provider import LLMGenerationConfig
from reqai.infrastructure.database import make_engine, make_session_factory
from reqai.infrastructure.llm.factory import build_analysis_llm_provider
from reqai.infrastructure.settings import Settings, get_settings
from reqai.infrastructure.supabase_jwt import SupabaseJwtVerifier


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or get_settings()
    llm_provider = build_analysis_llm_provider(config)
    engine = make_engine(config.database_url)
    session_factory = make_session_factory(engine)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            try:
                await llm_provider.aclose()
            finally:
                engine.dispose()

    app = FastAPI(title="ReqAI API", version="0.1.0", lifespan=lifespan)
    app.state.settings = config
    app.state.engine = engine
    app.state.session_factory = session_factory
    app.state.jwt_verifier = SupabaseJwtVerifier(config)
    app.state.analysis_llm_provider = llm_provider
    app.state.llm_provider = llm_provider
    app.state.llm_generation_config = LLMGenerationConfig(
        max_output_tokens=config.max_output_tokens,
        timeout_seconds=config.analysis_timeout_seconds,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-Request-ID"],
    )
    install_error_handlers(app)
    app.include_router(health_router)
    app.include_router(v1_router, prefix="/v1")
    return app


app = create_app()


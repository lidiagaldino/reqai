from fastapi import APIRouter

from reqai.api.v1.routes.analyses import router as analyses_router
from reqai.api.v1.routes.health import router as health_router
from reqai.api.v1.routes.me import router as me_router
from reqai.api.v1.routes.projects import router as projects_router
from reqai.api.v1.routes.requirements import router as requirements_router
from reqai.api.v1.routes.workspaces import router as workspaces_router

router = APIRouter()
router.include_router(health_router, tags=["health"])
router.include_router(me_router, tags=["identity"])
router.include_router(workspaces_router)
router.include_router(projects_router)
router.include_router(requirements_router)
router.include_router(analyses_router)


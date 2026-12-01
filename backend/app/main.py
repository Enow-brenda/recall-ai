from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

import app.core.models_registry  # noqa: F401  (registers every table model)
from app.core.config import API_PREFIX, settings
from app.core.dto.api_response_dto import ApiResponseDto
from app.core.exception_handlers import registerExceptionHandlers
from app.core.frontend import FrontendServer
from app.core.logging import setupLogging
from app.modules.accounts.routes.accounts_routes import accountsRouter
from app.modules.auth.routes.auth_routes import authRouter
from app.modules.chat.routes.chat_routes import chatRouter
from app.modules.chat.routes.conversation_routes import conversationsRouter
from app.modules.support.routes.support_routes import supportRouter
from app.modules.users.routes.user_routes import usersRouter

TAGS_METADATA = [
    {"name": "Users", "description": "The signed-in user's profile, stats and account deletion"},
    {"name": "Auth", "description": "Google sign-in and sessions"},
    {"name": "Accounts", "description": "Connected inboxes and providers"},
    {"name": "Conversations", "description": "Conversation listing, creation and history"},
    {"name": "Chat", "description": "Send a question and get a cited answer"},
    {"name": "Support", "description": "Contact form"},
]

MODULE_ROUTERS = [usersRouter, authRouter, accountsRouter, conversationsRouter, chatRouter, supportRouter]


def createApp() -> FastAPI:
    setupLogging()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        openapi_tags=TAGS_METADATA,
        docs_url=f"{API_PREFIX}/docs",
        redoc_url=None,
        swagger_ui_oauth2_redirect_url=f"{API_PREFIX}/docs/oauth2-redirect",
        openapi_url=f"{API_PREFIX}/openapi.json",
    )

    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    registerExceptionHandlers(app)

    api = APIRouter(prefix=API_PREFIX)

    @api.get("/health", tags=["Health"])
    def health():
        return ApiResponseDto.ok({"app": settings.app_name, "environment": settings.environment})

    for router in MODULE_ROUTERS:
        api.include_router(router)
    app.include_router(api)

    # Last, so the catch-all page route never shadows an API route.
    FrontendServer(settings.frontend_dist).mount(app)
    return app


app = createApp()

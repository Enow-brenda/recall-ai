from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

import app.core.modelsRegistry  # noqa: F401  (registers every table model)
from app.core.config import API_PREFIX, settings
from app.core.dto.apiResponseDto import ApiResponseDto
from app.core.exceptionHandlers import registerExceptionHandlers
from app.core.webServer import WebServer
from app.core.logging import setupLogging
from app.modules.accounts.routes.accountsRoutes import accountsRouter
from app.modules.admin.routes.adminRoutes import adminRouter
from app.modules.auth.routes.authRoutes import authRouter
from app.modules.chat.routes.chatRoutes import chatRouter
from app.modules.chat.routes.conversationRoutes import conversationsRouter
from app.modules.mail.routes.emailRoutes import emailsRouter
from app.modules.mail.routes.gmailPushRoutes import gmailPushRouter
from app.modules.mail.routes.subscriptionRoutes import subscriptionsRouter
from app.modules.push.routes.pushRoutes import pushRouter
from app.modules.support.routes.supportRoutes import supportRouter
from app.modules.telegram.routes.telegramRoutes import telegramRouter
from app.modules.testers.routes.testerRoutes import testersRouter
from app.modules.users.routes.userRoutes import usersRouter

TAGS_METADATA = [
    {"name": "Users", "description": "The signed-in user's profile, stats and account deletion"},
    {"name": "Auth", "description": "Google sign-in and sessions"},
    {"name": "Accounts", "description": "Connected inboxes and providers"},
    {"name": "Conversations", "description": "Conversation listing, creation and history"},
    {"name": "Chat", "description": "Send a question and get a cited answer"},
    {"name": "Support", "description": "Contact form"},
    {"name": "Mail", "description": "Read a stored email; Gmail push notifications (called by Google Pub/Sub)"},
    {"name": "Subscriptions", "description": "Mailing lists in the inbox and one-click unsubscribe"},
    {"name": "Telegram", "description": "Link a Telegram chat: ask questions there and get important-mail alerts"},
    {"name": "Push notifications", "description": "Web push on the user's browsers and installed apps"},
    {"name": "Test team", "description": "Ask to join the test team (public)"},
    {"name": "Admin", "description": "Usage counts and test-team requests; admins (ADMIN_EMAILS) only"},
]

MODULE_ROUTERS = [
    usersRouter,
    authRouter,
    accountsRouter,
    conversationsRouter,
    chatRouter,
    supportRouter,
    gmailPushRouter,
    subscriptionsRouter,
    emailsRouter,
    telegramRouter,
    pushRouter,
    testersRouter,
    adminRouter,
]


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

    # Last, so the catch-all web route never shadows an API route.
    WebServer(settings.web_dist).mount(app)
    return app


app = createApp()

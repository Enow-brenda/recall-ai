from fastapi import APIRouter, BackgroundTasks, Depends, Header
from sqlalchemy.orm import Session

from app.core.database import getSession
from app.modules.auth.dependencies import getCurrentUser
from app.modules.telegram.controllers.telegramController import TelegramController
from app.modules.telegram.dto.telegramDto import TelegramSettingsDto, TelegramUpdateDto
from app.modules.users.models.user import User

telegramRouter = APIRouter(prefix="/telegram", tags=["Telegram"])


@telegramRouter.get("")
def getStatus(user: User = Depends(getCurrentUser), session: Session = Depends(getSession)):
    """Whether Telegram is available on this server and linked for this user."""
    return TelegramController(session).status(user)


@telegramRouter.post("/connect")
def connect(user: User = Depends(getCurrentUser), session: Session = Depends(getSession)):
    """A one-time t.me link; opening it in Telegram links that chat."""
    return TelegramController(session).connect(user)


@telegramRouter.get("/senders")
def listSenderSuggestions(user: User = Depends(getCurrentUser), session: Session = Depends(getSession)):
    """People who write to the user most, to pick important people from."""
    return TelegramController(session).senderSuggestions(user)


@telegramRouter.patch("")
def updateSettings(
    request: TelegramSettingsDto, user: User = Depends(getCurrentUser), session: Session = Depends(getSession)
):
    return TelegramController(session).updateSettings(user, request)


@telegramRouter.delete("")
def disconnect(user: User = Depends(getCurrentUser), session: Session = Depends(getSession)):
    return TelegramController(session).disconnect(user)


@telegramRouter.post("/webhook")
def receiveUpdate(
    update: TelegramUpdateDto,
    background: BackgroundTasks,
    secret: str | None = Header(default=None, alias="X-Telegram-Bot-Api-Secret-Token"),
    session: Session = Depends(getSession),
):
    """Called by Telegram for every message sent to the bot."""
    return TelegramController(session).receive(update, secret, background)

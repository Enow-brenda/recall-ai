from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.database import getSession
from app.core.exceptions import AuthenticationError
from app.modules.auth.services.session_service import SessionService
from app.modules.users.models.user import User
from app.modules.users.repositories.user_repository import UserRepository
from app.modules.users.services.usage_service import UsageService


def getCurrentUser(request: Request, session: Session = Depends(getSession)) -> User:
    """Route dependency: the signed-in user, or 401."""
    userId = SessionService().readUserId(request)
    user = UserRepository(session).findById(userId)
    if user is None:
        raise AuthenticationError()
    return user


def getOptionalUser(request: Request, session: Session) -> User | None:
    """The signed-in user, or None when nobody is signed in."""
    try:
        return getCurrentUser(request, session)
    except AuthenticationError:
        return None


def requireQuota(user: User = Depends(getCurrentUser), session: Session = Depends(getSession)) -> User:
    """Route dependency: the signed-in user, if they still have questions left today."""
    UsageService(session).ensureQuotaLeft(user)
    return user

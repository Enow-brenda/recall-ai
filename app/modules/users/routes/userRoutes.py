from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import getSession
from app.modules.auth.dependencies import getCurrentUser
from app.modules.users.controllers.userController import UserController
from app.modules.users.dto.deleteAccountDto import DeleteAccountDto
from app.modules.users.models.user import User

usersRouter = APIRouter(prefix="/users", tags=["Users"])


@usersRouter.get("/me")
def getProfile(user: User = Depends(getCurrentUser), session: Session = Depends(getSession)):
    return UserController(session).getProfile(user)


@usersRouter.get("/me/stats")
def getStats(user: User = Depends(getCurrentUser), session: Session = Depends(getSession)):
    return UserController(session).getStats(user)


@usersRouter.delete("/me")
def deleteAccount(request: DeleteAccountDto, user: User = Depends(getCurrentUser), session: Session = Depends(getSession)):
    return UserController(session).deleteAccount(user, request)

from fastapi import APIRouter, BackgroundTasks, Depends, Request
from sqlalchemy.orm import Session

from app.core.database import getSession
from app.modules.auth.controllers.auth_controller import AuthController
from app.modules.auth.dependencies import getCurrentUser
from app.modules.users.models.user import User

authRouter = APIRouter(prefix="/auth", tags=["Auth"])


@authRouter.get("/login")
def login():
    return AuthController().login()


@authRouter.get("/callback")
def callback(
    request: Request,
    code: str,
    state: str,
    backgroundTasks: BackgroundTasks,
    session: Session = Depends(getSession),
):
    return AuthController(session).callback(request, code, state, backgroundTasks)


@authRouter.post("/logout")
def logout():
    return AuthController().logout()


@authRouter.get("/me")
def me(user: User = Depends(getCurrentUser)):
    return AuthController().me(user)

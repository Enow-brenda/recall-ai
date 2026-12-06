import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import getSession
from app.modules.accounts.controllers.accountsController import AccountsController
from app.modules.accounts.dto.accountDto import ConnectProviderDto, ExtendSyncDto
from app.modules.auth.dependencies import getCurrentUser
from app.modules.users.models.user import User

accountsRouter = APIRouter(prefix="/accounts", tags=["Accounts"])


@accountsRouter.post("/connect")
def connectAccount(
    request: ConnectProviderDto,
    user: User = Depends(getCurrentUser),
    session: Session = Depends(getSession),
):
    return AccountsController(session).connect(request)


@accountsRouter.get("")
def listAccounts(user: User = Depends(getCurrentUser), session: Session = Depends(getSession)):
    return AccountsController(session).listAccounts(user)


@accountsRouter.get("/providers")
def listProviders(user: User = Depends(getCurrentUser), session: Session = Depends(getSession)):
    return AccountsController(session).listProviders()


@accountsRouter.post("/extend-sync")
def extendSync(
    request: ExtendSyncDto,
    user: User = Depends(getCurrentUser),
    session: Session = Depends(getSession),
):
    return AccountsController(session).extendSync(request, user)


@accountsRouter.post("/{accountId}/sync")
def syncAccount(
    accountId: uuid.UUID,
    user: User = Depends(getCurrentUser),
    session: Session = Depends(getSession),
):
    return AccountsController(session).sync(accountId, user)


@accountsRouter.patch("/{accountId}/toggle")
def toggleAccount(
    accountId: uuid.UUID,
    user: User = Depends(getCurrentUser),
    session: Session = Depends(getSession),
):
    return AccountsController(session).toggle(accountId, user)

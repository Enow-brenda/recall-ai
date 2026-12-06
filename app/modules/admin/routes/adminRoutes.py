import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import getSession
from app.modules.admin.controllers.adminController import AdminController
from app.modules.auth.dependencies import requireAdmin
from app.modules.testers.dto.testerRequestDto import AcceptTesterDto

# Every route needs an admin (an email listed in ADMIN_EMAILS).
adminRouter = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[Depends(requireAdmin)])


@adminRouter.get("/stats")
def getStats(session: Session = Depends(getSession)):
    """Users, questions and AI tokens: counts only, never content."""
    return AdminController(session).overview()


@adminRouter.get("/testers")
def listTesterRequests(session: Session = Depends(getSession)):
    return AdminController(session).testerRequests()


@adminRouter.post("/testers/{requestId}/accept")
def acceptTester(requestId: uuid.UUID, request: AcceptTesterDto | None = None, session: Session = Depends(getSession)):
    """Accepts the request and emails the person (again, if called twice)."""
    return AdminController(session).acceptTester(requestId, request or AcceptTesterDto())


@adminRouter.post("/testers/{requestId}/decline")
def declineTester(requestId: uuid.UUID, session: Session = Depends(getSession)):
    return AdminController(session).declineTester(requestId)

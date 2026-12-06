from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.database import getSession
from app.modules.testers.controllers.testerController import TesterController
from app.modules.testers.dto.testerRequestDto import JoinTestTeamDto

testersRouter = APIRouter(prefix="/testers", tags=["Test team"])


@testersRouter.post("")
def joinTestTeam(request: JoinTestTeamDto, httpRequest: Request, session: Session = Depends(getSession)):
    """Public: ask to join the test team. Admins decide in the admin panel."""
    return TesterController(session).join(request, httpRequest)

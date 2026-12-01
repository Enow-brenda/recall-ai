from fastapi import APIRouter, Request

from app.modules.support.controllers.supportController import SupportController
from app.modules.support.dto.supportRequestDto import SupportRequestDto

supportRouter = APIRouter(tags=["Support"])


@supportRouter.post("/support")
def sendSupportMessage(request: SupportRequestDto, httpRequest: Request):
    return SupportController().send(request, httpRequest)

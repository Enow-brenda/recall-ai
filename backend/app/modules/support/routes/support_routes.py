from fastapi import APIRouter, Request

from app.modules.support.controllers.support_controller import SupportController
from app.modules.support.dto.support_request_dto import SupportRequestDto

supportRouter = APIRouter(tags=["Support"])


@supportRouter.post("/support")
def sendSupportMessage(request: SupportRequestDto, httpRequest: Request):
    return SupportController().send(request, httpRequest)

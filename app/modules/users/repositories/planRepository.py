from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.users.models.plan import Plan


class PlanRepository:
    def __init__(self, session: Session):
        self.session = session

    def findByName(self, name: str) -> Plan | None:
        return self.session.scalars(select(Plan).where(Plan.name == name)).first()

    def save(self, plan: Plan) -> Plan:
        self.session.add(plan)
        return plan

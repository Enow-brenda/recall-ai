from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.accounts.models.provider import Provider, ProviderKey


class ProviderRepository:
    def __init__(self, session: Session):
        self.session = session

    def findByKey(self, key: ProviderKey | str) -> Provider | None:
        value = key.value if isinstance(key, ProviderKey) else key
        return self.session.scalars(select(Provider).where(Provider.key == value)).first()

    def listAll(self) -> list[Provider]:
        return list(self.session.scalars(select(Provider).order_by(Provider.display_name)))

    def save(self, provider: Provider) -> Provider:
        self.session.add(provider)
        return provider

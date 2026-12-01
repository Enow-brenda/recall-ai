"""Creates or updates the providers and plans Recall needs. Safe to re-run.

Run from backend/: python scripts/seed_providers.py
"""
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import app.core.models_registry  # noqa: E402,F401
from app.core.database import database  # noqa: E402
from app.modules.accounts.models.provider import AuthType, Provider, ProviderKey  # noqa: E402
from app.modules.accounts.repositories.provider_repository import ProviderRepository  # noqa: E402
from app.modules.users.models.plan import FREE_PLAN_NAME, PRO_PLAN_NAME, UNLIMITED_QUERIES, Plan  # noqa: E402
from app.modules.users.repositories.plan_repository import PlanRepository  # noqa: E402


@dataclass
class ProviderSeed:
    key: ProviderKey
    displayName: str
    authType: AuthType
    isActive: bool


@dataclass
class PlanSeed:
    name: str
    price: Decimal
    maxDailyQueries: int
    memoryLimitGb: Decimal


PROVIDERS = [
    ProviderSeed(ProviderKey.GMAIL, "Gmail", AuthType.OAUTH, True),
    ProviderSeed(ProviderKey.WHATSAPP, "WhatsApp", AuthType.PHONE_VERIFICATION, False),
    ProviderSeed(ProviderKey.SLACK, "Slack", AuthType.OAUTH, False),
    ProviderSeed(ProviderKey.SMS, "SMS", AuthType.PHONE_VERIFICATION, False),
]

PLANS = [
    PlanSeed(FREE_PLAN_NAME, Decimal("0.00"), 25, Decimal("0.5")),
    PlanSeed(PRO_PLAN_NAME, Decimal("9.99"), UNLIMITED_QUERIES, Decimal("50")),
]


def seedProviders(repository: ProviderRepository) -> None:
    for seed in PROVIDERS:
        provider = repository.findByKey(seed.key) or Provider(key=seed.key.value)
        provider.display_name = seed.displayName
        provider.auth_type = seed.authType
        if seed.isActive and not provider.is_active:
            provider.activated_at = datetime.now(timezone.utc)
        provider.is_active = seed.isActive
        repository.save(provider)


def seedPlans(repository: PlanRepository) -> None:
    for seed in PLANS:
        plan = repository.findByName(seed.name) or Plan(name=seed.name, price=seed.price)
        plan.max_daily_queries = seed.maxDailyQueries
        plan.memory_limit_gb = seed.memoryLimitGb
        repository.save(plan)


def main() -> None:
    with database.sessionScope() as session:
        seedProviders(ProviderRepository(session))
        seedPlans(PlanRepository(session))
    print(f"Seeded {len(PROVIDERS)} providers and {len(PLANS)} plans")


if __name__ == "__main__":
    main()

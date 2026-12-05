import enum

from app.modules.mail.models.email import Email


class AlertCategory(str, enum.Enum):
    """Kinds of new mail a user can choose to be alerted about on Telegram."""

    IMPORTANT = "important"  # Gmail's Important label, minus newsletters and the non-Primary tabs
    PERSONAL = "personal"  # the Primary tab: no other Gmail tab, not a mailing list
    UPDATES = "updates"  # receipts, bills, confirmations, statements
    SOCIAL = "social"
    PROMOTIONS = "promotions"
    FORUMS = "forums"
    NEWSLETTERS = "newsletters"  # anything sent through a mailing list


DEFAULT_ALERT_CATEGORIES = [AlertCategory.IMPORTANT.value]

IMPORTANT_LABEL = "IMPORTANT"
TAB_LABELS = {
    AlertCategory.UPDATES: "CATEGORY_UPDATES",
    AlertCategory.SOCIAL: "CATEGORY_SOCIAL",
    AlertCategory.PROMOTIONS: "CATEGORY_PROMOTIONS",
    AlertCategory.FORUMS: "CATEGORY_FORUMS",
}
NON_PRIMARY_TABS = set(TAB_LABELS.values())


def isMailingList(email: Email) -> bool:
    return bool(email.list_unsubscribe or email.list_id)


def emailMatches(email: Email, category: AlertCategory) -> bool:
    labels = set(email.label_ids or [])
    if category == AlertCategory.IMPORTANT:
        return IMPORTANT_LABEL in labels and not labels & NON_PRIMARY_TABS and not isMailingList(email)
    if category == AlertCategory.PERSONAL:
        return not labels & NON_PRIMARY_TABS and not isMailingList(email)
    if category == AlertCategory.NEWSLETTERS:
        return isMailingList(email)
    return TAB_LABELS[category] in labels


def parseCategories(values: list | None) -> list[AlertCategory]:
    """Stored values to categories; unknown ones are ignored."""
    known = {category.value: category for category in AlertCategory}
    return [known[value] for value in (values or []) if value in known]

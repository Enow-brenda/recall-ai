"""People and topics a user marks as important, on top of the mail categories."""

import re
from email.utils import parseaddr

from app.modules.mail.models.email import Email

MAX_IMPORTANT_SENDERS = 50
MAX_IMPORTANT_TOPICS = 20
MIN_TOPIC_CHARS = 2
MAX_TOPIC_CHARS = 40
TOPIC_TEXT_CHARS = 4000  # subject + start of the body is enough to tell the topic
EMAIL_PATTERN = re.compile(r"^[^@\s<>]+@[^@\s<>]+\.[^@\s<>]+$")

# Ready-made topics: a mail matches when one of these words appears (English and French).
PRESET_TOPICS: dict[str, list[str]] = {
    "tech": [
        "tech", "technology", "software", "developer", "programming", "github", "api", "ai",
        "artificial intelligence", "machine learning", "startup", "cloud", "cybersecurity", "python",
        "javascript", "logiciel", "développeur", "informatique", "intelligence artificielle",
    ],
    "events": [
        "event", "events", "conference", "meetup", "webinar", "workshop", "invitation", "invite", "rsvp",
        "ticket", "tickets", "concert", "festival", "summit", "save the date", "événement", "conférence",
        "atelier", "billet", "billets", "soirée",
    ],
    "football": [
        "football", "soccer", "premier league", "champions league", "ligue 1", "la liga", "serie a",
        "bundesliga", "fifa", "uefa", "world cup", "coupe du monde", "afcon", "kickoff", "kick-off",
        "fixture", "fixtures", "transfer window", "mercato",
    ],
    "school": [
        "school", "class", "classes", "course", "courses", "exam", "exams", "assignment", "homework",
        "grade", "grades", "semester", "university", "college", "lecture", "tuition", "enrollment",
        "école", "cours", "examen", "examens", "devoir", "devoirs", "université", "semestre",
        "inscription", "scolarité",
    ],
}


def normalizeSender(value: str) -> str | None:
    """A bare lower-case address, or None when `value` is not an email address."""
    address = parseaddr(value or "")[1].strip().lower()
    return address if EMAIL_PATTERN.match(address) else None


def normalizeTopic(value: str) -> str:
    return " ".join((value or "").split()).lower()


def _phrasePattern(phrase: str) -> re.Pattern:
    # Whole words only: "ai" must not match "said".
    return re.compile(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", re.IGNORECASE)


def topicMatches(email: Email, topic: str) -> bool:
    text = f"{email.subject or ''}\n{(email.raw_body or '')[:TOPIC_TEXT_CHARS]}"
    phrases = PRESET_TOPICS.get(topic, [topic])
    return any(_phrasePattern(phrase).search(text) for phrase in phrases)


def senderMatches(email: Email, senders: list[str]) -> bool:
    address = normalizeSender(email.sender or "")
    return address is not None and address in senders

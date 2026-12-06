"""Imports every table model so SQLAlchemy and Alembic see the full schema."""

from app.core.database import ModelBase
from app.modules.accounts.models.connectedAccount import ConnectedAccount
from app.modules.accounts.models.provider import Provider
from app.modules.chat.models.chatUpload import ChatUpload
from app.modules.chat.models.conversation import Conversation
from app.modules.chat.models.llmUsage import LlmUsage
from app.modules.chat.models.message import Message
from app.modules.jobs.models.job import Job
from app.modules.mail.models.attachment import Attachment
from app.modules.mail.models.email import Email
from app.modules.mail.models.link import Link
from app.modules.mail.models.unsubscribe import Unsubscribe
from app.modules.push.models.pushSubscription import PushSubscription
from app.modules.telegram.models.telegramLink import TelegramLink
from app.modules.testers.models.testerRequest import TesterRequest
from app.modules.users.models.plan import Plan
from app.modules.users.models.user import User

ALL_MODELS = [Plan, User, Provider, ConnectedAccount, Email, Attachment, Link, Conversation, Message, ChatUpload, Job, TelegramLink, Unsubscribe, LlmUsage, PushSubscription, TesterRequest]

metadata = ModelBase.metadata

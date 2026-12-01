from datetime import datetime, timedelta, timezone

import pytest

from app.core.database import database
from app.core.exceptions import InvalidRequestError
from app.modules.auth.dto.googleDto import GoogleTokensDto
from app.modules.auth.services.googleOauthService import GoogleOAuthService
from app.modules.jobs.models.job import Job, JobKind, JobStatus
from app.modules.jobs.repositories.jobRepository import JobRepository
from app.modules.jobs.services import jobRunner
from app.modules.jobs.services.jobQueue import JobQueue
from app.modules.jobs.services.jobRunner import MAX_ATTEMPTS, JobRunner
from app.modules.jobs.services.syncScheduler import SyncScheduler
from app.modules.mail.services import gmailApiFactory
from app.modules.mail.services.gmailSyncService import GmailSyncService
from app.modules.users.repositories.userRepository import UserRepository
from tests.support import FakeGmailApi, FakeGmailMessage, createGmailAccount, createUser, pendingSyncIdentifiers


@pytest.fixture
def gmail(monkeypatch):
    api = FakeGmailApi([FakeGmailMessage("m1", "Invoice m1", attachmentName=None)])
    monkeypatch.setattr(gmailApiFactory, "build", lambda *args, **kwargs: api)
    monkeypatch.setattr(
        GoogleOAuthService, "refreshAccessToken", lambda self, token: GoogleTokensDto(access_token="fresh", expires_in=3600)
    )
    return api


@pytest.fixture
def runner():
    return JobRunner(database)


def newAccount(email="me@example.com", isActive=True):
    user = createUser(email)
    with database.sessionScope() as session:
        return user, createGmailAccount(session, user.id, email, isActive).id


def queueSync(accountId) -> None:
    with database.sessionScope() as session:
        JobQueue(session).enqueueAccountSync(accountId)


def onlyJob(accountId) -> Job:
    with database.sessionScope() as session:
        [job] = JobRepository(session).listForAccount(accountId)
        return job


def testRunnerSyncsTheQueuedInbox(gmail, runner):
    user, accountId = newAccount()
    queueSync(accountId)

    assert runner.runNext() is True
    assert runner.runNext() is False  # queue is empty now
    assert (onlyJob(accountId).status, onlyJob(accountId).last_error) == (JobStatus.DONE, None)
    with database.sessionScope() as session:
        assert UserRepository(session).countEmails(user.id) == 1


def testFailedJobIsRetriedLaterThenGivenUp(gmail, runner, monkeypatch):
    monkeypatch.setattr(GmailSyncService, "syncAccount", lambda self, account: 1 / 0)
    _, accountId = newAccount()
    queueSync(accountId)

    runner.runNext()
    job = onlyJob(accountId)
    assert (job.status, job.attempts) == (JobStatus.PENDING, 1)
    assert job.run_after > datetime.now(timezone.utc)
    assert "ZeroDivisionError" in job.last_error
    assert runner.runNext() is False  # not due yet

    for _ in range(MAX_ATTEMPTS - 1):
        with database.sessionScope() as session:
            JobRepository(session).findById(job.id).run_after = datetime.now(timezone.utc)
        runner.runNext()
    assert (onlyJob(accountId).status, onlyJob(accountId).attempts) == (JobStatus.FAILED, MAX_ATTEMPTS)


def testInboxNeedingReconnectFailsWithoutRetry(runner, monkeypatch):
    def needsReconnect(self, account):
        raise InvalidRequestError("Reconnect this account to continue syncing")

    monkeypatch.setattr(GmailSyncService, "syncAccount", needsReconnect)
    _, accountId = newAccount()
    queueSync(accountId)

    runner.runNext()
    job = onlyJob(accountId)
    assert (job.status, job.attempts, job.last_error) == (
        JobStatus.FAILED,
        1,
        "Reconnect this account to continue syncing",
    )


def testSchedulerQueuesEachActiveInboxOnce():
    newAccount("on@example.com")
    newAccount("off@example.com", isActive=False)
    scheduler = SyncScheduler(database)

    assert scheduler.enqueueActiveAccounts() == 1
    assert scheduler.enqueueActiveAccounts() == 0  # already waiting
    assert pendingSyncIdentifiers() == ["on@example.com"]


def testInboxIsNeverSyncedTwiceAtOnce(runner):
    _, accountId = newAccount()
    with database.sessionScope() as session:
        session.add(Job(kind=JobKind.SYNC_ACCOUNT, account_id=accountId, status=JobStatus.RUNNING))
    queueSync(accountId)

    assert runner.runNext() is False


def testJobsLeftRunningByADeadWorkerAreRequeued(runner, monkeypatch):
    _, accountId = newAccount()
    longAgo = datetime.now(timezone.utc) - jobRunner.STUCK_AFTER - timedelta(minutes=1)
    with database.sessionScope() as session:
        session.add(Job(kind=JobKind.SYNC_ACCOUNT, account_id=accountId, status=JobStatus.RUNNING, started_at=longAgo))

    assert runner.requeueStuck() == 1
    assert onlyJob(accountId).status == JobStatus.PENDING

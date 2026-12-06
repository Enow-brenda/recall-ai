"""Background worker: runs queued jobs, the periodic inbox sync and the daily digests.

Run it next to the web server:  uv run python -m app.worker
"""

import logging
import signal
import time

import app.core.modelsRegistry  # noqa: F401  (registers every table model)
from app.core.config import settings
from app.core.database import Database, database
from app.core.logging import setupLogging
from app.modules.jobs.services.jobRunner import JobRunner
from app.modules.jobs.services.syncScheduler import SyncScheduler
from app.modules.telegram.services.dailyDigestService import DailyDigestScheduler

logger = logging.getLogger(__name__)

SECONDS_PER_MINUTE = 60
DIGEST_CHECK_SECONDS = 5 * SECONDS_PER_MINUTE


class Worker:
    def __init__(self, database: Database):
        self.runner = JobRunner(database)
        self.scheduler = SyncScheduler(database)
        self.digests = DailyDigestScheduler(database)
        self.running = True
        self.nextScheduleAt = 0.0
        self.nextDigestCheckAt = 0.0

    def stop(self, *args) -> None:
        # Finish the current job, then exit.
        logger.info("Worker stopping")
        self.running = False

    def runForever(self) -> None:
        signal.signal(signal.SIGTERM, self.stop)
        signal.signal(signal.SIGINT, self.stop)
        logger.info("Worker started")
        while self.running:
            try:
                self.tick()
            except Exception:
                # A lost database connection must not kill the worker.
                logger.exception("Worker loop error")
                time.sleep(settings.worker_poll_seconds)

    def tick(self) -> None:
        if time.monotonic() >= self.nextScheduleAt:
            requeued = self.runner.requeueStuck()
            if requeued:
                logger.info("Requeued %d jobs left running by a stopped worker", requeued)
            self.scheduler.enqueueActiveAccounts()
            self.nextScheduleAt = time.monotonic() + settings.sync_interval_minutes * SECONDS_PER_MINUTE
        if time.monotonic() >= self.nextDigestCheckAt:
            self.nextDigestCheckAt = time.monotonic() + DIGEST_CHECK_SECONDS
            self.digests.sendDue()
        if not self.runner.runNext():
            time.sleep(settings.worker_poll_seconds)


if __name__ == "__main__":
    setupLogging()
    Worker(database).runForever()

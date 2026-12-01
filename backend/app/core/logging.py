import logging

LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s %(message)s"


def setupLogging() -> None:
    logging.basicConfig(level=logging.INFO, format=LOG_FORMAT)

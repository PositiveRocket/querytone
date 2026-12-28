"""Writes errors to LOG_FILE (see settings.py), as the app has no console to show them in."""

import logging
import platform
import sys
import threading

from settings import LOG_FILE

MAX_SIZE = 500_000  # bytes; a log bigger than this is set aside when the app starts


def start():
    handlers = []
    if sys.stderr:  # there is a console after all
        handlers.append(logging.StreamHandler())
    try:
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        if LOG_FILE.exists() and LOG_FILE.stat().st_size > MAX_SIZE:
            LOG_FILE.replace(LOG_FILE.with_suffix(".old.txt"))
        handlers.append(logging.FileHandler(LOG_FILE, encoding="utf-8"))
    except OSError:
        pass  # the app still works without a log
    logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s", handlers=handlers)

    # Errors that nothing else catches
    sys.excepthook = lambda *error: logging.critical("The app crashed", exc_info=error)
    threading.excepthook = lambda error: logging.error(
        "A background task failed", exc_info=(error.exc_type, error.exc_value, error.exc_traceback)
    )

    logger = logging.getLogger("querytone")
    logger.setLevel(logging.INFO)
    logger.info("Started on %s with Python %s", platform.platform(), platform.python_version())

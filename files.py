"""The files the app keeps in DATA_FOLDER (see settings.py): history, settings and the error log."""

import json
import logging
import platform
import sys
import threading

from settings import LOG_FILE

MAX_LOG_SIZE = 500_000  # bytes; a log bigger than this is set aside when the app starts


def load(file, default):
    """Return what was saved in the file, or the default if there is nothing usable."""
    try:
        data = json.loads(file.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except ValueError:
        data = None
    if type(data) is not type(default):  # the file is damaged, so set it aside
        file.replace(file.with_suffix(".damaged"))
        return default
    return data


def save(file, data):
    file.parent.mkdir(parents=True, exist_ok=True)
    # Write a new file first, so that a crash halfway can't damage the old one.
    new_file = file.with_suffix(".new")
    new_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    new_file.replace(file)


def start_log():
    """Write errors to LOG_FILE, as the app has no console to show them in."""
    handlers = []
    if sys.stderr:  # there is a console after all
        handlers.append(logging.StreamHandler())
    try:
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        if LOG_FILE.exists() and LOG_FILE.stat().st_size > MAX_LOG_SIZE:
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

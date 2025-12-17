import logging
from logging.handlers import RotatingFileHandler
import os

# Create logs folder if not exists
if not os.path.exists("logs"):
    os.makedirs("logs")

def setup_logging():
    # ---- Main Log (all logs) ----
    app_handler = RotatingFileHandler(
        "logs/app.log",
        maxBytes=5 * 1024 * 1024,
        backupCount=3
    )
    app_handler.setLevel(logging.INFO)
    app_handler.setFormatter(logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s'
    ))

    # ---- Error Log (only errors) ----
    error_handler = RotatingFileHandler(
        "logs/error.log",
        maxBytes=2 * 1024 * 1024,
        backupCount=3
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s'
    ))

    # ---- Root Logger ----
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    logger.addHandler(app_handler)
    logger.addHandler(error_handler)

    return logger

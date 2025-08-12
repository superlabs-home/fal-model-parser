import logging
import os
from typing import Optional


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """Project logger factory.

    - Logs to stdout with timestamp, level, and module name.
    - Level is controlled by LOG_LEVEL env var (default INFO).
    - Designed to be extended later with a Telegram handler.
    """
    logger_name = name or "fal_parser"
    logger = logging.getLogger(logger_name)

    if logger.handlers:
        return logger

    level_name = os.getenv("LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)
    logger.setLevel(level)

    handler = logging.StreamHandler()
    handler.setLevel(level)
    formatter = logging.Formatter(
        fmt="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.propagate = False

    # Placeholder for future Telegram integration
    # token = os.getenv("TELEGRAM_BOT_TOKEN")
    # chat_id = os.getenv("TELEGRAM_CHAT_ID")
    # if token and chat_id:
    #     logger.addHandler(TelegramHandler(token, chat_id))

    return logger

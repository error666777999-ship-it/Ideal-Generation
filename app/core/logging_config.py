import logging
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo


logs_dir = Path(__file__).resolve().parents[2] / "logs"
logs_dir.mkdir(exist_ok=True)

logger = logging.getLogger("app.sessions")
logger.setLevel(logging.INFO)

formatter = logging.Formatter(
    "%(asctime)s | %(levelname)s | %(message)s"
)

formatter.converter = lambda timestamp: datetime.fromtimestamp(
    timestamp,
    ZoneInfo("Asia/Almaty")
).timetuple()

if not logger.handlers:
    file_handler = TimedRotatingFileHandler(
        logs_dir / "sessions.log",
        when="midnight",
        interval=1,
        backupCount=30,
        encoding="utf-8",
    )

    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

logger.propagate = False
"""
Logging configuration.

Sets up a logger that writes timestamped entries to both the console
and a log file in outputs/logs/.

Path sanitisation
-----------------
Absolute paths in log messages are replaced with portable tokens:

    ~/...              for paths under the user's home directory
    ${PROJECT}/...     for paths under the project root

This prevents personal directory structures from leaking into log
files that may be committed, shared, or included in reports.
"""

import logging
import os
from datetime import datetime
from pathlib import Path


# Resolve once at module load
_PROJECT_ROOT = str(Path(__file__).resolve().parent.parent)
_HOME_DIR = str(Path.home())


class PathSanitizingFilter(logging.Filter):
    """
    Logging filter that replaces absolute paths with portable tokens.

    Replacement order matters: project root is checked first (it is
    typically a subdirectory of HOME), so that project-internal paths
    get the more specific ${PROJECT} prefix rather than ~.
    """

    def __init__(self, project_root: str = _PROJECT_ROOT, home_dir: str = _HOME_DIR):
        super().__init__()
        # Ensure consistent trailing separator handling
        self.project_root = project_root.rstrip(os.sep)
        self.home_dir = home_dir.rstrip(os.sep)

    def filter(self, record: logging.LogRecord) -> bool:
        # Sanitise the main log message
        record.msg = self._sanitize(record.msg)

        # Also sanitise any string arguments that will be interpolated
        if record.args:
            if isinstance(record.args, dict):
                record.args = {
                    k: self._sanitize(v) if isinstance(v, str) else v
                    for k, v in record.args.items()
                }
            elif isinstance(record.args, tuple):
                record.args = tuple(
                    self._sanitize(a) if isinstance(a, str) else a
                    for a in record.args
                )

        return True

    def _sanitize(self, text) -> str:
        if not isinstance(text, str):
            return text
        # Project root first (more specific), then home dir (broader)
        text = text.replace(self.project_root, "${PROJECT}")
        text = text.replace(self.home_dir, "~")
        return text


def setup_logger(name: str = "alignment_eval", log_dir: str = None) -> logging.Logger:
    """
    Configure and return a logger with console and file handlers.

    All handlers have a PathSanitizingFilter attached so that absolute
    paths are replaced with ${PROJECT} and ~ tokens in both console
    output and log files.

    Parameters
    ----------
    name : str
        Logger name.
    log_dir : str or None
        Directory for log files. Defaults to <project_root>/outputs/logs/.

    Returns
    -------
    logging.Logger
    """
    logger = logging.getLogger(name)

    # Avoid adding duplicate handlers if called multiple times
    if logger.handlers:
        return logger

    logger.setLevel(logging.DEBUG)

    # Determine log directory
    if log_dir is None:
        project_root = Path(__file__).resolve().parent.parent
        log_dir = project_root / "outputs" / "logs"

    os.makedirs(log_dir, exist_ok=True)

    # Timestamped log filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = os.path.join(log_dir, f"eval_{timestamp}.log")

    # Path sanitisation filter (attached at logger level — applies to all handlers)
    sanitizer = PathSanitizingFilter()

    # Formatters
    file_formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s.%(funcName)s:%(lineno)d | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    console_formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%H:%M:%S",
    )

    # File handler (DEBUG level — captures everything)
    fh = logging.FileHandler(log_file, encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(file_formatter)
    logger.addHandler(fh)

    # Console handler (INFO level — cleaner output)
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(console_formatter)
    logger.addHandler(ch)

    # Attach filter to the logger itself (covers all handlers)
    logger.addFilter(sanitizer)

    logger.info(f"Log file: {log_file}")

    return logger

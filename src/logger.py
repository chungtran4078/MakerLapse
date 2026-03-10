import logging
import os
from logging.handlers import RotatingFileHandler

def get_logger(name="MakerLapse"):
    logger = logging.getLogger(name)
    
    # Do not add duplicate handlers if already added
    if logger.hasHandlers():
        return logger

    logger.setLevel(logging.DEBUG)

    # Set up cross-platform log directory
    # macOS/Linux/Windows: ~/.makerlapse/app.log
    log_dir = os.path.join(os.path.expanduser("~"), ".makerlapse")
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, "app.log")

    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # File handler (5 MB per file, keep 2 backup files)
    file_handler = RotatingFileHandler(
        log_file, maxBytes=5*1024*1024, backupCount=2, encoding='utf-8'
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.DEBUG)

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.DEBUG)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger

import logging
import logging.handlers
import os
from .infra.settings import settings

def setup_logging():
    """Настройка системы логирования"""
    logger = logging.getLogger('valutatrade')
    
    if logger.handlers:
        return  # Уже настроен
    
    logger.setLevel(getattr(logging, settings.get('log_level', 'INFO')))
    
    # Форматтер
    formatter = logging.Formatter(
        '%(levelname)s %(asctime)s %(message)s',
        datefmt='%Y-%m-%dT%H:%M:%S'
    )
    
    # File handler с ротацией
    log_file = settings.get('log_file', 'logs/actions.log')
    os.makedirs(os.path.dirname(log_file), exist_ok=True)
    
    file_handler = logging.handlers.RotatingFileHandler(
        log_file,
        maxBytes=settings.get('max_log_size_mb', 10) * 1024 * 1024,
        backupCount=settings.get('backup_count', 5)
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    # Console handler для DEBUG
    if settings.get('log_level') == 'DEBUG':
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

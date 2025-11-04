import functools
import logging
from datetime import datetime
from typing import Any, Callable


# Настройка логирования
def setup_logging():
    """Настройка системы логирования"""
    from .infra.settings import settings
    
    logger = logging.getLogger('valutatrade')
    logger.setLevel(getattr(logging, settings.get('log_level', 'INFO')))
    
    if not logger.handlers:
        # File handler с ротацией
        from logging.handlers import RotatingFileHandler
        file_handler = RotatingFileHandler(
            settings.get('log_file', 'logs/actions.log'),
            maxBytes=settings.get('max_log_size_mb', 10) * 1024 * 1024,
            backupCount=settings.get('backup_count', 5)
        )
        
        formatter = logging.Formatter(
            '%(levelname)s %(asctime)s %(message)s',
            datefmt='%Y-%m-%dT%H:%M:%S'
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

def log_action(action: str, verbose: bool = False):
    """Декоратор для логирования действий"""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            setup_logging()
            logger = logging.getLogger('valutatrade')
            
            # Базовая информация для лога
            log_data = {
                'action': action,
                'timestamp': datetime.now().isoformat(),
                'result': 'OK'
            }
            
            try:
                # Выполняем функцию
                result = func(*args, **kwargs)
                
                # Добавляем дополнительную информацию если verbose
                if verbose and hasattr(args[0], '__dict__'):
                    log_data.update({
                        'context': str(args[0].__dict__)
                    })
                
                logger.info(f"{action} {log_data}")
                return result
                
            except Exception as e:
                # Логируем ошибку
                log_data.update({
                    'result': 'ERROR',
                    'error_type': type(e).__name__,
                    'error_message': str(e)
                })
                logger.error(f"{action} {log_data}")
                raise
        
        return wrapper
    return decorator

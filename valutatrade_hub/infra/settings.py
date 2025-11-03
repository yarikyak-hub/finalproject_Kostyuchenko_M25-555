import json
import os
from typing import Any

class SettingsLoader:
    """Singleton для загрузки конфигурации"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(SettingsLoader, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if not self._initialized:
            self._config = {}
            self._load_config()
            self._initialized = True
    
    def _load_config(self):
        """Загружает конфигурацию из файлов"""
        # Конфигурация по умолчанию
        default_config = {
            "data_dir": "data",
            "rates_ttl_seconds": 300,  # 5 минут
            "default_base_currency": "USD",
            "log_level": "INFO",
            "log_file": "logs/actions.log",
            "max_log_size_mb": 10,
            "backup_count": 5
        }
        
        # Пытаемся загрузить из config.json
        try:
            with open("config.json", "r") as f:
                user_config = json.load(f)
                default_config.update(user_config)
        except FileNotFoundError:
            pass
        
        self._config = default_config
        
        # Создаем необходимые директории
        os.makedirs(self._config["data_dir"], exist_ok=True)
        os.makedirs("logs", exist_ok=True)
    
    def get(self, key: str, default: Any = None) -> Any:
        """Возвращает значение конфигурации"""
        return self._config.get(key, default)
    
    def reload(self):
        """Перезагружает конфигурацию"""
        self._load_config()

# Глобальный экземпляр настроек
settings = SettingsLoader()

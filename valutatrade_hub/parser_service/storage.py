# valutatrade_hub/parser_service/storage.py
import json
import os
import tempfile
from datetime import datetime
from typing import Dict, Any
from .config import config

class RateStorage:
    """Класс для работы с хранилищем курсов валют"""
    
    def __init__(self):
        self.rates_file = config.RATES_FILE_PATH
        self.history_file = config.HISTORY_FILE_PATH
        os.makedirs(os.path.dirname(self.rates_file), exist_ok=True)
    
    def _atomic_write(self, filepath: str, data: Dict[str, Any]) -> None:
        """Атомарная запись в файл через временный файл"""
        try:
            # Создаем временный файл
            with tempfile.NamedTemporaryFile(
                mode='w', 
                dir=os.path.dirname(filepath),
                delete=False,
                encoding='utf-8'
            ) as tmp_file:
                json.dump(data, tmp_file, indent=2, ensure_ascii=False)
                tmp_path = tmp_file.name
            
            # Заменяем оригинальный файл
            os.replace(tmp_path, filepath)
            
        except Exception as e:
            # Удаляем временный файл в случае ошибки
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
            raise e
    
    def save_current_rates(self, rates_data: Dict[str, Any]) -> None:
        """Сохраняет текущие курсы в rates.json"""
        current_data = {
            "pairs": {},
            "last_refresh": datetime.utcnow().isoformat() + 'Z'
        }
        
        # Обрабатываем данные от всех источников
        for source_data in rates_data.get('sources', []):
            if source_data['success']:
                for pair, rate in source_data['rates'].items():
                    current_data['pairs'][pair] = {
                        "rate": rate,
                        "updated_at": source_data['timestamp'],
                        "source": source_data['source']
                    }
        
        # Атомарная запись
        self._atomic_write(self.rates_file, current_data)
    
    def save_historical_record(self, source_data: Dict[str, Any]) -> None:
        """Сохраняет историческую запись в exchange_rates.json"""
        if not source_data['success']:
            return
        
        # Загружаем существующие исторические данные
        historical_data = self.load_historical_data()
        
        # Создаем новые записи для каждой пары
        timestamp = source_data['timestamp']
        for pair, rate in source_data['rates'].items():
            from_currency, to_currency = pair.split('_')
            
            record_id = f"{from_currency}_{to_currency}_{timestamp.replace(':', '-').replace('+', '-')}"
            
            record = {
                "id": record_id,
                "from_currency": from_currency,
                "to_currency": to_currency,
                "rate": rate,
                "timestamp": timestamp,
                "source": source_data['source'],
                "meta": {
                    "request_ms": 0,  # Можно добавить реальное время запроса
                    "status_code": 200,
                    "etag": ""
                }
            }
            
            historical_data.setdefault('history', []).append(record)
        
        # Сохраняем только последние 1000 записей
        if 'history' in historical_data:
            historical_data['history'] = historical_data['history'][-1000:]
        
        # Атомарная запись
        self._atomic_write(self.history_file, historical_data)
    
    def load_current_rates(self) -> Dict[str, Any]:
        """Загружает текущие курсы из rates.json"""
        try:
            with open(self.rates_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {"pairs": {}, "last_refresh": None}
    
    def load_historical_data(self) -> Dict[str, Any]:
        """Загружает исторические данные из exchange_rates.json"""
        try:
            with open(self.history_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {"history": []}
    
    def is_cache_valid(self) -> bool:
        """Проверяет валидность кэша"""
        rates = self.load_current_rates()
        last_refresh = rates.get('last_refresh')
        
        if not last_refresh:
            return False
        
        try:
            last_update = datetime.fromisoformat(last_refresh.replace('Z', '+00:00'))
            current_time = datetime.utcnow()
            cache_age = (current_time - last_update).total_seconds()
            
            return cache_age < config.CACHE_TTL
        except (ValueError, TypeError):
            return False

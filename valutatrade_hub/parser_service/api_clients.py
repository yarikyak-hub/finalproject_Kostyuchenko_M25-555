import time
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, Optional

import requests

from ..core.exceptions import ApiRequestError
from .config import config


class BaseApiClient(ABC):
    """Абстрактный базовый класс для API клиентов"""
    
    def __init__(self):
        self.timeout = config.REQUEST_TIMEOUT
        self.max_retries = config.MAX_RETRIES
        self.retry_delay = config.RETRY_DELAY
    
    @abstractmethod
    def fetch_rates(self) -> Dict[str, Any]:
        """Получает курсы валют от API"""
        pass
    
    def _make_request(self, url: str, headers: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        """Выполняет HTTP запрос с повторными попытками"""
        for attempt in range(self.max_retries):
            try:
                response = requests.get(
                    url, 
                    headers=headers or {},
                    timeout=self.timeout
                )
                response.raise_for_status()
                return response.json()
                
            except requests.exceptions.RequestException as e:
                if attempt == self.max_retries - 1:
                    raise ApiRequestError(f"Ошибка запроса: {str(e)}") from e
                time.sleep(self.retry_delay)
        
        raise ApiRequestError("Превышено максимальное количество попыток")

class CoinGeckoClient(BaseApiClient):
    """Клиент для работы с CoinGecko API"""
    
    def fetch_rates(self) -> Dict[str, Any]:
        """Получает курсы криптовалют"""
        print("Fetching from CoinGecko...", end=" ")
        
        try:
            # Формируем URL
            crypto_ids = list(config.CRYPTO_ID_MAP.values())
            url = config.get_coingecko_url(crypto_ids)
            
            # Выполняем запрос (без API ключа)
            data = self._make_request(url)
            
            # Преобразуем данные в стандартный формат
            rates = {}
            for crypto_code, crypto_id in config.CRYPTO_ID_MAP.items():
                if crypto_id in data and 'usd' in data[crypto_id]:
                    # CoinGecko возвращает цену 1 криптовалюты в USD
                    usd_price = data[crypto_id]['usd']
                    pair_key = f"{crypto_code}_USD"
                    rates[pair_key] = usd_price
            
            print(f"OK ({len(rates)} rates)")
            return {
                'success': True,
                'rates': rates,
                'source': 'CoinGecko',
                'timestamp': datetime.utcnow().isoformat() + 'Z'
            }
            
        except ApiRequestError as e:
            print(f"ERROR: {e}")
            return {
                'success': False,
                'error': str(e),
                'source': 'CoinGecko'
            }

class ExchangeRateApiClient(BaseApiClient):
    """Клиент для работы с ExchangeRate-API"""
    
    def fetch_rates(self) -> Dict[str, Any]:
        """Получает курсы фиатных валют"""
        print("Fetching from ExchangeRate-API...", end=" ")
        
        try:
            # Формируем URL
            url = config.get_exchangerate_url()
            
            # Выполняем запрос
            data = self._make_request(url)
            
            # ДЕБАГ: выведем структуру ответа для диагностики
            print(f"DEBUG: API response keys: {list(data.keys())}")
            
            # Проверяем статус ответа
            if data.get('result') != 'success':
                error_type = data.get('error-type', 'unknown')
                raise ApiRequestError(f"API вернуло ошибку: {error_type}")
            
            # Ищем курсы в разных возможных местах
            rates_data = None
            if 'conversion_rates' in data:
                rates_data = data['conversion_rates']
            elif 'rates' in data:
                rates_data = data['rates']
            elif 'conversion_rates' in data.get('data', {}):
                rates_data = data['data']['conversion_rates']
            elif 'rates' in data.get('data', {}):
                rates_data = data['data']['rates']
            
            if rates_data is None:
                print(f"DEBUG: Available keys: {list(data.keys())}")
                raise ApiRequestError("Ответ API не содержит данные о курсах")
            
            # ExchangeRate-API возвращает курсы в формате: 1 USD = X foreign_currency
            # Нам нужно преобразовать в формат: 1 foreign_currency = Y USD
            rates = {}
            base_currency = data.get('base_code', 'USD')
            
            for currency_code, rate in rates_data.items():
                if currency_code in config.FIAT_CURRENCIES:
                    if currency_code == base_currency:
                        # Для базовой валюты (USD) курс всегда 1.0
                        pair_key = f"{currency_code}_USD"
                        rates[pair_key] = 1.0
                    else:
                        # Для других валют инвертируем курс
                        # Если 1 USD = 92.5 RUB, то 1 RUB = 1/92.5 USD
                        pair_key = f"{currency_code}_USD"
                        try:
                            rates[pair_key] = 1.0 / rate
                        except ZeroDivisionError:
                            # Пропускаем нулевые курсы
                            continue
            
            if not rates:
                available_currencies = list(rates_data.keys())[:10]  # первые 10 для примера
                print(f"DEBUG: Available currencies in response: {available_currencies}")
                print(f"DEBUG: We're looking for: {config.FIAT_CURRENCIES}")
                raise ApiRequestError("Не удалось получить ни одного курса валют")
            
            print(f"OK ({len(rates)} rates)")
            return {
                'success': True,
                'rates': rates,
                'source': 'ExchangeRate-API',
                'timestamp': data.get('time_last_update_utc', datetime.utcnow().isoformat() + 'Z')
            }
            
        except ApiRequestError as e:
            print(f"ERROR: {e}")
            return {
                'success': False,
                'error': str(e),
                'source': 'ExchangeRate-API'
            }

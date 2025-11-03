import time
import requests
from abc import ABC, abstractmethod
from typing import Dict, Any
from datetime import datetime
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
    
    def _make_request(self, url: str, headers: Dict = None) -> Dict[str, Any]:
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
                    raise ApiRequestError(f"Ошибка запроса: {str(e)}")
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
            
            # Добавляем API ключ если есть
            headers = {}
            if config.COINGECKO_API_KEY:
                headers['x-cg-demo-api-key'] = config.COINGECKO_API_KEY
            
            # Выполняем запрос
            data = self._make_request(url, headers)
            
            # Преобразуем данные в стандартный формат
            rates = {}
            for crypto_code, crypto_id in config.CRYPTO_ID_MAP.items():
                if crypto_id in data and 'usd' in data[crypto_id]:
                    rate = data[crypto_id]['usd']
                    pair_key = f"{crypto_code}_{config.BASE_CURRENCY}"
                    rates[pair_key] = rate
            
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
            
            # Проверяем статус ответа
            if data.get('result') != 'success':
                error_type = data.get('error-type', 'unknown')
                raise ApiRequestError(f"API вернуло ошибку: {error_type}")
            
            # Преобразуем данные в стандартный формат
            rates = {}
            base_currency = data['base_code']
            for currency_code, rate in data['rates'].items():
                if currency_code in config.FIAT_CURRENCIES:
                    pair_key = f"{currency_code}_{base_currency}"
                    rates[pair_key] = rate
            
            print(f"OK ({len(rates)} rates)")
            return {
                'success': True,
                'rates': rates,
                'source': 'ExchangeRate-API',
                'timestamp': data['time_last_update_utc']
            }
            
        except ApiRequestError as e:
            print(f"ERROR: {e}")
            return {
                'success': False,
                'error': str(e),
                'source': 'ExchangeRate-API'
            }

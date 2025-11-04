import os
from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple


@dataclass
class ParserConfig:
    """Конфигурация Parser Service"""
    
    # API Keys (загружаются из переменных окружения)
    EXCHANGERATE_API_KEY: str = field(
        default_factory=lambda: os.getenv("EXCHANGERATE_API_KEY", "your_exchangerate_api_key_here")
    )
    
    # API Endpoints
    COINGECKO_URL: str = "https://api.coingecko.com/api/v3/simple/price"
    EXCHANGERATE_API_URL: str = "https://v6.exchangerate-api.com/v6"
    
    # Валюты
    BASE_CURRENCY: str = "USD"
    FIAT_CURRENCIES: Tuple[str, ...] = ("EUR", "GBP", "JPY", "CAD", "AUD", "CHF", "CNY", "RUB")
    CRYPTO_CURRENCIES: Tuple[str, ...] = ("BTC", "ETH", "SOL", "BNB", "XRP", "ADA", "DOGE")
    
    # Соответствие кодов и ID для CoinGecko
    CRYPTO_ID_MAP: Optional[Dict[str, str]] = None
    
    # Параметры запросов
    REQUEST_TIMEOUT: int = 10
    MAX_RETRIES: int = 3
    RETRY_DELAY: float = 1.0
    
    # Пути к файлам
    RATES_FILE_PATH: str = "data/rates.json"
    HISTORY_FILE_PATH: str = "data/exchange_rates.json"
    
    # TTL кэша (в секундах)
    CACHE_TTL: int = 300  # 5 минут
    
    def __post_init__(self):
        """Инициализация после создания dataclass"""
        if self.CRYPTO_ID_MAP is None:
            self.CRYPTO_ID_MAP = {
                "BTC": "bitcoin",
                "ETH": "ethereum", 
                "SOL": "solana",
                "BNB": "binancecoin",
                "XRP": "ripple",
                "ADA": "cardano",
                "DOGE": "dogecoin"
            }
    
    def get_exchangerate_url(self, base_currency: Optional[str] = None) -> str:
        """Генерирует URL для ExchangeRate-API"""
        base = base_currency or self.BASE_CURRENCY
        return f"{self.EXCHANGERATE_API_URL}/{self.EXCHANGERATE_API_KEY}/latest/{base}"
    
    def get_coingecko_url(self, crypto_ids: Optional[list] = None, vs_currencies: str = "usd") -> str:
        """Генерирует URL для CoinGecko API"""
        if crypto_ids is None:
            crypto_ids = list(self.CRYPTO_ID_MAP.values())
        
        ids = ",".join(crypto_ids)
        return f"{self.COINGECKO_URL}?ids={ids}&vs_currencies={vs_currencies}"


# Глобальный экземпляр конфигурации
config = ParserConfig()

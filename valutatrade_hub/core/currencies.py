from abc import ABC, abstractmethod
from typing import Dict


class CurrencyNotFoundError(Exception):
    """Исключение для неизвестной валюты"""
    def __init__(self, code: str):
        super().__init__(f"Неизвестная валюта '{code}'")

class Currency(ABC):
    """Абстрактный базовый класс валюты"""
    
    def __init__(self, name: str, code: str):
        if not name or not name.strip():
            raise ValueError("Название валюты не может быть пустым")
        
        code = code.upper().strip()
        if not (2 <= len(code) <= 5) or ' ' in code:
            raise ValueError("Код валюты должен быть 2-5 символов в верхнем регистре без пробелов")
        
        self.name = name
        self.code = code
    
    @abstractmethod
    def get_display_info(self) -> str:
        """Возвращает строковое представление для UI/логов"""
        pass

class FiatCurrency(Currency):
    """Фиатная валюта"""
    
    def __init__(self, name: str, code: str, issuing_country: str):
        super().__init__(name, code)
        self.issuing_country = issuing_country
    
    def get_display_info(self) -> str:
        return f"[FIAT] {self.code} — {self.name} (Issuing: {self.issuing_country})"

class CryptoCurrency(Currency):
    """Криптовалюта"""
    
    def __init__(self, name: str, code: str, algorithm: str, market_cap: float = 0.0):
        super().__init__(name, code)
        self.algorithm = algorithm
        self.market_cap = market_cap
    
    def get_display_info(self) -> str:
        mcap_str = f"{self.market_cap:.2e}" if self.market_cap > 1e6 else f"{self.market_cap:,.2f}"
        return f"[CRYPTO] {self.code} — {self.name} (Algo: {self.algorithm}, MCAP: {mcap_str})"

# Реестр валют
_currencies: Dict[str, Currency] = {}

def _initialize_currencies():
    """Инициализация стандартных валют"""
    global _currencies
    
    #Доступные фиатные валюты
    _currencies.update({
        'USD': FiatCurrency("US Dollar", "USD", "United States"),
        'EUR': FiatCurrency("Euro", "EUR", "Eurozone"),
        'GBP': FiatCurrency("British Pound", "GBP", "United Kingdom"),
        'JPY': FiatCurrency("Japanese Yen", "JPY", "Japan"),
        'CAD': FiatCurrency("Canadian Dollar", "CAD", "Canada"),
        'AUD': FiatCurrency("Australian Dollar", "AUD", "Australia"),
        'CHF': FiatCurrency("Swiss Franc", "CHF", "Switzerland"),
        'CNY': FiatCurrency("Chinese Yuan", "CNY", "China"),
        'RUB': FiatCurrency("Russian Ruble", "RUB", "Russia"),
    })
    
    #Доступные криптовалюты
    _currencies.update({
        'BTC': CryptoCurrency("Bitcoin", "BTC", "SHA-256", 1.12e12),
        'ETH': CryptoCurrency("Ethereum", "ETH", "Ethash", 4.5e11),
        'SOL': CryptoCurrency("Solana", "SOL", "Proof of History", 6.5e10),
        'BNB': CryptoCurrency("Binance Coin", "BNB", "BEP-2", 8.5e10),
        'XRP': CryptoCurrency("Ripple", "XRP", "XRP Ledger", 4.0e10),
        'ADA': CryptoCurrency("Cardano", "ADA", "Ouroboros", 3.5e10),
        'DOGE': CryptoCurrency("Dogecoin", "DOGE", "Scrypt", 2.5e10),
    })

def get_currency(code: str) -> Currency:
    """Фабричный метод для получения валюты по коду"""
    code = code.upper()
    
    if not _currencies:
        _initialize_currencies()
    
    if code not in _currencies:
        raise CurrencyNotFoundError(code)
    
    return _currencies[code]

def get_available_currencies() -> Dict[str, Currency]:
    """Возвращает словарь всех доступных валют"""
    if not _currencies:
        _initialize_currencies()
    return _currencies.copy()

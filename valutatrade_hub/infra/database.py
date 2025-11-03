import json
import os
from typing import Dict, Any
from ..core.models import User, Portfolio

class DatabaseManager:
    """Singleton для работы с JSON-хранилищем"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DatabaseManager, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if not self._initialized:
            from .settings import settings
            self.data_dir = settings.get('data_dir', 'data')
            os.makedirs(self.data_dir, exist_ok=True)
            self._initialized = True
    
    def _get_file_path(self, filename: str) -> str:
        return os.path.join(self.data_dir, filename)
    
    def load_users(self) -> Dict[int, User]:
        """Загружает пользователей из JSON"""
        try:
            with open(self._get_file_path('users.json'), 'r') as f:
                data = json.load(f)
                users = {}
                for user_data in data:
                    user = User(
                        user_id=user_data['user_id'],
                        username=user_data['username'],
                        password=user_data['hashed_password']  # В реальности нужна отдельная логика
                    )
                    # Восстанавливаем приватные атрибуты
                    user._salt = user_data['salt']
                    user._hashed_password = user_data['hashed_password']
                    user._registration_date = user_data['registration_date']
                    users[user_data['user_id']] = user
                return users
        except FileNotFoundError:
            return {}
    
    def save_users(self, users: Dict[int, User]) -> None:
        """Сохраняет пользователей в JSON"""
        data = []
        for user in users.values():
            data.append({
                'user_id': user.user_id,
                'username': user.username,
                'hashed_password': user._hashed_password,
                'salt': user._salt,
                'registration_date': user.registration_date.isoformat()
            })
        with open(self._get_file_path('users.json'), 'w') as f:
            json.dump(data, f, indent=2)
    
    def load_portfolios(self) -> Dict[int, Portfolio]:
        """Загружает портфели из JSON"""
        try:
            with open(self._get_file_path('portfolios.json'), 'r') as f:
                data = json.load(f)
                portfolios = {}
                for user_id_str, wallets_data in data.items():
                    user_id = int(user_id_str)
                    portfolio = Portfolio(user_id)
                    for currency_code, balance in wallets_data.items():
                        portfolio.add_currency(currency_code)
                        portfolio.get_wallet(currency_code).balance = balance
                    portfolios[user_id] = portfolio
                return portfolios
        except FileNotFoundError:
            return {}
    
    def save_portfolios(self, portfolios: Dict[int, Portfolio]) -> None:
        """Сохраняет портфели в JSON"""
        data = {}
        for user_id, portfolio in portfolios.items():
            data[str(user_id)] = {
                currency: wallet.balance 
                for currency, wallet in portfolio.wallets.items()
            }
        with open(self._get_file_path('portfolios.json'), 'w') as f:
            json.dump(data, f, indent=2)
    
    def load_rates(self) -> Dict[str, Any]:
        """Загружает курсы валют из JSON"""
        try:
            with open(self._get_file_path('rates.json'), 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            return {}
    
    def save_rates(self, rates: Dict[str, Any]) -> None:
        """Сохраняет курсы валют в JSON"""
        with open(self._get_file_path('rates.json'), 'w') as f:
            json.dump(rates, f, indent=2)

# Глобальный экземпляр
db = DatabaseManager()

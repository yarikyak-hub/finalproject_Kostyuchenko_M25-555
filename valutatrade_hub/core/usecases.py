# core/usecases.py
import json
import os
from datetime import datetime
from typing import Dict, Tuple, Optional
from models import User, Portfolio, Wallet

# Data file paths
DATA_DIR = "data"
USERS_FILE = os.path.join(DATA_DIR, "users.json")
PORTFOLIOS_FILE = os.path.join(DATA_DIR, "portfolios.json")
RATES_FILE = os.path.join(DATA_DIR, "rates.json")

# Current session
_current_user: Optional[User] = None

# Initialize data directory
os.makedirs(DATA_DIR, exist_ok=True)

def _load_users() -> Dict[int, User]:
    """Load users from JSON file"""
    try:
        with open(USERS_FILE, 'r') as f:
            data = json.load(f)
            users = {}
            for user_data in data:
                user = User(
                    user_id=user_data['user_id'],
                    username=user_data['username'],
                    hashed_password=user_data['hashed_password'],
                    salt=user_data['salt'],
                    registration_date=datetime.fromisoformat(user_data['registration_date'])
                )
                users[user_data['user_id']] = user
            return users
    except FileNotFoundError:
        return {}

def _save_users(users: Dict[int, User]) -> None:
    """Save users to JSON file"""
    data = []
    for user in users.values():
        data.append({
            'user_id': user.user_id,
            'username': user.username,
            'hashed_password': user.hashed_password,
            'salt': user.salt,
            'registration_date': user.registration_date.isoformat()
        })
    with open(USERS_FILE, 'w') as f:
        json.dump(data, f, indent=2)

def _load_portfolios() -> Dict[int, Portfolio]:
    """Load portfolios from JSON file"""
    try:
        with open(PORTFOLIOS_FILE, 'r') as f:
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

def _save_portfolios(portfolios: Dict[int, Portfolio]) -> None:
    """Save portfolios to JSON file"""
    data = {}
    for user_id, portfolio in portfolios.items():
        data[str(user_id)] = {
            currency: wallet.balance 
            for currency, wallet in portfolio.wallets.items()
        }
    with open(PORTFOLIOS_FILE, 'w') as f:
        json.dump(data, f, indent=2)

def _load_rates() -> Dict:
    """Load exchange rates from JSON file"""
    try:
        with open(RATES_FILE, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        # Default exchange rates
        default_rates = {
            "USD": 1.0,
            "EUR": 0.85,
            "GBP": 0.73,
            "JPY": 110.0,
            "BTC": 0.000025,
            "ETH": 0.0004,
            "last_updated": datetime.now().isoformat()
        }
        _save_rates(default_rates)
        return default_rates

def _save_rates(rates: Dict) -> None:
    """Save exchange rates to JSON file"""
    with open(RATES_FILE, 'w') as f:
        json.dump(rates, f, indent=2)

def register_user(username: str, password: str) -> Tuple[bool, str]:
    """Register a new user"""
    users = _load_users()
    
    # Check if username already exists
    for user in users.values():
        if user.username == username:
            return False, "Error: Username already exists"
    
    # Create new user
    user_id = max(users.keys(), default=0) + 1
    new_user = User(user_id, username, password)
    
    # Create portfolio for user
    portfolios = _load_portfolios()
    portfolio = Portfolio(user_id)
    portfolio.add_currency("USD")  # Default currency
    portfolios[user_id] = portfolio
    
    # Save data
    users[user_id] = new_user
    _save_users(users)
    _save_portfolios(portfolios)
    
    return True, f"User {username} registered successfully"

def login_user(username: str, password: str) -> Tuple[bool, str]:
    """Login user"""
    global _current_user
    users = _load_users()
    
    for user in users.values():
        if user.username == username and user.verify_password(password):
            _current_user = user
            return True, f"Welcome {username}!"
    
    return False, "Error: Invalid username or password"

def get_current_user() -> Optional[User]:
    """Get current logged in user"""
    return _current_user

def get_current_portfolio() -> Optional[Portfolio]:
    """Get portfolio for current user"""
    if not _current_user:
        return None
    
    portfolios = _load_portfolios()
    return portfolios.get(_current_user.user_id)

def buy_currency(currency_code: str, amount: float, price: float) -> Tuple[bool, str]:
    """Buy currency"""
    if not _current_user:
        return False, "Error: Please login first"
    
    portfolios = _load_portfolios()
    portfolio = portfolios.get(_current_user.user_id)
    
    if not portfolio:
        return False, "Error: No portfolio found"
    
    try:
        success = portfolio.buy_currency(currency_code, amount, price)
        if success:
            _save_portfolios(portfolios)
            return True, f"Successfully bought {amount} {currency_code}"
        else:
            return False, "Error: Insufficient funds or invalid operation"
    except Exception as e:
        return False, f"Error: {str(e)}"

def sell_currency(currency_code: str, amount: float, price: float) -> Tuple[bool, str]:
    """Sell currency"""
    if not _current_user:
        return False, "Error: Please login first"
    
    portfolios = _load_portfolios()
    portfolio = portfolios.get(_current_user.user_id)
    
    if not portfolio:
        return False, "Error: No portfolio found"
    
    try:
        success = portfolio.sell_currency(currency_code, amount, price)
        if success:
            _save_portfolios(portfolios)
            return True, f"Successfully sold {amount} {currency_code}"
        else:
            return False, "Error: Insufficient funds or invalid operation"
    except Exception as e:
        return False, f"Error: {str(e)}"

def get_exchange_rate(currency_code: str = None) -> Optional[float]:
    """Get exchange rate for currency"""
    rates = _load_rates()
    
    if currency_code is None:
        return {k: v for k, v in rates.items() if k != 'last_updated'}
    
    currency_code = currency_code.upper()
    return rates.get(currency_code)

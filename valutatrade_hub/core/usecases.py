import json
import os
from typing import Optional, Tuple

from ..decorators import log_action
from ..infra.database import db
from ..parser_service.storage import RateStorage
from ..parser_service.updater import RatesUpdater
from .currencies import CurrencyNotFoundError, get_currency
from .exceptions import ApiRequestError, InsufficientFundsError
from .models import Portfolio, User

# Файл для хранения текущей сессии
SESSION_FILE = "data/session.json"


def _get_current_user_id() -> Optional[int]:
    """Получает ID текущего пользователя из файла сессии"""
    try:
        with open(SESSION_FILE) as f:
            data = json.load(f)
            return data.get("user_id")
    except (FileNotFoundError, json.JSONDecodeError, KeyError):
        return None


def _save_current_user_id(user_id: Optional[int]) -> None:
    """Сохраняет ID текущего пользователя в файл сессии"""
    os.makedirs(os.path.dirname(SESSION_FILE), exist_ok=True)
    with open(SESSION_FILE, "w") as f:
        json.dump({"user_id": user_id}, f, indent=2)


def _get_current_user() -> Optional[User]:
    """Получает текущего пользователя из базы данных"""
    user_id = _get_current_user_id()
    if user_id is None:
        return None
    
    users = db.load_users()
    return users.get(user_id)


@log_action("REGISTER")
def register_user(username: str, password: str) -> Tuple[bool, str]:
    """Регистрация нового пользователя"""
    users = db.load_users()

    # Проверка уникальности username
    for user in users.values():
        if user.username == username:
            return False, f"Имя пользователя '{username}' уже занято"

    # Проверка пароля
    if len(password) < 4:
        return False, "Пароль должен быть не короче 4 символов"

    # Создание пользователя
    user_id = max(users.keys(), default=0) + 1
    new_user = User(user_id, username, password)

    # Создание портфеля
    portfolios = db.load_portfolios()
    portfolio = Portfolio(user_id)
    portfolios[user_id] = portfolio

    # Сохранение данных
    users[user_id] = new_user
    db.save_users(users)
    db.save_portfolios(portfolios)

    return True, f"Пользователь '{username}' зарегистрирован (id={user_id}). Войдите: login --username {username} --password ****"


@log_action("LOGIN")
def login_user(username: str, password: str) -> Tuple[bool, str]:
    """Вход пользователя"""
    users = db.load_users()

    for user in users.values():
        if user.username == username and user.verify_password(password):
            # Сохраняем сессию
            _save_current_user_id(user.user_id)
            return True, f"Добро пожаловать {username}!"

    return False, "Ошибка: Неверное имя пользователя или пароль"


def logout_user() -> Tuple[bool, str]:
    """Выход пользователя"""
    _save_current_user_id(None)
    return True, "Вы вышли из системы"


def get_current_user() -> Optional[User]:
    """Получение текущего пользователя"""
    return _get_current_user()


def get_current_portfolio() -> Optional[Portfolio]:
    """Получение портфеля текущего пользователя"""
    current_user = _get_current_user()
    if not current_user:
        return None
    portfolios = db.load_portfolios()
    return portfolios.get(current_user.user_id)


@log_action("BUY", verbose=True)
def buy_currency(currency_code: str, amount: float, price: float) -> Tuple[bool, str]:
    """Покупка валюты"""
    current_user = _get_current_user()
    if not current_user:
        return False, "Ошибка: Пожалуйста, войдите в систему"

    # Валидация валюты
    try:
        get_currency(currency_code)  # Просто проверяем что валюта существует
    except CurrencyNotFoundError:
        return False, f"Неизвестная валюта '{currency_code}'"

    if amount <= 0:
        return False, "Ошибка: Сумма должна быть положительной"

    portfolios = db.load_portfolios()
    portfolio = portfolios.get(current_user.user_id)

    if not portfolio:
        return False, "Ошибка: Портфель не найден"

    try:
        # Автоматическое создание кошелька если нужно
        if currency_code not in portfolio.wallets:
            portfolio.add_currency(currency_code)

        wallet = portfolio.get_wallet(currency_code)
        wallet.deposit(amount)

        # Сохранение изменений
        db.save_portfolios(portfolios)

        return True, f"Куплено {amount:.4f} {currency_code}"

    except Exception as e:
        return False, f"Ошибка при покупке: {str(e)}"


@log_action("SELL", verbose=True)
def sell_currency(currency_code: str, amount: float, price: float) -> Tuple[bool, str]:
    """Продажа валюты"""
    current_user = _get_current_user()
    if not current_user:
        return False, "Ошибка: Пожалуйста, войдите в систему"

    # Валидация валюты
    try:
        get_currency(currency_code)  # Просто проверяем что валюта существует
    except CurrencyNotFoundError:
        return False, f"Неизвестная валюта '{currency_code}'"

    if amount <= 0:
        return False, "Ошибка: Сумма должна быть положительной"

    portfolios = db.load_portfolios()
    portfolio = portfolios.get(current_user.user_id)

    if not portfolio:
        return False, "Ошибка: Портфель не найден"

    try:
        wallet = portfolio.get_wallet(currency_code)
        wallet.withdraw(amount)

        # Сохранение изменений
        db.save_portfolios(portfolios)

        return True, f"Продано {amount:.4f} {currency_code}"

    except InsufficientFundsError as e:
        return False, str(e)
    except Exception as e:
        return False, f"Ошибка при продаже: {str(e)}"


def get_exchange_rate(from_currency: str, to_currency: str = "USD") -> Optional[float]:
    """Получение курса валюты с автоматическим обновлением при устаревании"""
    try:
        # Валидация кодов валют
        get_currency(from_currency)
        get_currency(to_currency)
    except CurrencyNotFoundError as e:
        raise e

    storage = RateStorage()

    # Проверяем валидность кэша
    if not storage.is_cache_valid():
        try:
            updater = RatesUpdater()
            updater.run_update()
        except ApiRequestError as e:
            # Логируем ошибку, но продолжаем со старыми данными
            print(f"Warning: Failed to update rates: {e}")
        except Exception as e:
            print(f"Warning: Error during rate update: {e}")

    # Загружаем текущие курсы
    current_rates = storage.load_current_rates()
    pairs = current_rates.get("pairs", {})

    # Ищем прямую пару
    direct_pair = f"{from_currency}_{to_currency}"
    if direct_pair in pairs:
        return pairs[direct_pair]["rate"]

    # Ищем обратную пару
    reverse_pair = f"{to_currency}_{from_currency}"
    if reverse_pair in pairs:
        return 1 / pairs[reverse_pair]["rate"]

    # Пытаемся найти через базовую валюту USD
    if from_currency != "USD" and to_currency != "USD":
        from_usd_pair = f"{from_currency}_USD"
        to_usd_pair = f"{to_currency}_USD"

        if from_usd_pair in pairs and to_usd_pair in pairs:
            from_rate = pairs[from_usd_pair]["rate"]
            to_rate = pairs[to_usd_pair]["rate"]
            return from_rate / to_rate

    return None


def _update_exchange_rates() -> dict:
    """Обновление курсов валют через Parser Service"""
    try:
        updater = RatesUpdater()
        result = updater.run_update()

        if result["success"]:
            # Загружаем обновленные курсы
            storage = RateStorage()
            rates = storage.load_current_rates()
            return rates
        else:
            raise ApiRequestError(result["message"])

    except Exception as e:
        raise ApiRequestError(f"Ошибка при обновлении курсов: {str(e)}") from e


def update_rates_manual(source: Optional[str] = None) -> Tuple[bool, str]:
    """Ручное обновление курсов валют"""
    try:
        updater = RatesUpdater()
        result = updater.run_update(source)
        return result["success"], result["message"]
    except Exception as e:
        return False, f"Ошибка при обновлении курсов: {str(e)}"


def get_rates_status() -> dict:
    """Получение статуса курсов валют"""
    updater = RatesUpdater()
    return updater.get_update_status()


def get_available_currencies() -> dict:
    """Получение списка доступных валют"""
    from .currencies import get_available_currencies as get_currencies
    return get_currencies()

def start_rate_scheduler() -> Tuple[bool, str]:
    """Запускает планировщик обновления курсов"""
    try:
        from ..parser_service.scheduler import start_scheduler
        success = start_scheduler()
        if success:
            return True, "Планировщик обновления курсов запущен"
        else:
            return False, "Не удалось запустить планировщик"
    except Exception as e:
        return False, f"Ошибка при запуске планировщика: {str(e)}"

def stop_rate_scheduler() -> Tuple[bool, str]:
    """Останавливает планировщик обновления курсов"""
    try:
        from ..parser_service.scheduler import stop_scheduler
        success = stop_scheduler()
        if success:
            return True, "Планировщик обновления курсов остановлен"
        else:
            return False, "Не удалось остановить планировщик"
    except Exception as e:
        return False, f"Ошибка при остановке планировщика: {str(e)}"

def get_scheduler_status() -> dict:
    """Возвращает статус планировщика"""
    from ..parser_service.scheduler import get_scheduler_status
    return get_scheduler_status()

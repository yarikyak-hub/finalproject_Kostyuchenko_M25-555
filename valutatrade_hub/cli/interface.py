import argparse
import traceback

from ..core.exceptions import (
    ApiRequestError,
    CurrencyNotFoundError,
    InsufficientFundsError,
)
from ..core.usecases import (
    buy_currency,
    get_current_portfolio,
    get_current_user,
    get_exchange_rate,
    login_user,
    logout_user,
    register_user,
    sell_currency,
)
from ..parser_service.storage import RateStorage
from ..parser_service.updater import RatesUpdater


def main():
    parser = argparse.ArgumentParser(description="Система управления валютным портфелем")
    subparsers = parser.add_subparsers(dest="command", help="Доступные команды")

    # Регистрация нового пользователя
    register = subparsers.add_parser("register", help="Зарегистрировать нового пользователя")
    register.add_argument("--username", required=True, help="Имя пользователя")
    register.add_argument("--password", required=True, help="Пароль")

    # Вход в систему нового пользователя
    login = subparsers.add_parser("login", help="Войти в систему")
    login.add_argument("--username", required=True, help="Имя пользователя")
    login.add_argument("--password", required=True, help="Пароль")

    # Выход с текущего аккаунт
    subparsers.add_parser("logout", help="Выйти из системы")

    # Демонстрация портфеля пользователя
    show_portfolio = subparsers.add_parser("show-portfolio", help="Показать текущий портфель")
    show_portfolio.add_argument("--base", default="USD", help="Базовая валюта (по умолчанию: USD)")

    # Покупка фиатной валюты и крипты
    buy = subparsers.add_parser("buy", help="Купить валюту")
    buy.add_argument("--currency", required=True, help="Код валюты (например, EUR, BTC)")
    buy.add_argument("--amount", type=float, required=True, help="Количество для покупки")

    # Продажа фиатной валюты и крипты
    sell = subparsers.add_parser("sell", help="Продать валюту")
    sell.add_argument("--currency", required=True, help="Код валюты (например, EUR, BTC)")
    sell.add_argument("--amount", type=float, required=True, help="Количество для продажи")

    # Информация по курсу двух валют
    get_rate = subparsers.add_parser("get-rate", help="Получить курс обмена")
    get_rate.add_argument("--from", dest="from_currency", required=True, help="Исходная валюта")
    get_rate.add_argument("--to", dest="to_currency", required=True, help="Целевая валюта")

    # Для обновления курсов валют на более актуальные
    update_rates = subparsers.add_parser("update-rates", help="Обновить курсы валют вручную")
    update_rates.add_argument("--source", choices=["coingecko", "exchangerate"],
                            help="Обновить только из указанного источника")

    # Для демонстрации статистики по имеющимся на платформе валютам
    show_rates = subparsers.add_parser("show-rates", help="Показать текущие курсы из кеша")
    show_rates.add_argument("--currency", help="Показать курсы только для указанной валюты")
    show_rates.add_argument("--top", type=int, help="Показать топ N криптовалют по стоимости")
    show_rates.add_argument("--base", default="USD", help="Базовая валюта для курсов (по умолчанию: USD)")
    
    # Для обновления валют планировщиком
    scheduler_cmd = subparsers.add_parser('scheduler', help='Управление автоматическим обновлением курсов валют')
    scheduler_cmd.add_argument('action', choices=['start', 'stop', 'status', 'force-update'], 
                          help='Scheduler action')
    
    # Демонстрация всех доступных валют
    subparsers.add_parser('list-currencies', help='Список доступных на платформе валют')


    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return

    try:
        if args.command == "register":
            success, message = register_user(args.username, args.password)
            print(message)

        elif args.command == "login":
            success, message = login_user(args.username, args.password)
            print(message)

        elif args.command == 'logout':
            success, message = logout_user()
            print(message)

        elif args.command == "show-portfolio":
            current_user = get_current_user()
            if not current_user:
                print("Ошибка: Пожалуйста, войдите в систему")
                return

            portfolio = get_current_portfolio()
            if not portfolio:
                print("Портфель не найден")
                return

            base_currency = args.base.upper()

            # Получаем общую стоимость портфеля
            total_value = 0.0
            print(f"Портфель пользователя {current_user.username} (в {base_currency}):")
            print("-" * 50)

            for currency_code, wallet in portfolio.wallets.items():
                balance = wallet.balance
                if balance > 0:
                    # Получаем курс для конвертации в базовую валюту
                    rate = get_exchange_rate(currency_code, base_currency)
                    if rate:
                        value_in_base = balance * rate
                        total_value += value_in_base
                        print(f"  {currency_code}: {balance:.4f} (≈ {value_in_base:.2f} {base_currency})")
                    else:
                        print(f"  {currency_code}: {balance:.4f} (курс недоступен)")

            print("-" * 50)
            print(f"Общая стоимость: {total_value:.2f} {base_currency}")

        elif args.command == "buy":
            from ..core.currencies import get_available_currencies
            current_user = get_current_user()
            if not current_user:
                print("Ошибка: Пожалуйста, войдите в систему")
                return

            currency = args.currency.upper()
            amount = args.amount

            if amount <= 0:
                print("Ошибка: Сумма должна быть положительной")
                return

            # Получение текущего курса
            try:
                rate = get_exchange_rate(currency, "USD")
                if not rate:
                    print(f"Ошибка: Недоступен курс для валюты {currency}")
                    return

                success, message = buy_currency(currency, amount, rate)
                print(message)

            except CurrencyNotFoundError as e:
                print(str(e))
                currencies = get_available_currencies()
                print("Доступные валюты:", ", ".join(currencies.keys()))
            except InsufficientFundsError as e:
                print(str(e))

        elif args.command == "sell":
            current_user = get_current_user()
            if not current_user:
                print("Ошибка: Пожалуйста, войдите в систему")
                return

            currency = args.currency.upper()
            amount = args.amount

            if amount <= 0:
                print("Ошибка: Сумма должна быть положительной")
                return

            # Получение текущего курса
            try:
                rate = get_exchange_rate(currency, "USD")
                if not rate:
                    print(f"Ошибка: Недоступен курс для валюты {currency}")
                    return

                success, message = sell_currency(currency, amount, rate)
                print(message)

            except CurrencyNotFoundError as e:
                print(str(e))
                currencies = get_available_currencies()
                print("Доступные валюты:", ", ".join(currencies.keys()))
            except InsufficientFundsError as e:
                print(str(e))

        elif args.command == "get-rate":
            from_currency = args.from_currency.upper()
            to_currency = args.to_currency.upper()

            try:
                rate = get_exchange_rate(from_currency, to_currency)
                if rate:
                    print(f"1 {from_currency} = {rate:.6f} {to_currency}")
                else:
                    print(f"Ошибка: Не удалось получить курс для {from_currency} -> {to_currency}")

            except CurrencyNotFoundError as e:
                print(str(e))
                print("Используйте команду 'show-rates' для просмотра доступных валют")

            except ApiRequestError as e:
                print(str(e))
                print("Пожалуйста, попробуйте позже или проверьте подключение к сети")

        elif args.command == "update-rates":
            try:
                updater = RatesUpdater()
                result = updater.run_update(args.source)

                if result["success"]:
                    print(f"{result['message']}")
                else:
                    print(f"{result['message']}")
                    if result.get("errors"):
                        print("Ошибки:", ", ".join(result["errors"]))

            except Exception as e:
                print(f"Ошибка при обновлении: {str(e)}")

        elif args.command == "show-rates":
            storage = RateStorage()
            rates_data = storage.load_current_rates()

            if not rates_data.get("pairs"):
                print("Локальный кеш курсов пуст. Выполните 'update-rates', чтобы загрузить данные.")
                return

            last_refresh = rates_data.get("last_refresh", "Неизвестно")
            print(f"Курсы из кеша (обновлено: {last_refresh}):")
            print("-" * 60)

            # Фильтруем и сортируем пары
            pairs = rates_data["pairs"]
            filtered_pairs = {}

            # Применяем фильтр по валюте
            if args.currency:
                currency = args.currency.upper()
                for pair, data in pairs.items():
                    from_curr, to_curr = pair.split("_")
                    if from_curr == currency or to_curr == currency:
                        filtered_pairs[pair] = data

                if not filtered_pairs:
                    print(f"Курс для '{args.currency}' не найден в кеше.")
                    return

            # Если фильтр не задан, используем все пары
            else:
                filtered_pairs = pairs

            # Применяем фильтр по топу (только для криптовалют)
            if args.top:
                crypto_pairs = {}
                for pair, data in filtered_pairs.items():
                    from_curr, to_curr = pair.split("_")
                    # Ищем криптовалютные пары
                    if from_curr in ["BTC", "ETH", "SOL", "BNB", "XRP", "ADA", "DOGE"] and to_curr == "USD":
                        crypto_pairs[pair] = data

                # Сортируем по значению курса (по убыванию)
                sorted_pairs = sorted(
                    crypto_pairs.items(),
                    key=lambda x: x[1]["rate"],
                    reverse=True
                )
                filtered_pairs = dict(sorted_pairs[:args.top])

            # Выводим результаты
            if not filtered_pairs:
                print("Нет данных для отображения.")
                return

            # Сортируем по имени валюты
            sorted_pairs = sorted(filtered_pairs.items(), key=lambda x: x[0])

            for pair, data in sorted_pairs:
                rate = data["rate"]
                source = data["source"]
                updated = data["updated_at"]

                print(f"- {pair}: {rate:12.6f} (источник: {source:15}, обновлено: {updated})")

            print("-" * 60)
            print(f"Всего пар: {len(filtered_pairs)}")

        elif args.command == 'scheduler':
            from ..parser_service.scheduler import (
                get_scheduler,
                get_scheduler_status,
                start_scheduler,
                stop_scheduler,
            )
            
            if args.action == 'start':
                if start_scheduler():
                    print("Планировщик обновления курсов запущен")
                else:
                    print("Не удалось запустить планировщик")
                    
            elif args.action == 'stop':
                if stop_scheduler():
                    print("Планировщик обновления курсов остановлен")
                else:
                    print("Не удалось остановить планировщик")
                    
            elif args.action == 'status':
                status = get_scheduler_status()
                if status.get('running'):
                    print("Планировщик: ЗАПУЩЕН")
                else:
                    print("Планировщик: ОСТАНОВЛЕН")
                
                print(f"Интервал обновления: {status.get('update_interval_seconds', 0)} секунд")
                
                last_update = status.get('last_update')
                if last_update:
                    from datetime import datetime
                    last_dt = datetime.fromisoformat(last_update)
                    print(f"Последнее обновление: {last_dt.strftime('%Y-%m-%d %H:%M:%S')}")
                    
                    mins_ago = status.get('minutes_since_last_update', 0)
                    print(f"Прошло минут: {mins_ago:.1f}")
                else:
                    print("Последнее обновление: никогда")
                    
            elif args.action == 'force-update':
                scheduler = get_scheduler()
                result = scheduler.force_update()
                if result['success']:
                    print(f"{result['message']}")
                else:
                    print(f"{result['message']}")

        elif args.command == 'list-currencies':
            from ..core.currencies import CryptoCurrency, FiatCurrency, get_available_currencies

            currencies = get_available_currencies()
            
            print("Доступные валюты в системе:")
            print("=" * 50)
            
            print("\nФИАТНЫЕ ВАЛЮТЫ:")
            fiat_count = 0
            for code, currency in currencies.items():
                if isinstance(currency, FiatCurrency):
                    print(f"  - {code}: {currency.name}")
                    fiat_count += 1
            
            print("\nКРИПТОВАЛЮТЫ:")
            crypto_count = 0
            for code, currency in currencies.items():
                if isinstance(currency, CryptoCurrency):
                    print(f"  - {code}: {currency.name}")
                    crypto_count += 1
            
            print(f"\nВсего: {fiat_count} фиатных + {crypto_count} криптовалют = {len(currencies)} валют")

    except Exception as e:
        print(f"Неожиданная ошибка: {str(e)}")
        traceback.print_exc()

if __name__ == "__main__":
    main()

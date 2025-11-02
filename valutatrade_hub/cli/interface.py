# cli/interface.py
import argparse
import sys
from core.usecases import (
    register_user, login_user, get_current_portfolio,
    buy_currency, sell_currency, get_exchange_rate,
    get_current_user
)

def main():
    parser = argparse.ArgumentParser(description='Currency Portfolio Management System')
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Register command
    register_parser = subparsers.add_parser('register', help='Register new user')
    register_parser.add_argument('username', help='Username')
    register_parser.add_argument('password', help='Password')
    
    # Login command
    login_parser = subparsers.add_parser('login', help='Login to system')
    login_parser.add_argument('username', help='Username')
    login_parser.add_argument('password', help='Password')
    
    # Show portfolio command
    subparsers.add_parser('show-portfolio', help='Show current portfolio')
    
    # Buy currency command
    buy_parser = subparsers.add_parser('buy', help='Buy currency')
    buy_parser.add_argument('currency', help='Currency code (e.g., EUR, BTC)')
    buy_parser.add_argument('amount', type=float, help='Amount to buy')
    buy_parser.add_argument('--price', type=float, help='Price per unit in USD')
    
    # Sell currency command
    sell_parser = subparsers.add_parser('sell', help='Sell currency')
    sell_parser.add_argument('currency', help='Currency code (e.g., EUR, BTC)')
    sell_parser.add_argument('amount', type=float, help='Amount to sell')
    sell_parser.add_argument('--price', type=float, help='Price per unit in USD')
    
    # Get rate command
    rate_parser = subparsers.add_parser('get-rate', help='Get exchange rate')
    rate_parser.add_argument('currency', nargs='?', help='Currency code')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    try:
        if args.command == 'register':
            success, message = register_user(args.username, args.password)
            print(message)
            
        elif args.command == 'login':
            success, message = login_user(args.username, args.password)
            print(message)
            
        elif args.command == 'show-portfolio':
            current_user = get_current_user()
            if not current_user:
                print("Error: Please login first")
                return
                
            portfolio = get_current_portfolio()
            if not portfolio:
                print("No portfolio found")
                return
                
            print(f"Portfolio for {current_user.username}:")
            total_value = 0.0
            for currency_code, wallet in portfolio.wallets.items():
                balance = wallet.balance
                rate = get_exchange_rate(currency_code)
                value_in_usd = balance * rate if rate else 0
                total_value += value_in_usd
                print(f"  {currency_code}: {balance:.2f} (≈ ${value_in_usd:.2f})")
            print(f"Total value: ${total_value:.2f}")
            
        elif args.command == 'buy':
            current_user = get_current_user()
            if not current_user:
                print("Error: Please login first")
                return
                
            currency = args.currency.upper()
            amount = args.amount
            
            if amount <= 0:
                print("Error: Amount must be positive")
                return
                
            price = args.price or get_exchange_rate(currency)
            if not price:
                print(f"Error: No exchange rate available for {currency}")
                return
                
            success, message = buy_currency(currency, amount, price)
            print(message)
            
        elif args.command == 'sell':
            current_user = get_current_user()
            if not current_user:
                print("Error: Please login first")
                return
                
            currency = args.currency.upper()
            amount = args.amount
            
            if amount <= 0:
                print("Error: Amount must be positive")
                return
                
            price = args.price or get_exchange_rate(currency)
            if not price:
                print(f"Error: No exchange rate available for {currency}")
                return
                
            success, message = sell_currency(currency, amount, price)
            print(message)
            
        elif args.command == 'get-rate':
            if args.currency:
                currency = args.currency.upper()
                rate = get_exchange_rate(currency)
                if rate:
                    print(f"{currency}/USD: {rate:.4f}")
                else:
                    print(f"Error: No rate available for {currency}")
            else:
                rates = get_exchange_rate()
                print("Available exchange rates:")
                for currency, rate in rates.items():
                    print(f"  {currency}/USD: {rate:.4f}")
                    
    except Exception as e:
        print(f"Error: {str(e)}")

if __name__ == '__main__':
    main()

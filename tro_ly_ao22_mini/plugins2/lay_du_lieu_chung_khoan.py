# Có thể nhập số ngày ở câu lệnh thay vì để cố định : days=245
import webbrowser
from typing import Any
from vnstock import Vnstock
import pandas as pd
from datetime import datetime, timedelta


class CleanChartHandler:

    def __init__(self, assistant: Any):
        self.assistant = assistant
        self.vn_exchanges = {'HOSE': ['HPG', 'VCB', 'PLX', 'FPT', 'MWG',
            'VNM'], 'HNX': ['SHS', 'PVS', 'IDC'], 'UPCOM': ['VGI', 'ACV']}

    def detect_exchange(self, symbol: str) ->str:
        symbol = symbol.upper()
        for exchange, symbols in self.vn_exchanges.items():
            if symbol in symbols:
                return exchange
        return 'HOSE'

    def get_candle_data(self, symbol: str, exchange: str, days: int=15):
        try:
            stock = Vnstock().stock(symbol=symbol, source='VCI')
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days * 2)
            df = stock.quote.history(start=start_date.strftime('%Y-%m-%d'),
                end=end_date.strftime('%Y-%m-%d'), interval='1D')
            if df.empty:
                return pd.DataFrame()
            df = df.tail(days)
            return df[['time', 'open', 'high', 'low', 'close', 'volume']]
        except Exception as e:
            print(f'⚠️ Lỗi khi lấy dữ liệu {symbol}: {e}')
            return pd.DataFrame()

    def get_all_candles(self, days: int=1):
        all_data = []
        for exchange, symbols in self.vn_exchanges.items():
            for sym in symbols:
                print(f'📥 Đang lấy {sym} ({exchange})...')
                df = self.get_candle_data(sym, exchange, days)
                if not df.empty:
                    df['symbol'] = sym
                    df['exchange'] = exchange
                    all_data.append(df)
        if all_data:
            return pd.concat(all_data, ignore_index=True)
        else:
            print('❌ Không lấy được dữ liệu.')
            return pd.DataFrame()

    def can_handle(self, command: str) ->bool:
        return command.startswith('chart') or command.startswith('tv'
            ) or command.startswith('getdata')

    def handle(self, command: str) ->None:
        try:
            parts = command.split()
            if len(parts) < 2:
                print(
                    '❗ Cách dùng: chart HPG          # mở TradingView + FireAnt'
                    )
                print(
                    '            getdata all         # lấy dữ liệu nến tất cả cổ phiếu'
                    )
                print('            getdata all excel   # lưu ra file Excel')
                print(
                    '            getdata HPG         # lấy dữ liệu riêng một mã'
                    )
                print('            getdata HPG 30      # lấy 30 ngày dữ liệu')
                print('            getdata HPG 30 excel # lấy 30 ngày và lưu Excel')
                print('            getdata HPG excel   # lưu ra file Excel')
                return
            
            sub_cmd = parts[1].lower()
            save_excel = 'excel' in parts
            
            # Kiểm tra và lấy số ngày từ tham số
            days = 245  # Giá trị mặc định
            days_param_index = None
            
            # Tìm tham số số ngày (phần tử là số)
            for i, part in enumerate(parts[2:], start=2):
                try:
                    days = int(part)
                    days_param_index = i
                    break
                except ValueError:
                    continue
            
            # Xóa tham số số ngày và 'excel' khỏi danh sách để xử lý symbol
            clean_parts = []
            for i, part in enumerate(parts):
                if i == days_param_index:
                    continue
                if part.lower() == 'excel':
                    continue
                clean_parts.append(part)
            
            # Cập nhật lại parts đã làm sạch
            parts = clean_parts
            
            # Xử lý lệnh
            if sub_cmd == 'all':
                print(f'🔄 Đang thu thập dữ liệu nến {days} ngày cho tất cả cổ phiếu...')
                df = self.get_all_candles(days=days)
                if not df.empty:
                    print('\n📊 Kết quả (giá mở cửa, đóng cửa):')
                    print(df[['symbol', 'exchange', 'time', 'open', 'close',
                        'volume']].to_string(index=False))
                    df.to_csv('candle_data.csv', index=False, encoding='utf-8')
                    print(f'\n✅ Đã lưu vào candle_data.csv (dữ liệu {days} ngày)')
                    if save_excel:
                        excel_file = 'candle_data.xlsx'
                        df.to_excel(excel_file, index=False, engine='openpyxl')
                        print(f'✅ Đã lưu vào {excel_file}')
                else:
                    print('Không có dữ liệu.')
                return
            
            # Xử lý trường hợp mở TradingView (không có tham số số ngày)
            symbol = parts[1].upper()
            if ':' in symbol:
                print(f'📈 Mở TradingView cho {symbol}')
                webbrowser.open(
                    f'https://www.tradingview.com/chart/?symbol={symbol}')
                return
            
            # Lấy dữ liệu cho một mã cụ thể
            exchange = self.detect_exchange(symbol)
            print(f'📊 Lấy dữ liệu nến {days} ngày cho {symbol}...')
            df = self.get_candle_data(symbol, exchange, days=days)
            
            if not df.empty:
                print(df[['time', 'open', 'high', 'low', 'close', 'volume']
                    ].to_string(index=False))
                if save_excel:
                    excel_file = f'{symbol}_data_{days}days.xlsx'
                    df.to_excel(excel_file, index=False, engine='openpyxl')
                    print(f'✅ Đã lưu dữ liệu {days} ngày của {symbol} vào {excel_file}')
            else:
                print(f'Không có dữ liệu cho {symbol}')
                
            if command.startswith('chart') or command.startswith('tv'):
                self.open_tradingview(symbol, exchange)
                self.open_fireant(symbol)
                
        except Exception as e:
            print(f'⚠️ Lỗi: {e}')

    def open_tradingview(self, symbol: str, exchange: str):
        tv_symbol = f'{exchange}:{symbol}'
        url = f'https://www.tradingview.com/chart/?symbol={tv_symbol}'
        print(f'📈 TradingView: {tv_symbol}')
        webbrowser.open(url)

    def open_fireant(self, symbol: str):
        url = f'https://fireant.vn/ma-chung-khoan/{symbol}'
        print(f'🔥 FireAnt: {symbol}')
        webbrowser.open(url)


def register(assistant: Any):
    assistant.handlers.append(CleanChartHandler(assistant))


plugin_info = {
'enabled': True,
 'register': register,
  'command_handle': [
    'chart',
     'tv',
      'getdata HPG 30 excel',  # Ví dụ: lấy 30 ngày và lưu Excel
      'getdata HPG 30',         # Ví dụ: lấy 30 ngày
      'getdata HPG excel',      # Lấy mặc định 245 ngày và lưu Excel
      'getdata HPG',            # Lấy mặc định 245 ngày
      'getdata all 30 excel',   # Lấy 30 ngày cho tất cả
      'getdata all 30',         # Lấy 30 ngày cho tất cả
      'getdata all',             # Lấy mặc định 245 ngày
      'getdata'
      
    ]}
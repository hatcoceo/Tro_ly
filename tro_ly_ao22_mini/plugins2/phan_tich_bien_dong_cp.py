'''
Hiển thị độ dốc xu hướng theo %/phiên thay vì giá tuyệt đối.
Định nghĩa Doji theo tỷ lệ Body/(High−Low) thay vì Body_% < 1%.
Bổ sung thống kê Gap = 0 để tổng số phiên khớp với dữ liệu và tránh gây nhầm lẫn.
'''
import os
import re
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib as mpl
from datetime import datetime, timedelta
from scipy import stats

# Cấu hình font Unicode để hiển thị tiếng Việt và emoji
plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'DejaVu Sans', 'sans-serif']
plt.rcParams['axes.unicode_minus'] = False

def register(assistant):
    """Đăng ký plugin với trợ lý"""
    assistant.handlers.append(PriceAnalyzer(assistant))
    print("✅ Đã tải plugin Phân tích biến động giá (OHLC)")

class PriceAnalyzer:
    def __init__(self, assistant):
        self.assistant = assistant
        self.data = None
        self.file_name = "VCI_data_10days.xlsx"  # File mặc định
        self.chart_folder = "charts"
        self.data_folder = "data"  # Thư mục chứa dữ liệu
        self.report_folder = "reports"  # Thư mục chứa báo cáo
        
        # Tạo thư mục nếu chưa tồn tại
        os.makedirs(self.chart_folder, exist_ok=True)
        os.makedirs(self.data_folder, exist_ok=True)
        os.makedirs(self.report_folder, exist_ok=True)
        
    def can_handle(self, command: str) -> bool:
        """Kiểm tra xem command có thuộc plugin này không"""
        command_lower = command.lower().strip()
        triggers = [
            "phân tích giá", 
            "phân tích cổ phiếu", 
            "phân tích vci",
            "phân tích gas",
            "biến động giá",
            "phân tích biến động",
            "phân tích",
            "giá",
            "stock analysis",
            "lưu biểu đồ",
            "save chart",
            "đổi file",
            "change file",
            "tải dữ liệu",
            "load data",
            "hồi giá",
            "pullback",
            "báo cáo",
            "report",
            "xu hướng",
            "trend",
            "rsi",
            "macd"
        ]
        return any(trigger in command_lower for trigger in triggers)
    
    def handle(self, command: str) -> bool:
        """Xử lý lệnh phân tích"""
        command_lower = command.lower().strip()
        
        # Kiểm tra lệnh đổi file dữ liệu
        if "đổi file" in command_lower or "change file" in command_lower:
            return self.change_data_file(command)
        
        # Kiểm tra lệnh tải dữ liệu mới
        if "tải dữ liệu" in command_lower or "load data" in command_lower:
            return self.load_data()
        
        # Kiểm tra nếu yêu cầu lưu biểu đồ
        if "lưu biểu đồ" in command_lower or "save chart" in command_lower:
            return self.save_chart()
        
        # Kiểm tra nếu yêu cầu xuất báo cáo
        if "báo cáo" in command_lower or "report" in command_lower:
            return self.generate_report()
        
        # Kiểm tra nếu yêu cầu phân tích cụ thể
        if "phân tích" in command_lower or "biến động" in command_lower or "hồi giá" in command_lower:
            return self.analyze_price()
        
        # Mặc định: hiển thị trợ giúp
        self.show_help()
        return True
    
    def show_help(self):
        """Hiển thị trợ giúp"""
        print("\n📊 Plugin Phân tích Biến động Giá (OHLC)")
        print("="*50)
        print("  📌 Các lệnh hỗ trợ:")
        print("  • 'phân tích giá' hoặc 'phân tích vci'")
        print("    → Phân tích chi tiết và lưu biểu đồ")
        print("  • 'lưu biểu đồ' hoặc 'save chart'")
        print("    → Lưu biểu đồ giá vào file")
        print("  • 'báo cáo' hoặc 'report'")
        print("    → Xuất báo cáo phân tích dạng text")
        print("  • 'đổi file <tên_file>' hoặc 'change file <filename>'")
        print("    → Đổi file dữ liệu cần phân tích")
        print("  • 'tải dữ liệu' hoặc 'load data'")
        print("    → Tải lại dữ liệu từ file hiện tại")
        print(f"\n  📁 File hiện tại: {self.file_name}")
        print(f"  📂 Thư mục lưu biểu đồ: {self.chart_folder}/")
        print(f"  📂 Thư mục lưu báo cáo: {self.report_folder}/")
        print("  📊 Yêu cầu dữ liệu: Các cột OHLC (open, high, low, close)")
        print("="*50 + "\n")
    
    def change_data_file(self, command: str):
        """Đổi file dữ liệu cần phân tích"""
        # Trích xuất tên file từ câu lệnh
        patterns = [
            r'đổi file\s+([^\s]+\.xlsx?)',
            r'change file\s+([^\s]+\.xlsx?)',
            r'dùng file\s+([^\s]+\.xlsx?)',
            r'use file\s+([^\s]+\.xlsx?)',
            r'file\s+([^\s]+\.xlsx?)'
        ]
        
        filename = None
        for pattern in patterns:
            match = re.search(pattern, command.lower())
            if match:
                filename = match.group(1)
                break
        
        if not filename:
            print("❌ Vui lòng chỉ định tên file. Ví dụ: 'đổi file VCI_data.xlsx'")
            print(f"📁 File hiện tại: {self.file_name}")
            return True
        
        # Lưu tên file mới
        old_file = self.file_name
        self.file_name = filename
        self.data = None  # Reset dữ liệu
        
        # Thử tải dữ liệu mới
        df = self.load_data()
        if df is not None and not df.empty:
            print(f"✅ Đã đổi file thành công: {old_file} → {self.file_name}")
            print(f"📊 Đã tải {len(df)} dòng dữ liệu")
            
            # Hiển thị thông tin cơ bản về dữ liệu mới
            print(f"📅 Kỳ dữ liệu: {df['time'].min().strftime('%d/%m/%Y')} → {df['time'].max().strftime('%d/%m/%Y')}")
            print(f"💰 Giá hiện tại: {df['close'].iloc[-1]:,.2f} VND")
        else:
            # Khôi phục file cũ nếu không tải được
            self.file_name = old_file
            print(f"❌ Không thể tải file {filename}. Đã khôi phục file cũ: {old_file}")
        
        return True
    
    def load_data(self):
        """Tải dữ liệu từ file Excel"""
        if self.data is not None:
            print(f"📊 Đã có dữ liệu trong bộ nhớ ({len(self.data)} dòng)")
            return self.data
            
        # Tìm file trong các thư mục khác nhau
        possible_paths = [
            self.file_name,
            os.path.join(self.data_folder, self.file_name),
            os.path.join("..", self.file_name),
            os.path.join("..", self.data_folder, self.file_name),
            os.path.join(os.path.dirname(__file__), "..", self.file_name),
            os.path.join(os.path.dirname(__file__), "..", self.data_folder, self.file_name),
            os.path.join(os.getcwd(), self.file_name),
            os.path.join(os.getcwd(), self.data_folder, self.file_name),
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                try:
                    df = pd.read_excel(path)
                    
                    # Kiểm tra các cột OHLC cần thiết
                    required_cols = ['time', 'open', 'high', 'low', 'close']
                    if not all(col in df.columns for col in required_cols):
                        print(f"⚠️ File {path} thiếu cột cần thiết: {', '.join(required_cols)}")
                        print(f"📌 Các cột hiện có: {', '.join(df.columns)}")
                        continue
                    
                    df["time"] = pd.to_datetime(df["time"])
                    df = df.sort_values("time")
                    
                    # Lưu dữ liệu
                    self.data = df
                    
                    print(f"📁 Đã tải dữ liệu từ: {path}")
                    print(f"📊 Số dòng dữ liệu: {len(df)}")
                    print(f"📊 Các cột dữ liệu: {', '.join(df.columns)}")
                    return self.data
                except Exception as e:
                    print(f"⚠️ Lỗi khi đọc file {path}: {e}")
                    continue
        
        print(f"❌ Không tìm thấy file dữ liệu: {self.file_name}")
        print(f"💡 Vui lòng kiểm tra:")
        print(f"   - File có tồn tại trong thư mục hiện tại hoặc thư mục {self.data_folder}/")
        print(f"   - File có đúng định dạng Excel (.xlsx hoặc .xls)")
        print(f"   - File chứa các cột: 'time', 'open', 'high', 'low', 'close'")
        print(f"\n📌 Để đổi file khác, sử dụng lệnh: 'đổi file <tên_file>'")
        return None
    
    def calculate_rsi(self, data, window=14):
        """Tính chỉ số RSI"""
        delta = data.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def analyze_price(self):
        """Phân tích biến động giá sử dụng dữ liệu OHLC"""
        df = self.load_data()
        if df is None or df.empty:
            return True
            
        try:
            # Đảm bảo dữ liệu số
            for col in ['open', 'high', 'low', 'close']:
                df[col] = pd.to_numeric(df[col], errors='coerce')
            
            # Tính toán các chỉ số từ OHLC
            df["Price_Change"] = df["close"].diff()
            df["Return_%"] = df["close"].pct_change() * 100
            df["Log_Return"] = np.log(df["close"] / df["close"].shift(1))
            
            # Biến động trong ngày (High - Low)
            df["Daily_Range"] = df["high"] - df["low"]
            df["Daily_Range_%"] = (df["Daily_Range"] / df["open"]) * 100
            
            # Gap (Open - Previous Close)
            df["Gap"] = df["open"] - df["close"].shift(1)
            
            # Body size (Close - Open)
            df["Body"] = df["close"] - df["open"]
            df["Body_%"] = (df["Body"] / df["open"]) * 100
            
            # Tỷ lệ Body so với biên độ (High - Low) để xác định Doji chính xác hơn
            df["Body_Ratio"] = df["Body"].abs() / df["Daily_Range"]
            
            # Upper shadow (High - max(Open, Close))
            df["Upper_Shadow"] = df["high"] - df[["open", "close"]].max(axis=1)
            
            # Lower shadow (min(Open, Close) - Low)
            df["Lower_Shadow"] = df[["open", "close"]].min(axis=1) - df["low"]
            
            # ===== CHỈ BÁO KỸ THUẬT =====
            # RSI
            if len(df) >= 14:
                df["RSI_14"] = self.calculate_rsi(df["close"])
            
            # SMA
            if len(df) >= 3:
                df["SMA_3"] = df["close"].rolling(window=3).mean()
            if len(df) >= 5:
                df["SMA_5"] = df["close"].rolling(window=5).mean()
            if len(df) >= 10:
                df["SMA_10"] = df["close"].rolling(window=10).mean()
            if len(df) >= 20:
                df["SMA_20"] = df["close"].rolling(window=20).mean()
            
            # MACD
            if len(df) >= 26:
                exp1 = df["close"].ewm(span=12, adjust=False).mean()
                exp2 = df["close"].ewm(span=26, adjust=False).mean()
                df["MACD"] = exp1 - exp2
                df["Signal"] = df["MACD"].ewm(span=9, adjust=False).mean()
                df["MACD_Histogram"] = df["MACD"] - df["Signal"]
            
            # ===== PHÂN TÍCH HỒI GIÁ (Pullback/Retracement) =====
            # Xác định các đỉnh/đáy cục bộ (swing high/low)
            df["Swing_High"] = ((df["high"] > df["high"].shift(1)) & 
                               (df["high"] > df["high"].shift(-1)) & 
                               (df["high"] > df["high"].shift(2)) & 
                               (df["high"] > df["high"].shift(-2)))
            
            df["Swing_Low"] = ((df["low"] < df["low"].shift(1)) & 
                              (df["low"] < df["low"].shift(-1)) & 
                              (df["low"] < df["low"].shift(2)) & 
                              (df["low"] < df["low"].shift(-2)))
            
            # Lấy danh sách các đỉnh/đáy
            swing_highs = df[df["Swing_High"] == True].copy()
            swing_lows = df[df["Swing_Low"] == True].copy()
            
            # Phân tích hồi giá sau mỗi đợt tăng (pullback)
            pullback_data = []
            pullback_levels = []
            
            for i in range(5, len(df) - 1):
                # Tìm đáy gần nhất trước đó
                recent_lows = swing_lows[swing_lows.index < i]
                if len(recent_lows) > 0:
                    last_low_idx = recent_lows.index[-1]
                    last_low_price = recent_lows.loc[last_low_idx, "low"]
                    
                    # Tìm đỉnh gần nhất sau đáy đó
                    recent_highs = swing_highs[(swing_highs.index > last_low_idx) & (swing_highs.index < i)]
                    if len(recent_highs) > 0:
                        last_high_idx = recent_highs.index[-1]
                        last_high_price = recent_highs.loc[last_high_idx, "high"]
                        
                        # Kiểm tra nếu đáy trước < đỉnh sau (xu hướng tăng)
                        if last_low_price < last_high_price:
                            # Tính mức hồi giá hiện tại so với đỉnh
                            current_close = df.loc[i, "close"]
                            pullback_pct = ((last_high_price - current_close) / (last_high_price - last_low_price)) * 100
                            
                            # Nếu giá đang điều chỉnh từ đỉnh (pullback > 0)
                            if pullback_pct > 0 and current_close < last_high_price:
                                pullback_data.append({
                                    'date': df.loc[i, "time"],
                                    'pullback_pct': pullback_pct,
                                    'from_price': last_high_price,
                                    'to_price': current_close,
                                    'low_price': last_low_price
                                })
                                pullback_levels.append(pullback_pct)
            
            # Phân tích hồi giá sau mỗi đợt giảm (bounce)
            bounce_data = []
            bounce_levels = []
            
            for i in range(5, len(df) - 1):
                # Tìm đỉnh gần nhất trước đó
                recent_highs = swing_highs[swing_highs.index < i]
                if len(recent_highs) > 0:
                    last_high_idx = recent_highs.index[-1]
                    last_high_price = recent_highs.loc[last_high_idx, "high"]
                    
                    # Tìm đáy gần nhất sau đỉnh đó
                    recent_lows = swing_lows[(swing_lows.index > last_high_idx) & (swing_lows.index < i)]
                    if len(recent_lows) > 0:
                        last_low_idx = recent_lows.index[-1]
                        last_low_price = recent_lows.loc[last_low_idx, "low"]
                        
                        # Kiểm tra nếu đỉnh trước > đáy sau (xu hướng giảm)
                        if last_high_price > last_low_price:
                            # Tính mức hồi giá hiện tại so với đáy
                            current_close = df.loc[i, "close"]
                            bounce_pct = ((current_close - last_low_price) / (last_high_price - last_low_price)) * 100
                            
                            # Nếu giá đang hồi phục từ đáy (bounce > 0)
                            if bounce_pct > 0 and current_close > last_low_price:
                                bounce_data.append({
                                    'date': df.loc[i, "time"],
                                    'bounce_pct': bounce_pct,
                                    'from_price': last_low_price,
                                    'to_price': current_close,
                                    'high_price': last_high_price
                                })
                                bounce_levels.append(bounce_pct)
            
            # ===== PHÂN TÍCH XU HƯỚNG =====
            trend_analysis = {}
            if len(df) >= 5:
                x = np.arange(len(df))
                slope, intercept, r_value, p_value, std_err = stats.linregress(x, df['close'])
                r_squared = r_value ** 2
                
                # Tính độ dốc theo %/phiên
                avg_price = df['close'].mean()
                slope_pct_per_session = (slope / avg_price) * 100
                
                trend_analysis = {
                    'slope': slope,
                    'slope_pct_per_session': slope_pct_per_session,
                    'r_squared': r_squared,
                    'p_value': p_value,
                    'std_err': std_err
                }
                
                # Đánh giá độ tin cậy của xu hướng
                if r_squared > 0.7:
                    trend_reliability = "Rất cao"
                elif r_squared > 0.4:
                    trend_reliability = "Khá cao"
                else:
                    trend_reliability = "Thấp (nhiều nhiễu)"
                
                trend_analysis['reliability'] = trend_reliability
            
            # Thống kê hồi giá (pullback)
            avg_pullback = np.mean(pullback_levels) if pullback_levels else 0
            max_pullback = np.max(pullback_levels) if pullback_levels else 0
            min_pullback = np.min(pullback_levels) if pullback_levels else 0
            median_pullback = np.median(pullback_levels) if pullback_levels else 0
            std_pullback = np.std(pullback_levels) if pullback_levels else 0
            
            # Thống kê hồi phục (bounce)
            avg_bounce = np.mean(bounce_levels) if bounce_levels else 0
            max_bounce = np.max(bounce_levels) if bounce_levels else 0
            min_bounce = np.min(bounce_levels) if bounce_levels else 0
            median_bounce = np.median(bounce_levels) if bounce_levels else 0
            std_bounce = np.std(bounce_levels) if bounce_levels else 0
            
            # Phân phối theo Fibonacci levels
            fib_levels = [0.236, 0.382, 0.5, 0.618, 0.786]
            pullback_distribution = {}
            bounce_distribution = {}
            
            for level in fib_levels:
                if pullback_levels:
                    pullback_distribution[level] = sum(1 for p in pullback_levels if p >= level*100) / len(pullback_levels) * 100
                else:
                    pullback_distribution[level] = 0
                    
                if bounce_levels:
                    bounce_distribution[level] = sum(1 for b in bounce_levels if b >= level*100) / len(bounce_levels) * 100
                else:
                    bounce_distribution[level] = 0
            
            # Lấy các phiên hồi giá gần nhất
            recent_pullbacks = pullback_data[-5:] if len(pullback_data) >= 5 else pullback_data
            recent_bounces = bounce_data[-5:] if len(bounce_data) >= 5 else bounce_data
            
            # Tính độ biến động
            volatility = df["Return_%"].std()
            
            # Biến động toàn bộ giai đoạn
            total_return = ((df["close"].iloc[-1] - df["close"].iloc[0]) / df["close"].iloc[0]) * 100
            
            # Thống kê thêm
            max_price = df["high"].max()
            min_price = df["low"].min()
            avg_close = df["close"].mean()
            price_range = max_price - min_price
            
            # Thống kê phiên tăng/giảm
            up_days = (df["Price_Change"] > 0).sum()
            down_days = (df["Price_Change"] < 0).sum()
            unchanged_days = (df["Price_Change"] == 0).sum()
            
            # Thống kê về biến động ngày
            avg_daily_range = df["Daily_Range"].mean()
            max_daily_range = df["Daily_Range"].max()
            avg_daily_range_pct = df["Daily_Range_%"].mean()
            
            # Thống kê về Gap (bao gồm cả Gap = 0)
            gap_up_days = (df["Gap"] > 0).sum()
            gap_down_days = (df["Gap"] < 0).sum()
            gap_zero_days = (df["Gap"] == 0).sum()
            
            # Thống kê về Body (nến) - sử dụng Body_Ratio để xác định Doji
            bullish_days = (df["Body"] > 0).sum()
            bearish_days = (df["Body"] < 0).sum()
            # Doji được định nghĩa là Body_Ratio < 0.1 (Body < 10% của biên độ High-Low)
            doji_threshold = 0.1
            doji_days = (df["Body_Ratio"] < doji_threshold).sum()
            
            # RSI hiện tại
            current_rsi = df["RSI_14"].iloc[-1] if "RSI_14" in df.columns and not pd.isna(df["RSI_14"].iloc[-1]) else None
            
            # In kết quả
            print("\n" + "="*70)
            print(f"📊 PHÂN TÍCH BIẾN ĐỘNG GIÁ (OHLC)")
            print(f"📁 File: {self.file_name}")
            print("="*70)
            print(f"📅 Kỳ phân tích: {df['time'].min().strftime('%d/%m/%Y')} → {df['time'].max().strftime('%d/%m/%Y')}")
            print(f"📈 Số phiên giao dịch: {len(df)}")
            print("-"*70)
            
            # Thống kê giá cơ bản
            print(f"💰 Thống kê giá:")
            print(f"   - Giá mở cửa đầu kỳ: {df['open'].iloc[0]:,.2f} VND")
            print(f"   - Giá đóng cửa cuối kỳ: {df['close'].iloc[-1]:,.2f} VND")
            print(f"   - Cao nhất kỳ: {max_price:,.2f} VND")
            print(f"   - Thấp nhất kỳ: {min_price:,.2f} VND")
            print(f"   - Giá đóng cửa TB: {avg_close:,.2f} VND")
            print(f"   - Biên độ kỳ: {price_range:,.2f} VND")
            print("-"*70)
            
            # Thống kê biến động
            print(f"📊 Biến động:")
            print(f"   - Tổng biến động: {total_return:.2f}%")
            print(f"   - Độ biến động (Volatility): {volatility:.2f}%")
            if current_rsi is not None:
                rsi_status = "Quá mua" if current_rsi > 70 else "Quá bán" if current_rsi < 30 else "Trung lập"
                print(f"   - RSI (14): {current_rsi:.2f} - {rsi_status}")
            print("-"*70)
            
            # Thống kê biến động ngày
            print(f"📊 Biến động trong ngày:")
            print(f"   - Biến động ngày TB: {avg_daily_range:,.2f} VND ({avg_daily_range_pct:.2f}%)")
            print(f"   - Biến động ngày lớn nhất: {max_daily_range:,.2f} VND")
            print(f"   - Phiên tăng giá: {up_days} ({up_days/len(df)*100:.1f}%)")
            print(f"   - Phiên giảm giá: {down_days} ({down_days/len(df)*100:.1f}%)")
            print(f"   - Phiên đi ngang: {unchanged_days} ({unchanged_days/len(df)*100:.1f}%)")
            print("-"*70)
            
            # Thống kê nến
            print(f"🕯️ Phân tích nến (Candlestick):")
            print(f"   - Nến xanh (Bullish): {bullish_days} phiên ({bullish_days/len(df)*100:.1f}%)")
            print(f"   - Nến đỏ (Bearish): {bearish_days} phiên ({bearish_days/len(df)*100:.1f}%)")
            print(f"   - Nến Doji (Body < 10% biên độ): {doji_days} phiên ({doji_days/len(df)*100:.1f}%)")
            print(f"   - Gap tăng: {gap_up_days} phiên ({gap_up_days/len(df)*100:.1f}%)")
            print(f"   - Gap giảm: {gap_down_days} phiên ({gap_down_days/len(df)*100:.1f}%)")
            print(f"   - Gap bằng 0: {gap_zero_days} phiên ({gap_zero_days/len(df)*100:.1f}%)")
            print("-"*70)
            
            # ===== PHÂN TÍCH HỒI GIÁ =====
            print(f"🔄 PHÂN TÍCH HỒI GIÁ (Pullback/Retracement)")
            print("-"*70)
            
            if pullback_levels:
                print(f"📉 Hồi giá sau đợt tăng (Pullback):")
                print(f"   - Số lần hồi giá: {len(pullback_levels)}")
                print(f"   - Mức hồi giá TB: {avg_pullback:.2f}%")
                print(f"   - Mức hồi giá nhỏ nhất: {min_pullback:.2f}%")
                print(f"   - Mức hồi giá lớn nhất: {max_pullback:.2f}%")
                print(f"   - Trung vị: {median_pullback:.2f}%")
                print(f"   - Độ lệch chuẩn: {std_pullback:.2f}%")
                print(f"\n   📊 Phân phối theo Fibonacci:")
                for level in fib_levels:
                    pct = pullback_distribution[level]
                    bar = "█" * int(pct/5) + "░" * (20 - int(pct/5))
                    print(f"      {level*100:>6.1f}%: {bar} {pct:.1f}%")
            else:
                print(f"📉 Hồi giá sau đợt tăng: Không có dữ liệu đủ để phân tích")
            
            print()
            
            if bounce_levels:
                print(f"📈 Hồi phục sau đợt giảm (Bounce):")
                print(f"   - Số lần hồi phục: {len(bounce_levels)}")
                print(f"   - Mức hồi phục TB: {avg_bounce:.2f}%")
                print(f"   - Mức hồi phục nhỏ nhất: {min_bounce:.2f}%")
                print(f"   - Mức hồi phục lớn nhất: {max_bounce:.2f}%")
                print(f"   - Trung vị: {median_bounce:.2f}%")
                print(f"   - Độ lệch chuẩn: {std_bounce:.2f}%")
                print(f"\n   📊 Phân phối theo Fibonacci:")
                for level in fib_levels:
                    pct = bounce_distribution[level]
                    bar = "█" * int(pct/5) + "░" * (20 - int(pct/5))
                    print(f"      {level*100:>6.1f}%: {bar} {pct:.1f}%")
            else:
                print(f"📈 Hồi phục sau đợt giảm: Không có dữ liệu đủ để phân tích")
            
            print("-"*70)
            
            # ===== PHÂN TÍCH XU HƯỚNG =====
            if trend_analysis:
                print(f"📈 PHÂN TÍCH XU HƯỚNG:")
                print(f"   - Độ dốc xu hướng: {trend_analysis['slope']:.4f} VND/phiên")
                print(f"   - Độ dốc xu hướng: {trend_analysis['slope_pct_per_session']:.4f} %/phiên")
                print(f"   - R-squared: {trend_analysis['r_squared']:.4f}")
                print(f"   - Độ tin cậy: {trend_analysis['reliability']}")
                if trend_analysis['r_squared'] > 0.7:
                    print(f"   - Xu hướng rất rõ ràng")
                elif trend_analysis['r_squared'] > 0.4:
                    print(f"   - Xu hướng khá rõ ràng")
                else:
                    print(f"   - Xu hướng không rõ ràng, nhiều nhiễu")
                print("-"*70)
            
            # Hiển thị các phiên hồi giá gần nhất
            if recent_pullbacks:
                print(f"\n🕐 Các phiên hồi giá gần nhất (Pullback):")
                for i, pb in enumerate(recent_pullbacks[::-1], 1):
                    date_str = pb['date'].strftime('%d/%m')
                    print(f"   {i}. {date_str}: Hồi {pb['pullback_pct']:.1f}% (Từ {pb['from_price']:,.0f} → {pb['to_price']:,.0f})")
            
            if recent_bounces:
                print(f"\n🕐 Các phiên hồi phục gần nhất (Bounce):")
                for i, bo in enumerate(recent_bounces[::-1], 1):
                    date_str = bo['date'].strftime('%d/%m')
                    print(f"   {i}. {date_str}: Hồi {bo['bounce_pct']:.1f}% (Từ {bo['from_price']:,.0f} → {bo['to_price']:,.0f})")
            
            print("-"*70)
            
            # Đánh giá xu hướng
            if total_return > 2:
                trend = "TĂNG MẠNH 📈"
            elif total_return > 0:
                trend = "TĂNG NHẸ 📈"
            elif total_return > -2:
                trend = "ĐI NGANG ➡️"
            elif total_return > -5:
                trend = "GIẢM NHẸ 📉"
            else:
                trend = "GIẢM MẠNH 📉"
            
            # Đánh giá rủi ro
            if volatility < 1:
                risk = "Thấp 🟢"
            elif volatility < 2.5:
                risk = "Trung bình 🟡"
            else:
                risk = "Cao 🔴"
            
            # Đánh giá biến động
            if avg_daily_range_pct < 1:
                range_assessment = "Thấp (ít biến động)"
            elif avg_daily_range_pct < 2.5:
                range_assessment = "Trung bình"
            else:
                range_assessment = "Cao (biến động mạnh)"
            
            # Đánh giá hồi giá
            if pullback_levels:
                if avg_pullback < 30:
                    pullback_assessment = "Hồi giá yếu (giá còn tăng tiếp)"
                elif avg_pullback < 50:
                    pullback_assessment = "Hồi giá trung bình (có thể tiếp tục xu hướng)"
                elif avg_pullback < 70:
                    pullback_assessment = "Hồi giá mạnh (có thể đảo chiều)"
                else:
                    pullback_assessment = "Hồi giá rất mạnh (đảo chiều cao)"
            else:
                pullback_assessment = "Không đủ dữ liệu"
                
            print(f"🎯 Nhận định:")
            print(f"   - Xu hướng chính: {trend}")
            print(f"   - Mức độ rủi ro: {risk}")
            print(f"   - Biến động ngày: {range_assessment}")
            print(f"   - Hồi giá TB: {pullback_assessment}")
            if current_rsi is not None:
                print(f"   - RSI: {current_rsi:.2f} ({rsi_status})")
            print("="*70 + "\n")
            
            # Lưu dữ liệu đã xử lý vào context
            self.assistant.context["price_data"] = df
            self.assistant.context["price_analysis"] = {
                "total_return": total_return,
                "volatility": volatility,
                "trend": trend,
                "risk": risk,
                "file": self.file_name,
                "avg_daily_range": avg_daily_range,
                "avg_daily_range_pct": avg_daily_range_pct,
                "bullish_days": bullish_days,
                "bearish_days": bearish_days,
                "doji_days": doji_days,
                "up_days": up_days,
                "down_days": down_days,
                "current_rsi": current_rsi,
                "trend_analysis": trend_analysis,
                # Thêm dữ liệu hồi giá
                "pullback": {
                    "count": len(pullback_levels),
                    "avg": avg_pullback,
                    "max": max_pullback,
                    "min": min_pullback,
                    "median": median_pullback,
                    "std": std_pullback,
                    "distribution": pullback_distribution,
                    "recent": recent_pullbacks[-3:] if recent_pullbacks else []
                },
                "bounce": {
                    "count": len(bounce_levels),
                    "avg": avg_bounce,
                    "max": max_bounce,
                    "min": min_bounce,
                    "median": median_bounce,
                    "std": std_bounce,
                    "distribution": bounce_distribution,
                    "recent": recent_bounces[-3:] if recent_bounces else []
                },
                "pullback_assessment": pullback_assessment,
                "gap_stats": {
                    "up": gap_up_days,
                    "down": gap_down_days,
                    "zero": gap_zero_days
                }
            }
            
            # Tự động lưu biểu đồ sau khi phân tích
            print("📊 Đang tạo và lưu biểu đồ OHLC...")
            self.save_chart()
            
            # Tự động tạo báo cáo
            print("📄 Đang tạo báo cáo...")
            self.generate_report()
            
        except Exception as e:
            print(f"⚠️ Lỗi khi phân tích: {e}")
            import traceback
            traceback.print_exc()
            
        return True
    
    def generate_report(self):
        """Tạo báo cáo phân tích tổng hợp"""
        df = self.load_data()
        if df is None or df.empty:
            print("❌ Không có dữ liệu để tạo báo cáo")
            return True
            
        analysis = self.assistant.context.get('price_analysis', {})
        
        # Tạo tên file báo cáo
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base_name = os.path.splitext(os.path.basename(self.file_name))[0]
        report_filename = f"{base_name}_report_{timestamp}.txt"
        report_path = os.path.join(self.report_folder, report_filename)
        
        # Lấy dữ liệu pullback và bounce
        pullback = analysis.get('pullback', {})
        bounce = analysis.get('bounce', {})
        trend_analysis = analysis.get('trend_analysis', {})
        gap_stats = analysis.get('gap_stats', {})
        
        # Tạo nội dung báo cáo
        report = []
        report.append("=" * 70)
        report.append(f"📊 BÁO CÁO PHÂN TÍCH CỔ PHIẾU")
        report.append(f"📁 File: {os.path.basename(self.file_name)}")
        report.append(f"📅 Ngày tạo: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        report.append("=" * 70)
        
        if df is not None:
            report.append(f"\n📅 Kỳ phân tích: {df['time'].min().strftime('%d/%m/%Y')} → {df['time'].max().strftime('%d/%m/%Y')}")
            report.append(f"📈 Số phiên giao dịch: {len(df)}")
        
        report.append("\n" + "-" * 70)
        report.append("💰 THÔNG TIN GIÁ")
        report.append("-" * 70)
        if df is not None:
            report.append(f"  - Giá mở cửa đầu kỳ: {df['open'].iloc[0]:,.2f} VND")
            report.append(f"  - Giá đóng cửa cuối kỳ: {df['close'].iloc[-1]:,.2f} VND")
            report.append(f"  - Cao nhất kỳ: {df['high'].max():,.2f} VND")
            report.append(f"  - Thấp nhất kỳ: {df['low'].min():,.2f} VND")
            report.append(f"  - Giá đóng cửa TB: {df['close'].mean():,.2f} VND")
        
        report.append("\n" + "-" * 70)
        report.append("📊 BIẾN ĐỘNG")
        report.append("-" * 70)
        report.append(f"  - Tổng biến động: {analysis.get('total_return', 0):.2f}%")
        report.append(f"  - Độ biến động (Volatility): {analysis.get('volatility', 0):.2f}%")
        if analysis.get('current_rsi') is not None:
            rsi = analysis['current_rsi']
            rsi_status = "Quá mua" if rsi > 70 else "Quá bán" if rsi < 30 else "Trung lập"
            report.append(f"  - RSI (14): {rsi:.2f} - {rsi_status}")
        
        report.append("\n" + "-" * 70)
        report.append("🕯️ PHÂN TÍCH NẾN")
        report.append("-" * 70)
        report.append(f"  - Nến xanh (Bullish): {analysis.get('bullish_days', 0)} phiên")
        report.append(f"  - Nến đỏ (Bearish): {analysis.get('bearish_days', 0)} phiên")
        report.append(f"  - Nến Doji (Body < 10% biên độ): {analysis.get('doji_days', 0)} phiên")
        report.append(f"  - Gap tăng: {gap_stats.get('up', 0)} phiên")
        report.append(f"  - Gap giảm: {gap_stats.get('down', 0)} phiên")
        report.append(f"  - Gap bằng 0: {gap_stats.get('zero', 0)} phiên")
        
        report.append("\n" + "-" * 70)
        report.append("🔄 PHÂN TÍCH HỒI GIÁ")
        report.append("-" * 70)
        
        if pullback.get('count', 0) > 0:
            report.append(f"\n📉 Hồi giá sau đợt tăng (Pullback):")
            report.append(f"  - Số lần: {pullback['count']}")
            report.append(f"  - Trung bình: {pullback['avg']:.2f}%")
            report.append(f"  - Nhỏ nhất: {pullback['min']:.2f}%")
            report.append(f"  - Lớn nhất: {pullback['max']:.2f}%")
            report.append(f"  - Trung vị: {pullback['median']:.2f}%")
        else:
            report.append("\n📉 Hồi giá sau đợt tăng: Không có dữ liệu")
        
        if bounce.get('count', 0) > 0:
            report.append(f"\n📈 Hồi phục sau đợt giảm (Bounce):")
            report.append(f"  - Số lần: {bounce['count']}")
            report.append(f"  - Trung bình: {bounce['avg']:.2f}%")
            report.append(f"  - Nhỏ nhất: {bounce['min']:.2f}%")
            report.append(f"  - Lớn nhất: {bounce['max']:.2f}%")
            report.append(f"  - Trung vị: {bounce['median']:.2f}%")
        else:
            report.append("\n📈 Hồi phục sau đợt giảm: Không có dữ liệu")
        
        if trend_analysis:
            report.append("\n" + "-" * 70)
            report.append("📈 PHÂN TÍCH XU HƯỚNG")
            report.append("-" * 70)
            report.append(f"  - Độ dốc xu hướng: {trend_analysis.get('slope', 0):.4f} VND/phiên")
            report.append(f"  - Độ dốc xu hướng: {trend_analysis.get('slope_pct_per_session', 0):.4f} %/phiên")
            report.append(f"  - R-squared: {trend_analysis.get('r_squared', 0):.4f}")
            report.append(f"  - Độ tin cậy: {trend_analysis.get('reliability', 'N/A')}")
        
        report.append("\n" + "-" * 70)
        report.append("🎯 NHẬN ĐỊNH")
        report.append("-" * 70)
        report.append(f"  - Xu hướng chính: {analysis.get('trend', 'N/A')}")
        report.append(f"  - Mức độ rủi ro: {analysis.get('risk', 'N/A')}")
        report.append(f"  - Biến động ngày TB: {analysis.get('avg_daily_range_pct', 0):.2f}%")
        report.append(f"  - Hồi giá TB: {analysis.get('pullback_assessment', 'N/A')}")
        report.append("=" * 70)
        
        # Ghi báo cáo
        try:
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(report))
            
            # In ra console
            print("\n" + '\n'.join(report))
            print(f"\n✅ Đã lưu báo cáo tại: {report_path}")
            print(f"📊 Kích thước file: {os.path.getsize(report_path) / 1024:.1f} KB")
            
            # Lưu đường dẫn vào context
            self.assistant.context["last_report_path"] = report_path
            
        except Exception as e:
            print(f"⚠️ Lỗi khi lưu báo cáo: {e}")
        
        return True
    
    def save_chart(self, filename=None):
        """Lưu biểu đồ giá OHLC vào file"""
        df = self.load_data()
        if df is None or df.empty:
            return True
            
        try:
            # Tạo tên file nếu không được chỉ định
            if filename is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                base_name = os.path.splitext(os.path.basename(self.file_name))[0]
                filename = f"{base_name}_ohlc_analysis_{timestamp}.png"
            
            # Đảm bảo đường dẫn đầy đủ
            filepath = os.path.join(self.chart_folder, filename)
            
            # Tạo biểu đồ với kích thước lớn hơn để hiển thị nhiều thông tin
            fig = plt.figure(figsize=(18, 14))
            
            # Sử dụng GridSpec để tạo layout linh hoạt
            gs = fig.add_gridspec(3, 3, hspace=0.3, wspace=0.3)
            
            # Biểu đồ 1: Giá đóng cửa và SMA (hàng 1, cột 1-2)
            ax1 = fig.add_subplot(gs[0, 0:2])
            ax1.plot(df["time"], df["close"], label="Giá đóng cửa", linewidth=2, color="blue")
            
            # Vẽ SMA
            if "SMA_3" in df.columns:
                ax1.plot(df["time"], df["SMA_3"], label="SMA 3", linewidth=1.5, linestyle="--", color="orange")
            if "SMA_5" in df.columns:
                ax1.plot(df["time"], df["SMA_5"], label="SMA 5", linewidth=1.5, linestyle="--", color="green")
            if "SMA_10" in df.columns:
                ax1.plot(df["time"], df["SMA_10"], label="SMA 10", linewidth=1.5, linestyle="--", color="red")
            if "SMA_20" in df.columns:
                ax1.plot(df["time"], df["SMA_20"], label="SMA 20", linewidth=1.5, linestyle="--", color="purple")
            
            ax1.set_title(f"Giá đóng cửa và SMA - {os.path.basename(self.file_name)}", fontsize=12, fontweight="bold")
            ax1.set_ylabel("Giá (VND)", fontsize=10)
            ax1.grid(True, alpha=0.3)
            ax1.legend(loc="upper left")
            ax1.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
            ax1.xaxis.set_major_locator(mdates.DayLocator(interval=1))
            
            # Biểu đồ 2: Candlestick (nến) - hàng 1, cột 3
            ax2 = fig.add_subplot(gs[0, 2])
            for i in range(len(df)):
                date = df["time"].iloc[i]
                open_price = df["open"].iloc[i]
                close_price = df["close"].iloc[i]
                high_price = df["high"].iloc[i]
                low_price = df["low"].iloc[i]
                
                # Màu nến
                color = "green" if close_price >= open_price else "red"
                
                # Vẽ thân nến
                ax2.plot([date, date], [open_price, close_price], color=color, linewidth=3, alpha=0.7)
                # Vẽ bóng nến
                ax2.plot([date, date], [high_price, low_price], color=color, linewidth=1, alpha=0.5)
            
            ax2.set_title("Biểu đồ nến (Candlestick)", fontsize=12, fontweight="bold")
            ax2.set_ylabel("Giá (VND)", fontsize=10)
            ax2.grid(True, alpha=0.2)
            ax2.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
            ax2.xaxis.set_major_locator(mdates.DayLocator(interval=1))
            
            # Biểu đồ 3: Biến động trong ngày (hàng 2, cột 1)
            ax3 = fig.add_subplot(gs[1, 0])
            ax3.bar(df["time"], df["Daily_Range_%"], color="blue", alpha=0.6, width=0.8)
            ax3.axhline(y=df["Daily_Range_%"].mean(), color="red", linestyle="--", 
                       label=f"TB: {df['Daily_Range_%'].mean():.2f}%")
            ax3.set_title("Biến động trong ngày (% so với giá mở cửa)", fontsize=12, fontweight="bold")
            ax3.set_ylabel("Biến động (%)", fontsize=10)
            ax3.grid(True, alpha=0.3)
            ax3.legend()
            ax3.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
            ax3.xaxis.set_major_locator(mdates.DayLocator(interval=1))
            
            # Biểu đồ 4: Phân phối nến (hàng 2, cột 2)
            ax4 = fig.add_subplot(gs[1, 1])
            bullish_days = (df["Body"] > 0).sum()
            bearish_days = (df["Body"] < 0).sum()
            # Sử dụng Body_Ratio để xác định Doji
            doji_threshold = 0.1
            doji_days = (df["Body_Ratio"] < doji_threshold).sum()
            
            colors_candle = ["green", "red", "gray"]
            labels = [f"Nến xanh\n{bullish_days} ({bullish_days/len(df)*100:.1f}%)", 
                     f"Nến đỏ\n{bearish_days} ({bearish_days/len(df)*100:.1f}%)",
                     f"Doji\n{doji_days} ({doji_days/len(df)*100:.1f}%)"]
            sizes = [bullish_days, bearish_days, doji_days]
            
            if sum(sizes) > 0:
                ax4.pie(sizes, labels=labels, colors=colors_candle, autopct="%1.1f%%", 
                       startangle=90, explode=[0.02, 0.02, 0.02])
                ax4.set_title("Phân phối nến", fontsize=12, fontweight="bold")
            else:
                ax4.text(0.5, 0.5, "Không đủ dữ liệu\nđể phân tích", 
                        ha="center", va="center", transform=ax4.transAxes, fontsize=14)
                ax4.set_title("Phân phối nến", fontsize=12, fontweight="bold")
            
            # Biểu đồ 5: Phân phối hồi giá (Pullback) - hàng 2, cột 3
            ax5 = fig.add_subplot(gs[1, 2])
            analysis = self.assistant.context.get('price_analysis', {})
            pullback_data = analysis.get('pullback', {})
            
            if pullback_data.get('count', 0) > 0:
                distribution = pullback_data.get('distribution', {})
                if distribution:
                    levels = list(distribution.keys())
                    pcts = list(distribution.values())
                    bars = ax5.bar([f"{l*100:.0f}%" for l in levels], pcts, color='orange', alpha=0.7)
                    ax5.set_title("Phân phối hồi giá (Pullback)", fontsize=12, fontweight="bold")
                    ax5.set_ylabel("% phiên đạt mức hồi", fontsize=10)
                    ax5.set_xlabel("Mức hồi giá", fontsize=10)
                    ax5.grid(True, alpha=0.3, axis='y')
                    for bar, pct in zip(bars, pcts):
                        ax5.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 2, 
                                f"{pct:.1f}%", ha='center', va='bottom', fontsize=8)
            else:
                ax5.text(0.5, 0.5, "Không có dữ liệu\nhồi giá (Pullback)", 
                        ha="center", va="center", transform=ax5.transAxes, fontsize=12)
                ax5.set_title("Phân phối hồi giá (Pullback)", fontsize=12, fontweight="bold")
            
            # Biểu đồ 6: Phân phối hồi phục (Bounce) - hàng 3, cột 1
            ax6 = fig.add_subplot(gs[2, 0])
            bounce_data = analysis.get('bounce', {})
            
            if bounce_data.get('count', 0) > 0:
                distribution = bounce_data.get('distribution', {})
                if distribution:
                    levels = list(distribution.keys())
                    pcts = list(distribution.values())
                    bars = ax6.bar([f"{l*100:.0f}%" for l in levels], pcts, color='green', alpha=0.7)
                    ax6.set_title("Phân phối hồi phục (Bounce)", fontsize=12, fontweight="bold")
                    ax6.set_ylabel("% phiên đạt mức hồi", fontsize=10)
                    ax6.set_xlabel("Mức hồi phục", fontsize=10)
                    ax6.grid(True, alpha=0.3, axis='y')
                    for bar, pct in zip(bars, pcts):
                        ax6.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 2, 
                                f"{pct:.1f}%", ha='center', va='bottom', fontsize=8)
            else:
                ax6.text(0.5, 0.5, "Không có dữ liệu\nhồi phục (Bounce)", 
                        ha="center", va="center", transform=ax6.transAxes, fontsize=12)
                ax6.set_title("Phân phối hồi phục (Bounce)", fontsize=12, fontweight="bold")
            
            # Biểu đồ 7: Thông tin hồi giá gần nhất - hàng 3, cột 2-3
            ax7 = fig.add_subplot(gs[2, 1:3])
            ax7.axis('off')
            
            recent_pullbacks = pullback_data.get('recent', [])
            recent_bounces = bounce_data.get('recent', [])
            
            info_text = "THONG TIN HOI GIA GAN NHAT\n"
            info_text += "="*40 + "\n\n"
            
            if recent_pullbacks:
                info_text += "HOI GIA (Pullback) - 3 phien gan nhat:\n"
                for i, pb in enumerate(recent_pullbacks, 1):
                    date_str = pb['date'].strftime('%d/%m/%Y') if hasattr(pb['date'], 'strftime') else str(pb['date'])
                    info_text += f"  {i}. {date_str}: {pb['pullback_pct']:.1f}% (Tu {pb['from_price']:,.0f} -> {pb['to_price']:,.0f})\n"
            else:
                info_text += "HOI GIA: Chua co du lieu\n"
            
            info_text += "\n"
            
            if recent_bounces:
                info_text += "HOI PHUC (Bounce) - 3 phien gan nhat:\n"
                for i, bo in enumerate(recent_bounces, 1):
                    date_str = bo['date'].strftime('%d/%m/%Y') if hasattr(bo['date'], 'strftime') else str(bo['date'])
                    info_text += f"  {i}. {date_str}: {bo['bounce_pct']:.1f}% (Tu {bo['from_price']:,.0f} -> {bo['to_price']:,.0f})\n"
            else:
                info_text += "HOI PHUC: Chua co du lieu\n"
            
            # Thêm thống kê tóm tắt
            info_text += "\n" + "="*40 + "\n"
            info_text += f"Pullback TB: {pullback_data.get('avg', 0):.2f}%  |  Bounce TB: {bounce_data.get('avg', 0):.2f}%\n"
            info_text += f"Pullback Min: {pullback_data.get('min', 0):.2f}%  |  Bounce Min: {bounce_data.get('min', 0):.2f}%\n"
            info_text += f"Pullback Max: {pullback_data.get('max', 0):.2f}%  |  Bounce Max: {bounce_data.get('max', 0):.2f}%\n"
            
            ax7.text(0.05, 0.95, info_text, transform=ax7.transAxes, fontsize=10,
                    verticalalignment='top', fontfamily='monospace',
                    bbox=dict(boxstyle="round", facecolor="lightblue", alpha=0.3))
            
            # Thêm thông tin thống kê tổng quát vào cuối biểu đồ
            trend_analysis = analysis.get('trend_analysis', {})
            slope_pct = trend_analysis.get('slope_pct_per_session', 0)
            stats_text = f"""
            File: {os.path.basename(self.file_name)}
            Tong bien dong: {analysis.get('total_return', 0):.2f}%
            Volatility: {analysis.get('volatility', 0):.2f}%
            Do doc xu huong: {slope_pct:.4f} %/phien
            So phien: {len(df)}
            Xu huong: {analysis.get('trend', 'N/A')}
            Bien dong ngay TB: {analysis.get('avg_daily_range_pct', 0):.2f}%
            """
            fig.text(0.02, 0.02, stats_text, fontsize=9, 
                    bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.5))
            
            # Sử dụng subplots_adjust thay vì tight_layout để tránh lỗi
            plt.subplots_adjust(left=0.05, right=0.95, top=0.95, bottom=0.05)
            
            # Lưu biểu đồ
            plt.savefig(filepath, dpi=300, bbox_inches="tight")
            plt.close()
            
            print(f"✅ Đã lưu biểu đồ tại: {filepath}")
            print(f"📊 Kích thước file: {os.path.getsize(filepath) / 1024:.1f} KB")
            
            # Lưu đường dẫn vào context
            self.assistant.context["last_chart_path"] = filepath
            
        except ImportError:
            print("⚠️ Chưa cài đặt matplotlib. Vui lòng cài đặt: pip install matplotlib")
        except Exception as e:
            print(f"⚠️ Lỗi khi lưu biểu đồ: {e}")
            import traceback
            traceback.print_exc()
            
        return True

# Thêm plugin_info
plugin_info = {
    "enabled": True,
    "register": register,
    "command_handle": [
        "phân tích giá",
        "phân tích vci", 
        "phân tích gas",
        "biến động giá",
        "lưu biểu đồ",
        "đổi file",
        "tải dữ liệu",
        "phân tích",
        "dùng file data.xls",
        "dùng file",
        "hồi giá",
        "pullback",
        "báo cáo",
        "report",
        "xu hướng",
        "trend",
        "rsi",
        "macd"
    ],
    "description": "Phân tích biến động giá cổ phiếu từ dữ liệu OHLC với các chỉ báo kỹ thuật và phân tích hồi giá",
    "version": "2.1.1"
}
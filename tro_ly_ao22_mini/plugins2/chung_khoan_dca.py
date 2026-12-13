# dca_strategy.py
# Plugin chiến lược DCA (Dollar Cost Averaging) cho Asi-86
# cho nhập số thập phân
import pandas as pd
import numpy as np

class DCAStrategy:
    """Chiến lược DCA với tín hiệu mua +/-15%"""
    
    def __init__(self):
        self.P1 = 100.0       # giá mua ban đầu (cho phép float)
        self.q = 1            # số cổ phiếu mỗi lần mua
        self.alpha = 0.15     # ngưỡng +/-15%
        self.n_steps = 30     # số lần mua tiếp theo
        self.signals = [
            -1, -1, -1, -1, +1,
            +1, -1, +1, -1, +1,
            -1, -1, +1, -1, +1,
            -1, +1, -1, +1, -1
        ]
        
        # Trạng thái hiện tại
        self.prices = []
        self.avg_price = 0.0
        self.total_shares = 0
        self.total_cost = 0.0
        self.records = []
        self.is_initialized = False
        self.signal_pattern_name = "Xen kẽ mặc định"
        
    def initialize(self):
        """Khởi tạo chiến lược"""
        self.prices = [self.P1]
        self.avg_price = self.P1
        self.total_shares = self.q
        self.total_cost = self.P1 * self.q
        self.is_initialized = True
        
        self.records = []
        self.records.append({
            "step": 1,
            "signal": 0,
            "buy_price": round(self.P1, 4),
            "avg_price": round(self.avg_price, 4),
            "shares": self.total_shares,
            "capital": round(self.total_cost, 2)
        })
        
        return f"✅ Đã khởi tạo DCA với giá đầu vào {self.P1:.4f}, cổ phiếu {self.q}, ngưỡng {self.alpha*100}%"
    
    def set_signals(self, signals, pattern_name="Tùy chỉnh"):
        """Thiết lập tín hiệu mới"""
        if len(signals) >= self.n_steps:
            self.signals = signals[:self.n_steps]
        else:
            self.signals = signals + [-1] * (self.n_steps - len(signals))
        self.signal_pattern_name = pattern_name
        self.is_initialized = False
        return f"✅ Đã thiết lập chuỗi tín hiệu: {pattern_name} ({len(self.signals)} bước)"
    
    def generate_all_up(self):
        """Tạo chuỗi toàn tăng (+1)"""
        signals = [1] * self.n_steps
        return self.set_signals(signals, "Toàn tăng (+1)")
    
    def generate_all_down(self):
        """Tạo chuỗi toàn giảm (-1)"""
        signals = [-1] * self.n_steps
        return self.set_signals(signals, "Toàn giảm (-1)")
    
    def generate_alternating(self):
        """Tạo chuỗi xen kẽ (+1, -1)"""
        signals = [1 if i % 2 == 0 else -1 for i in range(self.n_steps)]
        return self.set_signals(signals, "Xen kẽ (+1,-1)")
    
    def generate_random(self, seed=None):
        """Tạo chuỗi ngẫu nhiên"""
        if seed is not None:
            np.random.seed(seed)
        signals = np.random.choice([-1, 1], size=self.n_steps).tolist()
        return self.set_signals(signals, f"Ngẫu nhiên (seed={seed})")
    
    def generate_percent(self, up_percent):
        """Tạo chuỗi với tỷ lệ % tăng nhất định"""
        up_count = int(self.n_steps * up_percent / 100)
        down_count = self.n_steps - up_count
        signals = [1] * up_count + [-1] * down_count
        np.random.shuffle(signals)
        return self.set_signals(signals, f"{up_percent}% tăng, {100-up_percent}% giảm")
    
    def generate_pattern(self, pattern):
        """Tạo chuỗi theo pattern lặp lại"""
        signals = []
        while len(signals) < self.n_steps:
            signals.extend(pattern)
        signals = signals[:self.n_steps]
        pattern_str = ",".join([str(x) for x in pattern])
        return self.set_signals(signals, f"Pattern [{pattern_str}]")
    
    def show_signals(self):
        """Hiển thị chuỗi tín hiệu hiện tại"""
        if not self.signals:
            return "⚠️ Chưa có tín hiệu"
        
        result = f"📊 CHUỖI TÍN HIỆU: {self.signal_pattern_name}\n"
        result += "=" * 60 + "\n"
        
        # Hiển thị theo hàng 10 số
        for i in range(0, len(self.signals), 10):
            chunk = self.signals[i:i+10]
            chunk_str = " ".join([f"{s:>+2}" for s in chunk])
            result += f"Bước {i+1:>2}-{min(i+10, len(self.signals)):>2}: {chunk_str}\n"
        
        result += "=" * 60 + "\n"
        
        # Thống kê nhanh
        up_count = sum(1 for s in self.signals if s > 0)
        down_count = sum(1 for s in self.signals if s < 0)
        result += f"Tăng: {up_count} lần ({up_count/len(self.signals)*100:.1f}%) | "
        result += f"Giảm: {down_count} lần ({down_count/len(self.signals)*100:.1f}%)\n"
        
        return result
    
    def run_simulation(self):
        """Chạy mô phỏng toàn bộ chiến lược"""
        if not self.is_initialized:
            self.initialize()
            
        # Reset records nếu chạy lại
        if len(self.records) > 1:
            self.records = [self.records[0]]
            self.total_shares = self.q
            self.total_cost = self.P1 * self.q
            self.avg_price = self.P1
            
        for i in range(self.n_steps):
            s = self.signals[i]
            next_price = self.avg_price * (1 + s * self.alpha)
            
            self.total_cost += next_price * self.q
            self.total_shares += self.q
            self.avg_price = self.total_cost / self.total_shares
            
            self.records.append({
                "step": i + 2,
                "signal": s,
                "buy_price": round(next_price, 4),
                "avg_price": round(self.avg_price, 4),
                "shares": self.total_shares,
                "capital": round(self.total_cost, 2)
            })
            
        return self.get_summary()
    
    def get_dataframe(self):
        """Trả về DataFrame kết quả"""
        return pd.DataFrame(self.records)
    
    def get_statistics(self):
        """Tính toán các chỉ số thống kê"""
        if not self.is_initialized or len(self.records) <= 1:
            return None
            
        df = self.get_dataframe()
        buy_prices = df['buy_price'].values
        first_price = buy_prices[0]
        last_price = buy_prices[-1]
        avg_price = self.avg_price
        min_price = np.min(buy_prices)
        max_price = np.max(buy_prices)
        
        # Chỉ số
        stats = {
            'first_price': first_price,
            'last_price': last_price,
            'avg_price': avg_price,
            'min_price': min_price,
            'max_price': max_price,
            'price_range': max_price - min_price,
            
            # So với giá đầu tiên
            'change_from_first': last_price - first_price,
            'change_percent_from_first': ((last_price - first_price) / first_price) * 100,
            
            # So với giá cao nhất
            'diff_from_high': last_price - max_price,
            'diff_percent_from_high': ((last_price - max_price) / max_price) * 100 if max_price != 0 else 0,
            
            # So với giá thấp nhất
            'diff_from_low': last_price - min_price,
            'diff_percent_from_low': ((last_price - min_price) / min_price) * 100 if min_price != 0 else 0,
            
            # So với giá trung bình
            'diff_from_avg': last_price - avg_price,
            'diff_percent_from_avg': ((last_price - avg_price) / avg_price) * 100 if avg_price != 0 else 0,
            
            # Biến động giá
            'price_volatility': np.std(buy_prices),
            'price_variance': np.var(buy_prices),
            
            # Số lần mua tăng/giảm
            'buy_up_count': np.sum(np.array(df['signal']) > 0),
            'buy_down_count': np.sum(np.array(df['signal']) < 0),
            
            # Tổng vốn và cổ phiếu
            'total_shares': self.total_shares,
            'total_cost': self.total_cost,
        }
        
        return stats
    
    def get_summary(self):
        """Tóm tắt kết quả cuối cùng"""
        summary = f"""
===================
KẾT QUẢ CUỐI
===================
Tổng cổ phiếu : {self.total_shares}
Tổng vốn      : {self.total_cost:.2f}
Giá vốn TB    : {self.avg_price:.4f}
"""
        return summary
    
    def get_detailed_stats(self):
        """Hiển thị chi tiết các chỉ số"""
        stats = self.get_statistics()
        if not stats:
            return "⚠️ Chưa có dữ liệu. Hãy chạy 'dca init' và 'dca run' trước"
        
        result = f"""
📊 PHÂN TÍCH CHI TIẾT - {self.signal_pattern_name}
========================================
"""
        result += f"""
📈 THÔNG TIN GIÁ:
  Giá đầu tiên    : {stats['first_price']:.4f}
  Giá cuối cùng   : {stats['last_price']:.4f}
  Giá thấp nhất   : {stats['min_price']:.4f}
  Giá cao nhất    : {stats['max_price']:.4f}
  Giá vốn TB      : {stats['avg_price']:.4f}
  Biên độ giá     : {stats['price_range']:.4f}

🔄 BIẾN ĐỘNG SO VỚI GIÁ ĐẦU TIÊN:
  Tăng/giảm       : {stats['change_from_first']:+.4f}
  Tỷ lệ %         : {stats['change_percent_from_first']:+.2f}%

⬆️ SO VỚI GIÁ CAO NHẤT ({stats['max_price']:.4f}):
  Chênh lệch      : {stats['diff_from_high']:+.4f}
  Tỷ lệ %         : {stats['diff_percent_from_high']:+.2f}%

⬇️ SO VỚI GIÁ THẤP NHẤT ({stats['min_price']:.4f}):
  Chênh lệch      : {stats['diff_from_low']:+.4f}
  Tỷ lệ %         : {stats['diff_percent_from_low']:+.2f}%

📊 SO VỚI GIÁ TRUNG BÌNH ({stats['avg_price']:.4f}):
  Chênh lệch      : {stats['diff_from_avg']:+.4f}
  Tỷ lệ %         : {stats['diff_percent_from_avg']:+.2f}%

📉 BIẾN ĐỘNG GIÁ:
  Độ lệch chuẩn   : {stats['price_volatility']:.4f}
  Phương sai      : {stats['price_variance']:.4f}

📊 THỐNG KÊ MUA:
  Số lần mua tăng : {stats['buy_up_count']}
  Số lần mua giảm : {stats['buy_down_count']}
  Tổng số lần mua : {stats['buy_up_count'] + stats['buy_down_count']}

💼 TỔNG KẾT:
  Tổng cổ phiếu   : {stats['total_shares']}
  Tổng vốn        : {stats['total_cost']:.2f}
"""
        return result
    
    def show_result(self):
        """Hiển thị kết quả đầy đủ giống mã cũ"""
        df = self.get_dataframe()
        
        # In DataFrame giống như print(df) trong mã cũ
        result = f"📊 KẾT QUẢ MÔ PHỎNG - {self.signal_pattern_name}\n"
        result += "=" * 80 + "\n"
        result += str(df) + "\n"
        result += "\n===================\n"
        result += "KẾT QUẢ CUỐI\n"
        result += "===================\n"
        result += f"Tổng cổ phiếu : {self.total_shares}\n"
        result += f"Tổng vốn      : {self.total_cost:.2f}\n"
        result += f"Giá vốn TB    : {self.avg_price:.4f}\n"
        result += "=" * 80
        
        return result
    
    def show_buy_prices_only(self):
        """Chỉ hiển thị các mức giá mua"""
        if not self.is_initialized or len(self.records) <= 1:
            return "⚠️ Chưa có dữ liệu. Hãy chạy 'dca init' và 'dca run' trước"
        
        result = f"📊 CÁC MỨC GIÁ MUA - {self.signal_pattern_name}\n"
        result += "-" * 80 + "\n"
        result += f"{'Bước':<6} {'Tín hiệu':<10} {'Giá mua':<12} {'Giá TB':<12} {'Cổ phiếu':<10} {'Vốn':<12}\n"
        result += "-" * 80 + "\n"
        
        for record in self.records:
            signal = "MUA▲" if record['signal'] > 0 else "BÁN▼" if record['signal'] < 0 else "KHỞI TẠO"
            result += f"{record['step']:<6} {signal:<10} {record['buy_price']:<12.4f} {record['avg_price']:<12.4f} {record['shares']:<10} {record['capital']:<12.2f}\n"
        
        result += "-" * 80 + "\n"
        
        # Thêm thống kê nhanh
        stats = self.get_statistics()
        if stats:
            result += f"""
📊 THỐNG KÊ NHANH:
  Giá thấp nhất : {stats['min_price']:.4f}  |  Giá cao nhất : {stats['max_price']:.4f}
  Giá đầu tiên  : {stats['first_price']:.4f}  |  Giá cuối cùng: {stats['last_price']:.4f}
  Biến động     : {stats['change_percent_from_first']:+.2f}% (so với giá đầu)
  Tổng vốn      : {stats['total_cost']:.2f}  |  Giá vốn TB   : {stats['avg_price']:.4f}
"""
        
        return result
    
    def set_params(self, P1=None, q=None, alpha=None, n_steps=None, signals=None):
        """Cập nhật tham số chiến lược"""
        if P1 is not None:
            self.P1 = float(P1)  # Cho phép float
        if q is not None:
            self.q = int(q)      # q vẫn là integer
        if alpha is not None:
            self.alpha = float(alpha)
        if n_steps is not None:
            self.n_steps = int(n_steps)
        if signals is not None:
            if len(signals) >= self.n_steps:
                self.signals = signals[:self.n_steps]
            else:
                self.signals = signals + [-1] * (self.n_steps - len(signals))
        self.is_initialized = False
        return f"✅ Đã cập nhật tham số:\n  P1={self.P1:.4f}\n  q={self.q}\n  alpha={self.alpha:.2f}\n  n_steps={self.n_steps}"


# Hàm xử lý lệnh
def handle_dca_command(command: str, strategy: DCAStrategy):
    """Xử lý lệnh DCA"""
    parts = command.strip().split()
    if not parts:
        return "⚠️ Vui lòng nhập lệnh hợp lệ"
    
    cmd = parts[0].lower()
    
    if cmd == "dca":
        if len(parts) == 1:
            # Mặc định hiển thị kết quả
            if strategy.is_initialized and len(strategy.records) > 1:
                return strategy.show_result()
            elif strategy.is_initialized:
                return strategy.show_result()
            else:
                return strategy.initialize()
        
        sub_cmd = parts[1].lower() if len(parts) > 1 else ""
        
        # ===== LỆNH TẠO CHUỖI TÍN HIỆU =====
        if sub_cmd == "allup":
            return strategy.generate_all_up()
            
        elif sub_cmd == "alldown":
            return strategy.generate_all_down()
            
        elif sub_cmd == "alternate" or sub_cmd == "alt":
            return strategy.generate_alternating()
            
        elif sub_cmd == "random":
            seed = None
            if len(parts) > 2:
                try:
                    seed = int(parts[2])
                except:
                    pass
            return strategy.generate_random(seed)
            
        elif sub_cmd == "percent" or sub_cmd == "pct":
            if len(parts) < 3:
                return "⚠️ Cần nhập tỷ lệ %. Ví dụ: dca percent 70 (tăng 70%, giảm 30%)"
            try:
                up_percent = float(parts[2])
                if 0 <= up_percent <= 100:
                    return strategy.generate_percent(up_percent)
                else:
                    return "⚠️ Tỷ lệ phải từ 0-100%"
            except ValueError:
                return "⚠️ Vui lòng nhập số hợp lệ"
                
        elif sub_cmd == "pattern":
            if len(parts) < 3:
                return "⚠️ Cần nhập pattern. Ví dụ: dca pattern 1,-1,1"
            try:
                pattern_str = parts[2]
                pattern = [int(x.strip()) for x in pattern_str.split(',')]
                # Kiểm tra pattern chỉ có +1 hoặc -1
                if all(x in [1, -1] for x in pattern):
                    return strategy.generate_pattern(pattern)
                else:
                    return "⚠️ Pattern chỉ được chứa +1 và -1"
            except:
                return "⚠️ Pattern không hợp lệ. Ví dụ: dca pattern 1,-1,1"
        
        elif sub_cmd == "signals" or sub_cmd == "signal":
            # Hiển thị chuỗi tín hiệu hiện tại
            return strategy.show_signals()
        
        # ===== LỆNH CƠ BẢN =====
        elif sub_cmd == "init":
            return strategy.initialize()
            
        elif sub_cmd == "run":
            result = strategy.run_simulation()
            # Sau khi chạy xong, hiển thị kết quả
            return strategy.show_result()
            
        elif sub_cmd == "show":
            if strategy.is_initialized:
                return strategy.show_result()
            return "⚠️ Hãy chạy 'dca init' trước"
        
        elif sub_cmd == "prices" or sub_cmd == "price":
            # Hiển thị các mức giá mua
            return strategy.show_buy_prices_only()
        
        elif sub_cmd == "stats" or sub_cmd == "stat":
            # Hiển thị phân tích chi tiết
            if strategy.is_initialized and len(strategy.records) > 1:
                return strategy.get_detailed_stats()
            return "⚠️ Hãy chạy 'dca init' và 'dca run' trước"
            
        elif sub_cmd == "set":
            try:
                # dca set P1 200.5
                if len(parts) >= 4:
                    param = parts[2].upper()
                    value = float(parts[3])
                    
                    if param == "P1":
                        return strategy.set_params(P1=value)
                    elif param == "Q":
                        return strategy.set_params(q=value)
                    elif param == "ALPHA":
                        return strategy.set_params(alpha=value)
                    elif param == "STEPS":
                        return strategy.set_params(n_steps=int(value))
                    else:
                        return f"⚠️ Tham số '{param}' không hợp lệ. Các tham số: P1, Q, ALPHA, STEPS"
                return "⚠️ Cú pháp: dca set <P1|Q|ALPHA|STEPS> <value>"
            except ValueError:
                return "⚠️ Giá trị không hợp lệ. Vui lòng nhập số."
                
        elif sub_cmd == "help":
            return """
📖 HƯỚNG DẪN LỆNH DCA

🔹 TẠO CHUỖI TÍN HIỆU:
  dca allup             - Tạo chuỗi toàn tăng (+1)
  dca alldown           - Tạo chuỗi toàn giảm (-1)
  dca alternate/alt     - Tạo chuỗi xen kẽ (+1,-1)
  dca random [seed]     - Tạo chuỗi ngẫu nhiên
  dca percent <n>       - Tạo chuỗi với n% tăng, (100-n)% giảm
  dca pattern <p>       - Tạo chuỗi theo pattern (VD: 1,-1,1)
  dca signals           - Hiển thị chuỗi tín hiệu hiện tại

🔸 LỆNH CƠ BẢN:
  dca init              - Khởi tạo chiến lược
  dca run               - Chạy mô phỏng và hiển thị kết quả
  dca show              - Hiển thị kết quả (DataFrame)
  dca prices            - Hiển thị các mức giá mua

🔹 PHÂN TÍCH:
  dca stats             - Hiển thị phân tích chi tiết các chỉ số
  dca stat              - (viết tắt của stats)

🔸 CÀI ĐẶT:
  dca set P1 <value>    - Đặt giá mua ban đầu (có thể là số thập phân)
  dca set Q <value>     - Đặt số cổ phiếu mỗi lần (số nguyên)
  dca set ALPHA <value> - Đặt ngưỡng (+/-%) (số thập phân, VD: 0.15 = 15%)
  dca set STEPS <value> - Đặt số bước mua (số nguyên)

❓ TRỢ GIÚP:
  dca help              - Hiển thị hướng dẫn này

💡 VÍ DỤ:
  dca allup             # Tạo chuỗi toàn tăng
  dca set P1 43.885     # Đặt giá mua đầu tiên là 43.885
  dca run               # Chạy mô phỏng
  dca percent 70        # 70% tăng, 30% giảm
  dca pattern 1,1,-1    # Lặp pattern 1,1,-1
  dca random 42         # Ngẫu nhiên với seed=42
  dca signals           # Xem chuỗi tín hiệu
"""
        
        return f"⚠️ Không hiểu lệnh 'dca {sub_cmd}'"

    return None


# Plugin registration
def register(assistant):
    """Đăng ký plugin với assistant"""
    strategy = DCAStrategy()
    
    # Lưu strategy vào context của assistant
    assistant.context['dca_strategy'] = strategy
    
    # Định nghĩa hàm can_handle và handle
    def can_handle(command: str) -> bool:
        return command.strip().startswith("dca")
    
    def handle(command: str):
        result = handle_dca_command(command, strategy)
        if result:
            print(result)
        return True
    
    # Tạo handler object
    class DCAHandler:
        @staticmethod
        def can_handle(command):
            return command.strip().startswith("dca")
        
        @staticmethod
        def handle(command):
            result = handle_dca_command(command, strategy)
            if result:
                print(result)
            return True
    
    # Thêm handler vào assistant
    assistant.handlers.append(DCAHandler)
    
    print("📈 Plugin DCA đã được tải!")
    print("   Nhập 'dca' để bắt đầu")
    print("   Nhập 'dca help' để xem hướng dẫn")
    print("   Nhập 'dca run' để chạy mô phỏng")
    print("   Nhập 'dca stats' để xem phân tích chi tiết")
    print("   Nhập 'dca set P1 43.885' để đặt giá mua đầu tiên")


# Plugin info
plugin_info = {
    "enabled": False,
    "register": register,
    "command_handle": ["dca"]
}
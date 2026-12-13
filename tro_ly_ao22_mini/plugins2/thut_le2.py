# thêm lệnh sửa lỗi thụt lề 
from typing import Any
import os
import keyword
import builtins
import traceback
import tokenize
from io import BytesIO
import re

# ============================================
# COLORS
# ============================================

RESET = "\033[0m"

BLUE = "\033[94m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
RED = "\033[91m"
GRAY = "\033[90m"

PY_KEYWORDS = set(keyword.kwlist)
BUILTINS = set(dir(builtins))


# ============================================
# MAIN PLUGIN
# ============================================

class MobileIDEPlugin:

    def __init__(self):
        self.last_file = None

    # ========================================
    # COMMAND DETECTION
    # ========================================

    def can_handle(self, command: str) -> bool:

        return (
            command.startswith("code")
            or command.startswith("run")
            or command.startswith("edit")
            or command.startswith("find")
            or command.startswith("stats")
            or command.startswith("new")
            or command.startswith("lint")
            or command.startswith("indent")
            or command.startswith("hiển thị thụt lề")
            or command.startswith("restore")
            or command.startswith("phục hồi thụt lề")
            or command.startswith("fix_indent")   # Lệnh sửa tự động
        )

    # ========================================
    # COMMAND HANDLER
    # ========================================

    def handle(self, command: str):

        args = command.split()

        if not args:
            return True

        cmd = args[0]

        try:

            # ====================================
            # VIEW CODE + EDIT INTERACTIVE (HỖ TRỢ LỆNH "tab")
            # ====================================

            if cmd == "code":

                filename = self._resolve_file(args)

                if not filename:
                    return True

                while True:
                    with open(filename, "r", encoding="utf-8") as f:
                        code = f.read()

                    print_code_view(code, filename)

                    print("\n" + "─" * 50)
                    print("Nhấn [Enter] để thoát | Nhập số dòng để sửa")
                    choice = input("→ ").strip()

                    if choice == "":
                        print("Thoát chế độ xem.")
                        break

                    # Xử lý sửa theo số dòng
                    if choice.isdigit():
                        line_num = int(choice)
                        lines = code.splitlines()
                        if 1 <= line_num <= len(lines):
                            old_line = lines[line_num - 1]
                            # Hiển thị thông tin dòng cũ
                            indent_len = len(old_line) - len(old_line.lstrip())
                            print(f"\n✏️ Dòng {line_num} hiện tại:")
                            print(f"   {old_line}")
                            print(f"   (Indent: {indent_len} khoảng trắng)")
                            print("Nhập nội dung mới (hoặc 'tab <số> <nội dung>' để set indent):")
                            new_input = input("→ ").strip()

                            # Xử lý lệnh tab rút gọn
                            if new_input.lower().startswith("tab "):
                                # Phân tích: tab <số> [phần còn lại]
                                parts = new_input.split(maxsplit=2)
                                if len(parts) >= 2:
                                    try:
                                        num_spaces = int(parts[1])
                                        # Nếu có phần nội dung thì lấy, không thì giữ nguyên nội dung cũ
                                        if len(parts) == 3:
                                            content = parts[2]
                                        else:
                                            # Giữ nguyên nội dung cũ (bỏ qua indent cũ)
                                            content = old_line.lstrip()
                                        new_text = " " * num_spaces + content
                                        edit_line(filename, line_num, new_text)
                                    except ValueError:
                                        print("⚠️ Số spaces không hợp lệ, sửa theo cách thông thường.")
                                        edit_line(filename, line_num, new_input)
                                else:
                                    print("⚠️ Cú pháp: tab <số spaces> [nội dung]")
                                    continue
                            else:
                                # Bình thường: nhập toàn bộ dòng mới (có thể có spaces đầu)
                                edit_line(filename, line_num, new_input)

                            print("\n✅ Đã cập nhật. Hiển thị lại code:\n")
                        else:
                            print("⚠️ Số dòng không hợp lệ")
                    else:
                        print("⚠️ Vui lòng nhập số dòng hoặc Enter để thoát.")

                return True

            # ====================================
            # RUN FILE
            # ====================================

            elif cmd == "run":

                filename = self._resolve_file(args)

                if not filename:
                    return True

                print(f"\n▶️ Running {filename}\n")

                namespace = {}

                try:

                    with open(filename, "r", encoding="utf-8") as f:
                        source = f.read()

                    exec(source, namespace)

                except Exception:

                    print(f"{RED}\n❌ Runtime Error:\n{RESET}")

                    traceback.print_exc()

                return True

            # ====================================
            # EDIT LINE (cũ, giữ nguyên)
            # ====================================

            elif cmd == "edit":

                if len(args) < 4:
                    print("⚠️ Dùng: edit <file.py> <line> <new_text>")
                    print("   Lưu ý: new_text có thể bắt đầu bằng khoảng trắng để tạo indent.")
                    return True

                filename = args[1]
                line_number = int(args[2])
                new_text = " ".join(args[3:])
                edit_line(filename, line_number, new_text)
                return True

            # ====================================
            # FIND TEXT
            # ====================================

            elif cmd == "find":

                if len(args) < 3:
                    print("⚠️ Dùng: find <file.py> <text>")
                    return True

                filename = args[1]
                text = " ".join(args[2:])
                find_text(filename, text)
                return True

            # ====================================
            # FILE STATS
            # ====================================

            elif cmd == "stats":

                filename = self._resolve_file(args)

                if not filename:
                    return True

                show_stats(filename)
                return True

            # ====================================
            # CREATE FILE
            # ====================================

            elif cmd == "new":

                if len(args) < 2:
                    print("⚠️ Dùng: new <file.py>")
                    return True

                filename = args[1]

                if os.path.exists(filename):
                    print("⚠️ File đã tồn tại")
                    return True

                with open(filename, "w", encoding="utf-8") as f:
                    f.write("")

                print(f"✅ Đã tạo {filename}")
                return True

            # ====================================
            # LINT INDENTATION
            # ====================================

            elif cmd == "lint":

                filename = self._resolve_file(args)

                if not filename:
                    return True

                check_indentation(filename)
                return True

            # ====================================
            # INDENT VISUALIZATION
            # ====================================

            elif cmd in ("indent", "hiển thị thụt lề"):
                if len(args) < 2:
                    print("⚠️ Cú pháp: indent <file.py> [level_offset]")
                    print("   level_offset mặc định = 2")
                    return True

                filename = args[1]
                level_offset = int(args[2]) if len(args) > 2 else 2

                if not os.path.exists(filename):
                    print(f"❌ Không tìm thấy file: {filename}")
                    return True

                show_indentation(filename, level_offset)
                return True

            # ====================================
            # RESTORE INDENT
            # ====================================

            elif cmd in ("restore", "restore indent", "phục hồi thụt lề"):
                if len(args) < 2:
                    print("⚠️ Cú pháp: restore <file_indent.py>")
                    return True

                filename = args[1]
                restore_indentation(filename)
                return True

            # ====================================
            # FIX INDENTATION ERRORS (TỰ ĐỘNG SỬA)
            # ====================================

            elif cmd == "fix_indent":
                if len(args) < 2:
                    print("⚠️ Cú pháp: fix_indent <file.py>")
                    return True

                filename = args[1]
                if not os.path.exists(filename):
                    print(f"❌ Không tìm thấy file: {filename}")
                    return True

                fix_indentation_errors(filename)
                return True

        except Exception as e:
            print(f"{RED}⚠️ {e}{RESET}")

        return True

    # ========================================
    # FILE RESOLVER
    # ========================================

    def _resolve_file(self, args):

        if len(args) >= 2:
            filename = args[1]
            if os.path.isfile(filename):
                self.last_file = filename
                return filename
            print("⚠️ File không tồn tại")
            return None

        if self.last_file:
            return self.last_file

        print("⚠️ Chưa có file")
        return None


# ============================================
# COLORIZER
# ============================================

def colorize_python(line: str) -> str:

    words = line.split()
    colored = []

    for word in words:
        clean = word.strip("():,.")
        if clean in PY_KEYWORDS:
            colored.append(f"{BLUE}{word}{RESET}")
        elif clean in BUILTINS:
            colored.append(f"{CYAN}{word}{RESET}")
        elif clean.startswith("#"):
            colored.append(f"{GREEN}{word}{RESET}")
        elif clean.isdigit():
            colored.append(f"{YELLOW}{word}{RESET}")
        else:
            colored.append(word)

    return " ".join(colored)


# ============================================
# CODE VIEW
# ============================================

def print_code_view(code: str, filename: str):

    lines = code.splitlines()
    print(f"\n📄 {filename}\n")

    for idx, line in enumerate(lines, start=1):
        if not line.strip():
            print("")
            continue

        leading_spaces = len(line) - len(line.lstrip(' '))
        indent_level = leading_spaces // 4
        content = line.lstrip()
        guides = ""
        for _ in range(indent_level):
            guides += f"{GRAY}│   {RESET}"
        line_number = f"{GRAY}{str(idx).rjust(3)}{RESET}"
        colored = colorize_python(content)
        print(f"{line_number} {guides}{colored}")


# ============================================
# FILE STATS
# ============================================

def show_stats(filename: str):

    with open(filename, "r", encoding="utf-8") as f:
        code = f.read()

    lines = code.splitlines()
    total_lines = len(lines)
    blank = sum(1 for l in lines if not l.strip())
    comments = sum(1 for l in lines if l.strip().startswith("#"))
    functions = sum(1 for l in lines if l.strip().startswith("def "))
    classes = sum(1 for l in lines if l.strip().startswith("class "))

    print(f"\n📊 Stats: {filename}\n")
    print(f"Lines      : {total_lines}")
    print(f"Blank      : {blank}")
    print(f"Comments   : {comments}")
    print(f"Functions  : {functions}")
    print(f"Classes    : {classes}")


# ============================================
# FIND TEXT
# ============================================

def find_text(filename: str, text: str):

    with open(filename, "r", encoding="utf-8") as f:
        lines = f.readlines()

    print(f"\n🔎 '{text}' trong {filename}\n")
    found = False

    for idx, line in enumerate(lines, start=1):
        if text.lower() in line.lower():
            found = True
            print(f"{YELLOW}{idx:>3}{RESET} | {line.rstrip()}")

    if not found:
        print("Không tìm thấy")


# ============================================
# EDIT LINE (hỗ trợ ghi đè)
# ============================================

def edit_line(filename: str, line_number: int, new_text: str):
    """
    Ghi đè dòng `line_number` bằng `new_text`.
    `new_text` có thể bắt đầu bằng khoảng trắng để tạo indent.
    """
    with open(filename, "r", encoding="utf-8") as f:
        lines = f.readlines()

    if line_number < 1 or line_number > len(lines):
        print("⚠️ Line không hợp lệ")
        return

    old_line = lines[line_number - 1].rstrip()
    lines[line_number - 1] = new_text + "\n"

    with open(filename, "w", encoding="utf-8") as f:
        f.writelines(lines)

    print("\n✏️ Updated\n")
    print(f"OLD: {old_line}")
    print(f"NEW: {new_text}")


# ============================================
# INDENTATION CHECKER (NÂNG CAO CÓ GỢI Ý SỬA)
# ============================================

def check_indentation(filename: str):

    try:
        with open(filename, "r", encoding="utf-8") as f:
            code = f.read()

        lines = code.splitlines()
        print(f"\n🔍 Kiểm tra indentation: {filename}\n")
        issues = []

        # Kiểm tra trộn tab & space
        for idx, line in enumerate(lines, start=1):
            indent = line[:len(line)-len(line.lstrip())]
            if "\t" in indent and " " in indent:
                issues.append((idx, "Trộn TAB và SPACE"))

        # Kiểm tra bằng tokenize
        try:
            tokens = tokenize.tokenize(BytesIO(code.encode("utf-8")).readline)
            for _ in tokens:
                pass
        except IndentationError as e:
            issues.append((e.lineno, f"IndentationError: {e.msg}"))
        except TabError as e:
            issues.append((e.lineno, f"TabError: {e}"))
        except Exception:
            pass

        # Kiểm tra bội số 4 và block
        stack = [0]
        for idx, line in enumerate(lines, start=1):
            if not line.strip():
                continue
            leading = len(line) - len(line.lstrip(' '))
            if leading % 4 != 0:
                issues.append((idx, f"Indent không phải bội số của 4 ({leading} spaces)"))
            if leading > stack[-1]:
                if leading - stack[-1] != 4:
                    issues.append((idx, "Block indent nhảy không hợp lệ"))
                stack.append(leading)
            elif leading < stack[-1]:
                while stack and leading < stack[-1]:
                    stack.pop()
                if stack and leading != stack[-1]:
                    issues.append((idx, "Dedent không khớp block"))

        if not issues:
            print(f"{GREEN}✅ Không phát hiện lỗi indentation{RESET}")
            return

        for line_no, msg in issues:
            source = lines[line_no - 1]
            print(f"{RED}❌ Line {line_no}{RESET}")
            print(f"   {msg}")
            print(f"   {source}\n")

        # Gợi ý sửa tự động
        print(f"{CYAN}💡 Gợi ý: Gõ `fix_indent {filename}` để tự động sửa các lỗi trên.{RESET}")

    except FileNotFoundError:
        print("⚠️ File không tồn tại")


# ============================================
# INDENT VISUALIZATION & RESTORE
# ============================================

def show_indentation(filepath: str, level_offset: int = 2):
    """Tạo file _indent.py với các ký tự ---| và . thể hiện mức thụt lề"""
    if not os.path.exists(filepath):
        print(f"❌ Không tìm thấy file: {filepath}")
        return

    base, ext = os.path.splitext(filepath)
    output_path = base + "_indent" + ext
    tab_size = 4

    with open(filepath, "r", encoding="utf-8") as f_in, \
         open(output_path, "w", encoding="utf-8") as f_out:

        for i, line in enumerate(f_in, 1):
            original_line = line
            line = line.replace("\t", " " * tab_size)
            indent_count = len(line) - len(line.lstrip(" "))

            level = indent_count // tab_size + level_offset
            remainder = indent_count % tab_size

            indicator = "---|" * level + "." * remainder
            warn = ""
            if "\t" in original_line:
                warn += " [⚠️ Có ký tự tab]"
            if remainder != 0:
                warn += f" [⚠️ Không chia hết cho {tab_size}]"

            f_out.write(f"{indicator}{line.lstrip().rstrip()}{warn}\n")

    print(f"✅ Đã ghi kết quả hiển thị thụt lề vào: {output_path}")


def restore_indentation(filepath: str, tab_size: int = 4):
    """Phục hồi file đã được đánh dấu bởi show_indentation"""
    if not os.path.exists(filepath):
        print(f"❌ Không tìm thấy file: {filepath}")
        return

    base, ext = os.path.splitext(filepath)
    if "_indent" in base:
        base = base.replace("_indent", "")
    output_path = base + "_restored" + ext

    with open(filepath, "r", encoding="utf-8") as f_in, \
         open(output_path, "w", encoding="utf-8") as f_out:

        for line in f_in:
            # Loại bỏ các ký hiệu ---| và .
            count = 0
            while line.startswith("---|"):
                line = line[len("---|"):]
                count += 1
            remainder = 0
            while line.startswith("."):
                line = line[1:]
                remainder += 1
            # Bỏ qua các cảnh báo [⚠️ ...]
            line = line.split("[⚠️")[0].rstrip()
            # Tạo lại indent bằng spaces
            restored_line = " " * (count * tab_size + remainder) + line + "\n"
            f_out.write(restored_line)

    print(f"✅ Đã phục hồi file và ghi vào: {output_path}")


# ============================================
# FIX INDENTATION ERRORS (TỰ ĐỘNG SỬA)
# ============================================

def fix_indentation_errors(filepath: str, tab_size: int = 4):
    """
    Tự động sửa lỗi thụt lề:
    - Thay tab bằng spaces
    - Điều chỉnh số spaces thành bội số của tab_size (làm tròn xuống)
    - Tạo file backup trước khi sửa
    """
    backup_path = filepath + ".bak"
    with open(filepath, "r", encoding="utf-8") as f_in, \
         open(backup_path, "w", encoding="utf-8") as f_bak:
        original = f_in.read()
        f_bak.write(original)

    lines = original.splitlines()
    fixed_lines = []
    changes = 0

    for line in lines:
        # 1. Thay tab bằng spaces
        if '\t' in line:
            line = line.replace('\t', ' ' * tab_size)
            changes += 1

        # 2. Tính indent hiện tại
        stripped = line.lstrip(' ')
        indent_len = len(line) - len(stripped)

        # 3. Điều chỉnh thành bội số của tab_size (làm tròn xuống)
        new_indent = (indent_len // tab_size) * tab_size
        if new_indent != indent_len and stripped:  # chỉ sửa nếu dòng không rỗng
            line = ' ' * new_indent + stripped
            changes += 1

        fixed_lines.append(line)

    # Ghi lại file đã sửa
    with open(filepath, "w", encoding="utf-8") as f_out:
        f_out.write("\n".join(fixed_lines))

    print(f"\n🔧 Đã sửa {changes} lỗi thụt lề trong {filepath}")
    print(f"📦 Backup lưu tại {backup_path}")

    # Kiểm tra lại sau khi sửa
    print("\n🔍 Kiểm tra lại indentation...")
    check_indentation(filepath)


# ============================================
# REGISTER
# ============================================

def register(assistant: Any):
    assistant.handlers.append(MobileIDEPlugin())


plugin_info = {
    "enabled": True,
    "register": register,
    "command_handle": [
        "code thut_le.py",
        "run",
        "edit",
        "find",
        "stats thut_le.py",
        "new",
        "lint thut_le.py",
        "indent thut_le.py 2",
        "restore thut_le_indent.py",
        "fix_indent thut_le.py",
        "indent",
        "restore"
    ]
}
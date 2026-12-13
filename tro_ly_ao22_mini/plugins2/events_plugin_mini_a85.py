# thêm tìm kiếm sự kiện 
import os
import json

from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta

from typing import List, Dict, Optional


class EventHandler:

    def __init__(self, data_file='events.json'):
        self.data_file = data_file
        self.events: List[Dict] = []
        self.load_events()

    # =========================
    # LOAD / SAVE
    # =========================

    def load_events(self):
        if os.path.exists(self.data_file):
            try:
                with open(
                    self.data_file,
                    'r',
                    encoding='utf-8'
                ) as f:
                    self.events = json.load(f)
            except Exception:
                self.events = []

    def save_events(self):
        with open(
            self.data_file,
            'w',
            encoding='utf-8'
        ) as f:
            json.dump(
                self.events,
                f,
                ensure_ascii=False,
                indent=2
            )

    # =========================
    # DATE PARSER
    # =========================

    def parse_date(self, text: str) -> datetime:

        text = text.strip().lower()

        if text == "hôm nay":
            return datetime.now()

        if text == "mai":
            return datetime.now() + timedelta(days=1)

        if text == "hôm qua":
            return datetime.now() - timedelta(days=1)

        formats = [
            "%Y-%m-%d",
            "%d/%m/%Y",
            "%d-%m-%Y",
        ]

        for fmt in formats:
            try:
                return datetime.strptime(text, fmt)
            except Exception:
                pass

        raise ValueError(
            "Định dạng ngày không hợp lệ"
        )

    # =========================
    # CRUD
    # =========================

    def add_event(
        self,
        content: str,
        date_text: Optional[str] = None
    ):

        event_date = (
            self.parse_date(date_text)
            if date_text
            else datetime.now()
        )

        event = {
            'content': content.strip(),
            'date': event_date.isoformat()
        }

        self.events.append(event)
        self.save_events()

        return event

    def find_event(
        self,
        keyword: str
    ) -> Optional[Dict]:

        for event in reversed(self.events):
            if keyword.lower() in (
                event['content'].lower()
            ):
                return event

        return None

    def search_events(
        self,
        keyword: str
    ) -> List[Dict]:

        keyword = keyword.lower().strip()

        return [
            event
            for event in self.events
            if keyword in (
                event['content'].lower()
            )
        ]

    def edit_event(
        self,
        keyword: str,
        new_content: Optional[str] = None,
        new_date: Optional[str] = None
    ) -> Optional[Dict]:

        event = self.find_event(keyword)

        if not event:
            return None

        if (
            new_content is not None
            and new_content.strip()
        ):
            event['content'] = (
                new_content.strip()
            )

        if (
            new_date is not None
            and new_date.strip()
        ):
            parsed_date = (
                self.parse_date(new_date)
            )

            event['date'] = (
                parsed_date.isoformat()
            )

        self.save_events()

        return event

    def delete_event(
        self,
        keyword: str
    ) -> Optional[Dict]:

        for i in range(
            len(self.events) - 1,
            -1,
            -1
        ):

            event = self.events[i]

            if keyword.lower() in (
                event['content'].lower()
            ):

                deleted = (
                    self.events.pop(i)
                )

                self.save_events()

                return deleted

        return None

    # =========================
    # TIME
    # =========================

    def format_relative_time(
        self,
        start_date: datetime,
        end_date: datetime
    ) -> str:

        diff = relativedelta(
            end_date,
            start_date
        )

        total_days = (
            end_date.date()
            - start_date.date()
        ).days

        parts = []

        if diff.years:
            parts.append(
                f"{diff.years} năm"
            )

        if diff.months:
            parts.append(
                f"{diff.months} tháng"
            )

        if diff.days:
            parts.append(
                f"{diff.days} ngày"
            )

        if not parts:
            parts.append("0 ngày")

        readable = " ".join(parts)

        return (
            f"{readable} "
            f"({total_days} ngày)"
        )

    def time_since_event(
        self,
        keyword: str
    ) -> Optional[Dict]:

        event = self.find_event(keyword)

        if not event:
            return None

        event_date = (
            datetime.fromisoformat(
                event['date']
            )
        )

        return {
            "event": event,
            "time": (
                self.format_relative_time(
                    event_date,
                    datetime.now()
                )
            )
        }

    def time_until_event(
        self,
        keyword: str
    ) -> Optional[Dict]:

        event = self.find_event(keyword)

        if not event:
            return None

        event_date = (
            datetime.fromisoformat(
                event['date']
            )
        )

        now = datetime.now()

        if event_date < now:
            return None

        return {
            "event": event,
            "time": (
                self.format_relative_time(
                    now,
                    event_date
                )
            )
        }

    # =========================
    # LIST
    # =========================

    def list_events(self):

        if not self.events:
            print(
                "📭 Chưa có sự kiện nào"
            )
            return

        print(
            "\n📅 DANH SÁCH SỰ KIỆN\n"
        )

        for i, event in enumerate(
            self.events,
            start=1
        ):

            date_str = (
                datetime
                .fromisoformat(
                    event['date']
                )
                .strftime("%d/%m/%Y")
            )

            print(
                f"{i}. "
                f"{event['content']} "
                f"({date_str})"
            )


class EventCommandHandler:

    def __init__(
        self,
        event_handler: EventHandler
    ):

        self.event_handler = (
            event_handler
        )

        self.event_prefix = (
            'sự kiện:'
        )

        self.search_prefix = (
            'tìm sự kiện:'
        )

        self.edit_prefix = (
            'sửa sự kiện:'
        )

        self.delete_prefix = (
            'xóa sự kiện:'
        )

        self.question_prefixes = [
            'bao lâu rồi',
            'bao nhiêu ngày rồi',
            'mấy ngày rồi',
            'lâu chưa'
        ]

        self.future_prefixes = [
            'còn bao nhiêu ngày',
            'còn mấy ngày',
            'còn bao lâu'
        ]

    def can_handle(
        self,
        command: str
    ) -> bool:

        command_lower = (
            command.lower()
        )

        return (
            command_lower.startswith(
                self.event_prefix
            )
            or command_lower.startswith(
                self.search_prefix
            )
            or command_lower.startswith(
                self.edit_prefix
            )
            or command_lower.startswith(
                self.delete_prefix
            )
            or any(
                command_lower.endswith(q)
                for q in (
                    self.question_prefixes
                )
            )
            or any(
                command_lower.endswith(q)
                for q in (
                    self.future_prefixes
                )
            )
            or command_lower == (
                "danh sách sự kiện"
            )
        )

    def handle(
        self,
        command: str
    ) -> bool:

        command_lower = (
            command.lower()
        )

        # SEARCH
        if command_lower.startswith(
            self.search_prefix
        ):

            keyword = command[
                len(
                    self.search_prefix
                ):
            ].strip()

            if not keyword:
                print(
                    "⚠️ Vui lòng nhập từ khóa"
                )
                return True

            results = (
                self.event_handler
                .search_events(
                    keyword
                )
            )

            if not results:
                print(
                    f"🔍 Không tìm thấy "
                    f"sự kiện nào cho "
                    f"'{keyword}'"
                )
                return True

            print(
                "\n🔎 KẾT QUẢ "
                "TÌM KIẾM\n"
            )

            for i, event in enumerate(
                results,
                start=1
            ):

                date_str = (
                    datetime
                    .fromisoformat(
                        event['date']
                    )
                    .strftime(
                        "%d/%m/%Y"
                    )
                )

                print(
                    f"{i}. "
                    f"{event['content']} "
                    f"({date_str})"
                )

            return True

        # EDIT
        if command_lower.startswith(
            self.edit_prefix
        ):

            raw = command[
                len(
                    self.edit_prefix
                ):
            ].strip()

            parts = [
                x.strip()
                for x in (
                    raw.split("|")
                )
            ]

            if len(parts) < 2:
                print(
                    "⚠️ Cú pháp:\n"
                    "sửa sự kiện: "
                    "từ khóa | "
                    "nội dung mới | "
                    "ngày mới"
                )
                return True

            keyword = parts[0]

            new_content = (
                parts[1]
                if len(parts) >= 2
                else None
            )

            new_date = (
                parts[2]
                if len(parts) >= 3
                else None
            )

            try:

                result = (
                    self.event_handler
                    .edit_event(
                        keyword,
                        new_content,
                        new_date
                    )
                )

                if result is None:
                    print(
                        f"🔍 Không tìm thấy "
                        f"'{keyword}'"
                    )

                else:

                    date_str = (
                        datetime
                        .fromisoformat(
                            result['date']
                        )
                        .strftime(
                            "%d/%m/%Y"
                        )
                    )

                    print(
                        f"✏️ Đã sửa: "
                        f"{result['content']} "
                        f"({date_str})"
                    )

            except Exception as e:
                print(
                    f"⚠️ Lỗi: {e}"
                )

            return True

        # DELETE
        if command_lower.startswith(
            self.delete_prefix
        ):

            keyword = command[
                len(
                    self.delete_prefix
                ):
            ].strip()

            if not keyword:
                print(
                    "⚠️ Vui lòng nhập từ khóa"
                )
                return True

            result = (
                self.event_handler
                .delete_event(
                    keyword
                )
            )

            if result is None:
                print(
                    f"🔍 Không tìm thấy "
                    f"'{keyword}'"
                )

            else:
                print(
                    f"🗑️ Đã xóa sự kiện: "
                    f"'{result['content']}'"
                )

            return True

        # ADD
        if command_lower.startswith(
            self.event_prefix
        ):

            raw = command[
                len(
                    self.event_prefix
                ):
            ].strip()

            if not raw:
                print(
                    "⚠️ Vui lòng nhập sự kiện"
                )
                return True

            if "|" in raw:

                content, date_text = (
                    raw.split("|", 1)
                )

                try:

                    self.event_handler.add_event(
                        content.strip(),
                        date_text.strip()
                    )

                    print(
                        f"📝 Đã ghi sự kiện: "
                        f"{content.strip()} "
                        f"({date_text.strip()})"
                    )

                except Exception as e:
                    print(
                        f"⚠️ Lỗi ngày tháng: "
                        f"{e}"
                    )

            else:

                self.event_handler.add_event(
                    raw
                )

                print(
                    f"📝 Đã ghi sự kiện: "
                    f"{raw}"
                )

            return True

        # LIST
        if command_lower == (
            "danh sách sự kiện"
        ):

            self.event_handler.list_events()
            return True

        # FUTURE
        for q in (
            self.future_prefixes
        ):

            if command_lower.endswith(q):

                keyword = (
                    command[:-len(q)]
                    .strip()
                )

                result = (
                    self.event_handler
                    .time_until_event(
                        keyword
                    )
                )

                if result is None:
                    print(
                        f"🔍 Không tìm thấy "
                        f"hoặc sự kiện "
                        f"đã qua: "
                        f"'{keyword}'"
                    )

                else:
                    print(
                        f"📅 "
                        f"'{result['event']['content']}' "
                        f"còn "
                        f"{result['time']}"
                    )

                return True

        # PAST
        keyword = command

        for q in (
            self.question_prefixes
        ):

            if command_lower.endswith(q):

                keyword = (
                    keyword[:-len(q)]
                    .strip()
                )

                break

        result = (
            self.event_handler
            .time_since_event(
                keyword
            )
        )

        if result is None:
            print(
                f"🔍 Không tìm thấy "
                f"'{keyword}'"
            )

        else:
            print(
                f"⏳ "
                f"'{result['event']['content']}' "
                f"đã xảy ra "
                f"{result['time']} trước"
            )

        return True


# =========================
# PLUGIN
# =========================

event_handler = EventHandler()

plugin_info = {

    'enabled': True,

    'register': (
        lambda core:
        core.handlers.append(
            EventCommandHandler(
                event_handler
            )
        )
    ),

    'command_handle': [

        'sự kiện: mưa',
        'sự kiện: sinh nhật | 2026-04-20',
        'sự kiện: trời mưa | hôm qua',

        'danh sách sự kiện',

        'tìm sự kiện:',

        'còn mấy ngày',
        'sinh nhật bao lâu rồi',

        'sửa sự kiện: sinh nhật | sinh nhật mẹ',
        'sửa sự kiện:',

        'xóa sự kiện:',
        "bao lâu rồi",
          'sự kiện:',
          'còn bao lâu',
          'lâu chưa',
        
    ]
}

# plugins/process_command_priority.py

def process_command_factory(assistant):

    def process_command(command: str):
        command = command.strip()

        if command in [
            'exit',
            'quit',
            'thoát'
        ]:
            print("👋 Tạm biệt!")
            return False

        # sort priority cao → thấp
        handlers = sorted(
            assistant.handlers,
            key=lambda h: getattr(
                h,
                "priority",
                0
            ),
            reverse=True
        )

        for handler in handlers:

            if (
                hasattr(
                    handler,
                    'can_handle'
                )
                and handler.can_handle(
                    command
                )
            ):

                if hasattr(
                    handler,
                    'handle'
                ):

                    result = (
                        handler.handle(
                            command
                        )
                    )

                    # plugin bỏ qua
                    if result is None:
                        continue

                    # plugin xử lý xong
                    return result

        print(
            "🤷 Tôi không hiểu lệnh đó"
        )

        return True

    return process_command


def register(assistant):
    assistant._process_command = (
        process_command_factory(
            assistant
        )
    )


plugin_info = {
    "enabled": True,
    "register": register
}
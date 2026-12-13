# khi plugin không có command_handle thì tải luôn thay vì lazy load 
import os
import sys
import json
import importlib.util


class MyLoader:
    def __init__(self):
        self.plugins_folder = "plugins2"

        self.index_file = os.path.join(
            self.plugins_folder,
            "plugin_commands.json",
        )

        self.plugins = {}
        self.loaded_plugins = {}
        self.plugin_mtime = {}

    # ==========================
    # BUILD INDEX
    # ==========================
    def build_index(self):
        result = {}

        if not os.path.exists(self.plugins_folder):
            os.makedirs(self.plugins_folder)

        for filename in os.listdir(
            self.plugins_folder
        ):
            if not filename.endswith(".py"):
                continue

            if filename.startswith("_"):
                continue

            if filename == "my_loader.py":
                continue

            plugin_name = filename[:-3]

            plugin_path = os.path.join(
                self.plugins_folder,
                filename,
            )

            try:
                spec = (
                    importlib.util
                    .spec_from_file_location(
                        f"_scan_{plugin_name}",
                        plugin_path,
                    )
                )

                if (
                    spec is None
                    or spec.loader is None
                ):
                    continue

                module = (
                    importlib.util
                    .module_from_spec(spec)
                )

                spec.loader.exec_module(
                    module
                )

                plugin_info = getattr(
                    module,
                    "plugin_info",
                    {},
                )

                # plugin bị disable
                if not plugin_info.get(
                    "enabled",
                    True,
                ):
                    continue

                commands = plugin_info.get(
                    "command_handle",
                    [],
                )

                # lưu index
                result[plugin_name] = commands

            except Exception as e:
                print(
                    f"❌ Scan "
                    f"{filename}: {e}"
                )

        try:
            with open(
                self.index_file,
                "w",
                encoding="utf-8",
            ) as f:
                json.dump(
                    result,
                    f,
                    ensure_ascii=False,
                    indent=4,
                )

            print(
                "✅ plugin_commands.json "
                "created"
            )

        except Exception as e:
            print(
                f"❌ Save index: {e}"
            )

    # ==========================
    # LOAD JSON INDEX
    # ==========================
    def load_index(self):
        if not os.path.exists(
            self.index_file
        ):
            print(
                "🛠 Creating "
                "plugin index..."
            )

            self.build_index()

        try:
            with open(
                self.index_file,
                "r",
                encoding="utf-8",
            ) as f:
                data = json.load(f)

            self.plugins.clear()

            for (
                plugin_name,
                commands,
            ) in data.items():

                self.plugins[
                    plugin_name
                ] = {
                    "path": os.path.join(
                        self.plugins_folder,
                        f"{plugin_name}.py",
                    ),
                    "commands": commands,
                }

        except Exception as e:
            print(
                f"❌ load_index: {e}"
            )

    # ==========================
    # LOAD PLUGIN
    # ==========================
    def _load_plugin(
        self,
        plugin_name,
        assistant,
    ):
        meta = self.plugins.get(
            plugin_name
        )

        if not meta:
            return False

        path = meta["path"]

        if not os.path.exists(path):
            print(
                f"❌ Plugin "
                f"not found: "
                f"{plugin_name}"
            )
            return False

        try:
            module_name = (
                f"plugins."
                f"{plugin_name}"
            )

            spec = (
                importlib.util
                .spec_from_file_location(
                    module_name,
                    path,
                )
            )

            if (
                spec is None
                or spec.loader is None
            ):
                return False

            module = (
                importlib.util
                .module_from_spec(spec)
            )

            sys.modules[
                module_name
            ] = module

            spec.loader.exec_module(
                module
            )

            plugin_info = getattr(
                module,
                "plugin_info",
                {},
            )

            register_fn = (
                plugin_info.get(
                    "register"
                )
            )

            if callable(
                register_fn
            ):
                register_fn(
                    assistant
                )

            self.loaded_plugins[
                plugin_name
            ] = module

            self.plugin_mtime[
                plugin_name
            ] = os.path.getmtime(
                path
            )

            '''print(
                f"✅ Loaded: "
                f"{plugin_name}"
            )'''

            return True

        except Exception as e:
            print(
                f"❌ Load "
                f"{plugin_name}: "
                f"{e}"
            )
            return False

    # ==========================
    # HOT RELOAD
    # ==========================
    def reload_if_changed(
        self,
        plugin_name,
        assistant,
    ):
        if (
            plugin_name
            not in self.loaded_plugins
        ):
            return

        meta = self.plugins.get(
            plugin_name
        )

        if not meta:
            return

        path = meta["path"]

        try:
            current = (
                os.path.getmtime(path)
            )

            old = (
                self.plugin_mtime.get(
                    plugin_name
                )
            )

            if (
                old is None
                or current <= old
            ):
                return

            print(
                f"♻️ Reload: "
                f"{plugin_name}"
            )

            module_name = (
                f"plugins."
                f"{plugin_name}"
            )

            if (
                module_name
                in sys.modules
            ):
                del sys.modules[
                    module_name
                ]

            self.loaded_plugins.pop(
                plugin_name,
                None,
            )

            self._load_plugin(
                plugin_name,
                assistant,
            )

        except Exception as e:
            print(
                f"❌ Reload "
                f"{plugin_name}: "
                f"{e}"
            )

    # ==========================
    # MAIN
    # ==========================
    def load_plugins(
        self,
        assistant,
    ):
        '''print(
            "🔥 Loader riêng "
            "(true lazy)"
        )'''

        self.load_index()

        # ======================
        # PRELOAD:
        # plugin không có
        # command_handle
        # ======================
        for (
            plugin_name,
            meta,
        ) in self.plugins.items():

            commands = meta.get(
                "commands",
                [],
            )

            if not commands:
                self._load_plugin(
                    plugin_name,
                    assistant,
                )

        original_process = (
            assistant
            .process_command
        )

        def lazy_process(command):
            text = (
                command
                .strip()
                .lower()
            )

            if text:
                for (
                    plugin_name,
                    meta,
                ) in (
                    self.plugins
                    .items()
                ):
                    commands = (
                        meta.get(
                            "commands",
                            [],
                        )
                    )

                    # preload plugin
                    # thì bỏ qua
                    if not commands:
                        continue

                    matched = any(
                        keyword.lower()
                        in text
                        for keyword
                        in commands
                    )

                    if not matched:
                        continue

                    # lazy load
                    if (
                        plugin_name
                        not in
                        self.loaded_plugins
                    ):
                        self._load_plugin(
                            plugin_name,
                            assistant,
                        )

                    # hot reload
                    self.reload_if_changed(
                        plugin_name,
                        assistant,
                    )

            return original_process(
                command
            )

        assistant.process_command = (
            lazy_process
        )


def register(assistant):
    assistant.loader = MyLoader()


plugin_info = {
    "enabled": True,
    "register": register,
}